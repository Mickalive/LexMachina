"""Cycle 50435788486 — operational resume of audit-fast-fail run.

Run 50435788486's team job succeeded and persisted snapshot bfdced65 (the
operational resume of 50434843246 over the preserved 50426884312 live-cache
replay deliverable), but the independent audit step failed fast (16.0 s, exit 1,
no LEX annotation; logs 403 UNOBSERVED) before writing a gate. No audit ref, no
gate, no accept commit: the run is UNADJUDICATED. This test pins the diagnosis
and the preserved deliverable's audit-ready evidence without minting a gate or
verdict.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "50435788486"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RUN}_run_jobs_raw.json"
DIAG = ROOT / f"results/product/orchestration/CYCLE_{RUN}_resume_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RUN}_audit_fast_fail.json"
VERIFY = ROOT / f"results/product/orchestration/CYCLE_{RUN}_resume_verification.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
STATE = ROOT / "state/product.json"
# Preserved deliverable from the snapshot chain (authored in 50426884312).
REPLAY_DE = ROOT / "results/product/live_cache_replay/CYCLE_50426884312/summary.json"
REPLAY_FR = ROOT / "results/product/live_cache_replay/CYCLE_50426884312_rent_default/summary.json"
PREV_TEST = ROOT / "product/tests/test_cycle_50434843246.py"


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
    assert diag["durable_delta"]["snapshot_head"] == "bfdced651b677ac81cb5b4140f90188f82dfb8fb"
    assert diag["durable_delta"]["predecessor_ref"] == "39aa423c862dd2b510667650282d6d6baf2e67ef"
    assert diag["durable_delta"]["changed_files"] == 6
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["verdict_written"] is False
    assert fast["run_id"] == RUN
    assert fast["fast_fail"] is True
    assert fast["independent_audit_step_seconds"] == 16.0
    assert fast["exit_code"] == 1
    assert fast["logs_endpoint_status"] == 403
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    rec = fast.get("recurrence") or {}
    streak = rec.get("streak_length") or rec.get("length") or rec.get("consecutive_fast_fail_count")
    if streak is not None:
        assert int(streak) >= 4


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
    assert de["query"] == "külung mietvertrag"
    assert de["bundle"]["n_decisions"] == 100
    assert fr["query"] == "rent default"
    assert fr["bundle"]["n_decisions"] == 150
    assert PREV_TEST.is_file()


def test_fresh_replay_verification_preserves_substantive_bytes():
    verify = load(VERIFY)
    assert verify["run_id"] == RUN
    assert verify["resumed_from_run_id"] == "50434843246"
    assert verify["runtime_preflight"]["before_bootstrap"]["ok"] is False
    assert verify["runtime_preflight"]["after_bootstrap"]["ok"] is True
    replays = verify["preserved_deliverable"]["replays"]
    for key, rows, verified in (("kuelung_mietvertrag", 100, 4), ("rent_default", 150, 0)):
        r = replays[key]
        assert r["verdict"] == "PASS"
        assert r["checks_passed"] == 16 and r["checks_total"] == 16
        assert r["n_failed_checks"] == []
        assert r["rows"] == rows
        assert r["clusters"] == 8
        assert r["verified"] == verified
        assert r["verified_defective"] == 0
        assert r["page_contract_ok"] is True
        assert r["network"]["adapter_network_calls"] == 0
        assert r["network"]["adapter_cache_writes"] == 0
        assert r["network"]["n_files_touched"] == 0
        fresh = r["fresh_replay_to_tmp"]
        assert fresh["verdict"] == "PASS"
        assert fresh["checks_passed"] == 16
        assert fresh["adapter_network_calls"] == 0
        assert fresh["adapter_cache_writes"] == 0
        assert fresh["n_files_touched"] == 0
        cmp_ = r["fresh_vs_committed"]
        assert cmp_["substantive_fields_identical_excluding_provenance_timing"] is True
        assert all(p.startswith("/provenance/") for p in cmp_["diff_paths"])


def test_state_and_report_record_resume_without_gate_or_verdict():
    state = load(STATE)
    assert int(state["current_cycle_run_id"]) >= int(RUN)
    block = state["cycle_50435788486_operational_resume"]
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
    assert "CYCLE_50426884312" in report
