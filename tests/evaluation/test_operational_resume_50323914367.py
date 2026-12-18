#!/usr/bin/env python3
"""Contract tests for operational-resume run 50323914367 (v68 evaluation lane).

Pins the freeze-first, snapshot-preservation, additive run-attribution
correction, audit-leg orchestration diagnosis, deliverable re-verification,
additive state repair, workflow-validation reproduction and no-frozen-edit
properties of the resume of snapshot 50320794545 (head 161ff41e). These tests
do NOT edit any frozen bar/rubric and do NOT write claim-bearing records. They
are executed under evaluation/no_pytest_runner.py because pytest is absent in
the producer image; the state-dependent cases run after the additive state
update of this same run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50323914367"
SNAP = "50320794545"
PRED = "50318348070"
SNAP_HEAD = "161ff41e6a003f5792fec0a566163f14c911db58"
STATE_BASELINE_SHA = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"

SNAPSHOT_PINS = {
    "results/evaluation/orchestration/50318348070_pytest_contract.json":
        "420cf69f4badc436e5d13b819bb72abdf856d6af2330bcdbf4bc369459622a2c",
    "results/evaluation/orchestration/50318348070_pytest_shim_audit.json":
        "1afccfc03938448f974e765feeed692c71cae378ffedc237c3a462da226e26c4",
    "results/evaluation/orchestration/50318348070_pytest_shim_audit2.json":
        "b03dcc992245a2d531998fa585008d7ed375890d8b3ba3dc50ebd8024aa58a9c",
    "results/evaluation/orchestration/50318348070_pytest_shim_multilingual.json":
        "9af5ae86a1033754dbba0b6ef4652ceb9d0553d554e4ed0ac51f5c2362b174da",
    "results/evaluation/orchestration/50318348070_pytest_shim_provenance.json":
        "39ab11482de4c372482cfd75da3eb0b0af8a0fbd0a30a7d18771e1fee5ac14a2",
    "results/evaluation/orchestration/50318348070_pytest_shim_provenance2.json":
        "df4f4d7173f7f2efaec365bb0ac647cdfdde6bfe5fe476e2f968c970e099be49",
    "results/evaluation/v68_item2_precondition_gate/50318348072.json":
        "f8651e462221e6a16c90432e58dfd43fe9ddee37203b7e131116edb0991c05da",
}
REHOMED = {
    "results/evaluation/orchestration/50318348070_pytest_contract.json":
        "results/evaluation/orchestration/50320794545_pytest_contract.json",
    "results/evaluation/orchestration/50318348070_pytest_shim_audit.json":
        "results/evaluation/orchestration/50320794545_pytest_shim_audit.json",
    "results/evaluation/orchestration/50318348070_pytest_shim_audit2.json":
        "results/evaluation/orchestration/50320794545_pytest_shim_audit2.json",
    "results/evaluation/orchestration/50318348070_pytest_shim_multilingual.json":
        "results/evaluation/orchestration/50320794545_pytest_shim_multilingual.json",
    "results/evaluation/orchestration/50318348070_pytest_shim_provenance.json":
        "results/evaluation/orchestration/50320794545_pytest_shim_provenance.json",
    "results/evaluation/orchestration/50318348070_pytest_shim_provenance2.json":
        "results/evaluation/orchestration/50320794545_pytest_shim_provenance2.json",
    "results/evaluation/v68_item2_precondition_gate/50318348072.json":
        "results/evaluation/v68_item2_precondition_gate/50320794545_recheck.json",
}


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_digest_before_execution():
    freeze = load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert freeze["hypothesis"]["path"] == (
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert freeze["hypothesis"]["sha256"] == sha(freeze["hypothesis"]["path"])
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["run_id"] == RUN
    assert freeze["direction_version"] == 68
    assert freeze["mode"] == "OPERATIONAL_RESUME"
    assert freeze["resumed_snapshot_run_id"] == SNAP
    assert freeze["resumed_snapshot_head"] == SNAP_HEAD
    hyp = load(freeze["hypothesis"]["path"])
    disclosed = " ".join(hyp["pre_freeze_probes_disclosed"])
    assert "BEFORE this hypothesis" in disclosed
    assert "HTTP 403" in disclosed or "403" in disclosed
    assert "0 token-shaped matches" in disclosed
    assert hyp["out_of_scope"][0].startswith("No frozen bar")
    # freeze committed before the diagnosis leg: freeze sha is pinned in git history
    # of this run's first commit on top of the snapshot
    assert freeze["commit_order"].startswith("This freeze pair is committed FIRST")


def test_snapshot_of_record_preserved_and_verified():
    rec = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json")
    assert rec["verdict"] == "SNAPSHOT_PRESERVED_AND_VERIFIED"
    assert rec["resumed_snapshot_head"] == SNAP_HEAD
    assert rec["n_delta_paths"] == 7
    assert rec["delta_paths_match_freeze"] is True
    assert rec["all_files_byte_exact_vs_freeze"] is True
    assert rec["predecessor_files_modified_by_this_run"] == []
    assert rec["evidence_ref_directory_exists"] is True
    assert rec["predecessor_contract_test_absent"] is True
    assert rec["evidence_ref_assertion_defect"]["classification"].startswith("TEST DEFECT")
    assert rec["evidence_ref_assertion_defect"]["predecessor_test_edited_by_this_run"] is False
    # every snapshot file still byte-exact at its pre-freeze pin
    for rel, pin in SNAPSHOT_PINS.items():
        assert sha(rel) == pin, rel
    # the predecessor contract test file is still absent (never fabricated)
    assert not (REPO / f"tests/evaluation/test_operational_resume_{PRED}.py").exists()


def test_run_attribution_corrected_additively_without_destroying_bytes():
    rec = load(f"results/evaluation/operational_resume_{RUN}/attribution_map_{RUN}.json")
    assert rec["n_pairs"] == 7
    assert rec["all_originals_unchanged"] is True
    assert rec["all_copies_byte_identical"] is True
    assert rec["nothing_deleted"] is True
    assert rec["nothing_overwritten"] is True
    assert rec["nothing_renamed"] is True
    for e in rec["entries"]:
        assert e["original_unchanged"] is True
        assert e["byte_identical_copy"] is True
        assert e["execution_run"] == SNAP
        assert sha(e["original_path"]) == SNAPSHOT_PINS[e["original_path"]]
        assert sha(e["corrected_path"]) == sha(e["original_path"])
    # the non-existent filename run id is proven by the captured 404
    gate = [e for e in rec["entries"] if e["filename_run_id"] == "50318348072"][0]
    assert gate["filename_run_id_resolves_to_a_run"] is False
    assert gate["filename_run_id_http_status"] == 404
    assert gate["content_run_id"] == "50239776208"


def test_diagnosis_classifies_audit_leg_and_discloses_log_limitation():
    d = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert d["resumed_snapshot_run_id"] == SNAP
    assert d["predecessor_run_id"] == PRED
    assert "OPERATIONAL" in d["defect_class"] and "PROVIDER-CHAIN" in d["defect_class"]
    assert "NOT an audit verdict" in d["what_this_is_not"]
    assert d["job_chain"]["team"]["conclusion"] == "success"
    assert d["job_chain"]["audit"]["id"] == 155232507627
    assert d["job_chain"]["audit"]["conclusion"] == "failure"
    fl = d["failing_leg"]
    assert fl["step"] == "Independent audit"
    assert fl["step_number"] == 5
    assert fl["step_duration_s"] == 15
    assert fl["job_duration_s"] == 68
    assert "68 s is the AUDIT JOB" in fl["duration_note"]
    assert fl["steps_skipped"] == ["Enforce audit scope and read gate",
                                   "Persist audit snapshot"]
    corr = d["corrections_applied_in_this_revision"]
    assert corr["frozen_hypothesis_untouched"].startswith(
        "evaluation/OPERATIONAL_RESUME_50323914367_HYPOTHESIS_V1.json keeps")
    assert len(corr["items"]) == 2
    ann = d["annotation_evidence"]
    assert ann["audit_job_messages"] == ["Process completed with exit code 1."]
    assert ann["audit_job_warning_count"] == 0
    assert ann["wrapper_sha_matches_freeze_pin"] is True
    assert len(ann["branch_elimination"]["remaining_exit_1_paths"]) == 2
    assert ann["annotation_line_caveat"]["rule"].startswith("only the annotation MESSAGE")
    cls = d["classification"]
    assert any("403" in s for s in cls["UNAVAILABLE"])
    assert len(cls["INFERRED_NOT_ESTABLISHED"]) >= 1
    assert any("404" in s for s in cls["ESTABLISHED"])
    assert d["promotion_checks"]["audit_ref_present"] is False
    assert d["promotion_checks"]["accept_commit_matches"] == []
    assert d["captures"]["token_shaped_matches"] == 0
    assert d["producer_leg_status"]["note"].startswith("the producer leg")
    assert d["posture"]["owner_decision_required"] is False


def test_public_rest_captures_manifest_and_no_credentials():
    base = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
    man = load(f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json")
    assert man["auth"].startswith("unauthenticated public GET only")
    assert man["github_state_written"] is False
    statuses = {}
    for e in man["entries"]:
        body = (base / e["file"]).read_bytes()
        assert hashlib.sha256(body).hexdigest() == e["sha256"]
        assert len(body) == e["n_bytes"]
        text = body.decode("utf-8", errors="replace")
        assert "ghs_" not in text and "github_pat_" not in text
        assert "AKIA" not in text
        statuses[e["file"]] = e["http_status"]
    assert len(man["entries"]) == 15
    assert statuses["job_logs_155232507627.json"] == 403
    assert statuses["run_50318348072.json"] == 404
    assert man["job_log_body_retrievable"] is False
    assert sum(e["token_shaped_matches"] for e in man["entries"]) == 0


def test_item1_correction_note_preserved_byte_exact():
    assert sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d")
    rec = load("results/evaluation/bypass_clause_correction/40113448025.json")
    assert rec["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert rec["measurement_unchanged"] is True
    assert rec["serve_verdict_issued"] is False
    recheck = load(
        f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json")
    assert recheck["verdict"] == (
        "ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED")
    assert recheck["note"]["byte_exact"] is True
    assert recheck["note"]["not_edited_by_this_run"] is True
    bpr = recheck["bundle_provenance_recomputed"]
    assert bpr["byte_exact"] is True
    span = bpr["provenance_counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_candidates"] == 1
    assert span["n_selected"] == 0
    assert span["abstained_ids"] == ["gr_gerichte_ERZ 2010 25"]
    assert bpr["four_defective_rows_remain_incumbent_verified"][
        "all_present_in_falsifier_verified_rows"] is True
    agg = recheck["falsifier_40105794124_aggregate_recomputed"]
    assert agg["n_enriched"] == 5
    assert agg["n_defective_verified_scored_rows_total"] == 4
    assert agg["defect_histogram"] == {"D2_letterhead_zone": 2,
                                       "D3_markup_residue": 2,
                                       "D4_language_marker_mismatch": 1}
    assert agg["sound_decision_id"] == "bstger_SK.2023.49"
    assert agg["falsifier_reexecuted_by_this_run"] is False
    assert recheck["gap_still_disclosed"]["51d306c_resolvable_in_product_mount"] is False


def test_item2_stays_not_yet_discriminating():
    rec = load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert rec["verdict"] == "NOT_YET_DISCRIMINATING"
    assert rec["exit_code"] == 0
    pre = rec["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert "EXECUTE_ITEM2 iff P1 AND P2 AND P3" in pre["decision_rule"]
    assert rec["falsifier_reexecuted"] is False
    assert rec["d2_path_scope_probe_reexecuted"] is False
    assert rec["universal_174k_benchmark_rerun"] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["failed_controls"] == []
    assert all(v["holds"] for v in rec["controls"].values())
    # content run id stays the hypothesis run while the filename carries the
    # execution run, per the directory convention of record
    assert rec["run_id"] == "50239776208"


def test_frozen_bars_instrument_and_standing_record_unchanged():
    assert sha("evaluation/frozen_bars/RULES_LABEL.json") == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    assert sha("evaluation/frozen_bars/RULES_GEOMETRY.json") == (
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633")
    assert sha("evaluation/frozen_bars/VERDICT_CONTRACT.json") == (
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c")
    assert sha("evaluation/v68_item2_precondition_gate_v2.py") == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")
    assert sha("evaluation/counter_evidence_quality_benchmark.py") == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
    assert sha("results/evaluation/counter_authority_falsify_v68/68.json") == (
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e")


def test_reused_test_files_unchanged():
    assert sha("tests/evaluation/test_multilingual_counter_probe_validity.py") == (
        "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5")
    assert sha("tests/evaluation/test_mount_provenance_gate.py") == (
        "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd")
    assert sha("tests/evaluation/test_audit_correction_verification.py") == (
        "c81e1a5b91532e183f59870e898c85c4c8bacd2802190de8b31665b23f9befd5")


def test_state_twins_repaired_additively_and_posture_fail_closed():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    d = json.loads(a)
    assert d["lane"] == "evaluation"
    assert d["direction_version"] == 68
    assert d["cycle_status"] == "COMPLETE"
    assert d["accepted_run_id"] == 40258497460
    assert d["continue_recommended"] is False
    assert d["evidence_tier"] == "ACCEPTED"
    assert d["proposed_run_id"] == RUN
    assert d["state_sha256_before_" + RUN] == STATE_BASELINE_SHA
    stamp = d["operational_resume_" + RUN]
    assert stamp["resumed_snapshot_run_id"] == SNAP
    assert stamp["resumed_snapshot_head"] == SNAP_HEAD
    assert stamp["freeze_first"] is True
    assert stamp["resumed_not_restarted"] is True
    assert stamp["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert "baseline 249 keys" in stamp["state_repair"]
    assert "0 keys removed" in stamp["state_repair"]
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag
    assert d["next_recommendation"].startswith("Same-question work stays closed")


def test_no_gate_authored_and_audit_namespace_untouched():
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RUN}.md").exists()
    # no audit branch or accept commit exists for the resumed snapshot
    d = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert d["promotion_checks"]["ls_remote_rc"] == 0
    assert not any("/audit" in line for line in d["promotion_checks"]["ls_remote"])


def test_workflow_validations_reproduced_with_literal_jq():
    for tag in ("pre", "post"):
        rec = load(
            f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_{tag}.json")
        assert rec["passed"] is True, tag
        assert rec["exit_code"] == 0, tag
        assert "jq -e" in rec["command"]
        assert "direction_version // -1) == 68" in rec["command"]
        ws = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_{tag}.json")
        assert ws["passed"] is True, tag
        assert ws["out_of_scope_paths"] == [], tag
        assert ws["workflow_exit_if_failed"] == 3
    final = load(f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json")
    assert final["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert final["twins_byte_identical"] is True
    assert final["frozen_bars_untouched"] is True
    assert final["standing_record_untouched"] is True
    assert final["gate_authored_by_producer"] is False
    assert final["posture"]["owner_decision_required"] is False
    nested = load(
        f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json")
    assert nested["verdict"] == "ALL_RESOLVE"
    assert nested["n_unresolved"] == 0
    upd = load(f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json")
    assert upd["keys_removed"] == 0
    assert upd["refs_removed"] == 0
    assert upd["twins_byte_identical"] is True
    assert upd["additive_only"] is True
