#!/usr/bin/env python3
"""Contract tests for operational-resume run 50313408717 (v68 evaluation lane).

Pins the freeze-first, snapshot-preservation, contamination-quarantine,
orchestration-diagnosis, deliverable-status, additive-state-repair and
no-frozen-edit properties of the resume of snapshot 50311916911. These tests
do NOT edit any frozen bar/rubric and do NOT write claim-bearing records. They
are executed under evaluation/no_pytest_runner.py because pytest is absent in
the producer image.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50313408717"
SNAP = "50311916911"
SNAP_HEAD = "83caba14112015e3ec2360b024bbe2f8cbc9e650"


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_digest_before_execution():
    freeze = load("evaluation/OPERATIONAL_RESUME_%s_FREEZE_V1.json" % RUN)
    assert freeze["hypothesis"]["path"] == "evaluation/OPERATIONAL_RESUME_%s_HYPOTHESIS_V1.json" % RUN
    assert freeze["hypothesis"]["sha256"] == sha(freeze["hypothesis"]["path"])
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["run_id"] == RUN
    assert freeze["direction_version"] == 68
    assert freeze["mode"] == "OPERATIONAL_RESUME"
    assert freeze["resumed_snapshot_run_id"] == SNAP
    assert freeze["resumed_snapshot_head"] == SNAP_HEAD
    hyp = load(freeze["hypothesis"]["path"])
    disclosed = " ".join(hyp["pre_freeze_probes_disclosed"])
    assert "written as raw bytes with sha256 manifests" in disclosed
    assert "BEFORE this hypothesis" in disclosed
    assert "403" in disclosed
    assert hyp["out_of_scope"][0].startswith("No frozen bar")


def test_snapshot_of_record_preserved_including_quarantined_contamination():
    rec = load("results/evaluation/operational_resume_%s/snapshot_verification.json" % RUN)
    assert rec["verdict"] == "SNAPSHOT_%s_PRESERVED" % SNAP
    assert rec["resumed_snapshot_head"] == SNAP_HEAD
    assert rec["n_delta_paths"] == 4
    assert rec["failed_checks"] == []
    assert rec["tree_preservation"]["all_other_inherited_paths_blob_identical"] is True
    assert rec["tree_preservation"]["paths_removed_over_prior_resume"] == []
    assert rec["sha_stable_across_two_in_run_recomputations"] is True
    assert rec["matches_freeze_record"] is True
    assert rec["working_tree_vs_snapshot"]["only_disclosed_state_twins"] is True
    assert rec["state_repair"]["baseline_keys_removed"] == []
    assert rec["state_repair"]["baseline_evidence_refs_removed"] == []
    assert rec["state_repair"]["state_twins_byte_identical"] is True
    assert rec["state_repair"]["compact_summary_preserved_verbatim_under_namespaced_key"] is True
    assert sorted(rec["out_of_scope_snapshot_delta_paths"]) == [
        "reports/audit/evaluation/CYCLE_%s.md" % SNAP,
        "results/audit/evaluation/CYCLE_%s_GATE.json" % SNAP,
    ]
    for p, v in rec["contamination_preserved_and_quarantined"].items():
        assert v["preserved_byte_exact"] is True
        assert v["status"] == "INVALID_PRODUCER_AUTHORED_SELF_AUDIT_QUARANTINED"
        assert v["adopted_as_gate_or_evidence"] is False


def test_diagnosis_records_scope_failure_and_log_limitation():
    d = load("results/evaluation/operational_resume_%s/diagnosis_%s.json" % (RUN, RUN))
    assert d["diagnosed_run_id"] == SNAP
    assert d["predecessor_diagnosed_run_id"] == "50310039993"
    assert d["jobs"]["team"]["id"] == 155192135626
    assert d["jobs"]["team"]["conclusion"] == "failure"
    assert d["jobs"]["audit"]["conclusion"] == "skipped"
    ev = d["failing_step_evidence"]
    assert ev["step"]["number"] == 9
    assert ev["step"]["name"] == "Enforce lane write scope"
    assert ev["step"]["conclusion"] == "failure"
    assert ev["step_after_failure"]["number"] == 10
    assert ev["step_after_failure"]["name"] == "Persist team snapshot"
    assert ev["step_after_failure"]["conclusion"] == "success"
    assert ev["log_body_available"] is False
    assert "403" in ev["log_body_limitation"]
    assert ev["root_cause_evidence_class"].startswith("ESTABLISHED_FROM_PUBLIC_REST")
    assert sorted(ev["out_of_scope_paths_in_snapshot_delta"]) == [
        "reports/audit/evaluation/CYCLE_%s.md" % SNAP,
        "results/audit/evaluation/CYCLE_%s_GATE.json" % SNAP,
    ]
    assert d["predecessor_failure_evidence"]["audit_failing_step"]["number"] == 5
    assert d["predecessor_failure_evidence"]["cause_evidence_class"] == "INFERRED_NO_LOG_ACCESS"
    assert d["promotion_evidence"]["audit_ref_exists"] is False
    assert d["promotion_evidence"]["accept_commit_absent"] is True
    assert d["promotion_evidence"]["audit_gate_is_valid_independent_gate"] is False
    assert d["promotion_evidence"]["both_halves_of_requirement_4_satisfied"] is False
    assert "CONTROL-PLANE" in d["defect_class"]
    assert "PRODUCER SCOPE VIOLATION" in d["defect_class"]


def test_contamination_quarantined_without_editing_audit_namespace():
    d = load("results/evaluation/operational_resume_%s/diagnosis_%s.json" % (RUN, RUN))
    q = d["contamination_quarantine"]
    assert q["status"] == "INVALID_PRODUCER_AUTHORED_SELF_AUDIT"
    assert q["adopted_as_gate_or_evidence"] is False
    assert q["evidence"]["audit_job_conclusion"] == "skipped"
    assert q["evidence"]["audit_branch_exists"] is False
    assert q["evidence"]["accept_commit_absent"] is True
    assert "lex-evaluation-team" in q["evidence"]["snapshot_commit_author"]
    assert "nemotron-3.5-lightning-free" in q["evidence"]["claimed_auditor"]["text"]
    assert q["evidence"]["gate_payload"]["gate"] == "PASS"
    assert q["evidence"]["gate_payload"]["safe_to_integrate"] is True
    # bytes of the producer-authored audit artifacts are preserved untouched
    assert sha("reports/audit/evaluation/CYCLE_%s.md" % SNAP) == (
        "8f11f1388fe12464feb64acca12451d04ac0d5d69ca518176ff6d878e29f3b0f")
    assert sha("results/audit/evaluation/CYCLE_%s_GATE.json" % SNAP) == (
        "cf1e18906ecf5f21a8548e3f645db4869e3be98adb1c3aa5291b4f39c283cff9")
    # this run authors no gate in the audit namespace
    assert not (REPO / ("results/audit/evaluation/CYCLE_%s_GATE.json" % RUN)).exists()


def test_public_rest_captures_manifest_and_no_credentials():
    for run in (SNAP, "50310039993"):
        base = REPO / ("results/evaluation/orchestration/%s_github_api" % run)
        man = load("results/evaluation/orchestration/%s_github_api/MANIFEST.json" % run)
        assert man["auth"].startswith("NONE")
        assert man["job_logs_endpoint"]["http_status"] == 403
        for name, meta in man["files"].items():
            b = (base / name).read_bytes()
            assert hashlib.sha256(b).hexdigest() == meta["sha256"]
            assert len(b) == meta["bytes"]
            text = b.decode("utf-8", errors="replace")
            assert "ghs_" not in text and "github_pat_" not in text


def test_item1_correction_note_preserved_byte_exact():
    assert sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d")
    rec = load("results/evaluation/bypass_clause_correction/40113448025.json")
    assert rec["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert rec["measurement_unchanged"] is True
    assert rec["serve_verdict_issued"] is False
    recheck = load("results/evaluation/operational_resume_%s/item1_claim_recheck.json" % RUN)
    assert recheck["verdict"] == "ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED"
    assert recheck["correction_note"]["byte_exact_unchanged"] is True
    assert recheck["bundle_provenance_recomputed"]["matches_note_line_14"] is True
    assert recheck["bundle_provenance_recomputed"]["all_four_verified"] is True
    assert recheck["falsifier_40105794124_aggregate_recomputed"]["falsifier_reexecuted_by_this_run"] is False
    assert recheck["gap_still_disclosed"]["51d306c_resolvable_in_product_mount"] is False


def test_item2_stays_not_yet_discriminating():
    rec = load("results/evaluation/v68_item2_precondition_gate/%s_recheck.json" % RUN)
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


def test_frozen_bars_instrument_and_standing_record_unchanged():
    assert sha("evaluation/frozen_bars/RULES_LABEL.json") == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    assert sha("evaluation/frozen_bars/VERDICT_CONTRACT.json") == (
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c")
    assert sha("evaluation/v68_item2_precondition_gate_v2.py") == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")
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
    assert d["state_sha256_before_%s" % RUN] == (
        "37d2aa92eb0382792e50072b8dffdfb23cb510537f80c69a274ee1bc3f22ddbe")
    assert d["preserved_compact_state_50310039993"]["source_sha256"] == (
        "37d2aa92eb0382792e50072b8dffdfb23cb510537f80c69a274ee1bc3f22ddbe")
    assert d["preserved_compact_state_50310039993"]["validation"]["all_validated"] is True
    stamp = d["operational_resume_%s" % RUN]
    assert stamp["resumed_snapshot_run_id"] == SNAP
    assert stamp["freeze_first"] is True
    assert stamp["contamination_quarantine"]["adopted_as_gate_or_evidence"] is False
    assert stamp["state_repair"]["removed_baseline_keys"] == []
    assert stamp["state_repair"]["removed_baseline_refs"] == []
    assert stamp["state_repair"]["twins_byte_identical"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag


def test_workflow_validations_reproduced_with_literal_jq():
    pre = load("results/evaluation/operational_resume_%s/state_validation_%s_pre_state_pass.json" % (RUN, RUN))
    post = load("results/evaluation/operational_resume_%s/state_validation_%s_post_state_pass.json" % (RUN, RUN))
    for rec in (pre, post):
        assert rec["verdict"] == "PASS"
        assert rec["predicate_result"]["test_-s"]["exit_code"] == 0
        assert rec["predicate_result"]["jq_e"]["exit_code"] == 0
        assert rec["predicate_result"]["jq_e"]["jq_binary_present"] is True
        assert rec["predicate_result"]["jq_e"]["mode"] == "executed_literally_with_system_jq"
    assert post["observed"]["twins_byte_identical"] is True
    ws = load("results/evaluation/operational_resume_%s/write_scope_%s_pre.json" % (RUN, RUN))
    assert ws["verdict"] == "PASS"
    assert ws["n_out_of_scope"] == 0
