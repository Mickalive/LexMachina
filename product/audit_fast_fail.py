#!/usr/bin/env python3
"""Why the independent-audit step dies in seconds - from committed evidence only.

Why this exists
---------------
Product run 50341527624's team job went green end to end (10/10 steps, lane
cycle ~1200 s, state validation, write scope, snapshot published), and its
audit job still produced no gate: the ``Independent audit`` step failed after
**16.0 s** with exit code 1 and exactly one generic annotation.  The previous
run, 50338982651, failed the same step after **17.0 s**.  Neither run's logs
are readable (job-logs endpoint HTTP 403 unauthenticated), so a *cause* cannot
be observed - but three things CAN be recomputed from bytes the lane already
commits, and each of them changes what the next auditor or the control-plane
maintainer should do:

1. **Pre-flight gates are not indicated.**  ``run-ox-with-retry.sh`` emits its
   own ``::error::`` lines before the agent starts (missing agent card, no
   healthy model, missing ``--model``).  Those become check-run annotations.
   When only the generic ``Process completed with exit code N`` annotation is
   present, those gates are *not indicated* as the failure.  This is an
   absence-of-evidence deduction over a captured annotation set, and it is
   labelled as such - never as a read of the step log.

2. **The wrapper's retry contract does not cover auth-class failures.**
   ``NETWORK_RE`` matches HTTP 429/500/502/503/504, timeouts and connection
   resets, but **not** 401/403/404.  A non-transient exit therefore never
   retries (``MAX_ATTEMPTS=8`` is unused) and the job fails in seconds.  An
   auth/permission/not-found failure would look exactly like this.  Read-only
   inspection of ``.github/**``: recorded here, never edited from a lane.

3. **This is a streak, not a one-off.**  Every committed
   ``CYCLE_*_run_jobs_raw.json`` is re-classified with
   :func:`product.audit_step_diagnosis.classify` and the trailing consecutive
   run of identical classifications is measured.  A recurring pathology is
   what the workflow's own audit prompt tells the auditor to mark BLOCKED
   rather than REVISE, so the streak is published as a number instead of
   being rediscovered run by run.

What it never does
------------------
* never writes ``results/audit/**`` or mints a gate (only the independent
  auditor may);
* never asserts a provider, auth, timeout or model cause - no log body was
  read, and the mechanism stays ``UNOBSERVED`` in the diagnosis artifact;
* never edits ``.github/**`` (control-plane scope: recorded, not edited);
* never treats a failed audit job as a product defect, a verdict or a
  rejection of the persisted team snapshot.

Usage
-----
    python3 product/audit_fast_fail.py --run-id 50341527624 \\
        --out results/product/orchestration/CYCLE_50341527624_audit_fast_fail.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ORCH = ROOT / "results" / "product" / "orchestration"
WRAPPER = ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"
SCHEMA = "product-audit-fast-fail/1"

# A step that fails inside a minute never reached an agent turn of any size.
FAST_FAIL_SECONDS = 60.0

# Signatures that the retry wrapper's NETWORK_RE would have to match for a
# failure to be retried.  401/403/404 are the auth/permission/not-found class.
TRANSIENT_PROBES = {
    "http_429": "HTTP 429",
    "http_500": "HTTP 500",
    "http_502": "HTTP 502",
    "http_503": "HTTP 503",
    "http_504": "HTTP 504",
    "http_401": "HTTP 401",
    "http_403": "HTTP 403",
    "http_404": "HTTP 404",
    "connection_reset": "connection reset by peer",
    "econnreset": "ECONNRESET",
}
AUTH_CLASS = ("http_401", "http_403", "http_404")

# `::error::` markers the wrapper itself prints BEFORE the agent runs.  Each
# one becomes a check-run annotation, so their absence in the captured set is
# evidence about which branch of the wrapper failed - as an absence, never as
# a log line.
PREFLIGHT_MARKERS = (
    "LEX_MODEL_HEALTH_MISSING",
    "LEX_NO_HEALTHY_FREE_TOOL_MODEL",
    "LEX_MODEL_ARGUMENT_MISSING",
    "Missing canonical agent registry",
    "has no agent definition",
    "lacks canonical card",
    "is disabled",
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rel(path: Path) -> str:
    """Repository-relative path when possible, absolute otherwise.

    A test drives the instrument with a synthetic wrapper outside the tree, so
    ``relative_to`` must not be allowed to raise on a legitimate input.
    """
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def wrapper_retry_coverage(wrapper: Path = WRAPPER) -> dict[str, Any]:
    """Read-only: which failure classes the retry wrapper treats as transient.

    Returns ``available=False`` when the wrapper is not present in this
    checkout (a lane may run from a tree that does not carry ``.github/**``);
    an unavailable wrapper is reported, never guessed at.
    """
    if not wrapper.is_file():
        return {"available": False, "path": _rel(wrapper),
                "reason": "wrapper absent from this checkout"}
    text = wrapper.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^NETWORK_RE='(.*)'$", text, re.MULTILINE)
    pattern = m.group(1) if m else None
    coverage = {}
    if pattern is None:
        coverage = {k: None for k in TRANSIENT_PROBES}
    else:
        for key, probe in TRANSIENT_PROBES.items():
            try:
                coverage[key] = bool(re.search(pattern, probe, re.IGNORECASE))
            except re.error:  # pragma: no cover - pattern is committed
                coverage[key] = None
    return {
        "available": True,
        "path": _rel(wrapper),
        "network_re_present": pattern is not None,
        "transient_signature_coverage": coverage,
        "auth_class_retried": all(coverage.get(k) is True for k in AUTH_CLASS),
        "note": (
            "Read-only inspection of a control-plane file. The wrapper is "
            "recorded, never edited from a lane: .github/** is control-plane "
            "scope. 'auth_class_retried=false' means an HTTP 401/403/404-class "
            "failure is NOT retried by this wrapper, so MAX_ATTEMPTS never "
            "comes into play for it."
        ),
    }


def preflight_gate_indications(snapshot: dict) -> dict[str, Any]:
    """Which wrapper pre-flight gates, if any, are indicated by annotations."""
    messages: list[str] = []
    annotations = snapshot.get("annotations")
    if isinstance(annotations, dict):
        for value in annotations.values():
            if isinstance(value, list):
                messages.extend(str(a.get("message") or "") for a in value
                                if isinstance(a, dict))
    for job in snapshot.get("jobs") or []:
        for ann in job.get("annotations") or []:
            if isinstance(ann, dict):
                messages.append(str(ann.get("message") or ""))
    indicated = sorted({
        marker for marker in PREFLIGHT_MARKERS
        for message in messages if marker in message
    })
    captured = len(messages)
    return {
        "captured_annotation_messages": captured,
        "markers_indicated": indicated,
        "any_pre_flight_gate_indicated": bool(indicated),
        "deduction": (
            "ABSENCE-OF-EVIDENCE over the captured annotation set: the "
            "wrapper prints its own ::error:: line for a missing agent card, "
            "an unhealthy model pool and a missing --model argument, and each "
            "line becomes a check-run annotation. None is present here, so "
            "those pre-flight gates are not indicated as the failure. This is "
            "not a read of the step log; the job-logs endpoint answered HTTP "
            f"{snapshot.get('logs_endpoint_status')}."
        ),
    }


def recurrence(target_run_id: str, orch_dir: Path = ORCH) -> dict[str, Any]:
    """Trailing streak of committed snapshots with the same classification.

    Every committed ``CYCLE_*_run_jobs_raw.json`` at or before the target run
    is re-classified from its own bytes with
    :func:`product.audit_step_diagnosis.classify` - the streak is measured,
    never asserted.  Snapshots whose run id cannot be parsed are reported
    instead of dropped silently.  Snapshots from *later* runs are excluded so
    a historical artifact stays reproducible after new runs add snapshots.
    """
    from product.audit_step_diagnosis import classify

    rows: list[tuple[int, str, str, float | None]] = []
    unparsable: list[str] = []
    for path in sorted(orch_dir.glob("CYCLE_*_run_jobs_raw.json")):
        try:
            snapshot = _load(path)
            rec = classify(snapshot)
            # Five committed snapshots predate the run-id field (their
            # ``run.id`` is null), so the id falls back to the artifact's own
            # CYCLE_<id>_run_jobs_raw.json name.  A name that does not yield an
            # integer is reported below rather than silently skipped.
            run_id = str(rec.get("run_id") or "").strip()
            if not run_id.isdigit():
                m = re.match(r"CYCLE_(\d+)_run_jobs_raw\.json$", path.name)
                if not m:
                    raise ValueError(
                        f"run id not derivable (run.id={run_id!r}, "
                        "filename has no CYCLE_<digits>_ prefix)")
                run_id = m.group(1)
            step_seconds = (rec.get("audit") or {}).get(
                "independent_audit_step_seconds")
            rows.append((int(run_id), str(rec.get("classification")),
                         path.name, step_seconds))
        except Exception as exc:  # noqa: BLE001 - reported, never fatal
            unparsable.append(f"{path.name}: {exc}")
    rows.sort(key=lambda r: r[0])
    target_id = int(target_run_id)
    rows_as_of = [row for row in rows if row[0] <= target_id]
    target = None
    for run_id, classification, name, seconds in rows_as_of:
        if run_id == target_id:
            target = (run_id, classification, name, seconds)
    if target is None:
        return {
            "available": False,
            "reason": "no committed run/jobs snapshot for this run id",
            "snapshots_classified": len(rows_as_of),
            "unparsable": unparsable,
        }
    streak: list[tuple[int, str, str, float | None]] = [target]
    for row in reversed(rows_as_of):
        if row[0] == target[0]:
            continue
        if row[0] < target[0] and row[1] == target[1]:
            streak.append(row)
        elif row[0] < target[0]:
            break
    streak.reverse()
    return {
        "available": True,
        "snapshots_classified": len(rows_as_of),
        "classification": target[1],
        "streak_length": len(streak),
        "streak_run_ids": [str(r[0]) for r in streak],
        "streak_step_seconds": [r[3] for r in streak],
        "streak_files": [r[2] for r in streak],
        "unparsable": unparsable,
        "note": (
            "Measured by re-classifying every committed run/jobs snapshot, so "
            "the streak is reproducible from bytes in this tree rather than "
            "narrated. The workflow's own audit prompt says a recurring "
            "repair pathology should be BLOCKED rather than an infinite "
            "REVISE; this block is input to that judgement, not a verdict."
        ),
    }


def build(run_id: str, snapshot: dict, *, orch_dir: Path = ORCH,
          wrapper: Path = WRAPPER) -> dict[str, Any]:
    """Assemble the fast-fail record for one run from committed inputs."""
    from product.audit_step_diagnosis import classify

    rec = classify(snapshot)
    audit = rec.get("audit") or {}
    mechanism = rec.get("mechanism") or {}
    step_seconds = audit.get("independent_audit_step_seconds")
    fast = bool(
        rec.get("classification") == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
        and step_seconds is not None and step_seconds <= FAST_FAIL_SECONDS
    )
    coverage = wrapper_retry_coverage(wrapper)
    gates = preflight_gate_indications(snapshot)
    streak = recurrence(str(run_id), orch_dir=orch_dir)
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "run_id": str(run_id),
        "classification": rec.get("classification"),
        "fast_fail": fast,
        "independent_audit_step_seconds": step_seconds,
        "exit_code": (rec.get("observed_failure") or {}).get("exit_code"),
        "logs_endpoint_status": snapshot.get("logs_endpoint_status"),
        "gate_file_written": audit.get("gate_file_written"),
        "integration": rec.get("integrate"),
        "pre_flight_gates": gates,
        "wrapper_retry_contract": coverage,
        "recurrence": streak,
        "mechanism_status": mechanism.get("status"),
        "claim": (
            (
                "INFERENCE, NOT A LOG-BACKED CAUSE: the producer's lane-cycle "
                f"step failed with exit code "
                f"{(rec.get('observed_failure') or {}).get('exit_code')} after "
                f"{(rec.get('team') or {}).get('failed_step_seconds')} s; the "
                "audit and integrate jobs were skipped, so no independent "
                "audit ran and no gate was written. This is an orchestration "
                "fact about the TEAM job, not a product defect, not a verdict "
                "and not an adjudication of the persisted team snapshot."
                + (
                    " The public check-run annotation explicitly names "
                    "LEX_ZERO_DELTA_REPAIR (exit 67, HEAD unchanged, clean "
                    "worktree): the zero-delta guard fired because the "
                    "producer found nothing to do, observed without any admin "
                    "log access." if any(
                        "LEX_ZERO_DELTA_REPAIR" in str(a.get("message") or "")
                        for value in (snapshot.get("annotations") or {}).values()
                        if isinstance(value, list) for a in value
                        if isinstance(a, dict))
                    else " The wrapper's own pre-flight ::error:: gates are "
                         "not indicated in the captured annotation set."
                )
                + " The job-logs endpoint answered HTTP "
                f"{snapshot.get('logs_endpoint_status')} and NO LOG BODY WAS "
                "READ: no provider, auth, timeout, quota or model cause is "
                "asserted here."
            )
            if rec.get("classification") == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
            else (
                "INFERENCE, NOT A LOG-BACKED CAUSE: the independent-audit step "
                f"ended with exit code "
                f"{(rec.get('observed_failure') or {}).get('exit_code')} after "
                f"{step_seconds} s, the wrapper's own pre-flight ::error:: gates "
                "are not indicated in the captured annotation set, and the retry "
                "wrapper did not classify the failure as transient (its "
                "NETWORK_RE covers 429/5xx and connection faults, not "
                "401/403/404), so no retry ran. An auth/permission-class failure "
                "would present exactly this way, but the job-logs endpoint "
                f"answered HTTP {snapshot.get('logs_endpoint_status')} and NO LOG "
                "BODY WAS READ: no provider, auth, timeout, quota or model cause "
                "is asserted, and the mechanism stays UNOBSERVED in "
                "CYCLE_<run>_resume_diagnosis.json. This is an orchestration "
                "fact about the audit job, not a product defect, not a verdict "
                "and not an adjudication of the persisted team snapshot."
            )
        ),
        "control_plane": (
            ".github/** is control-plane scope: recorded here, never edited "
            "from a lane. The actionable upstream item is the retry wrapper's "
            "transient-signature coverage (401/403/404 are absent), plus the "
            "already-recorded dead-guard items in factory-wide requirements."
        ),
        "claim_ceiling": (
            "Orchestration forensics over committed public run/jobs snapshots "
            "and a read-only inspection of the retry wrapper. No gate is "
            "minted, no run is accepted or rejected, no frozen bar, rubric or "
            "verdict contract is read or touched, and no product, legal or "
            "serve claim is made."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--raw", default=None,
                    help="committed run/jobs snapshot (default: the CYCLE_<id>_"
                         "run_jobs_raw.json in results/product/orchestration)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    raw = Path(args.raw) if args.raw else (
        ORCH / f"CYCLE_{args.run_id}_run_jobs_raw.json")
    if not raw.is_file():
        print(json.dumps({"error": "snapshot not found", "path": str(raw)}))
        return 2
    record = build(args.run_id, _load(raw))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "run_id": record["run_id"],
        "fast_fail": record["fast_fail"],
        "streak_length": record["recurrence"].get("streak_length"),
        "auth_class_retried": record["wrapper_retry_contract"].get(
            "auth_class_retried"),
        "pre_flight_gate_indicated": record["pre_flight_gates"].get(
            "any_pre_flight_gate_indicated"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
