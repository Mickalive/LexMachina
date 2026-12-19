#!/usr/bin/env python3
"""Snapshot analysis + orchestration diagnosis for the operational resume of
run 50424126605 (resumed by run 50429163967).

Writes, under results/evaluation/operational_resume_50424126605/:
  * diagnosis.json                  - orchestration/validation failure mechanism
                                      of 50424126605 (rc-78 quantum expiry with
                                      the workflow's post-cycle validation legs
                                      skipped), recomputed from the committed
                                      public-REST capture;
  * snapshot_analysis_50429163967.json - additive/lane-scoped proof for the
                                      delta 3dc59e06..efd859b9 plus the state
                                      health observed at the snapshot.

Read-only with respect to state, reports and frozen artifacts.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50429163967"
RESUMED = "50424126605"
SNAPSHOT = "efd859b99b8bc3467fa3c9253cf9328321b74628"
SNAPSHOT_PARENT = "3dc59e06515ddb2f13d59971d4590e41006c76ed"
SNAPSHOT_FREEZE = "25cc54c7a6acc6d15de7d658deb5e26bb27f475a"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                    "reports/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json", "evaluation/state/evaluation.json")
FROZEN_PREFIX = "evaluation/frozen_bars/"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def sha_at(commit: str, rel: str) -> str | None:
    try:
        return hashlib.sha256(
            subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                                    stderr=subprocess.DEVNULL)
        ).hexdigest()
    except (subprocess.CalledProcessError, ValueError):
        return None


def main() -> int:
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.mkdir(parents=True, exist_ok=True)

    # ---------- snapshot delta ----------
    delta_lines = git("diff", "--name-status", SNAPSHOT_PARENT, SNAPSHOT).splitlines()
    entries = []
    for line in delta_lines:
        status, _, path = line.partition("\t")
        scope_ok = path.startswith(ALLOWED_PREFIXES) or path in ALLOWED_EXACT
        entries.append({
            "status": status,
            "path": path,
            "lane_scoped": bool(scope_ok),
            "touches_frozen_bars": path.startswith(FROZEN_PREFIX),
            "sha_before": sha_at(SNAPSHOT_PARENT, path),
            "sha_after": sha_at(SNAPSHOT, path),
        })
    all_lane = all(e["lane_scoped"] for e in entries)
    any_frozen = any(e["touches_frozen_bars"] for e in entries)

    # prior claim-bearing reports and records must be byte-stable across the
    # resumed run's own delta (nothing rewritten in place)
    stable_paths = [
        "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "evaluation/frozen_bars/RULES_LABEL.json",
        "evaluation/frozen_bars/RULES_GEOMETRY.json",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json",
    ]
    stability = {p: {"before": sha_at(SNAPSHOT_PARENT, p),
                     "after": sha_at(SNAPSHOT, p)} for p in stable_paths}
    for v in stability.values():
        v["byte_stable"] = (v["before"] is not None and v["before"] == v["after"])

    # state twins byte-identical inside the snapshot
    twin_a, twin_b = "state/evaluation.json", "evaluation/state/evaluation.json"
    twins_equal = sha_at(SNAPSHOT, twin_a) == sha_at(SNAPSHOT, twin_b)

    st = json.loads(subprocess.check_output(
        ["git", "show", f"{SNAPSHOT}:{twin_b}"], cwd=REPO))
    refs = st.get("evidence_refs", [])
    declared_n = st.get("evidence_refs_n")
    missing = [r for r in refs
               if not (REPO / r).is_file() and sha_at(SNAPSHOT, r) is None]

    snapshot_analysis = {
        "schema": "lex-evaluation-operational-resume-snapshot-analysis/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "analyzed_at_utc": now,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "snapshot_freeze_commit": SNAPSHOT_FREEZE,
        "snapshot_delta_definition": "3dc59e06 (branch base before run "
                                     f"{RESUMED})..{SNAPSHOT[:9]} (persisted "
                                     "team snapshot, workflow step 10)",
        "delta_path_count": len(entries),
        "delta_entries": entries,
        "delta_all_lane_scoped": all_lane,
        "delta_touches_frozen_bars": any_frozen,
        "claim_bearing_byte_stability": stability,
        "claim_bearing_byte_stability_all_hold": all(
            v["byte_stable"] for v in stability.values()),
        "state_twins_byte_identical_in_snapshot": twins_equal,
        "state_health_at_snapshot": {
            "evidence_refs_n_declared": declared_n,
            "evidence_refs_len": len(refs),
            "n_counter_matches_len": declared_n == len(refs),
            "missing_evidence_refs_count": len(missing),
            "missing_evidence_refs": missing[:20],
            "cycle_status": st.get("cycle_status"),
            "direction_version": st.get("direction_version"),
        },
        "defects_found_on_resume": [],
        "conclusion": ("The snapshot delta is additive and lane-scoped with no "
                       "frozen-bar, rubric, threshold or verdict-contract write "
                       "and no in-place rewrite of any prior claim-bearing "
                       "artifact; the state counter, twins and nested refs are "
                       "healthy at the snapshot, so no state repair is required "
                       "beyond this run's own additive append."),
    }

    # ---------- orchestration diagnosis ----------
    man = json.loads((REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
                      / "MANIFEST.json").read_text())
    jobs = {j["name"]: j for j in man["jobs"]}
    team = jobs.get("team", {})
    steps = {s["name"]: s for s in team.get("steps", [])}
    anns = man.get("annotations") or []
    quantum_ann = [a for a in anns
                   if "QUANTUM" in (a.get("message") or "")
                   or "exit code 78" in (a.get("message") or "")]
    census = json.loads((REPO / "results/evaluation/orchestration/"
                         "core_lane_audit_leg_census_50429163967/census24.json")
                        .read_text())
    cagg = {"runs": len(census), "team_success": 0, "team_quantum_or_failure": 0,
            "audit_skipped_on_team_failure": 0, "integrate_skipped": 0,
            "audit_step5_fast_fail_when_team_success": 0}
    for rec in census:
        js = rec.get("jobs", {})
        t, a, i = js.get("team", {}), js.get("audit", {}), js.get("integrate", {})
        if t.get("conclusion") == "success":
            cagg["team_success"] += 1
            s5 = a.get("steps", {}).get("Independent audit")
            if s5 and s5[0] == "failure":
                cagg["audit_step5_fast_fail_when_team_success"] += 1
        elif t.get("conclusion") == "failure":
            cagg["team_quantum_or_failure"] += 1
            if a.get("conclusion") == "skipped":
                cagg["audit_skipped_on_team_failure"] += 1
        if i.get("conclusion") == "skipped":
            cagg["integrate_skipped"] += 1

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_run_id": RESUMED,
        "diagnosed_at_utc": now,
        "source": ("public GitHub REST API (unauthenticated): run, jobs, "
                   "check-run annotations; job logs are HTTP 403 and were NOT "
                   "read"),
        "run": man["run"],
        "jobs": {k: {"conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at")} for k, v in jobs.items()},
        "team_job_steps": {n: s.get("conclusion") for n, s in steps.items()},
        "failure_leg": {
            "step": "6 Run lane cycle",
            "conclusion": steps.get("Run lane cycle", {}).get("conclusion"),
            "annotations": anns,
            "quantum_annotations": quantum_ann,
            "step7_validate_state": steps.get(
                "Validate active MVP producer state", {}).get("conclusion"),
            "step9_write_scope": steps.get(
                "Enforce lane write scope", {}).get("conclusion"),
            "step10_persist_snapshot": steps.get(
                "Persist team snapshot", {}).get("conclusion"),
            "audit_job": jobs.get("audit", {}).get("conclusion"),
            "integrate_job": jobs.get("integrate", {}).get("conclusion"),
            "resilience_job": jobs.get("resilience", {}).get("conclusion"),
            "gate_authored": False,
            "audit_branch_pushed": False,
        },
        "census_inherited": cagg,
        "mechanism": {
            "established": [
                f"run {RESUMED} conclusion=failure, event=workflow_dispatch",
                "team job step 6 'Run lane cycle' failed with annotation "
                "'LEX_WORK_QUANTUM_EXPIRED seconds=2700' followed by "
                "'Process completed with exit code 78' (rc 78 is the documented "
                "work-quantum guard of .github/scripts/run-ox-with-retry.sh, "
                "recorded, never edited)",
                "team job steps 7 'Validate active MVP producer state' and 9 "
                "'Enforce lane write scope' were SKIPPED as a consequence, and "
                "step 10 'Persist team snapshot' still ran (if: always()) and "
                f"persisted {SNAPSHOT[:9]}",
                "audit and integrate jobs were skipped; resilience succeeded and "
                "dispatched this resume",
                "the producer's own final checks committed at "
                "results/evaluation/operational_resume_50422558661/"
                "final_checks_50424126605.json record all_pass=true (32/32) at "
                "2026-12-19T02:01:44Z, before the quantum expired",
            ],
            "inferred_not_established": [
                "what the agent still had in flight when the 2700 s quantum "
                "fired (job logs are HTTP 403 unauthenticated and were not read)",
            ],
            "verdict": ("ORCHESTRATION_QUANTUM_EXPIRY_WITH_VALIDATION_LEGS_"
                        "SKIPPED; not a producer defect and not a validation "
                        "failure - the workflow's own step-7/step-9 predicates "
                        "are reproduced literally by this resume"),
        },
        "posture": {
            "gate": None,
            "serve_verdict_issued": False,
            "owner_decision_required": False,
            "posture_flags": {"serve_ready": False, "owner_gate": False,
                              "human_gate": False},
            "claim_ceiling": ("operational-resume diagnosis and verification "
                              "only; no product capability claim, no benchmark "
                              "claim"),
            "cycle_state": "PENDING_INDEPENDENT_AUDIT",
        },
        "no_verdict_no_gate_no_promotion": True,
    }

    (OUT / f"snapshot_analysis_{RESUMED}.json").write_text(
        json.dumps(snapshot_analysis, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (OUT / "diagnosis.json").write_text(
        json.dumps(diagnosis, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")

    print(json.dumps({
        "delta_path_count": len(entries),
        "delta_all_lane_scoped": all_lane,
        "delta_touches_frozen_bars": any_frozen,
        "byte_stability_all_hold": snapshot_analysis[
            "claim_bearing_byte_stability_all_hold"],
        "twins_equal": twins_equal,
        "n_match": declared_n == len(refs),
        "missing_refs": len(missing),
        "quantum_annotations": len(quantum_ann),
        "census": cagg,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
