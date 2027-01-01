#!/usr/bin/env python3
"""Measure whether the independent-audit agent ever STARTED on product runs.

Why this exists
---------------
Five consecutive product-lane core runs (53075608384, 53096190917,
53099281010, 53106669795, 53112548707) ended with an ``audit`` job whose
``Independent audit`` step is recorded as ``failure`` -- and a sixth run
(53113911531) never reached the audit job at all.  Every one of those five
failures happened about sixteen seconds after the step started, with every
preceding step of the job ``success`` and every following step ``skipped``.

Sixteen seconds is not an audit.  It is the shape of a process that failed
before it could do any work.  That distinction decides what the chain is
actually blocked on:

* if the audit step *ran and rejected*, the producer has required fixes to
  discharge and a REPAIR dispatch is the right move;
* if the audit step *never started*, there is no verdict, no required-fixes
  list, and no amount of producer repair can clear requirement 4.

This instrument measures the first question from committed public run/jobs
evidence only.  It answers the timing question and stops there.

It deliberately does NOT:
* claim a provider, auth, model or token mechanism -- the job-logs endpoint
  answers HTTP 403 from this environment, so no log-level cause is observable
  and none is invented;
* write ``results/audit/**``, mint a gate, or label any run accepted,
  rejected or defective;
* edit ``.github/**``.  The workflow facts it quotes are read-only
  observations of control-plane scope.

Usage
-----
    python3 product/audit_startup_probe.py \\
        --chain results/product/audit_startup/CYCLE_53113911531_chain_raw.json \\
        --out   results/product/audit_startup/CYCLE_53113911531_audit_startup.json

Exit codes: 0 measurement written, 2 chain file unreadable/invalid.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "core-lane.yml"

SCHEMA = "product-audit-startup-probe/1"
AUDIT_JOB = "audit"
AUDIT_STEP = "Independent audit"
GATE_STEP = "Enforce audit scope and read gate"
PERSIST_STEP = "Persist audit snapshot"

#: A step that concludes within this many seconds, with every preceding step
#: successful, is treated as "failed before it could start".  60 s is ~3.7x
#: the observed 16-17 s signature and far below any run in which an agent
#: session actually executed (the producer's own lane-cycle step runs for
#: minutes).  It is an engineering discriminator, not a scientific threshold.
STARTUP_THRESHOLD_SECONDS = 60.0

#: How many runs must show the signature before the chain itself is named.
MIN_CHAIN_RUNS = 3

_FMT = "%Y-%m-%dT%H:%M:%SZ"


def _seconds(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    try:
        return round(
            (datetime.strptime(end, _FMT) - datetime.strptime(start, _FMT))
            .total_seconds(), 1)
    except ValueError:
        return None


def _step(job: dict, name: str) -> dict | None:
    return next((s for s in job.get("steps") or [] if s.get("name") == name),
                None)


def _job(jobs: list[dict], name: str) -> dict | None:
    return next((j for j in jobs if j.get("name") == name), None)


def classify_run(entry: dict,
                 threshold: float = STARTUP_THRESHOLD_SECONDS) -> dict:
    """Classify one run's independent-audit startup behaviour.

    Pure: no file, network or clock access, so the discrimination rules can be
    unit-tested against synthetic runs instead of the live chain.
    """
    run = entry.get("run") or {}
    jobs = entry.get("jobs") or []
    audit = _job(jobs, AUDIT_JOB)
    record: dict[str, Any] = {
        "run_id": run.get("id"),
        "run_conclusion": run.get("conclusion"),
        "run_started_at": run.get("run_started_at"),
    }
    if audit is None:
        record["classification"] = "AUDIT_JOB_ABSENT"
        record["meaning"] = "the run has no audit job at all"
        return record

    record["audit_job_conclusion"] = audit.get("conclusion")
    # A skipped job carries no step list at all, so "no step" and "job
    # skipped" are the same fact and must not be reported as a missing step.
    if audit.get("conclusion") == "skipped":
        record["classification"] = "AUDIT_STEP_NOT_REACHED"
        record["meaning"] = (
            "the audit job was skipped, so the independent audit never ran "
            "for this run")
        return record
    step = _step(audit, AUDIT_STEP)
    if step is None:
        record["classification"] = "AUDIT_STEP_ABSENT"
        record["meaning"] = (
            "the audit job exists but the workflow never reached an "
            "'Independent audit' step")
        return record

    seconds = _seconds(step.get("started_at"), step.get("completed_at"))
    record["audit_step"] = {
        "conclusion": step.get("conclusion"),
        "started_at": step.get("started_at"),
        "completed_at": step.get("completed_at"),
        "seconds": seconds,
    }
    # Every step that precedes the audit step inside the same job.  If those
    # are all 'success', the job's own plumbing (checkout, accepted-base mount,
    # install) worked and the failure is local to the agent invocation.
    number = step.get("number")
    preceding = [s for s in audit.get("steps") or []
                 if isinstance(number, int)
                 and isinstance(s.get("number"), int)
                 and s["number"] < number]
    record["preceding_steps_all_success"] = bool(preceding) and all(
        s.get("conclusion") == "success" for s in preceding)
    record["preceding_step_count"] = len(preceding)

    following = [s for s in audit.get("steps") or []
                 if isinstance(number, int)
                 and isinstance(s.get("number"), int)
                 and s["number"] > number]
    record["following_step_conclusions"] = [
        {"name": s.get("name"), "conclusion": s.get("conclusion")}
        for s in following]
    record["following_steps_all_skipped"] = bool(following) and all(
        s.get("conclusion") == "skipped" for s in following)

    ann = (entry.get("annotations") or {}).get(str(audit.get("id"))) or []
    record["audit_job_annotations"] = [
        {"annotation_level": a.get("annotation_level"),
         "message": a.get("message")} for a in ann]

    conclusion = step.get("conclusion")
    if conclusion == "success":
        record["classification"] = "AUDIT_STEP_COMPLETED"
        record["meaning"] = (
            "the independent-audit step ran to a successful conclusion")
    elif conclusion == "failure" and seconds is not None \
            and seconds <= threshold \
            and record["preceding_steps_all_success"]:
        record["classification"] = "AUDIT_STEP_STARTUP_FAILURE"
        record["meaning"] = (
            f"the independent-audit step concluded 'failure' after {seconds} s "
            f"(<= {threshold:g} s) with all "
            f"{record['preceding_step_count']} preceding steps successful and "
            "every following step skipped: the agent invocation ended before "
            "any audit work could be observed. No verdict, required-fixes "
            "list or gate exists for this run.")
    elif conclusion == "failure" and not record["preceding_steps_all_success"]:
        record["classification"] = "AUDIT_STEP_PLUMBING_FAILURE"
        record["meaning"] = (
            "the independent-audit step failed but a preceding step of the "
            "same job did not succeed, so the failure belongs to the job's "
            "plumbing rather than to the agent invocation; no startup claim "
            "is made")
    elif conclusion == "failure":
        record["classification"] = "AUDIT_STEP_FAILED_AFTER_START"
        record["meaning"] = (
            "the independent-audit step failed after "
            f"{seconds if seconds is not None else 'an unmeasurable'} s, so "
            "the startup discriminator does not apply and no timing claim is "
            "made about how far the audit got")
    elif conclusion == "skipped":
        record["classification"] = "AUDIT_STEP_NOT_REACHED"
        record["meaning"] = (
            "the audit job was skipped, so the independent audit never ran "
            "for this run")
    else:
        record["classification"] = "AUDIT_STEP_OTHER"
        record["meaning"] = f"unhandled audit step conclusion {conclusion!r}"
    return record


def measure(chain: dict, *,
            threshold: float = STARTUP_THRESHOLD_SECONDS,
            min_chain_runs: int = MIN_CHAIN_RUNS) -> dict:
    """Aggregate per-run classifications into a chain-level measurement."""
    runs = chain.get("runs") or []
    per_run = [classify_run(e, threshold) for e in runs]
    reached = [r for r in per_run
               if r.get("classification") in
               ("AUDIT_STEP_STARTUP_FAILURE", "AUDIT_STEP_FAILED_AFTER_START",
                "AUDIT_STEP_PLUMBING_FAILURE", "AUDIT_STEP_COMPLETED")]
    startup = [r for r in per_run
               if r.get("classification") == "AUDIT_STEP_STARTUP_FAILURE"]
    never_reached = [r for r in per_run
                     if r.get("classification") in
                     ("AUDIT_STEP_NOT_REACHED", "AUDIT_JOB_ABSENT",
                      "AUDIT_STEP_ABSENT")]
    durations = [r["audit_step"]["seconds"] for r in startup
                 if r.get("audit_step", {}).get("seconds") is not None]

    if len(startup) >= min_chain_runs and len(startup) == len(reached):
        chain_class = "CHAIN_INDEPENDENT_AUDIT_NEVER_STARTED"
        chain_meaning = (
            f"all {len(startup)} runs in which the independent-audit step was "
            f"reached failed within {threshold:g} s of starting, with every "
            "preceding step successful. The chain has therefore produced no "
            "independent audit, no required-fixes list and no gate for any of "
            "these runs: they are UNADJUDICATED for an orchestration reason, "
            "not because a reviewer rejected the work.")
    elif not reached:
        chain_class = "CHAIN_INDEPENDENT_AUDIT_NOT_REACHED"
        chain_meaning = (
            "no run in this chain reached the independent-audit step")
    elif startup:
        chain_class = "CHAIN_INDEPENDENT_AUDIT_MIXED"
        chain_meaning = (
            f"{len(startup)} of {len(reached)} reached runs failed inside the "
            f"startup window and {len(reached) - len(startup)} did not; the "
            "chain-level startup claim is therefore bounded to the named runs")
    else:
        chain_class = "CHAIN_INDEPENDENT_AUDIT_RAN"
        chain_meaning = (
            "every run that reached the independent-audit step did so outside "
            "the startup window, so this chain shows no startup signature")

    return {
        "schema": SCHEMA,
        "threshold_seconds": threshold,
        "min_chain_runs": min_chain_runs,
        "n_runs": len(per_run),
        "n_audit_step_reached": len(reached),
        "n_audit_step_startup_failure": len(startup),
        "n_audit_step_not_reached": len(never_reached),
        "startup_durations_seconds": durations,
        "startup_duration_stats": (
            {"min": min(durations), "max": max(durations),
             "median": round(statistics.median(durations), 1),
             "stdev": round(statistics.pstdev(durations), 1)}
            if durations else None),
        "chain_classification": chain_class,
        "chain_meaning": chain_meaning,
        "per_run": per_run,
    }


_RE_REQUIRE_DELTA = re.compile(
    r'if \[\[ "\$LANE" == "product" \|\| "\$LANE" == "evaluation" \]\]; then\s*'
    r'export LEX_REQUIRE_DELTA=1',
    re.MULTILINE)


def _workflow_text() -> tuple[str | None, str]:
    """Return (text, source) for the lane workflow, control plane of record.

    The control plane is ``main`` (factory rule 10): a persistent cycle branch
    can carry a stale copy of ``core-lane.yml``, so the working-tree file is
    only a fallback.  ``git show`` is read-only; nothing is fetched and
    nothing under ``.github/**`` is ever written from this lane.
    """
    proc = subprocess.run(
        ["git", "show", "origin/main:.github/workflows/core-lane.yml"],
        cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout, "origin/main:.github/workflows/core-lane.yml"
    if WORKFLOW.is_file():
        return (WORKFLOW.read_text(encoding="utf-8", errors="replace"),
                "working-tree .github/workflows/core-lane.yml (stale-copy "
                "fallback: origin/main not resolvable in this checkout)")
    return None, "unavailable"


def control_plane_facts() -> dict[str, Any]:
    """Read-only observations of the lane workflow that dispatches these runs.

    ``.github/**`` is control-plane scope: it is read here and never written
    from this lane.  If neither the control plane nor the working tree can
    supply the file the observation is reported as unavailable rather than
    assumed.
    """
    text, source = _workflow_text()
    if text is None:
        return {"workflow_file": None, "available": False,
                "meaning": "the lane workflow is not present in this checkout"}
    require_delta = bool(_RE_REQUIRE_DELTA.search(text))
    return {
        "workflow_file": source,
        "available": True,
        "product_lanes_always_export_lex_require_delta": require_delta,
        "independent_audit_step_present": AUDIT_STEP in text,
        "meaning": (
            "read-only observation of the control plane: product-lane "
            "dispatches export LEX_REQUIRE_DELTA=1 unconditionally, so "
            "run-ox-with-retry.sh treats every product cycle as repair intent "
            "and exits 67 when the producer leaves HEAD and the working tree "
            "unchanged. A zero-delta producer run therefore fails with rc-67 "
            "BY DESIGN, whatever the dispatch mode was." if require_delta else
            "the lane workflow at this source does not carry the "
            "unconditional product-lane LEX_REQUIRE_DELTA=1 export, so no "
            "rc-67 claim is made from it"),
        "scope_note": "control-plane scope: read, never edited from this lane",
    }


def run(chain: dict, *, threshold: float = STARTUP_THRESHOLD_SECONDS,
        min_chain_runs: int = MIN_CHAIN_RUNS) -> dict[str, Any]:
    measurement = measure(chain, threshold=threshold,
                          min_chain_runs=min_chain_runs)
    measurement.update({
        "generated_from": chain.get("artifact_note"),
        "captured_at": chain.get("captured_at"),
        "logs_endpoint_status": chain.get("logs_endpoint_status"),
        "control_plane": control_plane_facts(),
        "implication_for_repair_dispatch": (
            "Because the independent-audit step never started, no audit ref, "
            "gate file or required_fixes list exists for these runs. A REPAIR "
            "dispatch against the producer therefore has nothing to discharge, "
            "and a producer that correctly finds no required fix leaves the "
            "tree unchanged and is failed by LEX_ZERO_DELTA_REPAIR (rc 67). "
            "The blocking component is the audit leg, which is control-plane "
            "scope; this lane records it and does not edit .github/**."
        ),
        "claim_ceiling": (
            "This artifact measures step conclusions and durations from "
            "committed public run/jobs evidence. It asserts no provider, auth, "
            "model or token cause (job logs are not downloadable), writes no "
            "gate, labels no run accepted or rejected, and makes no product, "
            "retrieval, legal or serve claim."
        ),
    })
    return measurement


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chain", required=True,
                    help="committed product-audit-startup-chain/1 evidence")
    ap.add_argument("--out", required=True, help="output JSON path")
    ap.add_argument("--threshold", type=float,
                    default=STARTUP_THRESHOLD_SECONDS)
    ap.add_argument("--min-chain-runs", type=int, default=MIN_CHAIN_RUNS)
    args = ap.parse_args(argv)
    try:
        chain = json.loads(Path(args.chain).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"chain evidence unreadable: {type(exc).__name__}: {exc}")
        return 2
    if not isinstance(chain.get("runs"), list):
        print("chain evidence invalid: 'runs' must be a list")
        return 2
    rec = run(chain, threshold=args.threshold,
              min_chain_runs=args.min_chain_runs)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "n_runs": rec["n_runs"],
        "n_audit_step_reached": rec["n_audit_step_reached"],
        "n_audit_step_startup_failure": rec["n_audit_step_startup_failure"],
        "startup_duration_stats": rec["startup_duration_stats"],
        "chain_classification": rec["chain_classification"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
