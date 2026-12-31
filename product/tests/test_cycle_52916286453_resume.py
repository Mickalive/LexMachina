"""Operational resume 52916286453: snapshot 52914960956 diagnosis + state hygiene.

The snapshot arrived at HEAD 98c1226b (parent origin/lab/product 1bae5661) with
only 60 query_cache JSON changes, while the team job succeeded and the
independent audit step failed before any gate.  This cycle preserves the
valid unmerged chain on its team refs, restores it, adds answer uncertainty
disclosure, and records the fail-closed posture — no audit ref, no gate, no
accept commit, no product defect claim.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / "CYCLE_52914960956_audit_step_diagnosis.json"
RESUME = ORCH / "CYCLE_52914960956_resume_diagnosis.json"
RAW = ORCH / "CYCLE_52914960956_team_step_raw.json"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_52916286453.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_snapshot_audit_step_failure_is_observed_and_unadjudicated():
    assert RAW.is_file() and DIAG.is_file()
    raw = _load(RAW)
    steps = {s["name"]: s["conclusion"] for j in raw["jobs"] for s in j["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    assert steps["Independent audit"] == "failure"
    assert steps["Enforce audit scope and read gate"] == "skipped"
    assert steps["Persist audit snapshot"] == "skipped"

    d = _load(DIAG)
    assert d["run_id"] == "52914960956"
    assert d["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert d["team"]["conclusion"] == "success"
    assert d["team"]["team_snapshot_persisted"] is True
    assert d["audit"]["conclusion"] == "failure"
    assert d["audit"]["failed_step"] == "Independent audit"
    assert d["audit"]["gate_file_written"] is False
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False
    assert d["mechanism"]["status"] == "UNOBSERVED"
    assert d["mechanism"]["logs_available"] is False
    assert d["mechanism"]["annotations_available"] is False
    # no cause invented beyond the observed step outcome
    assert d["observed_failure"]["source"] == "none"
    assert d["observed_failure"]["quantum_expired"] is False
    assert d["observed_failure"]["exit_code"] is None
    assert "no provider, auth, timeout or token mechanism is claimed" in (
        d["mechanism"]["claim"].lower())


def test_resume_diagnosis_records_cache_only_snapshot_delta_and_no_gate():
    r = _load(RESUME)
    assert r["run_id"] == "52914960956"
    assert r["orchestration"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert r["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert r["durable_delta"]["changed_files"] == 60
    sample = r["durable_delta"]["changed_paths_sample"]
    assert sample and all("results/product/query_cache/" in p for p in sample)
    assert r["adjudication"]["status"] == "UNADJUDICATED"
    assert r["adjudication"]["product_defect"] is False
    assert r["adjudication"]["verdict_written"] is False
    assert r["adjudication"]["accepted"] is False


def test_state_preserves_chain_and_records_this_cycle_fail_closed():
    s = _load(STATE)
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert isinstance(s["current_cycle_run_id"], int)
    # later cycles legitimately advance the mutable current pointer; this
    # run's own preserved cycle block below is the immutable record.
    assert s["current_cycle_run_id"] >= 52916286453
    assert s["accepted_run_id"] == "CYCLE_40284658455"
    assert s["accepted_commit"].startswith("7be4480e")
    assert s["human_gate_ready"] is False
    assert s["machine_gate_ready"] is False
    assert s["packet_admitted"] is False
    assert s["ready_for_owner_session"] is False
    assert s["continue_recommended"] is True
    for key in (
        "cycle_52897305327_answer_audit_linkage",
        "cycle_52903179149_operational_resume",
        "cycle_52907392382_operational_resume",
        "cycle_52911051806_operational_resume",
        "cycle_52916286453_answer_uncertainty_disclosure",
    ):
        assert key in s, key
    block = s["cycle_52916286453_answer_uncertainty_disclosure"]
    assert block["resumed_snapshot_run_id"] == "52914960956"
    assert block["snapshot_diagnosis"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["snapshot_diagnosis"]["product_defect"] is False
    assert any(h.get("run_id") == 52916286453
               for h in s["run_history"] if isinstance(h, dict))
    assert "no human gate" in s["next_recommendation"].lower()


def test_report_states_unadjudicated_and_claims_no_gate():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "52914960956" in text
    assert "unadjudicated" in text
    assert "audit_job_independent_audit_step_failed_no_gate" in text
    assert "pass 130 assertions" in text
    assert "60 files, all `results/product/query_cache" in text
    assert "gate=pass" not in text
    assert "safe_to_integrate" not in text
