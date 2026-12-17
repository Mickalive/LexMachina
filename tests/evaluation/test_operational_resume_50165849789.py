"""Contract tests for the operational-resume verification instrument (50165849789).

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark, touch no product code and make no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation import operational_resume_50165849789 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50165849789") == []


def test_hypothesis_instrument_and_test_match_freeze_pins():
    hyp = REPO / R.HYP_REL
    freeze = REPO / R.FREEZE_REL
    inst = REPO / "evaluation/operational_resume_50165849789.py"
    test = REPO / R.TEST_REL
    assert hyp.is_file() and freeze.is_file() and inst.is_file() and test.is_file()
    fdoc = json.loads(freeze.read_text(encoding="utf-8"))
    assert fdoc["hypothesis"]["sha256"] == hashlib.sha256(hyp.read_bytes()).hexdigest()
    assert fdoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    assert fdoc["test"]["sha256"] == hashlib.sha256(test.read_bytes()).hexdigest()
    assert fdoc["orchestration_evidence_manifest_sha256"] == hashlib.sha256(
        (REPO / R.API_DIR_REL / "MANIFEST.json").read_bytes()).hexdigest()


def test_state_files_posture_and_refs_contract():
    res = R.h3_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        if not isinstance(block, dict) or "checks" not in block:
            continue
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel
        assert block["checks"]["posture_flags_false"] is True, rel


def test_resumed_pack_replication_report_sha_and_totals():
    h2 = R.h2_pack_integrity()
    assert h2["checks"]["replication_identical_excl_ts_elapsed"] is True
    assert h2["checks"]["report_verification_sha_prefix_matches"] is True
    assert h2["checks"]["report_sha_claims_all_match_committed_bytes"] is True
    assert h2["checks"]["report_cited_prefixes_all_resolve"] is True
    assert h2["checks"]["reused_totals_match_report_claim"] is True
    assert h2["checks"]["post_update_recheck_passes"] is True
    assert h2["checks"]["post_update_state_integrity_all_pass"] is True
    assert h2["checks"]["prior_50158548544_chain_pack_pins_all_match"] is True


def test_snapshot_git_facts_durable_delta_no_promotion():
    h1 = R.h1_snapshot_facts()
    assert h1["checks"]["team_ref_equals_snapshot_head"] is True
    assert h1["checks"]["lab_evaluation_unmoved_at_predecessor_head"] is True
    assert h1["checks"]["no_local_audit_ref"] is True
    assert h1["checks"]["snapshot_state_stamps_resumed_run"] is True
    assert h1["durable_delta_persisted"] is True
    assert h1["promotion_landed"] is False


def test_orchestration_diagnosis_locates_audit_step_failure():
    o5 = R.o5_orchestration_evidence(R.h1_snapshot_facts())
    assert o5["checks"]["team_job_succeeded"] is True
    assert o5["checks"]["audit_job_failed"] is True
    assert o5["checks"]["audit_failed_at_independent_audit_step_only"] is True
    assert o5["checks"]["gate_reader_skipped"] is True
    assert o5["checks"]["audit_persist_skipped"] is True
    assert o5["checks"]["integrate_skipped"] is True
    assert o5["checks"]["resilience_succeeded"] is True
    assert o5["checks"]["audit_annotation_exit_code_1_present"] is True
    assert o5["checks"]["job_logs_http_403"] is True


def test_failure_mode_taxonomy_separates_three_modes():
    o6 = R.o6_failure_mode_taxonomy()
    assert o6["checks"]["annotations_captured_for_mode_a_exit76"] is True
    assert o6["checks"]["annotations_captured_for_mode_b_quantum"] is True
    assert o6["checks"]["audit_leg_samples_all_exit_1_without_wrapper_error"] is True
    assert o6["checks"]["repro_team_slot_rc_zero"] is True
    assert o6["checks"]["repro_audit_slot_rc_zero"] is True
    assert o6["checks"]["wrapper_regexes_do_not_match_model_unavailable"] is True
    assert o6["checks"]["historical_and_current_pool_models_respond"] is True
    assert o6["checks"]["production_logs_not_retrievable_unauthenticated"] is True


def test_item2_disposition_agrees_with_resumed_pack():
    h2 = R.h2_pack_integrity()
    h4 = R.h4_precondition_now(
        json.loads((REPO / R.HYP488_REL).read_text(encoding="utf-8")), h2)
    if h4.get("skipped"):
        assert h4["item2_disposition"] == "NOT_MEASURED_MOUNT_ABSENT"
    else:
        assert h4["agrees_with_50162312530_H4"] is True
        assert h4["item2_disposition"] == "NOT_YET_DISCRIMINATING"


def test_no_falsifier_or_d2_probe_invocation():
    src = (REPO / "evaluation/operational_resume_50165849789.py").read_text(encoding="utf-8")
    for token in ("fast_mvp_current_head_ca_falsifier", "d2_path_scope_probe"):
        for line in src.splitlines():
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")):
                assert token not in stripped, line
