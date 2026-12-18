#!/usr/bin/env python3
"""Contract tests for operational-resume run 50294918476 (v68 evaluation lane).

Pins the freeze-first, preservation, deliverable-status and no-frozen-edit
properties of the resume of snapshot 50293279626. These tests do NOT edit any
frozen bar/rubric and do NOT write claim-bearing records. They are executed
under evaluation/no_pytest_runner.py because pytest is absent in the producer.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_digest_before_execution():
    freeze = load("evaluation/OPERATIONAL_RESUME_50294918476_FREEZE_V1.json")
    assert freeze["hypothesis"]["path"] == "evaluation/OPERATIONAL_RESUME_50294918476_HYPOTHESIS_V1.json"
    assert freeze["hypothesis"]["sha256"] == sha(freeze["hypothesis"]["path"])
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["run_id"] == "50294918476"
    assert freeze["direction_version"] == 68


def test_resumed_snapshot_identity():
    hyp = load("evaluation/OPERATIONAL_RESUME_50294918476_HYPOTHESIS_V1.json")
    assert hyp["resumed_snapshot_run_id"] == "50293279626"
    assert hyp["resumed_snapshot_head"] == "ad056798b5aec6a2ff0dea1056d90f055e2aacd5"
    assert hyp["resumed_snapshot_team_ref"] == "refs/heads/cycle/core/evaluation/50293279626/team"


def test_all_11_snapshot_files_resolve():
    paths = [
        "reports/evaluation/OPERATIONAL_RESUME_50277477502_AUDIT_READY.md",
        "results/evaluation/operational_resume_50269852695/summary_50277477502.json",
        "results/evaluation/operational_resume_50285781966/state_validation_50285987016.json",
        "results/evaluation/operational_resume_50285781966/verification_50285987016.json",
        "results/evaluation/operational_resume_50285781966/write_scope_50285987016.json",
        "results/evaluation/operational_resume_50285987016/state_validation_50285987016.json",
        "results/evaluation/operational_resume_50285987016/summary_50285987016.json",
        "results/evaluation/operational_resume_50285987016/verification_50285987016.json",
        "results/evaluation/operational_resume_50285987016/write_scope_50285987016.json",
        "results/evaluation/orchestration/50277477502_nested_evidence_refs.json",
        "results/evaluation/v68_item2_precondition_gate/50285987016_recheck.json",
    ]
    assert len(paths) == 11
    for p in paths:
        assert (REPO / p).is_file(), p


def test_no_gate_file_is_producer_authored_for_this_run():
    assert not (REPO / "results/audit/evaluation/CYCLE_50294918476_GATE.json").exists()


def test_item1_correction_note_preserved_byte_exact():
    assert sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d")
    rec = load("results/evaluation/bypass_clause_correction/40113448025.json")
    assert rec["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert rec["measurement_unchanged"] is True
    assert rec["serve_verdict_issued"] is False


def test_item2_stays_not_yet_discriminating():
    rec = load("results/evaluation/v68_item2_precondition_gate/50285987016_recheck.json")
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
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag
