#!/usr/bin/env python3
"""Parse committed core-lane AUDIT job logs into machine-checkable evidence.

Why this module exists (operational resume of run 53229956319)
---------------------------------------------------------------
Two consecutive product runs (53228607311, then its operational resume
53229956319) had a green ``team`` job whose snapshot reached the team ref,
and then died at the audit job's ``Independent audit`` step in 16-18 s --
long before the 2700 s work quantum, with no gate written and ``integrate``
skipped.  The run/jobs snapshot alone cannot distinguish a fast agent crash
from a model-pool refusal, so both runs were UNADJUDICATED.

The runner's persisted git-credentials token can read the job logs (HTTP
200).  The committed audit logs show the same failure in both runs::

    LEX_MODEL_POOL size=4 slot=53229956319 requested=opencode/x-preview-f-free \\
        selected=opencode/big-pickle index=2
    Error: Free usage limit reached. Connect a provider or subscribe to
        OpenCode Go to keep going, or switch models.
    OpenCode failed without transient/auth signature (rc=1)
    ##[error]Process completed with exit code 1.

The selected free-pool model's usage quota was exhausted.  The workflow
wrapper's transient regex (``rate.?limit|too many requests|...``) does not
match the literal sentence "Free usage limit reached", so the wrapper treats
the exit as non-transient, does not retry or switch models, and exits 1; the
gate step is skipped and no gate exists.

Operational resume 53234030647 observed the same refusal for run 53231690662,
whose audit job selected a different free slot
(``opencode/nemotron-3.5-lightning-free``, index 1) after the pool rotated:
the parser is unchanged and the evidence builder now derives its control-plane
wording from whichever run/model the logs actually show.

Design notes
------------
* ``parse_audit_log`` is a **pure function** of log text: no network, no
  git, no state.  The committed logs are the input, so the evidence JSON and
  cycle tests re-derive the same facts from the same bytes.
* Nothing here writes a gate, labels a run accepted/rejected, or edits
  ``.github/**`` (control plane, never edited from this lane).  Control-plane
  items are recorded for the director.
* Logs are fetched once by hand inside a run that has the token; this module
  only **reads** the committed copies and pins each with sha256.

Usage
-----
    python3 product/audit_step_log_evidence.py \\
        --logs-dir results/product/orchestration/CYCLE_53231690662_lane_cycle_logs \\
        --run-ids 53229956319 53228607311 \\
        --resuming-run-id 53231690662 \\
        --out results/product/orchestration/CYCLE_53231690662_audit_step_log_evidence.json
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

PRODUCT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PRODUCT_ROOT.parent
for _p in (str(PRODUCT_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product.lane_cycle_log_evidence import (  # noqa: E402
    ANNOTATION_LINE_RE,
    ATTEMPT_RE,
    EXIT_RE,
    POOL_RE,
)

SCHEMA = "product-audit-step-log-evidence/1"

CLASS_FREE_USAGE_LIMIT = "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
CLASS_QUANTUM = "AUDIT_WORK_QUANTUM_EXPIRED"
CLASS_MODEL_PARAMETER = "AUDIT_MODEL_UPSTREAM_REJECTED_REQUEST_PARAMETER"
CLASS_UNCLASSIFIED = "UNCLASSIFIED_AUDIT_FAILURE"

FREE_USAGE_LIMIT_RE = (
    r"Free usage limit reached\.?\s*Connect a provider or subscribe to "
    r"OpenCode Go to keep going, or switch models\.?"
)
UPSTREAM_RE = r"Upstream request failed: \[(?P<signature>[^\]]+)\]\s*(?P<detail>.*)"

def _control_plane_items(runs: dict[str, Any]) -> list[dict[str, Any]]:
    """Name the control-plane gaps visible in *these* observed audit logs.

    Derived from the parsed runs instead of a hard-coded model name: the free
    model pool rotates between runs (53228607311/53229956319 selected
    ``opencode/big-pickle`` at index 2; 53231690662 selected
    ``opencode/nemotron-3.5-lightning-free`` at index 1), and the finding
    holds for whichever free slot the wrapper lands on.
    """
    observed: list[str] = []
    for run_id, entry in runs.items():
        if not isinstance(entry, dict) or not entry.get("present"):
            continue
        pool = entry.get("model_pool") or {}
        if not pool.get("selected"):
            continue
        observed.append(
            f"run {run_id} selected {pool.get('selected')} "
            f"(index {pool.get('index') or '?'}, requested "
            f"{pool.get('requested') or '?'})"
        )
    observed_text = "; ".join(observed) if observed else (
        "no audit-job log was available for this evidence set")
    return [
        {
            "item": "free_model_pool_quota_not_measured_by_health_probe",
            "owner": (
                "control-plane (state/model_health.json + model-health "
                "workflow)"
            ),
            "detail": (
                "The model-health probe reports free models healthy based on "
                "catalog presence/tool invocation, not remaining free-tier "
                "quota; yet " + observed_text + " refused the request with "
                "'Free usage limit reached'. A pool slot marked healthy can "
                "exhaust its free-tier quota between probes, and the pool "
                "composition can rotate between runs, so a different healthy "
                "free slot can hit the same refusal."
            ),
        },
        {
            "item": "wrapper_does_not_retry_free_usage_limit",
            "owner": "control-plane (.github/scripts/run-ox-with-retry.sh)",
            "detail": (
                "The wrapper's NETWORK_RE matches 'too many requests' and "
                "'rate.?limit' but NOT the literal sentence 'Free usage limit "
                "reached', so it prints 'OpenCode failed without "
                "transient/auth signature (rc=1)' and exits 1 on attempt 1 of "
                "8 without retrying or rotating to another model in the pool. "
                "Recording only: .github/** is control-plane scope and is "
                "never edited from a lane."
            ),
        },
    ]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


FREE_USAGE_LIMIT_PAT = re.compile(FREE_USAGE_LIMIT_RE)
UPSTREAM_PAT = re.compile(UPSTREAM_RE)


def parse_audit_log(text: str) -> dict[str, Any]:
    """Derive the observable failure facts of one ``Independent audit`` log.

    Pure and total: an input that shows none of the known markers returns
    ``classification = UNCLASSIFIED_AUDIT_FAILURE`` with the markers it did
    see, rather than being folded into a neighbouring class.
    """
    pool = None
    for match in POOL_RE.finditer(text):
        pool = match.groupdict()  # last attempt wins if a retry happened
    quota_match = FREE_USAGE_LIMIT_PAT.search(text)
    upstream_match = None
    for match in UPSTREAM_PAT.finditer(text):
        upstream_match = {
            "signature": match.group("signature").strip(),
            "detail": match.group("detail").strip()[:300],
        }
    exit_codes = [int(m.group(1)) for m in EXIT_RE.finditer(text)]
    attempts = [
        {"attempt": int(a), "max_attempts": int(b)}
        for a, b in ATTEMPT_RE.findall(text)
    ]
    annotation_texts = [m.group("text") for m in ANNOTATION_LINE_RE.finditer(text)]
    annotation_blob = "\n".join(annotation_texts)

    def _annotation(marker: str) -> bool:
        return marker in annotation_blob

    markers = {
        "free_usage_limit": bool(quota_match),
        "non_transient_failure": "failed without transient" in text,
        "agent_card_ok": "LEX_AGENT_CARD_OK" in text,
        "quantum_expired": _annotation("LEX_WORK_QUANTUM_EXPIRED"),
        "annotation_error_lines": sorted(set(
            m.group("text").strip()[:200]
            for m in ANNOTATION_LINE_RE.finditer(text)
            if m.group("level") == "error"
        )),
    }

    if markers["quantum_expired"]:
        classification = CLASS_QUANTUM
        why = "the audit wrapper's work quantum expired before a gate was written"
    elif markers["free_usage_limit"]:
        classification = CLASS_FREE_USAGE_LIMIT
        why = (
            "the selected free-pool model refused the request with 'Free "
            "usage limit reached'; the wrapper treats the exit as "
            "non-transient, does not retry or switch models, and exits 1 "
            "before any gate is written"
        )
    elif upstream_match and upstream_match["signature"] == "unsupported_parameter":
        classification = CLASS_MODEL_PARAMETER
        why = (
            "the selected upstream rejected a request argument OpenCode "
            "sent; the wrapper treats it as non-transient, so the audit "
            "agent never starts"
        )
    else:
        classification = CLASS_UNCLASSIFIED
        why = "none of the known audit failure markers were observed"

    return {
        "model_pool": pool,
        "quota_error": (
            {
                "message": quota_match.group(0).strip()[:300],
                "wrapper_signature": "non_transient_failure",
            }
            if quota_match else None
        ),
        "upstream_error": upstream_match,
        "exit_codes": exit_codes,
        "attempts": attempts,
        "markers": markers,
        "classification": classification,
        "why": why,
    }


def build(logs_dir: Path, run_ids: list[str], *,
          fetched_via: str, logs_endpoint_status: int,
          resuming_run_id: str) -> dict[str, Any]:
    runs: dict[str, Any] = {}
    for run_id in run_ids:
        path = logs_dir / f"{run_id}_audit_independent_audit.log"
        if not path.is_file():
            runs[run_id] = {"file": None, "present": False}
            continue
        raw = path.read_bytes()
        parsed = parse_audit_log(raw.decode("utf-8", errors="replace"))
        runs[run_id] = {
            "file": str(path),
            "present": True,
            "bytes": len(raw),
            "sha256": sha256_bytes(raw),
            **parsed,
        }
    classes = sorted({r["classification"] for r in runs.values()
                      if r.get("present")})
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "resuming_run_id": str(resuming_run_id),
        "logs_dir": str(logs_dir),
        "fetched_via": fetched_via,
        "logs_endpoint_status": int(logs_endpoint_status),
        "runs": runs,
        "observed_failure_classes": classes,
        "control_plane_items": _control_plane_items(runs),
        "meaning": (
            "Observed evidence from the committed audit-job log(s) of the "
            "product run(s) that died at the 'Independent audit' step. It "
            "names a free-model-pool quota exhaustion plus a wrapper "
            "retry-classification gap: a control-plane failure, not a product "
            "verdict. No gate is written, no run is labelled accepted or "
            "rejected, and no frozen bar, rubric or threshold is touched."
        ),
        "claim_ceiling": (
            "This artifact names why the independent-audit step exited, from "
            "bytes the workflow itself printed. It asserts nothing about "
            "product quality, retrieval, answer, counter-authority or map "
            "utility."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--logs-dir", required=True)
    ap.add_argument("--run-ids", nargs="+", required=True)
    ap.add_argument("--resuming-run-id", required=True)
    ap.add_argument("--fetched-via", default=(
        "GitHub Actions job-log endpoint (HTTP 200) using the runner's "
        "persisted git-credentials token; downloaded during the resuming run"
    ))
    ap.add_argument("--logs-endpoint-status", type=int, default=200)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    record = build(
        Path(args.logs_dir), args.run_ids,
        fetched_via=args.fetched_via,
        logs_endpoint_status=args.logs_endpoint_status,
        resuming_run_id=args.resuming_run_id,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "classes": record["observed_failure_classes"],
        "runs": {k: v.get("classification") for k, v in record["runs"].items()},
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
