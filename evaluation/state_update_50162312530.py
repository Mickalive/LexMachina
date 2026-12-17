#!/usr/bin/env python3
"""State update for evaluation operational resume 50162312530.

Appends only this run's artifacts to both state files, advances
proposed_run_id/github_run, records the operational-resume block, and does NOT
advance accepted_run_id (40258497460 disclosure stands). Reused-test totals are
derived from the committed shim artifact, never hardcoded. Asserts after
writing: refs resolve, counts match, posture false. Writes
results/evaluation/operational_resume_50162312530/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50162312530
RESUMED = 50158548544

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50162312530_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50162312530_FREEZE_V1.json",
    "evaluation/operational_resume_50162312530.py",
    "tests/evaluation/test_operational_resume_50162312530.py",
    "evaluation/run_reused_multiling_prov_tests_50162312530.py",
    "evaluation/state_update_50162312530.py",
    "results/evaluation/operational_resume_50162312530/verification.json",
    "results/evaluation/operational_resume_50162312530/verification_replication.json",
    "results/evaluation/operational_resume_50162312530/state_integrity_post_update.json",
    "results/evaluation/orchestration/50162312530_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/50162312530_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/50162312530_resume_contract_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/50162312530_local_reexec.json",
    "results/evaluation/orchestration/50162312530_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50162312530_github_api/annotations_audit_50158548544.json",
    "results/evaluation/orchestration/50162312530_github_api/contents_blockers_evaluation_main.http",
    "results/evaluation/orchestration/50162312530_github_api/contents_blockers_evaluation_main.json",
    "results/evaluation/orchestration/50162312530_github_api/contents_state_evaluation_lab_evaluation.json",
    "results/evaluation/orchestration/50162312530_github_api/core_runs_page1.json",
    "results/evaluation/orchestration/50162312530_github_api/core_runs_page2.json",
    "results/evaluation/orchestration/50162312530_github_api/jobs_50155721607.json",
    "results/evaluation/orchestration/50162312530_github_api/jobs_50157230929.json",
    "results/evaluation/orchestration/50162312530_github_api/jobs_50158548544.json",
    "results/evaluation/orchestration/50162312530_github_api/run_50155721607.json",
    "results/evaluation/orchestration/50162312530_github_api/run_50157230929.json",
    "results/evaluation/orchestration/50162312530_github_api/run_50158548544.json",
    "results/evaluation/orchestration/50162312530_github_api/run_50158548544_logs.http",
    "results/evaluation/orchestration/50162312530_github_api/run_50158548544_logs.json",
    "reports/evaluation/OPERATIONAL_RESUME_50162312530_AUDIT_READY.md",
]
# Generated after the first state update on the final tree; appended on re-run.
LATE_REFS = [
    "results/evaluation/operational_resume_50162312530/verification_post_update_recheck.json",
    "results/evaluation/orchestration/50162312530_state_integrity_gate_shim.json",
]

NEXT = (
    "Operational resume 50162312530 verified the 50158548544 snapshot (team ref 1418670e == "
    "snapshot HEAD, durable delta persisted; origin/lab/evaluation unmoved at 84ad0cee, no audit "
    "ref) as AUDIT-READY without re-running it: H2 recomputed all prior-pack checks (verdict "
    "SNAPSHOT_50157230929_VERIFIED_AUDIT_READY, controls true, replication identical, freeze "
    "pins d91b5e1e/1dda184e/36ee249b/9a596dad/b5798c70, report shas 77e47db6/31a26509/1dda184e/"
    "d91b5e1e/36ee249b/0fe23169/57b631a6/3aa902ae/ab0ab1fe, reused totals 57/2/4, disclosure "
    "restore 07dff416, post-update recheck, state integrity) and both state files were sound "
    "pre-update (472/379 refs). ORCHESTRATION DIAGNOSIS (public read-only GitHub API, pinned "
    "captures, no token): run 50158548544 concluded failure because the AUDIT job failed at the "
    "'Independent audit' agent step (exit 1; check-run annotation 'Process completed with exit "
    "code 1.') BEFORE writing any gate - gate-reader and audit-persist skipped, integrate "
    "skipped, resilience success and it dispatched this resume. The same signature holds for "
    "50157230929 and product control 50155721607; in 170 captured core-lane runs there were 0 "
    "successes (164 failures, 2 cancelled), 96 evaluation runs with an 85-run failure chain; the "
    "accepted state already says continue_recommended=false and no blocker exists on main. Job "
    "logs are HTTP 403 unauthenticated, so the exact provider error is NOT established; it is an "
    "audit-leg loop, not an evaluation defect and not a verdict on the snapshot. "
    "Item-(2) on the current mount fe3e1030 under frozen definitions: P1 LANDED, P2 false "
    "(server/served 3<4, deficit 1, despite 52 bundles - set relation, never totals), P3 false "
    "(packet 39319405429: 0 scored counter candidates) => NOT_YET_DISCRIMINATING; no falsifier "
    "re-run, no synthetic stand-in. Multilingual/provenance reuse: 43/1/4 per-file identical to "
    "50158548544 (prior_all_match true); contract group 23/1 (our file 9/0, 50158548544's 9/0; "
    "the pre-existing 50157230929 contract failure is the same snapshot-relative "
    "environment-scoped assertion disclosed in the prior report and is not repaired); shim is an "
    "upper bound (4 unsupported NOT-RUN); 1 pre-existing mount-pin failure. "
    "RECOMMENDATION PIVOT_WITHIN_MISSION (loop-break): stop re-dispatching this resume chain; the "
    "director should repair the audit-leg invocation, or move to discriminating work that does not "
    "wait on Product (e.g. the frozen 24-cell retrieval cache benchmark), or commission a fresh "
    "freeze of the item-(1) correction against the current accepted product head. "
    "accepted_run_id remains 40258497460 (not advanced); this run PENDING_INDEPENDENT_AUDIT, "
    "accepted_as_evidence=false; continue_recommended=false; packet_admitted=false; "
    "machine_gate_ready=false; human_gate_ready=false; owner_decision_required=false. No 174k "
    "benchmark, no falsifier re-run, no frozen edit."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    verification = json.loads(
        (REPO / "results/evaluation/operational_resume_50162312530/verification.json")
        .read_text(encoding="utf-8"))
    reused = json.loads(
        (REPO / "results/evaluation/orchestration/50162312530_reused_tests_multiling_prov.json")
        .read_text(encoding="utf-8"))
    totals = dict(reused["totals"])
    totals["note"] = ("shim upper bound; multilingual/provenance group 43/1/4 per-file identical "
                      "to 50158548544; contract group 23/1 (our file 9/0 and 50158548544's 9/0; "
                      "the pre-existing 50157230929 contract failure is snapshot-relative and "
                      "disclosed); 4 unsupported NOT-RUN; 1 pre-existing mount-pin failure")
    o5 = verification["O5_orchestration_evidence_reported_only"]
    o6 = verification["O6_redispatch_loop_reported_only"]
    h4 = verification["H4_precondition_on_current_mount"]
    h2 = verification["H2_pack_integrity"]
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": verification["snapshot_head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(
            REPO / "results/evaluation/operational_resume_50162312530/verification.json"),
        "replication_sha256": sha(
            REPO / "results/evaluation/operational_resume_50162312530/verification_replication.json"),
        "verified_snapshot_pack": {
            "verification_sha256": h2.get("verification_sha256"),
            "replication_sha256": h2.get("replication_sha256"),
            "post_update_recheck_sha256": h2.get("post_update_recheck_sha256"),
            "verdict": h2.get("prior_verdict"),
        },
        "orchestration_diagnosis": o5["statement"],
        "orchestration_primary_run": o5["primary_run"],
        "orchestration_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "redispatch_loop": {
            "checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
            "captured_window": o6["captured_window"],
            "accepted_state_continue_recommended": o6["accepted_state_on_lab_evaluation"]["continue_recommended"],
            "blocker_file_http_status": o6["blocker_file_http_status"],
        },
        "job_logs_http_status": o5["job_logs_http_status"],
        "item2_disposition_current_mount": h4.get("item2_disposition"),
        "preconditions_current_mount": h4.get("preconditions"),
        "deficit_roles": (h4.get("set_relation") or {}).get("deficit_roles"),
        "post_repair_inventory_roles": (h4.get("post_repair_inventory") or {}).get("roles"),
        "packet_scored_candidates": (h4.get("packet_of_record") or {}).get("n_scored_counter_candidates_total"),
        "mount_head": h4.get("mount_head"),
        "reused_tests_totals_derived": totals,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
    }
    integrity = {"schema": "lex-evaluation-state-integrity-post-update/1",
                 "run_id": str(RUN), "files": {}}
    out = REPO / "results/evaluation/operational_resume_50162312530/state_integrity_post_update.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.is_file():
        out.write_text("{}\n", encoding="utf-8")
    refs_to_add = list(NEW_REFS) + [r for r in LATE_REFS if (REPO / r).is_file()]
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        p = REPO / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        if "prior_next_recommendation_before_50162312530" not in d:
            d["prior_next_recommendation_before_50162312530"] = d.get("next_recommendation")
        refs = d.get("evidence_refs") or []
        for r in refs_to_add:
            if r not in refs:
                refs.append(r)
        d["evidence_refs"] = refs
        d["evidence_refs_n"] = len(refs)
        d["accepted_run_id"] = 40258497460
        d["proposed_run_id"] = RUN
        d["github_run"] = RUN
        d["resumed_run_id"] = RESUMED
        d["operational_resume_of"] = RESUMED
        d["operational_resume_50162312530"] = block
        d["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["continue_recommended"] = False
        d["packet_admitted"] = False
        d["machine_gate_ready"] = False
        d["human_gate_ready"] = False
        d["owner_decision_required"] = False
        d["next_recommendation"] = NEXT
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        integrity["files"][rel] = {"n_refs": len(refs)}
    checks = []
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = json.loads((REPO / rel).read_text(encoding="utf-8"))
        refs = d["evidence_refs"]
        missing = [r for r in refs if not (REPO / r).is_file()]
        ok = (d["evidence_refs_n"] == len(refs) and missing == []
              and len(refs) == len(set(refs)) and d["direction_version"] == 68
              and d["cycle_status"] != "INITIALIZED"
              and d["packet_admitted"] is False and d["human_gate_ready"] is False
              and d["machine_gate_ready"] is False and d["owner_decision_required"] is False)
        checks.append({"file": rel, "all_pass": ok, "n_refs": len(refs), "missing": missing})
        integrity["files"][rel].update({"all_pass": ok, "missing": missing})
    integrity["all_pass"] = all(c["all_pass"] for c in checks)
    integrity["checks"] = checks
    out.write_text(json.dumps(integrity, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrity_all_pass": integrity["all_pass"],
                      "files": integrity["files"]}, indent=1))
    return 0 if integrity["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
