"""Contract tests for the operational-resume verification instrument (50162312530).

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark and touch no product code.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation import operational_resume_50162312530 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50162312530") == []


def test_hypothesis_instrument_and_test_match_freeze_pins():
    hyp = REPO / R.HYP_REL
    freeze = REPO / R.FREEZE_REL
    inst = REPO / "evaluation/operational_resume_50162312530.py"
    test = REPO / R.TEST_REL
    runner = REPO / R.RUNNER_REL
    assert hyp.is_file() and freeze.is_file() and inst.is_file() and test.is_file()
    fdoc = json.loads(freeze.read_text(encoding="utf-8"))
    assert fdoc["hypothesis"]["sha256"] == hashlib.sha256(hyp.read_bytes()).hexdigest()
    assert fdoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    assert fdoc["test"]["sha256"] == hashlib.sha256(test.read_bytes()).hexdigest()
    assert fdoc["runner"]["sha256"] == hashlib.sha256(runner.read_bytes()).hexdigest()


def test_state_files_posture_and_refs_contract():
    res = R.h3_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel


def test_resumed_pack_replication_report_sha_and_totals():
    h2 = R.h2_pack_integrity()
    assert h2["checks"]["replication_identical_excl_ts_elapsed"] is True
    assert h2["checks"]["report_verification_sha_prefix_matches"] is True
    assert h2["checks"]["reused_totals_match_report_claim"] is True
    assert h2["checks"]["post_update_recheck_passes"] is True
    assert h2["checks"]["post_update_state_integrity_all_pass"] is True


def test_snapshot_git_facts_durable_delta_no_promotion():
    h1 = R.h1_snapshot_facts()
    assert h1["checks"]["team_ref_equals_snapshot_head_1418670e"] is True
    assert h1["checks"]["lab_evaluation_unmoved_at_predecessor_head"] is True
    assert h1["checks"]["no_local_audit_ref"] is True
    assert h1["checks"]["snapshot_state_stamps_resumed_run"] is True
    assert h1["durable_delta_persisted"] is True
    assert h1["promotion_landed"] is False


def test_orchestration_diagnosis_locates_audit_step_failure():
    o5 = R.o5_orchestration_evidence(R.h1_snapshot_facts())
    assert o5["checks"]["run_50158548544_team_job_succeeded"] is True
    assert o5["checks"]["run_50158548544_audit_job_failed"] is True
    assert o5["checks"]["run_50158548544_audit_failed_at_independent_audit_step"] is True
    assert o5["checks"]["run_50158548544_gate_reader_skipped"] is True
    assert o5["checks"]["run_50158548544_integrate_skipped"] is True
    assert o5["checks"]["audit_annotation_exit_code_1_present"] is True
    assert o5["checks"]["product_control_50155721607_same_audit_step_failure"] is True


def test_redispatch_loop_observed_without_blocker():
    o6 = R.o6_redispatch_loop()
    assert o6["checks"]["no_core_lane_success_in_captured_window"] is True
    assert o6["checks"]["at_least_three_evaluation_runs_captured"] is True
    assert o6["checks"]["accepted_state_continue_recommended_false"] is True
    assert o6["checks"]["blocker_file_absent_on_main"] is True


def test_item2_disposition_agrees_with_resumed_pack():
    h2 = R.h2_pack_integrity()
    h4 = R.h4_precondition_now(
        json.loads((REPO / R.HYP488_REL).read_text(encoding="utf-8")), h2)
    if h4.get("skipped"):
        assert h4["item2_disposition"] == "NOT_MEASURED_MOUNT_ABSENT"
    else:
        assert h4["agrees_with_50158548544_H4"] is True
        assert h4["item2_disposition"] == "NOT_YET_DISCRIMINATING"
