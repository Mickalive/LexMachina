#!/usr/bin/env python3
"""State update for evaluation operational resume run 50217553813.

Resumes persisted producer snapshot of run 50214784018 (team head
13ba67351f1f7170a626092fbd9502e8b07d4acf). Additive only: no key or evidence
ref of the accepted base is removed; twins stay byte-identical; evidence_refs_n
is recomputed. accepted_run_id stays at 40258497460; no posture flag flips;
this run is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false.
Idempotent on re-run (late refs are folded in by the second pass).

Run-order note (matches the lane's predecessor packs): this script is executed
AFTER the frozen pre-update verification, and its `LATE_REFS` are produced by
the post-update verification, final integrity gates, summary, write-scope and
report steps; the second (idempotent) pass then folds them into evidence_refs.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50217553813
RESUMED = 50214784018
SNAPSHOT_HEAD = "13ba67351f1f7170a626092fbd9502e8b07d4acf"
RUN_DIR = "results/evaluation/operational_resume_50214784018"
API = "results/evaluation/orchestration/50217553813_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50214784018_AUDIT_READY.md"
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"

# Refs that must exist before the FIRST pass.
CORE_REFS = [
    "evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50217553813.py",
    "evaluation/state_update_50217553813.py",
    "evaluation/run_reused_multiling_prov_tests_50217553813.py",
    "tests/evaluation/test_operational_resume_50217553813.py",
    f"{RUN_DIR}/verification_50217553813.json",
    f"{RUN_DIR}/state_integrity_gate_50217553813.json",
    f"{RUN_DIR}/50217553813_nested_evidence_refs.json",
    f"{RUN_DIR}/preupdate_pristine_13ba6735_contract_shim.json",
    f"{RUN_DIR}/preupdate_worktree_resume_contract_shim.json",
    f"{RUN_DIR}/preupdate_worktree_multiling_prov_shim.json",
    "results/evaluation/orchestration/50217553813_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/50217553813_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50217553813_multiling_prov_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/50217553813_local_reexec.json",
]

# Refs produced AFTER the first pass; folded in by the idempotent second pass.
LATE_REFS = [
    REPORT,
    "evaluation/operational_resume_50217553813_post_update.py",
    "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_AMENDMENT_V2.json",
    f"{RUN_DIR}/state_integrity_gate_50217553813_post_update.json",
    f"{RUN_DIR}/verification_post_update_50217553813.json",
    f"{RUN_DIR}/state_integrity_gate_50217553813_final.json",
    f"{RUN_DIR}/50217553813_nested_evidence_refs_post_update.json",
    f"{RUN_DIR}/preexisting_state_test_failures_50217553813.json",
    "evaluation/run_preexisting_state_test_check_50217553813.py",
    f"{RUN_DIR}/write_scope_50217553813.json",
    f"{RUN_DIR}/summary_50217553813.json",
]

NEW_REFS = list(dict.fromkeys(CORE_REFS + LATE_REFS))

NEXT = (
    "OPERATIONAL RESUME run 50217553813 resumed the persisted producer snapshot of run "
    "50214784018 (team ref 13ba6735; no cycle/core/evaluation/50214784018/audit ref and no "
    "results/audit/evaluation/CYCLE_50214784018_GATE.json). ORCHESTRATION FAILURE of the "
    "snapshot: team job 154867762557 green on every step (scope guard, MVP-state validation, "
    "snapshot persisted as 13ba6735 and force-pushed; zero annotations), audit job "
    "154876245861 failed ONLY at step 'Independent audit' (exit 1, 68 s job / 16 s step, "
    "annotation 'Process completed with exit code 1.'), audit scope/gate + persist steps "
    "skipped, integrate skipped, resilience succeeded and dispatched this resume. The audit "
    "job's log bytes were NOT retrievable in this run either (HTTP 403 'Must have admin rights "
    "to Repository.' unauthenticated; the predecessor pack recorded HTTP 401 with its workflow "
    "token), so the exact error string remains UNCONFIRMED. Diagnosis recorded as "
    "AUDIT_LEG_FAILURE_PROVIDER_OR_MODEL_RESOLUTION_SUSPECTED with confidence "
    "INFERENCE_NOT_LOG_PROVEN, NOT a log-proven claim. A cross-lane control sweep over the 10 "
    "most recent completed core-lane runs shows the identical audit-leg-only signature in BOTH "
    "lanes (10/10 audit jobs that ran failed at exactly 'Independent audit', 54-124 s, while "
    "10/11 team jobs were green), so the class is systemic orchestration/provider, not an "
    "evaluation-lane defect; the 54-124 s window excludes the work-quantum (rc 78, >=2700 s), "
    "stall and zero-delta (rc 67) classes. NOT an audit verdict, product defect, benchmark "
    "defect or human-gate problem. SNAPSHOT DELIVERABLE verified from committed bytes, no "
    "benchmark re-executed: twins byte-identical, evidence_refs_n == len(evidence_refs), all "
    "refs resolve, prior-pack freeze pins match, state-integrity gate ALL_CHECKS_PASS (11/11), "
    "nested-refs guard no worse than baseline 6 unresolved / 0 top-level, v68 item-(1) "
    "correction note present+referenced at b10eeb3a, accepted gate 40258497460 "
    "PASS/safe_to_integrate in tree, all posture flags false. v68 item (1) correction note "
    "(bypass clause superseded as explanation, 4/5 defects measurement stands) is PRESERVED and "
    "NOT re-derived. v68 item (2) conditional re-measure remains NOT_YET_DISCRIMINATING: no "
    "accepted product evidence proves the rejection/incumbent leg landed on the full flagship "
    "family AND the family regenerated (accepted product mount unchanged at fe3e1030); no "
    "synthetic stand-in, no frozen-bar movement, no serve verdict. accepted_run_id stays "
    "40258497460 (both-halves reading unchanged). Standing negatives unchanged: LABEL_SOUND "
    "5/65 unmet, GEOMETRY_SOUND 0/3 unmet, both DO-NOT-SERVE orders stand, continue_recommended="
    "false. Test reuse: accepted multilingual/provenance suites executed unchanged under the "
    "no-pytest shim (pytest absent in this image); their per-file outcome tuple matches run "
    "50162312530 exactly, including the standing pre-existing test_mount_provenance_gate.py "
    "8 pass / 1 fail / 4 unsupported. Three further contract-test failures are PRE-EXISTING at "
    "the pristine snapshot head 13ba6735 (proven by an arm-B worktree re-execution) and are "
    "invariant across this run's state update; they are recorded, not hidden. RECOMMENDATION: "
    "remain in operational-resume mode, no new same-question cycle; the next discriminating "
    "action is v68 item (2) ONLY after Product lands the rejection/incumbent leg AND "
    "regenerates the full flagship family. Control-plane items (systemic audit-leg provider/"
    "model-resolution failure across both lanes; the stale hardcoded run-identity block in "
    "tests/evaluation/test_state_preservation_guard.py left behind by run 50214784018) "
    "recorded, never edited from this lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification_50217553813.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json"
    hyp_path = REPO / "evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json"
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
            "note": "operational resume of the persisted producer snapshot of run 50214784018; "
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
        "verification_record": f"{RUN_DIR}/verification_50217553813.json",
        "verification_sha256": sha(ver_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(hyp_path),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50217553813.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50217553813.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "orchestration_capture_manifest_sha256": sha(manifest_path),
        "orchestration_failure": {
            "reported_only": True,
            "failed_step": "Independent audit",
            "audit_job_id": 154876245861,
            "team_job_id": 154867762557,
            "independent_audit_step_duration_s":
                h1["audit_job"]["independent_audit_step_duration_s"],
            "diagnosis": h1["diagnosis"],
            "diagnosis_confidence": h1["diagnosis_confidence"],
            "log_capture_limitation": h1["log_capture_limitation"],
            "cross_lane_control_sweep": {
                "n_rows": h1["control_sweep"]["n_rows"],
                "n_audit_jobs_that_ran": h1["control_sweep"]["n_audit_jobs_that_ran"],
                "n_audit_failed_at_independent_audit_only":
                    h1["control_sweep"]["n_audit_failed_at_independent_audit_only"],
                "lanes_covered": h1["control_sweep"]["lanes_covered"],
                "audit_duration_min_s": h1["control_sweep"]["audit_duration_min_s"],
                "audit_duration_max_s": h1["control_sweep"]["audit_duration_max_s"],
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
            "reuse_record": "results/evaluation/orchestration/50217553813_reused_tests_multiling_prov.json",
            "standing_preexisting_multiling_failure": "tests/evaluation/test_mount_provenance_gate.py "
                                                      "(8 pass / 1 fail / 4 unsupported; identical "
                                                      "tuple to runs 48875118218, 50158548544, 50162312530)",
            "preexisting_state_test_failures_record":
                f"{RUN_DIR}/preexisting_state_test_failures_50217553813.json",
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
            "owner_decision_required")),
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
    dst = REPO / RUN_DIR / "state_integrity_gate_50217553813_post_update.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=2))
    return 0 if out["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
