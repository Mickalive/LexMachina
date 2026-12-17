"""Contract tests for the operational-resume verification instrument (50181267821).

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark, touch no product code and make no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation import operational_resume_50181267821 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50181267821") == []


def test_hypothesis_instrument_and_test_match_freeze_pins():
    hyp = REPO / R.HYP_REL
    freeze = REPO / R.FREEZE_REL
    inst = REPO / R.INSTRUMENT_REL
    test = REPO / R.TEST_REL
    assert hyp.is_file() and freeze.is_file() and inst.is_file() and test.is_file()
    fdoc = json.loads(freeze.read_text(encoding="utf-8"))
    assert fdoc["hypothesis"]["sha256"] == hashlib.sha256(hyp.read_bytes()).hexdigest()
    assert fdoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    assert fdoc["test"]["sha256"] == hashlib.sha256(test.read_bytes()).hexdigest()
    assert fdoc["orchestration_evidence_manifest_sha256"] == hashlib.sha256(
        (REPO / R.API_DIR_REL / "MANIFEST.json").read_bytes()).hexdigest()
    assert fdoc["reachability_record_sha256"] == hashlib.sha256(
        (REPO / R.REACH_REL).read_bytes()).hexdigest()


def test_state_files_posture_and_refs_contract():
    res = R.h_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel
        assert block["checks"]["posture_flags_false"] is True, rel
        assert block["checks"]["accepted_run_id_not_advanced_to_this_run"] is True, rel


def test_snapshot_git_facts_partial_delta_no_promotion():
    h1 = R.h1_snapshot_facts()
    assert h1["checks"]["team_ref_equals_snapshot_head"] is True
    assert h1["checks"]["lab_evaluation_unmoved_at_predecessor_head"] is True
    assert h1["checks"]["no_local_audit_ref"] is True
    assert h1["checks"]["no_remote_audit_ref_in_capture"] is True
    assert h1["checks"]["snapshot_state_still_stamps_prior_50165849789"] is True
    assert h1["checks"]["expected_501744_pack_files_absent_from_snapshot"] is True
    assert h1["checks"]["snapshot_has_partial_resume_work"] is True
    assert h1["durable_partial_delta_persisted"] is True
    assert h1["promotion_landed"] is False


def test_prior_50165849789_pack_integrity_recomputed():
    h2 = R.h2_prior_pack_integrity()
    assert h2["all_pass"] is True
    assert h2["prior_h2_all_pass"] is True
    assert h2["prior_report_cited_prefixes_unresolved"] == []
    assert h2["prior_report_cited_prefixes_count"] >= 20
    assert h2["prior_api_manifest_file_count"] == 35


def test_preserved_501744_artifacts_and_benchmark_baseline():
    h3 = R.h3_preserved_artifacts()
    assert h3["all_pass"] is True
    assert h3["reachability"]["n_checks_true"] == 14
    assert h3["api_manifest_file_count"] == 12
    assert all(h3["benchmark"]["frozen_pins"].values())
    assert all(h3["benchmark"]["engine_match"].values())
    assert all(h3["benchmark"]["measurements_equal_accepted_baseline"].values())


def test_orchestration_diagnosis_locates_audit_step_failure():
    o5 = R.o5_orchestration_evidence(R.h1_snapshot_facts())
    assert o5["checks"]["run_concluded_failure"] is True
    assert o5["checks"]["team_job_succeeded"] is True
    assert o5["checks"]["audit_job_failed"] is True
    assert o5["checks"]["audit_failed_only_at_independent_audit"] is True
    assert o5["checks"]["audit_scope_and_gate_skipped"] is True
    assert o5["checks"]["audit_persist_skipped"] is True
    assert o5["checks"]["integrate_skipped"] is True
    assert o5["checks"]["resilience_succeeded"] is True
    assert o5["checks"]["audit_checkrun_single_exit_1_annotation"] is True
    assert o5["checks"]["job_logs_http_403_audit"] is True
    assert o5["checks"]["job_logs_http_403_team"] is True


def test_failure_mode_diagnostics_and_inherited_negative_result():
    h1 = R.h1_snapshot_facts()
    o5 = R.o5_orchestration_evidence(h1)
    o6 = R.o6_failure_mode_and_diagnostics(h1, o5)
    assert o6["n_checks_true"] == o6["n_checks"]
    assert o6["checks"]["mode_a_exit76_annotations_recount_8"] is True
    assert o6["checks"]["mode_b_exit78_annotations_recount_1"] is True
    assert o6["checks"]["audit_exit1_total_samples_4"] is True
    assert o6["checks"]["inherited_diagnostic_H2_all_pass"] is True
    assert o6["checks"]["inherited_diagnostic_failed_controls_exact"] is True
    assert o6["checks"]["production_logs_not_retrievable_unauthenticated"] is True


def test_item2_disposition_agrees_with_resumed_pack():
    h2 = R.h2_prior_pack_integrity()
    h4 = R.h4_precondition_now(
        json.loads((REPO / R.HYP488_REL).read_text(encoding="utf-8")),
        h2["prior_H4_recorded"])
    if h4.get("skipped"):
        assert h4["item2_disposition"] == "NOT_MEASURED_MOUNT_ABSENT"
    else:
        assert h4["agrees_with_prior_pack"] is True
        assert h4["item2_disposition"] == "NOT_YET_DISCRIMINATING"


def test_no_falsifier_or_d2_probe_invocation():
    src = (REPO / R.INSTRUMENT_REL).read_text(encoding="utf-8")
    for token in ("fast_mvp_current_head_ca_falsifier", "d2_path_scope_probe"):
        for line in src.splitlines():
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")):
                assert token not in stripped, line
