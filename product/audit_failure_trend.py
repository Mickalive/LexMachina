#!/usr/bin/env python3
"""Cross-run trend of the independent-audit stop, from committed bytes only.

Why this exists
---------------
Every operational resume in this lane answers "why did the previous run stop
before a gate?" for ONE run.  That is necessary but not sufficient: the chain
has now stopped at the same step on several consecutive runs, and an auditor
needs the *pattern* in one committed, re-runnable artifact instead of
rediscovering it run by run.

This module reads

* every committed public run/jobs snapshot matching
  ``results/product/orchestration/CYCLE_*_run_jobs_raw.json`` (captured by
  :mod:`product.fetch_run_jobs_snapshot`), and
* the committed agent wrapper ``.github/scripts/run-ox-with-retry.sh`` bytes,

and writes ``results/product/orchestration/CYCLE_<run>_audit_failure_trend.json``:

* a per-run row: team / audit / integrate conclusions, the failed step and its
  duration, the observable check-run exit code, and whether the workflow ever
  reached its gate-read or gate-persist step;
* a summary derived from those rows (counts, the team-green-with-audit-failure
  run ids, the number of workflow-persisted gates in the corpus);
* the wrapper's *parsed* exit-code map (each numeric ``exit``/``return`` literal
  with its source line and context), so the observed exit codes can be checked
  against what the wrapper can actually emit;
* a clearly-labelled **bounded inference** for the observed ``exit 1`` on the
  ``Independent audit`` step: which emission sites in the committed step
  script + wrapper bytes could produce it, and which named wrapper paths
  (transient retry 75, zero-delta 67, pre-flight 64/65/66/76/77) are ruled out
  by the observed code.  Job logs answer HTTP 403, so no provider/auth/token
  mechanism is claimed.

It deliberately does NOT: write ``results/audit/**`` or ``reports/audit/**``,
mint a gate, label any run accepted or rejected, edit ``.github/**``, or fetch
anything from the network.

Usage
-----
    python3 product/audit_failure_trend.py --run-id 53265857190
    python3 product/audit_failure_trend.py --run-id X \\
        --out results/product/orchestration/CYCLE_X_audit_failure_trend.json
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

from product import audit_step_diagnosis as asd  # noqa: E402

SCHEMA = "product-audit-failure-trend/1"
SNAPSHOT_GLOB = "CYCLE_*_run_jobs_raw.json"
ORCH = REPO_ROOT / "results" / "product" / "orchestration"
WRAPPER = REPO_ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "core-lane.yml"

EXIT_RE = re.compile(
    r"(?<![\w$])(exit|return)\s+\"?(\d{1,2}|\$rc|\$\?)\"?(?![\w])")

# Exit-code anchors the committed wrapper names in its own text.  Each entry is
# matched against the source LINE the literal was parsed from, so a code is
# only given a meaning when its own context proves it.
CODE_ANCHORS: list[tuple[int, str, str]] = [
    (67, "LEX_ZERO_DELTA_REPAIR",
     "repair-intent zero-delta guard: HEAD unchanged and tree clean"),
    (75, "exit 75",
     "transient/network failure path: retries exhausted or stall detected"),
    (75, "return 75",
     "run_once returns 75 after the monitor killed a network-stalled child"),
    (75, "-eq 75",
     "retry-loop check: the previous attempt returned the stall code 75"),
    (70, "exit 70",
     "run_once could not cd into the working directory"),
    (64, "return 64",
     "agent registry missing/invalid (validate_registry)"),
    (65, "return 65",
     "requested agent card is LEGACY_DISABLED (validate_registry)"),
    (66, "return 66",
     "agent card count/id mismatch (validate_registry)"),
    (76, "return 76",
     "model health file missing or unhealthy (resolve_model_args)"),
    (77, "return 77",
     "no explicit --model argument (resolve_model_args)"),
    (1, "restore_overlay || exit 1",
     "opencode succeeded (rc 0) but restoring the main control-plane "
     "overlay failed"),
    (0, "LEX_NETWORK_STALL",
     "monitor stopped a network-stalled child (LEX_NETWORK_STALL)"),
    (0, "exit 0",
     "opencode succeeded: the wrapper exits 0 after overlay restore"),
    (0, "return 0",
     "early-return guard: nothing to do"),
]

PASSTHROUGH_MEANINGS: dict[str, str] = {
    "$rc": ("opencode child return code passed through unchanged when it "
            "carries no transient/network signature (no retry attempted)"),
    "$?": "pre-flight return code (validate_registry / resolve_model_args)",
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_wrapper_exit_codes(source: str) -> dict[str, Any]:
    """Parse every ``exit``/``return`` literal out of committed script bytes.

    The map is derived, never asserted: each literal keeps its source line and
    context so a reader can re-check it against the file.  ``$rc`` and ``$?``
    are recorded as passthroughs, not as numbers.
    """
    literals: list[dict[str, Any]] = []
    passthroughs: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for lineno, raw in enumerate(source.splitlines(), start=1):
        line = raw.strip()
        for m in EXIT_RE.finditer(line):
            kind, code = m.group(1), m.group(2)
            key = (code, line)
            if key in seen:
                continue
            seen.add(key)
            entry = {"code": code, "kind": kind, "line": lineno,
                     "context": line[:240]}
            if not code.isdigit():
                entry["meaning"] = PASSTHROUGH_MEANINGS.get(code)
                passthroughs.append(entry)
                continue
            icode = int(code)
            meaning = None
            for anchor_code, anchor_text, anchor_meaning in CODE_ANCHORS:
                if icode == anchor_code and anchor_text in line:
                    meaning = anchor_meaning
                    break
            entry["meaning"] = meaning
            literals.append(entry)
    numeric = sorted({int(e["code"]) for e in literals})
    return {
        "source": ".github/scripts/run-ox-with-retry.sh",
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "literals": literals,
        "numeric_exit_codes": numeric,
        "passthroughs": passthroughs,
        "pre_flight_codes_propagated_via_exit_dollar_q":
            "exit $?" in source and "|| exit $?" in source,
    }


def _audit_row(snapshot: dict, path: Path) -> dict[str, Any]:
    """One per-run row from one committed run/jobs snapshot.

    Classification is delegated to the lane's accepted instrument
    (:func:`product.audit_step_diagnosis.classify`) so this trend cannot drift
    from the per-run diagnoses it aggregates.
    """
    run = snapshot.get("run") or {}
    jobs = {j.get("name"): j for j in snapshot.get("jobs") or []}
    team, audit = jobs.get("team") or {}, jobs.get("audit") or {}
    integ = jobs.get("integrate") or {}
    cls = asd.classify(snapshot)
    a = cls.get("audit") or {}
    t = cls.get("team") or {}
    obs = cls.get("observed_failure") or {}
    obs_job = obs.get("job")
    return {
        "run_id": run.get("id"),
        "file": path.name,
        "run_name": run.get("name"),
        "run_conclusion": run.get("conclusion"),
        "classification": cls.get("classification"),
        "team_conclusion": t.get("conclusion"),
        "team_failed_step": t.get("failed_step"),
        "team_failed_step_seconds": t.get("failed_step_seconds"),
        "audit_conclusion": a.get("conclusion"),
        "audit_failed_step": a.get("failed_step"),
        "audit_failed_step_seconds": a.get("independent_audit_step_seconds"),
        "audit_exit_code": obs.get("exit_code") if obs_job == "audit" else None,
        "team_exit_code": obs.get("exit_code") if obs_job == "team" else None,
        "audit_gate_step": a.get("gate_step"),
        "audit_persist_step": a.get("persist_step"),
        "workflow_persisted_gate": a.get("gate_file_written") is True,
        "integrate_conclusion": integ.get("conclusion"),
        "logs_endpoint_status": snapshot.get("logs_endpoint_status"),
    }


def build(run_id: str, orch_dir: Path = ORCH) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for path in sorted(orch_dir.glob(SNAPSHOT_GLOB)):
        try:
            snapshot = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:  # pragma: no cover
            rows.append({"file": path.name, "unreadable": str(exc)})
            continue
        rows.append(_audit_row(snapshot, path))
    readable = [r for r in rows if "unreadable" not in r]

    by_class: dict[str, int] = {}
    for r in readable:
        by_class[r["classification"]] = by_class.get(r["classification"], 0) + 1

    team_green_audit_failed = [
        r["run_id"] for r in readable
        if r["team_conclusion"] == "success"
        and r["audit_conclusion"] == "failure"
    ]
    audit_step_failures = [
        r for r in readable if r["audit_failed_step"] == "Independent audit"]
    observed_exit_codes = sorted({
        r["audit_exit_code"] for r in audit_step_failures
        if r["audit_exit_code"] is not None})
    all_observed_exit_codes = sorted({
        c for r in readable for c in (r.get("audit_exit_code"),
                                      r.get("team_exit_code"))
        if c is not None})

    wrapper_source = WRAPPER.read_text() if WRAPPER.exists() else ""
    wrapper = parse_wrapper_exit_codes(wrapper_source)
    wrapper_numeric = set(wrapper["numeric_exit_codes"])
    wrapper_codes = wrapper_numeric | {p["code"] for p in wrapper["passthroughs"]}
    exit_codes_not_in_wrapper = [c for c in all_observed_exit_codes
                                 if str(c) not in wrapper_codes
                                 and c not in wrapper_numeric]

    # Bounded inference for the observed exit 1 on the Independent audit step.
    step_script = ""
    if WORKFLOW.exists():
        wf = WORKFLOW.read_text()
        marker = "- name: Independent audit"
        idx = wf.find(marker)
        if idx != -1:
            end = wf.find("\n      - name:", idx + len(marker))
            step_script = wf[idx:end if end != -1 else None]
    step_script_exit1 = "set -euo pipefail" in step_script and \
        "mkdir -p" in step_script

    inference_targets = [r for r in audit_step_failures
                         if r["audit_exit_code"] == 1]
    bounded: dict[str, Any] = {
        "applies_to_runs": [r["run_id"] for r in inference_targets],
        "observed": ("public check-run annotation 'Process completed with "
                     "exit code 1.' on the Independent audit step; job logs "
                     "answer HTTP 403, so no log text is available"),
        "candidate_emission_sites_from_committed_bytes": [
            ("step script `set -euo pipefail` abort before/around the wrapper "
             "(e.g. the `mkdir -p results/audit/<lane> ...` line fails)"
             if step_script_exit1 else
             "step script could not be located in this checkout"),
            ("wrapper passthrough `exit \"$rc\"`: the opencode child exited 1 "
             "without a transient/network signature, so the wrapper gave up "
             "on attempt 1 of MAX_ATTEMPTS=8 and did not retry"),
            ("wrapper `restore_overlay || exit 1`: opencode exited 0 but "
             "restoring the main control-plane overlay failed"),
        ],
        "ruled_out_by_the_observed_code": [
            "75 transient/network retry path (not observed)",
            "67 LEX_ZERO_DELTA_REPAIR zero-delta guard (not observed)",
            "64/65/66 agent-registry pre-flight (not observed)",
            "76/77 model-health/model-argument pre-flight (not observed)",
            "78 LEX_WORK_QUANTUM_EXPIRED (not observed on this run; also "
            "absent from the current wrapper bytes)",
        ],
        "status": "BOUNDED_INFERENCE",
        "still_unobserved": ("which of the candidate emission sites fired - "
                             "only job logs (HTTP 403, admin rights) could "
                             "separate them"),
        "not_claimed": ("no provider, auth, token, model or product-defect "
                        "mechanism is claimed; a failed audit job is an "
                        "orchestration outcome, never a verdict"),
    }

    return {
        "schema": SCHEMA,
        "generated_at": _now(),
        "run_id": str(run_id),
        "snapshot_glob": f"results/product/orchestration/{SNAPSHOT_GLOB}",
        "n_snapshots": len(readable),
        "n_unreadable": len(rows) - len(readable),
        "snapshots": rows,
        "summary": {
            "by_classification": by_class,
            "team_green_audit_failure_runs": team_green_audit_failed,
            "n_team_green_audit_failure": len(team_green_audit_failed),
            "audit_step_independent_audit_failures":
                [r["run_id"] for r in audit_step_failures],
            "audit_step_failure_seconds": [
                r["audit_failed_step_seconds"] for r in audit_step_failures],
            "audit_jobs_succeeded":
                sum(1 for r in readable if r["audit_conclusion"] == "success"),
            "workflow_persisted_gate_count":
                sum(1 for r in readable if r["workflow_persisted_gate"]),
            "integrate_success_count":
                sum(1 for r in readable
                    if r["integrate_conclusion"] == "success"),
            "observed_audit_exit_codes": observed_exit_codes,
            "observed_team_exit_codes": sorted({
                r["team_exit_code"] for r in readable
                if r.get("team_exit_code") is not None}),
            "observed_exit_codes_absent_from_wrapper_bytes":
                exit_codes_not_in_wrapper,
        },
        "wrapper_exit_code_map": wrapper,
        "exit_1_bounded_inference": bounded,
        "caveats": [
            "The wrapper re-executes the copy from origin/main at run time "
            "(`LATEST_WRAPPER` bootstrap invariant), so the parsed exit-code "
            "map describes the wrapper bytes committed in THIS checkout; "
            "earlier runs may have executed an older wrapper (e.g. the "
            "historical exit 78 quantum annotation has no literal in the "
            "current bytes).",
            "Snapshots are the lane's committed captures; runs whose snapshot "
            "was never captured are outside this corpus and are not counted "
            "either way.",
            "A failed audit job is an orchestration outcome: it writes no "
            "gate, is not a REVISE/BLOCKED verdict, and is not a product "
            "defect or regression.",
        ],
        "claim_ceiling": (
            "Trend and bounded inference over committed public run/jobs "
            "snapshots and committed wrapper bytes. It mints no gate, labels "
            "no run accepted or rejected, asserts no unobservable mechanism, "
            "and makes no product, retrieval, answer-quality, latency, "
            "frozen-bar or serve claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out) if args.out else (
        ORCH / f"CYCLE_{args.run_id}_audit_failure_trend.json")
    doc = build(args.run_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    try:
        shown = str(out.relative_to(REPO_ROOT))
    except ValueError:
        shown = str(out)
    s = doc["summary"]
    print(json.dumps({
        "out": shown,
        "n_snapshots": doc["n_snapshots"],
        "n_team_green_audit_failure": s["n_team_green_audit_failure"],
        "audit_jobs_succeeded": s["audit_jobs_succeeded"],
        "workflow_persisted_gate_count": s["workflow_persisted_gate_count"],
        "observed_audit_exit_codes": s["observed_audit_exit_codes"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
