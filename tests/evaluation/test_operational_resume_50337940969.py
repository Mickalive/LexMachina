#!/usr/bin/env python3
"""Contract tests for operational-resume run 50337940969 (v68 evaluation lane).

Plain pytest-style tests executed under evaluation/no_pytest_runner.py (pytest is
absent in the producer image). No test mutates the repository, edits a frozen
artifact, or executes a benchmark/falsifier. State-dependent cases run after the
additive state update of this run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50337940969"
RESUMED = "50332727115"
SNAP_HEAD = "30d7cecd906c5fd9c53cfe1cdda0402cf3c20316"
BASELINE_COMMIT = "161ff41e6a003f5792fec0a566163f14c911db58"

HYP_SHA = "9b347caaaa975fa82f9728f71c5fb8d549c7738aa35b4ccc220d25fd5ec0d64e"
FREEZE_SHA = "bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a"
STATE_AT_SNAPSHOT_SHA = "77c90d82ab90ddc729ec3e7c94ff01df030bcb9445332f818f7b3167ffddcee1"
BASELINE_STATE_SHA = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"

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


def test_diagnosis_classifies_audit_leg_and_discloses_log_limitation():
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert "AUDIT-LEG-FAILURE" in diag["defect_class"]
    assert diag["failing_leg"]["step_number"] == 5
    assert diag["failing_leg"]["step_conclusion"] == "failure"
    assert diag["failing_leg"]["exit_code"] == 1
    assert diag["failing_leg"]["job_log"]["http_status"] == 403
    assert diag["failing_leg"]["job_log"]["retrievable"] is False
    assert len(diag["classification"]["INFERRED_NOT_ESTABLISHED"]) >= 1
    assert any("job log" in x or "log is inaccessible" in x
               for x in diag["classification"]["INFERRED_NOT_ESTABLISHED"])
    assert "ESTABLISHED" in diag["classification"]
    assert diag["producer_leg_status"]["conclusion"] == "success"
    assert diag["producer_leg_status"]["persisted_commit"] == SNAP_HEAD
    assert not diag["promotion_checks"]["audit_ref_present_for_resumed"]
    assert diag["promotion_checks"]["accept_commits_for_resumed"] == []


def test_producer_leg_validations_passed_in_failed_run():
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    leg = diag["producer_leg_status"]
    assert leg["all_steps_success"] is True
    assert leg["step7_validate_state"]["conclusion"] == "success"
    assert leg["step9_write_scope"]["conclusion"] == "success"
    assert leg["step10_persist"]["conclusion"] == "success"


def test_snapshot_preserved_and_pins_match():
    ver = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json")
    assert ver["head_parent_is_snapshot"] is True
    assert ver["origin_remote_matches_snapshot"] is True
    assert ver["all_pins_match"] is True
    assert ver["state_at_snapshot"]["twins_byte_identical"] is True
    assert ver["state_at_snapshot"]["state_sha256"] == STATE_AT_SNAPSHOT_SHA
    assert ver["additive_vs_baseline"]["keys_removed"] == []
    assert ver["additive_vs_baseline"]["refs_removed_count"] == 0
    assert ver["snapshot_delta_from_baseline"]["out_of_scope_paths"] == []
    assert ver["frozen_bars_untouched"] is True


def test_residual_verification_finds_nothing_to_repair():
    res = load(f"results/evaluation/operational_resume_{RUN}/residual_verification_{RUN}.json")
    assert res["verdict"] == "NO_RESIDUAL_DEFECT_FOUND"
    assert res["checks"]["n_missing"] == 0
    assert res["checks"]["twins_byte_identical_at_snapshot"] is True
    assert all(res["checks"]["prior_backfills_present"].values())
    assert res["residual_defects_found"] == []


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


def test_prior_contract_test_recorded_verbatim():
    rec = load(f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json")
    assert rec["prior_test_sha256"] == (
        "006a16cb5cdba0caa530f15a7d9fa670cc7f0450120114b642aa088a3497a46b")
    assert rec["executed_before_this_runs_state_update"] is True
    assert rec["verdict"] in ("SHIM_PASS", "SHIM_FAIL")
    if rec["verdict"] == "SHIM_FAIL":
        assert rec["n_cases_failed"] > 0


def test_workflow_validations_reproduced_literal_pre_post():
    pre = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre.json")
    post = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json")
    assert pre["passed"] is True and post["passed"] is True
    assert pre["exit_code"] == 0 and post["exit_code"] == 0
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
    assert stamp["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert state.get(flag) is False
    assert len(state) >= 253
    assert len(state["evidence_refs"]) >= 1288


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


def test_frozen_files_untouched_no_gate_no_forbidden_rerun():
    for rel, pin in FROZEN_PINS.items():
        assert sha(rel) == pin
    summary = load(f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json")
    assert summary["gate_authored_by_producer"] is False
    assert summary["residual_defects_found"] == 0
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
