"""Cycle 50436850552 — operational resume of audit-fast-fail run.

Run 50436850552's team job succeeded and persisted snapshot 9c895885 (which
contains the valid 50435788486 operational-resume deliverable over the
preserved 50426884312 live-cache replay), but the independent audit step failed
fast (16.0 s, exit 1, UNOBSERVED mechanism; logs 403) before writing a gate.
No audit ref, no gate, no accept commit: the run is UNADJUDICATED. This test
pins the diagnosis and the preserved deliverable's audit-ready evidence without
minting a gate or verdict.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "50436850552"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RUN}_run_jobs_raw.json"
DIAG = ROOT / f"results/product/orchestration/CYCLE_{RUN}_resume_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RUN}_audit_fast_fail.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
STATE = ROOT / "state/product.json"
# Preserved deliverable from the snapshot chain (authored in 50426884312).
REPLAY_DE = ROOT / "results/product/live_cache_replay/CYCLE_50426884312/summary.json"
REPLAY_FR = ROOT / "results/product/live_cache_replay/CYCLE_50426884312_rent_default/summary.json"
PREV_TEST = ROOT / "product/tests/test_cycle_50435788486.py"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_diagnosis_pins_audit_fast_fail_with_persisted_delta():
    raw, diag, fast = load(RAW), load(DIAG), load(FAST)
    orch = diag["orchestration"]
    assert str(raw["run"]["id"]) == RUN
    assert raw["run"]["conclusion"] == "failure"
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert diag["adjudication"]["audit"]["gate_file_present"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["accept"]["accept_commit"] is None
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["snapshot_head"] == "9c895885bb926a96839a0aa62924fd9c3ed38f58"
    assert diag["durable_delta"]["predecessor_ref"] == "bfdced651b677ac81cb5b4140f90188f82dfb8fb"
    assert diag["durable_delta"]["changed_files"] == 7
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert fast["run_id"] == RUN
    assert fast["fast_fail"] is True
    assert fast["mechanism_status"] == "UNOBSERVED"
    rec = fast["recurrence"]
    assert rec["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert int(rec["streak_length"]) >= 5
    assert RUN in rec["streak_run_ids"]
    assert PREV_TEST.is_file()


def test_preserved_replay_deliverable_is_audit_ready():
    de, fr = load(REPLAY_DE), load(REPLAY_FR)
    for s in (de, fr):
        assert s["verdict"] == "PASS"
        assert len(s["checks"]) == 16
        assert all(s["checks"].values())
        assert s["n_failed_checks"] == []
        assert s["page_contract"]["ok"] is True
        assert s["network"]["adapter_network_calls"] == 0
        assert s["network"]["adapter_cache_writes"] == 0
        assert s["network"]["independent_cache_probe"]["n_files_touched"] == 0
    assert de["query"] == "külung mietvertrag"
    assert de["bundle"]["n_decisions"] == 100
    assert fr["query"] == "rent default"
    assert fr["bundle"]["n_decisions"] == 150


def test_state_and_report_record_resume_without_gate_or_verdict():
    state = load(STATE)
    assert int(state["current_cycle_run_id"]) >= int(RUN)
    block = state["cycle_50436850552_operational_resume"]
    assert block["orchestration_failure"]["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["orchestration_failure"]["durable_delta"] == "COMMITTED_DELTA"
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted"] is False
    assert block["adjudication"]["gate_file_written"] is False
    assert block["adjudication"]["verdict_written"] is False
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["ready_for_owner_session"] is False
    assert not (ROOT / f"results/audit/product/CYCLE_{RUN}_GATE.json").exists()
    report = REPORT.read_text(encoding="utf-8")
    assert "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE" in report
    assert "UNADJUDICATED" in report
