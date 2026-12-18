#!/usr/bin/env python3
"""State update for evaluation operational resume run 50223369084.

Resumes persisted producer snapshot of run 50217553813 (team head
2dd60162e543d6b71ed9b333e0cfd2217b7b28a5). Additive only: no key or evidence
ref of the accepted base is removed; twins stay byte-identical; evidence_refs_n
is recomputed. accepted_run_id stays at 40258497460; no posture flag flips;
this run is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false.
Idempotent on re-run (late refs are folded in by later passes).

Run-order note: this script is executed AFTER the frozen pre-update
verification; its LATE_REFS are produced by the post-update verification,
final integrity gates, summary, write-scope and report steps; later idempotent
passes fold them into evidence_refs.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50223369084
RESUMED = 50217553813
SNAPSHOT_HEAD = "2dd60162e543d6b71ed9b333e0cfd2217b7b28a5"
RUN_DIR = "results/evaluation/operational_resume_50217553813"
API = "results/evaluation/orchestration/50223369084_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50217553813_AUDIT_READY.md"
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"

CORE_REFS = [
    "evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json",
    "evaluation/operational_resume_50223369084.py",
    "evaluation/state_update_50223369084.py",
    "evaluation/run_reused_multiling_prov_tests_50223369084.py",
    "tests/evaluation/test_operational_resume_50223369084.py",
    f"{RUN_DIR}/verification_50223369084.json",
    f"{RUN_DIR}/state_integrity_gate_50223369084.json",
    f"{RUN_DIR}/50223369084_nested_evidence_refs.json",
    f"{RUN_DIR}/preupdate_pristine_2dd60162_contract_shim.json",
    f"{RUN_DIR}/preupdate_worktree_resume_contract_shim.json",
    f"{RUN_DIR}/preupdate_worktree_multiling_prov_shim.json",
    "results/evaluation/orchestration/50223369084_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/50223369084_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50223369084_multiling_prov_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/50223369084_local_reexec.json",
]

LATE_REFS = [
    REPORT,
    "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_AMENDMENT_V1.json",
    "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_AMENDMENT_V2.json",
    "evaluation/operational_resume_50223369084_post_update.py",
    "evaluation/run_preexisting_state_test_check_50223369084.py",
    f"{RUN_DIR}/state_integrity_gate_50223369084_post_update.json",
    f"{RUN_DIR}/verification_post_update_50223369084.json",
    f"{RUN_DIR}/state_integrity_gate_50223369084_final.json",
    f"{RUN_DIR}/50223369084_nested_evidence_refs_post_update.json",
    f"{RUN_DIR}/preexisting_state_test_failures_50223369084.json",
    f"{RUN_DIR}/write_scope_50223369084.json",
    f"{RUN_DIR}/summary_50223369084.json",
]

NEW_REFS = list(dict.fromkeys(CORE_REFS + LATE_REFS))

NEXT = (
    "OPERATIONAL RESUME run 50223369084 resumed the persisted producer snapshot of run "
    "50217553813 (team ref 2dd60162 and team-attempt-1; no cycle/core/evaluation/50217553813/"
    "audit ref and no results/audit/evaluation/CYCLE_50217553813_GATE.json). ORCHESTRATION "
    "FAILURE of the snapshot: team job 154876976627 failed ONLY at step 'Run lane cycle' "
    "(2705 s, exit code 78; annotations 'Process completed with exit code 78.' and "
    "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3038' / 'Agent quantum ended cleanly; workflow "
    "must snapshot and resume rather than hang.'). The workflow skipped 'Validate active MVP "
    "producer state' and 'Enforce lane write scope'; 'Clean generated junk' and 'Persist team "
    "snapshot' succeeded (snapshot 2dd60162 pushed). Audit job 154895906414 and integrate job "
    "154895907154 were skipped; resilience job 154895905006 succeeded and dispatched this "
    "resume. Failure class WORK_QUANTUM_EXPIRED_EXIT_78 at the 2700 s quantum, proven by API "
    "metadata + annotations; agent-internal log bytes are NOT retrievable unauthenticated "
    "(HTTP 403) and are not claimed. A 12-run cross-lane control sweep shows the work-quantum "
    "class in BOTH lanes (50217791825 product, 50217553813 evaluation, 50206893193 evaluation), "
    "plus 8 audit-leg failures (exit 1, 54-124 s) and 1 lane-write-scope failure (exit 3), so "
    "the work-quantum class is systemic orchestration and distinct from the audit-leg and "
    "write-scope classes; sample, NOT a complete census. NOT a product defect, benchmark "
    "defect, human-gate problem or evaluation-lane defect. SNAPSHOT DELIVERABLE verified from "
    "committed bytes, no benchmark re-executed: twins byte-identical, evidence_refs_n == "
    "len(evidence_refs), 0 duplicates, 0 missing, freeze pins match, state-integrity gate "
    "ALL_CHECKS_PASS (11/11), nested-refs guard 6 unresolved / 0 top-level (baseline), "
    "workflow MVP-state validation condition holds (direction_version=68, cycle_status "
    "COMPLETE), v68 item-(1) correction note preserved+referenced at b10eeb3a, accepted gate "
    "40258497460 PASS/safe_to_integrate in tree, all posture flags false. Predecessor pack "
    "verdict records all SNAPSHOT_50214784018_VERIFIED_AUDIT_READY; its summary (04:13:08Z) "
    "predates the regenerated post-update records (04:15:28-41Z) and carries two stale "
    "self-hash fields (.post_update.sha256, .state.post_update_gate_sha256) - disclosed "
    "truthfully, NOT edited (preservation). v68 item (1) correction preserved, NOT re-derived. "
    "v68 item (2) conditional re-measure remains NOT_YET_DISCRIMINATING: accepted product "
    "mount unchanged at fe3e1030; no rejection/incumbent leg + full-family regeneration "
    "evidence; no synthetic stand-in, no frozen-bar movement, no serve verdict. accepted_run_id "
    "stays 40258497460. Standing negatives unchanged: LABEL_SOUND 5/65 unmet, GEOMETRY_SOUND "
    "0/3 unmet, both DO-NOT-SERVE orders stand, continue_recommended=false. Test reuse: "
    "multilingual/provenance suites unchanged under the no-pytest shim (pytest absent); "
    "per-file tuples match run 50217553813 exactly incl the standing pre-existing "
    "test_mount_provenance_gate.py 8 pass / 1 fail / 4 unsupported; disclosure-clobber restored "
    "and re-homed to 50223369084_local_reexec.json. Observable contract-test failures are "
    "PRE-EXISTING at snapshot head 2dd60162 (proven by arm-B worktree re-execution): stale "
    "hardcoded run-identity in test_state_preservation_guard.py, run-bound stamp fixture in "
    "test_operational_resume_50206893193.py, and two snapshot-diff baseline fixtures in "
    "test_operational_resume_50214784018.py and test_operational_resume_50217553813.py; no "
    "regression introduced, none edited. RECOMMENDATION: remain in operational-resume mode; "
    "the next discriminating action is v68 item (2) ONLY after Product lands the "
    "rejection/incumbent leg AND regenerates the full flagship family. Control-plane items "
    "(work-quantum class recurring in both lanes; unauthenticated job logs unavailable; stale "
    "durable state guard and historical run-bound fixtures) recorded, never edited from this "
    "lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification_50223369084.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json"
    hyp_path = REPO / "evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json"
    manifest_path = REPO / API / "MANIFEST.json"

    missing = [r for r in CORE_REFS if not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"missing core NEW_REFS: {missing}")
    refs_to_add = [r for r in NEW_REFS if (REPO / r).is_file()]

    state = json.loads(ROOT_STATE.read_text(encoding="utf-8"))

    if f"github_run_advance_{RUN}" not in state:
        state[f"github_run_advance_{RUN}"] = {
            "schema": "lex-evaluation-github-run-advance/1",
            "from": state.get("github_run"), "to": RUN,
            "resumed_from": state.get("resumed_run_id"), "resumed_to": RESUMED,
            "proposed_run_id_from": state.get("proposed_run_id"), "proposed_run_id_to": RUN,
            "snapshot_head": SNAPSHOT_HEAD, "direction_version": 68,
            "note": "operational resume of the persisted producer snapshot of run 50217553813; "
                    "run stamps advanced additively, no prior value deleted",
        }
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["resumed_run_id"] = RESUMED
    state["operational_resume_of"] = RESUMED
    state["direction_version"] = 68

    if f"prior_next_recommendation_before_{RUN}" not in state:
        state[f"prior_next_recommendation_before_{RUN}"] = state.get("next_recommendation")
    state["next_recommendation"] = NEXT
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"

    chain = state.get("resume_chain") or []
    if RUN not in chain:
        state["resume_chain"] = list(chain) + [RUN]
    state[f"resume_chain_staleness_disclosure_{RUN}"] = (
        "resume_chain is known-incomplete and is only ever appended to; intervening resumes "
        "are recorded under their own operational_resume_<run_id> / "
        "prior_next_recommendation_before_<run_id> keys."
    )

    h1 = verification["H1_orchestration_failure"]
    h2 = verification["H2_snapshot_deliverable_verifies"]

    state[f"operational_resume_{RUN}"] = {
        "schema": "lex-evaluation-operational-resume-run-state/1",
        "lane": "evaluation",
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "claim_bearing_run": RESUMED,
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "verdict": verification["verdict"],
        "exit_code": verification["exit_code"],
        "failed_hypotheses": verification["failed_hypotheses"],
        "verification_record": f"{RUN_DIR}/verification_50223369084.json",
        "verification_sha256": sha(ver_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(hyp_path),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50223369084.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50223369084.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "orchestration_capture_manifest_sha256": sha(manifest_path),
        "orchestration_failure": {
            "reported_only": True,
            "failure_class": "WORK_QUANTUM_EXPIRED_EXIT_78",
            "failed_step": "Run lane cycle",
            "exit_code": 78,
            "work_quantum_seconds": 2700,
            "team_job_id": 154876976627,
            "team_job_conclusion": h1["team_job"]["conclusion"],
            "team_job_duration_s": h1["team_job"]["duration_s"],
            "run_lane_cycle_step_duration_s": h1["team_job"]["run_lane_cycle_step_duration_s"],
            "skipped_steps": ["Validate active MVP producer state", "Enforce lane write scope"],
            "persist_snapshot_step": "success",
            "audit_job_id": 154895906414,
            "integrate_job_id": 154895907154,
            "resilience_job_id": 154895905006,
            "diagnosis": h1["diagnosis"],
            "diagnosis_confidence": h1["diagnosis_confidence"],
            "log_capture_limitation": h1["log_capture_limitation"],
            "cross_lane_control_sweep": {
                "n_rows": h1["control_sweep"]["n_rows"],
                "class_counts": h1["control_sweep"]["class_counts"],
                "work_quantum_rows": h1["control_sweep"]["work_quantum_rows"],
                "lanes_with_work_quantum": h1["control_sweep"]["lanes_with_work_quantum"],
                "scope": h1["control_sweep"]["scope"],
            },
            "jobs": {
                "team": h1["team_job"]["conclusion"],
                "audit": h1["audit_job"]["conclusion"],
                "integrate": h1["integrate_job"]["conclusion"],
                "resilience": h1["resilience_job"]["conclusion"],
            },
            "no_audit_ref": h1["no_audit_ref"],
            "no_gate_file": h1["no_gate_file"],
            "not_product_or_benchmark_or_human_defect": True,
        },
        "predecessor_summary_self_hash_disclosure": {
            "summary_path": h2["predecessor_summary_self_hash_check"]["summary_path"],
            "stale_fields": h2["predecessor_summary_self_hash_check"]["stale_fields"],
            "edited": False,
            "underlying_records_verify": h2["predecessor_summary_self_hash_check"]["underlying_records_verify"],
            "explanation": "summary generated 04:13:08Z predates the regenerated post-update records; preserved unedited, disclosed only",
        },
        "v68_ordered_work": {
            "item1_correction_note": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "item1_correction_note_preserved_not_derived": True,
            "item2_disposition": "NOT_YET_DISCRIMINATING",
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "universal_174k_benchmark_rerun": False,
            "no_frozen_bar_or_serve_verdict": True,
        },
        "state_integrity": {
            "twins_byte_identical": True,
            "evidence_refs_n_recomputed": True,
            "nested_refs_guard": {
                "n_unresolved": h2["nested_refs_guard"]["n_unresolved"],
                "n_top_level_unresolved": h2["nested_refs_guard"]["n_top_level_unresolved"],
            },
            "new_unresolved_refs_added_by_this_run": 0,
        },
        "test_execution": {
            "runner": "evaluation/no_pytest_runner.py (pytest ABSENT in producer image; "
                      "standing disclosure unchanged)",
            "reuse_record": "results/evaluation/orchestration/50223369084_reused_tests_multiling_prov.json",
            "standing_preexisting_multiling_failure": "tests/evaluation/test_mount_provenance_gate.py "
                                                      "(8 pass / 1 fail / 4 unsupported; identical "
                                                      "tuple to runs 48875118218, 50158548544, "
                                                      "50162312530, 50217553813)",
            "preexisting_state_test_failures_record":
                f"{RUN_DIR}/preexisting_state_test_failures_50223369084.json",
            "pytest": "ABSENT",
        },
        "posture": {
            "human_gate_ready": False, "machine_gate_ready": False,
            "ready_for_owner_session": False, "owner_decision_required": False,
            "serve_verdict_issued": False, "posture_flags_changed": False,
        },
        "claim_ceiling": verification["claim_ceiling"],
    }

    before = len(state.get("evidence_refs") or [])
    refs = list(dict.fromkeys(list(state.get("evidence_refs") or []) + refs_to_add))
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state[f"evidence_refs_added_by_{RUN}"] = sorted(set(refs_to_add))
    state[f"evidence_refs_added_count_{RUN}"] = len(set(refs_to_add))
    if f"evidence_refs_total_before_{RUN}" not in state:
        state[f"evidence_refs_total_before_{RUN}"] = before

    raw = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    ROOT_STATE.write_text(raw, encoding="utf-8")
    LANE_STATE.write_text(raw, encoding="utf-8")

    twin_ok = ROOT_STATE.read_bytes() == LANE_STATE.read_bytes()
    reloaded = json.loads(ROOT_STATE.read_text(encoding="utf-8"))
    missing_refs = [r for r in reloaded["evidence_refs"] if not (REPO / r).exists()]
    checks = {
        "twins_byte_identical": twin_ok,
        "evidence_refs_n_matches": reloaded["evidence_refs_n"] == len(reloaded["evidence_refs"]),
        "no_duplicate_refs": len(reloaded["evidence_refs"]) == len(set(reloaded["evidence_refs"])),
        "all_refs_resolve": missing_refs == [],
        "all_new_refs_exist": all((REPO / r).is_file() for r in refs_to_add),
        "run_stamps": (reloaded["github_run"] == RUN
                       and reloaded["proposed_run_id"] == RUN
                       and reloaded["resumed_run_id"] == RESUMED),
        "accepted_run_id_unchanged": reloaded["accepted_run_id"] == 40258497460,
        "posture_flags_false": all(reloaded.get(k) is False for k in (
            "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
            "owner_decision_required", "packet_admitted")),
        "continue_recommended_false": reloaded["continue_recommended"] is False,
        "baseline_keys_preserved": all(k in reloaded for k in (
            "lane", "direction_version", "evidence_tier", "cycle_status", "accepted_run_id",
            "evidence_refs", "evidence_refs_resolution", "next_recommendation",
            "metrics_summary", "frozen_protocol_digest", "no_universal_174k_benchmarks")),
        "accepted_gate_untouched": sha(REPO / "results/audit/evaluation/CYCLE_40258497460_GATE.json")
                                   == "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964",
        "correction_note_untouched":
            sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        "predecessor_summary_untouched":
            sha(REPO / "results/evaluation/operational_resume_50214784018/summary_50217553813.json")
            == "c4fd4bc146c893ec4fe986b66dd689166b47418db79642893047bd7ae6adafe0",
    }
    out = {
        "schema": "lex-evaluation-state-update/1", "lane": "evaluation", "direction_version": 68,
        "run_id": RUN, "resumed_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": checks, "all_pass": all(checks.values()),
        "evidence_refs_before": before, "evidence_refs_after": len(refs),
        "refs_added_this_run": sorted(set(refs_to_add)),
        "late_refs_still_absent": sorted(set(LATE_REFS) - set(refs_to_add)),
        "missing_refs": missing_refs[:20],
        "accepted_run_id": reloaded["accepted_run_id"], "accepted_run_id_advanced": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT", "accepted_as_evidence": False,
    }
    dst = REPO / RUN_DIR / "state_integrity_gate_50223369084_post_update.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=2))
    return 0 if out["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
