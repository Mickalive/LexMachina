#!/usr/bin/env python3
"""Contract tests for operational-resume run 50351760586 (v68 evaluation lane).

Plain pytest-style tests executed under evaluation/no_pytest_runner.py (pytest is
absent in the producer image). No test mutates the repository, edits a frozen
artifact, executes a benchmark/falsifier, or touches the resumed snapshot's
partial artifacts. State-dependent cases run after the additive state update of
this run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50351760586"
RESUMED = "50342982623"
PREDECESSOR = "50337940969"
SNAP_HEAD = "a67f046cd213e700d5ecf08faf1d408c85796c63"
STATE_AT_SNAPSHOT_SHA = "3109d894618b2d9bf9c92ee63352d1b6e253ed2d5064e2c4de23c8fe2781bb75"
BASELINE_STATE_SHA = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"

HYP_SHA = "947f951fea8d29590d0275add09dfc134811b63e3950ab56f5b8d309634b7482"
FREEZE_SHA = "fb280c9a00a9051be11d3c1e6bd83b376bc3d05a375a217994e9f51406d4cac1"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
PRIOR_CONTRACT_SHA = "68fc48516dcd70037acfea51b870ad6ee2c12231bede2854edd4550daa9469d9"

FROZEN_PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
}
REUSED_TEST_PINS = {
    "tests/evaluation/test_multilingual_counter_probe_validity.py":
        "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5",
    "tests/evaluation/test_mount_provenance_gate.py":
        "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd",
    "tests/evaluation/test_audit_correction_verification.py":
        "c81e1a5b91532e183f59870e898c85c4c8bacd2802190de8b31665b23f9befd5",
}
SNAPSHOT_PINS = {
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json":
        "a42bba232999626f9993c2b76eb1fe6bd6a4ee12922dd904c3fccb707cb283e5",
    f"evaluation/operational_resume_{RESUMED}.py":
        "264372c1d269af964e28bed239478fbca956c62e91bcebc2d343ba01a5c110fd",
    f"evaluation/rest_capture_{RESUMED}.py":
        "d627500eed4d9d94b05b640f1c549a6b534fdd5f62f390b964014e8cb15ab3fc",
    f"results/evaluation/orchestration/{RESUMED}_github_api/MANIFEST.json":
        "6602cc5fe1f98892dc6b1ee183e75663cdc1e56ae7d47ee8a651fc24925bb45a",
}


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_first_pair_and_pins():
    assert sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json") == HYP_SHA
    assert sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json") == FREEZE_SHA
    freeze = load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["frozen_inputs"]["snapshot_of_record"]["head"] == SNAP_HEAD
    assert freeze["frozen_inputs"]["state_at_freeze"]["snapshot_state"]["sha256"] == STATE_AT_SNAPSHOT_SHA


def test_diagnosis_classifies_quantum_expiry_and_discloses_log_limitation():
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert "PRODUCER-LEG-QUANTUM-EXPIRY" in diag["defect_class"]
    leg = diag["failing_leg"]
    assert leg["job"] == "team"
    assert leg["step_number"] == 6
    assert leg["step_conclusion"] == "failure"
    assert leg["exit_code"] == 78
    assert leg["step_duration_s"] == 2705
    assert leg["work_quantum_seconds"] == 2700
    assert leg["duration_beyond_quantum_s"] == 5
    assert leg["job_log"]["http_status"] == 403
    assert leg["job_log"]["retrievable"] is False
    msgs = leg["annotation_messages"]
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2332" == m for m in msgs)
    assert any("Agent quantum ended cleanly" in m for m in msgs)
    assert any("exit code 78" in m for m in msgs)
    assert "steps 7" in diag["what_this_is_not"] or "step 7" in diag["what_this_is_not"]
    assert len(diag["classification"]["INFERRED_NOT_ESTABLISHED"]) >= 1
    assert any("log" in x and ("403" in x or "inaccessible" in x)
               for x in diag["classification"]["INFERRED_NOT_ESTABLISHED"])
    assert "ESTABLISHED" in diag["classification"]
    assert diag["producer_leg_status"]["conclusion"] == "failure"
    assert diag["producer_leg_status"]["all_steps_success"] is False
    assert diag["producer_leg_status"]["persisted_commit"] == SNAP_HEAD
    assert not diag["promotion_checks"]["audit_ref_present_for_resumed"]
    assert diag["promotion_checks"]["accept_commits_for_resumed"] == []
    assert diag["promotion_checks"]["gate_file_in_producer_tree"] is False


def test_producer_leg_validations_were_skipped_not_passed():
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    leg = diag["producer_leg_status"]
    assert leg["step6_run_lane_cycle"]["conclusion"] == "failure"
    assert leg["step7_validate_state"]["conclusion"] == "skipped"
    assert leg["step9_write_scope"]["conclusion"] == "skipped"
    assert leg["step10_persist"]["conclusion"] == "success"
    assert leg["workflow_validations_passed_in_failed_run"] == []
    assert diag["failing_leg"]["steps_skipped"] == [
        "Validate active MVP producer state", "Enforce lane write scope"]


def test_snapshot_preserved_and_pins_match():
    ver = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json")
    assert ver["head_parent_is_snapshot"] is True
    assert ver["origin_remote_matches_snapshot"] is True
    assert ver["origin_team_attempt_1_matches_snapshot"] is True
    assert ver["all_pins_match"] is True
    assert ver["prior_artifacts_all_exist"] is True
    assert ver["state_at_snapshot"]["twins_byte_identical"] is True
    assert ver["state_at_snapshot"]["state_sha256"] == STATE_AT_SNAPSHOT_SHA
    assert ver["state_at_snapshot"]["keys"] == 255
    assert ver["state_at_snapshot"]["evidence_refs"] == 1319
    assert ver["state_at_snapshot"]["canonical_bytes_match"] is True
    assert ver["state_unchanged_vs_parent"]["byte_identical"] is True
    assert ver["additive_vs_baseline"]["keys_removed"] == []
    assert ver["additive_vs_baseline"]["refs_removed_count"] == 0
    assert ver["baseline_state"]["sha256"] == BASELINE_STATE_SHA
    assert ver["snapshot_delta_from_parent"]["n_paths"] == 21
    assert ver["snapshot_delta_from_parent"]["n_added"] == 21
    assert ver["snapshot_delta_from_parent"]["out_of_scope_paths"] == []
    assert ver["snapshot_artifacts_byte_exact"]["n_checked"] == 21
    assert ver["snapshot_artifacts_byte_exact"]["all_exact"] is True
    assert ver["frozen_bars_untouched"] is True
    for rel, pin in SNAPSHOT_PINS.items():
        assert sha(rel) == pin


def test_partial_snapshot_finding_published_not_repaired():
    find = load(f"results/evaluation/operational_resume_{RUN}/partial_snapshot_finding_{RUN}.json")
    assert find["finding"] == "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY"
    assert find["what_is_missing_from_snapshot"]["all_absent_in_worktree_at_diagnose"] is True
    missing = find["what_is_missing_from_snapshot"]["missing_verified"]
    assert len(missing) == 4
    assert any("FREEZE_V1.json" in m for m in missing)
    assert any("test_operational_resume_50342982623.py" in m for m in missing)
    pin = find["snapshot_instrument_pin_mismatch"]
    assert pin["that_pin_is_predecessor_50337940969_freeze_sha"] is True
    assert pin["declared_FREEZE_PIN_FREEZE"].startswith("bd3894f0")
    assert pin["snapshot_own_freeze_exists"] is False
    assert find["snapshot_state_not_updated"]["state_byte_identical_to_parent"] is True
    assert find["disposition"].startswith("PUBLISHED_NOT_SILENTLY_REPAIRED")
    assert not (REPO / "evaluation/OPERATIONAL_RESUME_50342982623_FREEZE_V1.json").exists()
    assert not (REPO / "results/evaluation/operational_resume_50342982623").exists()
    assert not (REPO / "tests/evaluation/test_operational_resume_50342982623.py").exists()


def test_residual_verification_publishes_partial_snapshot_defect():
    res = load(f"results/evaluation/operational_resume_{RUN}/residual_verification_{RUN}.json")
    assert res["verdict"] == "PARTIAL_SNAPSHOT_DEFECT_PUBLISHED_NOT_SILENTLY_REPAIRED"
    assert res["checks"]["n_missing"] == 0
    assert res["checks"]["twins_byte_identical_at_snapshot"] is True
    assert res["checks"]["serialization_is_canonical_indent2_baseline_order"] is True
    assert res["checks"]["n_snapshot_missing_expected_artifacts"] == 4
    assert res["n_residual_defects_found"] == 1
    assert res["residual_defects_found"][0]["defect"] == "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY"
    assert all(res["checks"]["prior_backfills_present"].values())


def test_item1_recheck_preserves_standing_record():
    item1 = load(f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json")
    assert item1["verdict"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert item1["falsifier_reexecuted_by_this_run"] is False
    assert sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == NOTE_SHA
    assert sha("results/evaluation/counter_authority_falsify_v68/68.json") == FALSIFIER_SHA


def test_item2_gate_stays_not_yet_discriminating():
    item2 = load(f"results/evaluation/operational_resume_{RUN}/item2_gate_execution_{RUN}.json")
    assert item2["exit_code"] == 0
    assert item2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert item2["conditional_remeasure_executed"] is False
    assert item2["falsifier_d2_probe_174k_executed"] is False


def test_reused_tests_counts_match_prior_and_files_unchanged():
    cmp_rec = load(f"results/evaluation/operational_resume_{RUN}/reused_test_comparison_{RUN}.json")
    assert cmp_rec["counts_match_prior"] is True
    assert cmp_rec["current"]["n_passed"] == 16
    assert cmp_rec["current"]["n_failed"] == 3
    assert cmp_rec["current"]["n_unsupported"] == 5
    assert cmp_rec["negative_results_preserved"] is True
    for rel, pin in REUSED_TEST_PINS.items():
        assert sha(rel) == pin


def test_prior_contract_test_recorded_verbatim_and_resumed_absent():
    rec = load(f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json")
    assert rec["subject_run_id"] == PREDECESSOR
    assert rec["prior_test_sha256"] == PRIOR_CONTRACT_SHA
    assert rec["executed_before_this_runs_state_update"] is True
    assert rec["verdict"] == "SHIM_PASS"
    assert rec["n_cases_passed"] == 14
    assert rec["n_cases_failed"] == 0
    assert rec["resumed_run_contract_test_exists"] is False


def test_workflow_validations_reproduced_literal_pre_post():
    pre = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre.json")
    post = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json")
    assert pre["passed"] is True and post["passed"] is True
    assert pre["exit_code"] == 0 and post["exit_code"] == 0
    assert pre["state_sha256"] == STATE_AT_SNAPSHOT_SHA
    wsp = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json")
    wso = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post.json")
    assert wsp["passed"] is True and wso["passed"] is True
    assert wsp["out_of_scope_paths"] == [] and wso["out_of_scope_paths"] == []


def test_state_additive_canonical_twins_and_posture():
    state = load("state/evaluation.json")
    twin = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert (REPO / "state/evaluation.json").read_bytes() == twin
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is False
    assert state["evidence_tier"] == "ACCEPTED"
    assert state["proposed_run_id"] == RUN
    assert state["state_sha256_before_" + RUN] == STATE_AT_SNAPSHOT_SHA
    stamp = state["operational_resume_" + RUN]
    assert stamp["resumed_snapshot_head"] == SNAP_HEAD
    assert stamp["resumed_snapshot_run_id"] == RESUMED
    assert stamp["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert "PARTIAL_SNAPSHOT" in stamp["partial_snapshot_finding"]
    assert "PRODUCER-LEG-QUANTUM-EXPIRY" in stamp["promotion_failure_diagnosis"]
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert state.get(flag) is False
    assert len(state) >= 257
    assert len(state["evidence_refs"]) > 1319
    upd = load(f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json")
    assert upd["keys_removed_vs_snapshot"] == []
    assert upd["keys_removed_vs_baseline"] == []
    assert upd["refs_removed_vs_snapshot"] == []
    assert upd["refs_removed_vs_baseline"] == []
    assert upd["additive_only"] is True
    assert upd["twins_byte_identical"] is True


def test_nested_evidence_refs_all_resolve():
    nested = load(f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json")
    assert nested["verdict"] == "ALL_RESOLVE"
    assert nested["n_unresolved_total"] == 0
    for ref in load("state/evaluation.json")["evidence_refs"]:
        assert (REPO / ref).exists(), ref


def test_public_rest_captures_manifest_and_no_credentials():
    man = load(f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json")
    assert man["github_state_written"] is False
    assert sum(e["token_shaped_matches"] for e in man["entries"]) == 0
    assert any(e["http_status"] == 403 for e in man["entries"])
    assert man["auth"].startswith("unauthenticated public GET only")
    assert len(man["entries"]) == 11
    assert sum(1 for e in man["entries"] if e["http_status"] == 200) == 9


def test_frozen_files_untouched_no_gate_no_forbidden_rerun():
    for rel, pin in FROZEN_PINS.items():
        assert sha(rel) == pin
    summary = load(f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json")
    assert summary["gate_authored_by_producer"] is False
    assert summary["partial_snapshot_finding"] is True
    assert summary["residual_defects_found"] == 1
    assert summary["snapshot_preserved_not_overwritten"] is True
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
