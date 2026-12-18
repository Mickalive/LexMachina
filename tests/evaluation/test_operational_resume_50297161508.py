#!/usr/bin/env python3
"""Contract tests for operational-resume run 50297161508 (v68 evaluation lane).

Pins the freeze-first, snapshot-preservation, orchestration-diagnosis,
deliverable-status and no-frozen-edit properties of the resume of snapshot
50294918476. These tests do NOT edit any frozen bar/rubric and do NOT write
claim-bearing records. They are executed under evaluation/no_pytest_runner.py
because pytest is absent in the producer image.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50297161508"
SNAP = "50294918476"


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


def test_resumed_snapshot_identity():
    hyp = load("evaluation/OPERATIONAL_RESUME_%s_HYPOTHESIS_V1.json" % RUN)
    assert hyp["resumed_snapshot_run_id"] == SNAP
    assert hyp["resumed_snapshot_head"] == "b95f0e93bd7ebe0d835b7890ca7cdf6c2ae0b240"
    assert hyp["resumed_snapshot_team_ref"] == "refs/heads/cycle/core/evaluation/%s/team" % SNAP
    assert len(hyp["out_of_scope"]) >= 8


def test_snapshot_of_record_resolves_and_is_verified():
    snap = load("results/evaluation/operational_resume_%s/snapshot_verification.json" % RUN)
    assert snap["verdict"] == "SNAPSHOT_50294918476_PRESERVED"
    assert snap["n_paths"] == 25
    assert snap["sha_stable_across_two_in_run_recomputations"] is True
    assert snap["matches_freeze_record"] is True
    assert snap["state_twins_additive_only"] is True
    assert snap["state_keys_removed"] == []
    assert snap["state_evidence_refs_removed"] == []
    assert snap["forbidden_path_violations"] == []
    assert snap["out_of_scope_paths"] == []


def test_no_gate_file_is_producer_authored_for_this_run():
    assert not (REPO / ("results/audit/evaluation/CYCLE_%s_GATE.json" % SNAP)).exists()
    assert not (REPO / ("results/audit/evaluation/CYCLE_%s_GATE.json" % RUN)).exists()


def test_diagnosis_establishes_root_cause_from_captured_log():
    d = load("results/evaluation/operational_resume_%s/diagnosis_%s.json" % (RUN, RUN))
    assert d["diagnosed_run_id"] == SNAP
    assert d["run_record"]["conclusion"] == "failure"
    assert d["jobs"]["team"]["conclusion"] == "success"
    assert d["jobs"]["audit"]["conclusion"] == "failure"
    ev = d["failing_step_evidence"]
    assert ev["step_number"] == 5
    assert ev["step_name"] == "Independent audit"
    joined = " ".join(ev["log_lines_verbatim"])
    assert "Free usage limit reached" in joined
    assert "rc=1" in joined
    assert "##[error]Process completed with exit code 1." in joined
    assert ev["root_cause"].startswith("ESTABLISHED")
    assert d["promotion_evidence"]["audit_branch_ref_exists"] is False
    assert d["promotion_evidence"]["audit_gate_exists"] is False
    assert d["scope"]["github_state_written"] is False
    assert d["scope"]["credential_bytes_committed"] is False
    log = REPO / ("results/evaluation/orchestration/%s_github_api/logs_job_155140991711_audit.txt" % SNAP)
    assert log.is_file() and log.stat().st_size > 10000
    assert "ghs_" not in log.read_text(errors="replace")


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


def test_frozen_bars_and_instrument_unchanged():
    assert sha("evaluation/frozen_bars/RULES_LABEL.json") == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    assert sha("evaluation/frozen_bars/VERDICT_CONTRACT.json") == (
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c")
    assert sha("evaluation/v68_item2_precondition_gate_v2.py") == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")


def test_reused_test_files_unchanged():
    assert sha("tests/evaluation/test_multilingual_counter_probe_validity.py") == (
        "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5")
    assert sha("tests/evaluation/test_mount_provenance_gate.py") == (
        "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd")


def test_state_twins_byte_identical_and_posture_fail_closed():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    d = json.loads(a)
    assert d["lane"] == "evaluation"
    assert d["direction_version"] == 68
    assert d["accepted_run_id"] == 40258497460
    assert d["proposed_run_id"] == RUN
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag
