#!/usr/bin/env python3
"""Parse a committed independent-audit job log into machine-checkable evidence.

Why this exists
---------------
Every resume in the 530xxxxx chain recorded ``mechanism.status = "UNOBSERVED"``
because the *unauthenticated* GitHub Actions job-log endpoint answers HTTP 403.
The runner's own persisted checkout token CAN read that endpoint (HTTP 200): the
response is a zip whose entry ``audit/5_Independent audit.txt`` is the failing
step's own log.  During run 53087988074 the audit log of run 53086911616 was
fetched, sanitized (secret-marker scan; zero hits) and committed as
``results/product/orchestration/CYCLE_53086911616_audit_logs/
53086911616_audit_independent_audit.log``.

The bytes name a mechanism the orchestration shell could not see:

* the wrapper selected ``opencode/big-pickle`` from the free model pool
  (``slot=53086911616 requested=opencode/x-preview-f-free selected=... index=2``)
  and started attempt 1 of 8 with a 2700 s quantum;
* the audit agent started and ran three read-only shell calls;
* the provider then answered
  ``Error: Free usage limit reached. Connect a provider or subscribe to
  OpenCode Go to keep going, or switch models.``;
* the wrapper printed ``OpenCode failed without transient/auth signature
  (rc=1)`` and the step ended with exit code 1, so ``Enforce audit scope and
  read gate`` and ``Persist audit snapshot`` were skipped and no gate existed.

That is a provider free-usage quota stop plus a control-plane retry-signature
gap: ``.github/scripts/run-ox-with-retry.sh``'s ``NETWORK_RE`` matches
``rate.?limit`` but not the literal ``Free usage limit``, so the wrapper never
retried nor switched models, and the audit job does not pin a model slot.  The
product lane records this as a control-plane hardening item (``.github/**`` is
never edited from a lane); it is NOT a product defect and NOT a verdict.

Design notes
------------
* ``parse_audit_job_log`` is a pure function of the committed bytes: the
  evidence JSON, the resume diagnosis and the cycle test re-derive the same
  numbers from the same file and sha256.
* ``build`` refuses to publish a log that still carries a secret-shaped token
  (``secret_lines``); a sanitized excerpt is only written with ``redactions``
  recorded explicitly.
* Nothing here writes an audit gate, labels a run accepted/rejected, edits
  ``.github/**`` or asserts anything about product quality.

Usage
-----
    python3 product/audit_job_log_evidence.py \\
        --log results/product/orchestration/CYCLE_53086911616_audit_logs/53086911616_audit_independent_audit.log \\
        --run-id 53086911616 --resuming-run-id 53087988074 \\
        --out results/product/orchestration/CYCLE_53086911616_audit_log_evidence.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "product-audit-job-log-evidence/1"

CLASS_FREE_USAGE_LIMIT = "AUDIT_MODEL_PROVIDER_FREE_USAGE_LIMIT"
CLASS_QUANTUM = "AUDIT_WORK_QUANTUM_EXPIRED"
CLASS_UNCLASSIFIED = "UNCLASSIFIED_AUDIT_FAILURE"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
POOL_RE = re.compile(
    r"LEX_MODEL_POOL size=(?P<size>\d+) slot=(?P<slot>\S+) "
    r"requested=(?P<requested>\S+) selected=(?P<selected>\S+) index=(?P<index>\d+)"
)
ATTEMPT_RE = re.compile(r"LEX_OX_ATTEMPT=(?P<attempt>\d+)/(?P<max>\d+)"
                        r"(?:\s+quantum=(?P<quantum>\d+)s)?")
QUANTUM_RE = re.compile(r"LEX_WORK_QUANTUM_EXPIRED")
PROVIDER_ERROR_RE = re.compile(r"(?m)^.*?Error:\s*(?P<message>[^\r\n]+)")
PROVIDER_ERROR_FILTER = re.compile(r"(usage limit|quota|rate.?limit)", re.I)
WRAPPER_FAIL_RE = re.compile(
    r"(?m)^.*?(?P<message>OpenCode failed [^\r\n]*?\(rc=(?P<rc>-?\d+)\))"
)
AGENT_START_RE = re.compile(r">\s*independent_auditor\s+·\s+(?P<model>\S+)")
SHELL_CALL_RE = re.compile(r"(?m)^\S+Z\s+\$\s+(?P<cmd>\S[^\r\n]*)")
#: The log line starts with an ISO timestamp + Z before the `$` prompt.
EXIT_RE = re.compile(r"Process completed with exit code\s+(-?\d+)")
ANNOTATION_RE = re.compile(r"##\[(?P<level>error|warning|notice)\](?P<text>.*)")
SECRET_RE = re.compile(
    r"(?i)(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"Bearer\s+[A-Za-z0-9._-]{20,}|"
    r"Authorization:\s*(?!\*\*\*)[A-Za-z0-9+/=]{20,})"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def secret_lines(text: str) -> list[int]:
    """Line numbers (1-based) that still look like a live credential."""
    return [i + 1 for i, line in enumerate(text.splitlines())
            if SECRET_RE.search(line)]


def parse_audit_job_log(text: str) -> dict[str, Any]:
    """Pure, total parse of the ``Independent audit`` step's own log."""
    clean = ANSI_RE.sub("", text)

    pools = [m.groupdict() for m in POOL_RE.finditer(clean)]
    pool = pools[-1] if pools else None

    attempts = []
    for m in ATTEMPT_RE.finditer(clean):
        attempts.append({
            "attempt": int(m.group("attempt")),
            "max_attempts": int(m.group("max")),
            "quantum_seconds": int(m.group("quantum")) if m.group("quantum") else None,
        })

    provider_error = None
    for m in PROVIDER_ERROR_RE.finditer(clean):
        message = m.group("message").strip()
        if PROVIDER_ERROR_FILTER.search(message):
            provider_error = {"message": message, "signature": "free_usage_limit"}

    wrapper = None
    wrapper_matches = list(WRAPPER_FAIL_RE.finditer(clean))
    if wrapper_matches:
        last = wrapper_matches[-1]
        wrapper = {
            "message": last.group("message").strip(),
            "rc": int(last.group("rc")),
            "classified_transient": "without transient" not in last.group("message"),
        }

    agent = AGENT_START_RE.search(clean)
    shell_calls = [m.group("cmd").strip()[:160]
                   for m in SHELL_CALL_RE.finditer(clean)]

    exit_codes = [int(m.group(1)) for m in EXIT_RE.finditer(clean)]
    annotation_errors = sorted({
        m.group("text").strip()[:200]
        for m in ANNOTATION_RE.finditer(clean)
        if m.group("level") == "error"
    })
    annotation_blob = "\n".join(
        m.group("text") for m in ANNOTATION_RE.finditer(clean)
    )

    free_usage = bool(provider_error and "usage limit" in
                      provider_error["message"].lower())
    markers = {
        "agent_card_ok": "LEX_AGENT_CARD_OK" in clean,
        "agent_started": bool(agent),
        "shell_calls": len(shell_calls),
        "free_usage_limit": free_usage,
        "non_transient_failure": bool(
            wrapper and "without transient" in wrapper["message"]
        ),
        "retry_started": len(attempts) > 1,
        "quantum_expired": bool(QUANTUM_RE.search(annotation_blob)),
        "annotation_error_lines": annotation_errors,
    }

    if free_usage:
        classification = CLASS_FREE_USAGE_LIMIT
        why = (
            "the provider answered 'Free usage limit reached' for the "
            "selected free model; the wrapper's transient-signature regex "
            "does not match that literal, so it logged 'OpenCode failed "
            "without transient/auth signature' and exited after "
            f"{attempts[-1]['attempt'] if attempts else 1}/"
            f"{attempts[-1]['max_attempts'] if attempts else 8} attempts "
            "without retrying or switching model"
        )
    elif markers["quantum_expired"]:
        classification = CLASS_QUANTUM
        why = "the wrapper's own work-quantum annotation fired"
    else:
        classification = CLASS_UNCLASSIFIED
        why = "none of the known audit-job failure markers were observed"

    return {
        "model_pool": pool,
        "agent": {
            "started": bool(agent),
            "selected_model_echo": agent.group("model") if agent else None,
            "shell_calls": shell_calls,
        },
        "attempts": attempts,
        "quantum_seconds": (
            attempts[-1].get("quantum_seconds") if attempts else None
        ),
        "provider_error": provider_error,
        "wrapper": wrapper,
        "exit_codes": exit_codes,
        "annotations": annotation_errors,
        "markers": markers,
        "classification": classification,
        "why": why,
    }


CONTROL_PLANE_ITEMS = (
    {
        "item": "free_usage_limit_not_retried_and_audit_model_unpinned",
        "owner": ("control-plane (.github/scripts/run-ox-with-retry.sh + "
                  ".github/workflows/core-lane.yml audit job)"),
        "detail": (
            "The wrapper's NETWORK_RE matches `rate.?limit` and HTTP "
            "429/5xx signatures but NOT the literal `Free usage limit "
            "reached` emitted by the free-model provider. Run 53086911616's "
            "independent-audit step logged LEX_MODEL_POOL ... "
            "selected=opencode/big-pickle index=2, LEX_OX_ATTEMPT=1/8 "
            "quantum=2700s, then the provider error, then `OpenCode failed "
            "without transient/auth signature (rc=1)` and exited 1 at ~15 s "
            "without retrying or rotating model; the audit job also sets no "
            "LEX_MODEL_SLOT so free-pool selection can vary per run. "
            "Intended upstream fix: treat free-usage/quota exhaustion as a "
            "retryable/switchable signature (or fail with an explicit quota "
            "annotation) and pin/rotate the audit model slot. .github/** is "
            "control-plane scope and is recorded here, never edited from a "
            "product lane."
        ),
    },
)


def build(
    log_path: Path,
    *,
    run_id: str,
    resuming_run_id: str,
    fetched_via: str,
    logs_endpoint_status: int = 200,
    unauthenticated_logs_endpoint_status: int = 403,
    extracted_entry: str = "audit/5_Independent audit.txt",
) -> dict[str, Any]:
    raw = Path(log_path).read_bytes()
    text = raw.decode("utf-8", errors="replace")
    hits = secret_lines(text)
    if hits:
        raise SystemExit(
            f"refusing to publish {log_path}: secret-shaped token on "
            f"line(s) {hits}; sanitize the excerpt first"
        )
    parsed = parse_audit_job_log(text)
    record = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "resuming_run_id": str(resuming_run_id),
        "run_id": str(run_id),
        "job": "audit",
        "log": {
            "file": str(log_path),
            "bytes": len(raw),
            "sha256": sha256_bytes(raw),
            "extracted_entry": extracted_entry,
            "fetched_via": fetched_via,
            "logs_endpoint_status": int(logs_endpoint_status),
            "unauthenticated_logs_endpoint_status": int(
                unauthenticated_logs_endpoint_status
            ),
            "secret_scan_lines": hits,
            "redactions": 0,
        },
        "runs": {str(run_id): parsed},
        "observed_failure_classes": [parsed["classification"]],
        "control_plane_items": [dict(i) for i in CONTROL_PLANE_ITEMS],
        "meaning": (
            "Observed evidence from the failing independent-audit step's own "
            "log. The failure is a provider free-usage quota stop compounded "
            "by a control-plane wrapper retry-signature gap; it is not a "
            "product defect, not a verdict and not a work-quantum expiry."
        ),
        "claim_ceiling": (
            "This artifact names why the audit step exited, from bytes the "
            "workflow itself printed. No gate is written, no run is labelled "
            "accepted or rejected, and no product/retrieval/legal claim is "
            "made."
        ),
    }
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", required=True, help="committed audit-step log")
    ap.add_argument("--run-id", required=True, help="failed run whose audit log this is")
    ap.add_argument("--resuming-run-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fetched-via", default=(
        "GitHub Actions run-log archive endpoint (HTTP 200) using the "
        "runner's persisted checkout token; entry "
        "audit/5_Independent audit.txt extracted during the resuming run; "
        "the unauthenticated public endpoint answers HTTP 403"
    ))
    ap.add_argument("--logs-endpoint-status", type=int, default=200)
    ap.add_argument("--unauth-logs-endpoint-status", type=int, default=403)
    args = ap.parse_args(argv)
    rec = build(
        Path(args.log), run_id=args.run_id, resuming_run_id=args.resuming_run_id,
        fetched_via=args.fetched_via,
        logs_endpoint_status=args.logs_endpoint_status,
        unauthenticated_logs_endpoint_status=args.unauth_logs_endpoint_status,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "classification": rec["runs"][str(args.run_id)]["classification"],
        "observed_failure_classes": rec["observed_failure_classes"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
