"""Contract tests for the operational-resume verification instrument (50189253107).

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark, touch no product code and make no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation import operational_resume_50189253107 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def _sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50189253107") == []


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
    assert fdoc["orchestration_evidence_manifest_sha256"] == _sha(
        f"{R.API_DIR_REL}/MANIFEST.json")
    assert fdoc["remote_refs_diagnostic_sha256"] == _sha(R.REFS_REL)
    assert fdoc["reachability_record_sha256"] == _sha(R.REACH_REL)
    assert fdoc["local_audit_wrapper_diagnostic_sha256"] == _sha(R.DIAG_LOCAL_REL)
    for name, (_, rel) in R.PRIOR_PINS.items():
        field = f"prior_50185398798_{name}_sha256"
        assert field in fdoc, field
        assert fdoc[field] == _sha(rel), name


def test_state_files_posture_and_refs_contract():
    res = R.h_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel
        assert block["checks"]["posture_flags_false"] is True, rel
        assert block["checks"]["accepted_run_id_not_advanced_to_this_run"] is True, rel


def test_snapshot_git_facts_complete_pack_no_promotion():
    h1 = R.h1_snapshot_facts()
    assert h1["snapshot_head"] == "f934923c65fcf3f298aa8529c613981f2a66d8bf"
    assert h1["checks"]["team_ref_equals_snapshot_head"] is True
    assert h1["checks"]["lab_evaluation_unmoved_at_predecessor_head"] is True
    assert h1["checks"]["no_local_audit_ref"] is True
    assert h1["checks"]["no_remote_audit_ref_in_capture"] is True
    assert h1["checks"]["snapshot_state_stamps_resumed_run"] is True
    assert h1["checks"]["snapshot_state_direction_68"] is True
    assert h1["checks"]["snapshot_state_cycle_complete"] is True
    assert h1["checks"]["expected_50185398798_pack_files_present"] is True
    assert h1["durable_complete_pack_persisted"] is True
    assert h1["promotion_landed"] is False


def test_prior_50185398798_pack_integrity_recomputed_and_replayed():
    h2 = R.h2_prior_pack_integrity()
    assert h2["all_pass"] is True
    assert h2["prior_verdict"] == "SNAPSHOT_50181267821_VERIFIED_AUDIT_READY"
    assert h2["prior_report_cited_prefixes_count"] == 43
    assert h2["prior_report_cited_prefixes_unresolved"] == []
    assert h2["prior_report_file_prefixes_count"] == 42
    assert h2["prior_api_manifest_file_count"] == 14
    assert all(h2["prior_api_manifest_pins"].values())
    rep = h2["replay_comparison"]
    assert rep["exit_code"] == 0
    assert rep["verdict"] == h2["prior_verdict"]
    assert rep["unexpected_diff_paths"] == []
    assert all(rep["core_equal"].values())


def test_preserved_50185398798_artifacts_pinned():
    h3 = R.h3_preserved_artifacts()
    assert h3["all_pass"] is True
    assert all(h3["pins"]["match"].values())
    assert h3["api_manifest_file_count"] == 14
    assert all(h3["api_manifest_pins"].values())
    assert h3["reachability"]["n_checks_true"] == 14
    assert h3["checks"]["prior_pack_files_unmodified_vs_snapshot_head"] is True
    assert h3["checks"]["prior_contract_shim_attempt1_fail_preserved"] is True
    assert h3["checks"]["prior_attempt1_verification_preserved"] is True
    assert h3["checks"]["prior_amendment_preserved"] is True
    assert h3["checks"]["prior_post_update_recheck_passes"] is True
    assert h3["checks"]["prior_state_integrity_post_update_passes"] is True
    assert h3["checks"]["prior_50181267821_diagnostic_preserved"] is True


def test_orchestration_diagnosis_locates_audit_step_failure():
    o5 = R.o5_orchestration_evidence(R.h1_snapshot_facts())
    assert o5["checks"]["run_concluded_failure"] is True
    assert o5["checks"]["team_job_succeeded"] is True
    assert o5["checks"]["team_all_steps_succeeded"] is True
    assert o5["checks"]["team_state_validate_step_succeeded"] is True
    assert o5["checks"]["audit_job_failed"] is True
    assert o5["checks"]["audit_failed_only_at_independent_audit"] is True
    assert o5["checks"]["audit_scope_and_gate_skipped"] is True
    assert o5["checks"]["audit_persist_skipped"] is True
    assert o5["checks"]["integrate_skipped"] is True
    assert o5["checks"]["resilience_succeeded"] is True
    assert o5["checks"]["audit_checkrun_single_exit_1_annotation"] is True
    assert o5["checks"]["team_checkrun_zero_annotations"] is True
    assert o5["checks"]["job_logs_http_403_audit"] is True
    assert o5["checks"]["job_logs_http_403_team"] is True
    assert o5["n_checks_true"] == o5["n_checks"]


def test_failure_mode_diagnostics_and_local_candidate_only():
    h1 = R.h1_snapshot_facts()
    o5 = R.o5_orchestration_evidence(h1)
    o6 = R.o6_failure_mode_and_diagnostics(h1, o5)
    assert o6["n_checks_true"] == o6["n_checks"]
    assert o6["checks"]["mode_a_exit76_annotations_recount_8"] is True
    assert o6["checks"]["mode_b_exit78_annotations_recount_1"] is True
    assert o6["checks"]["audit_exit1_total_samples_6_all_bare"] is True
    assert o6["checks"]["later_team_captures_no_mode_a"] is True
    assert o6["checks"]["reachability_record_14_14_true"] is True
    assert o6["checks"]["inherited_diagnostic_preserved"] is True
    assert o6["checks"]["production_logs_not_retrievable_unauthenticated"] is True
    assert o6["checks"]["local_diagnostic_pinned_in_freeze"] is True
    assert o6["checks"]["local_diagnostic_free_limit_unclassified_rc1"] is True
    assert o6["checks"]["local_diagnostic_zero_delta_guard_rc67_when_inherited"] is True
    assert o6["checks"]["control_plane_wrapper_sha_matches_diagnostic"] is True
    assert o6["checks"]["control_plane_workflow_sha_matches_diagnostic"] is True
    assert o6["checks"]["audit_job_does_not_export_lex_require_delta"] is True
    assert o6["checks"]["team_job_exports_lex_require_delta"] is True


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
