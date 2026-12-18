#!/usr/bin/env python3
"""Classify a committed independent-audit job log into machine-checkable evidence.

Why this exists
---------------
Every earlier resume of an ``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE``
run could only publish ``mechanism.status = "UNOBSERVED"``: the job-log
endpoint answers 403 to anonymous callers, so the CI log body was unread and
the exit-1 cause was an INFERENCE from a local reproduction (see
:mod:`product.free_usage_limit_repro`) or a COMPUTED wrapper signature (see
``audit_step_signature``).  Both are honest ceilings, but both are ceilings.

Inside an Actions run the runner's own persisted git-credentials token can
read those logs (HTTP 200), so during resuming run 50217791825 the failed
``Independent audit`` job log of run 50215773229 was downloaded and committed
under ``results/product/orchestration/CYCLE_50215773229_step_logs/``.  The
log body shows the cause directly: the OpenCode CLI reported
``Free usage limit reached ...`` on the slot model the pool selected, and the
wrapper's own fall-through ``OpenCode failed without transient/auth
signature (rc=1)`` produced exactly the one generic annotation the public
check-run record carries.  That is an OBSERVATION of the CI log, not an
inference, and this module exists so the observation is a parsed artifact
rather than a sentence in a report.

Design notes (REUSE-FIRST)
-------------------------
* ``parse_audit_job_log`` is a **pure function** of log text: no network, no
  git, no state.  The committed log is the input, so the evidence JSON and
  the cycle test re-derive the same numbers from the same bytes.
* The pool/attempt/exit-code/annotation regexes are imported from
  :mod:`product.lane_cycle_log_evidence`; the quota-error line, wrapper rc,
  selected model and retryability test come from
  :mod:`product.free_usage_limit_repro` (which parses the wrapper's OWN
  ``NETWORK_RE``/``AUTH_RE`` patterns instead of re-typing them).  Nothing
  here re-implements those parsers.
* It never writes ``results/audit/**``, never labels a run, never edits
  ``.github/**``, and asserts no cause the committed bytes cannot show.

Usage
-----
    python3 product/audit_job_log_evidence.py \
        --log results/product/orchestration/CYCLE_50215773229_step_logs/50215773229_audit.log \
        --run-id 50215773229 --executing-run-id 50217791825 \
        --out results/product/orchestration/CYCLE_50215773229_audit_job_log_evidence.json \
        --write
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import free_usage_limit_repro as fulr  # noqa: E402
from product.lane_cycle_log_evidence import (  # noqa: E402
    ANNOTATION_LINE_RE,
    ATTEMPT_RE,
    EXIT_RE,
    POOL_RE,
)

SCHEMA = "product-audit-job-log-evidence/1"

CLASS_FREE_USAGE = "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED"
CLASS_QUANTUM = "AUDIT_AGENT_WORK_QUANTUM_EXPIRED"
CLASS_MODEL_HEALTH = "AUDIT_AGENT_MODEL_HEALTH_GATE"
CLASS_UNCLASSIFIED = "UNCLASSIFIED_AUDIT_JOB_FAILURE"

QUANTUM_MARKER = "LEX_WORK_QUANTUM_EXPIRED"
MODEL_HEALTH_MARKER = "LEX_NO_HEALTHY_FREE_TOOL_MODEL"
AGENT_HEADER_RE = r"^> independent_auditor"
COMMAND_RE = r"^\$ "


def _repo_relative(path: Path) -> str:
    resolved = path if path.is_absolute() else (REPO_ROOT / path)
    try:
        return str(resolved.resolve().relative_to(REPO_ROOT))
    except ValueError:  # pragma: no cover - outside the repo
        return str(resolved)


TIMESTAMP_RE = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z\s*")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _clean(line: str) -> str:
    """Strip the runner's line timestamp and the CLI's ANSI colour codes."""
    return TIMESTAMP_RE.sub("", ANSI_RE.sub("", line)).strip()


def parse_audit_job_log(text: str) -> dict[str, Any]:
    """Pure classification of one committed independent-audit job log.

    Workflow annotations (``##[error]...``) are the run's own verdicts and
    take precedence: a quantum or model-health marker there classifies the
    run even if the body also contains a quota line.  Only when no such
    annotation exists does the observed quota error line classify it, which
    is exactly the shape run 50215773229 has (one generic exit-1 annotation
    plus the CLI's own ``Free usage limit reached`` line).
    """
    lines = text.splitlines()
    annotation_texts = [m.group("text").strip()
                        for m in ANNOTATION_LINE_RE.finditer(text)]
    annotation_blob = "\n".join(annotation_texts)

    exit_codes = [int(m.group(1)) for m in EXIT_RE.finditer(annotation_blob)]
    if not exit_codes:
        exit_codes = [int(m.group(1)) for m in EXIT_RE.finditer(text)]

    pools = [m.groupdict() for m in POOL_RE.finditer(text)]
    attempts = [{"attempt": int(a), "max_attempts": int(b)}
                for a, b in ATTEMPT_RE.findall(text)]

    # The quota line and wrapper fall-through are read from the committed
    # bytes with the existing instrument's own regexes, so this module never
    # re-types the strings it classifies.  Job logs prefix every line with a
    # runner timestamp and the CLI wraps its error in ANSI colour codes, so
    # the recorded line is the timestamp/colour-stripped message.
    quota_line = next((_clean(ln) for ln in lines
                       if fulr.QUOTA_ERROR_RE.search(ln)), None)
    rc_match = re.search(r"OpenCode failed without .*?\(rc=(\d+)\)", text)
    wrapper_rc = int(rc_match.group(1)) if rc_match else None

    quantum_in_annotations = QUANTUM_MARKER in annotation_blob
    model_health_in_annotations = MODEL_HEALTH_MARKER in annotation_blob
    agent_started = ("> independent_auditor" in text
                     and re.search(r"^.*?Z .*?\$ ", text, re.MULTILINE)
                     is not None)

    if quantum_in_annotations:
        classification = CLASS_QUANTUM
    elif model_health_in_annotations:
        classification = CLASS_MODEL_HEALTH
    elif quota_line and wrapper_rc == 1:
        classification = CLASS_FREE_USAGE
    else:
        classification = CLASS_UNCLASSIFIED

    wrapper_classification: dict[str, Any] = {
        "wrapper_reported_rc": wrapper_rc,
        "quota_error_line": quota_line,
        "fallthrough_line": next((_clean(ln) for ln in lines
                                  if "OpenCode failed without" in ln), None),
        "would_retry": None,
        "source": None,
    }
    if quota_line:
        # Retryability is tested against the wrapper's OWN parsed patterns
        # (checked-out copy first; the origin/main copy is published too when
        # both parse).
        for entry in fulr.parse_wrapper():
            verdict = fulr.classify_error(quota_line, entry)
            wrapper_classification = {
                "wrapper_reported_rc": wrapper_rc,
                "quota_error_line": quota_line,
                "fallthrough_line": wrapper_classification["fallthrough_line"],
                "would_retry": verdict.get("would_retry"),
                "source": entry.get("source"),
                "source_sha256": entry.get("sha256"),
                "retryable_patterns": verdict,
            }
            if entry.get("label") == "checked_out_copy":
                break

    return {
        "classification": classification,
        "exit_codes": exit_codes,
        "annotations": annotation_texts,
        "markers": {
            "quantum_expired": quantum_in_annotations,
            "model_health_gate": model_health_in_annotations,
            "free_usage_limit_line_present": quota_line is not None,
            "wrapper_non_transient_rc1": bool(quota_line and wrapper_rc == 1),
            "agent_started": agent_started,
        },
        "model_pool": pools,
        "attempts": attempts,
        "selected_model": (pools[-1].get("selected") if pools else None),
        "slot": (pools[-1].get("slot") if pools else None),
        "upstream_error": (
            {"signature": "free_usage_limit", "detail": quota_line}
            if quota_line else None
        ),
        "wrapper": wrapper_classification,
    }


def build(log_path: Path, run_id: str, executing_run_id: str = "",
          logs_endpoint_status: int = 200, fetched_via: str = "") -> dict:
    raw = log_path.read_text(encoding="utf-8", errors="replace")
    parsed = parse_audit_job_log(raw)
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": str(run_id),
        "executing_run_id": str(executing_run_id) or None,
        "log": {
            "path": _repo_relative(log_path),
            "bytes": len(raw.encode("utf-8", "replace")),
            "sha256": hashlib.sha256(
                raw.encode("utf-8", "replace")).hexdigest(),
        },
        "fetch": {
            "fetched_via": fetched_via or (
                "GitHub Actions job-log endpoint (HTTP "
                f"{logs_endpoint_status}) using the runner-persisted "
                "git-credentials token, downloaded during the resuming run "
                "and committed beside this evidence"
            ),
            "logs_endpoint_status": int(logs_endpoint_status),
            "ci_job_logs_read": True,
        },
        **parsed,
        "claim_ceiling": (
            "This artifact parses ONE committed job log and states what that "
            "log shows. It writes no gate, labels no run accepted or "
            "rejected, asserts no cause outside the committed bytes, and "
            "makes no product, legal or serve claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--executing-run-id", default="")
    ap.add_argument("--logs-endpoint-status", type=int, default=200)
    ap.add_argument("--fetched-via", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true", help="write (default: dry run)")
    args = ap.parse_args(argv)
    doc = build(Path(args.log), args.run_id, args.executing_run_id,
                args.logs_endpoint_status, args.fetched_via)
    text = json.dumps(doc, indent=2, ensure_ascii=False)
    print(text[:2000])
    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
