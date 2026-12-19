"""Cycle 50431830387 — operational resume of failed producer run.

Run 50431830387's team job failed at 'Run lane cycle' (exit 67, annotation
LEX_ZERO_DELTA_REPAIR) but 'Persist team snapshot' (if: always()) published a
real COMMITTED_DELTA snapshot (d6e7f40d) containing the live-cache replay
deliverable for the interrupted 50425382512 cache. Audit/integrate were skipped,
so the run is UNADJUDICATED. This test pins the diagnosis and the preserved
deliverable's audit-ready evidence without minting a gate or verdict.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "50431830387"
PREV = "50425382512"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RUN}_run_jobs_raw.json"
DIAG = ROOT / f"results/product/orchestration/CYCLE_{RUN}_resume_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RUN}_audit_fast_fail.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
STATE = ROOT / "state/product.json"
# Preserved deliverable from the snapshot (authored in 50426884312).
REPLAY_DE = ROOT / "results/product/live_cache_replay/CYCLE_50426884312/summary.json"
REPLAY_FR = ROOT / "results/product/live_cache_replay/CYCLE_50426884312_rent_default/summary.json"
PREV_TEST = ROOT / "product/tests/test_cycle_50426884312.py"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_diagnosis_pins_team_failure_with_persisted_delta():
    raw, diag, fast = load(RAW), load(DIAG), load(FAST)
    orch = diag["orchestration"]
    assert str(raw["run"]["id"]) == RUN
    assert raw["run"]["conclusion"] == "failure"
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "failure"
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["failed_step_seconds"] == 271.0
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "skipped"
    assert orch["team"]["write_scope_step_conclusion"] == "skipped"
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["integrate"]["conclusion"] == "skipped"
    assert orch["adjudication"]["verdict_written"] is False
    assert orch["adjudication"]["product_defect"] is False
    # diagnosis-level adjudication has no status/accepted/gate fields; those live in state block
    # exit 67 / zero-delta annotation observed, but durable delta is real
    msgs = (orch.get("observed_failure") or {}).get("messages") or []
    assert "LEX_ZERO_DELTA_REPAIR" in " ".join(msgs)
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert int(diag["durable_delta"]["changed_files"]) >= 1
    assert fast["run_id"] == RUN
    assert fast["fast_fail"] is False  # 271s, not 16s audit fast-fail
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False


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
        assert s["network"]["trap_probe"] == "blocked before any packet left the machine" 
        assert s["interrupted_run_artifact_gap"]["all_absent"] is True
    assert de["query"] == "külung mietvertrag"
    assert de["bundle"]["n_decisions"] == 100
    assert fr["query"] == "rent default"
    assert fr["bundle"]["n_decisions"] == 150
    assert PREV_TEST.is_file()


def test_state_and_report_record_resume_without_gate_or_verdict():
    state = load(STATE)
    # current_cycle_run_id advances on later resume cycles; this run's block must remain present.
    assert RUN in state["current_cycle_run_id"] or state["current_cycle_run_id"] >= RUN
    block = state["cycle_50431830387_operational_resume"]
    assert block["orchestration_failure"]["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert block["orchestration_failure"]["durable_delta"] == "COMMITTED_DELTA"
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted"] is False
    assert block["adjudication"]["gate_file_written"] is False
    assert block["adjudication"]["verdict_written"] is False
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["ready_for_owner_session"] is False
    report = REPORT.read_text(encoding="utf-8")
    assert "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE" in report
    assert "UNADJUDICATED" in report
    assert "LEX_ZERO_DELTA_REPAIR" in report
    assert "CYCLE_50426884312" in report
