"""
Cycle 50423852308 — operational resume of 50422219888 (audit-job fast-fail, UNOBSERVED).

Diagnoses run 50422219888: team green, audit "Independent audit" failed after 17s,
exit 1, only generic annotation, logs 403 (never read), mechanism UNOBSERVED.
Preserved deliverable is 50417281221 audit-ready snapshot (PASS). No product code
changed. No gate minted. No verdict written.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "product.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50422219888_run_jobs_raw.json"
DIAG = ROOT / "results/product/orchestration/CYCLE_50422219888_resume_diagnosis.json"
FAST = ROOT / "results/product/orchestration/CYCLE_50422219888_audit_fast_fail.json"
READINESS = ROOT / "results/product/audit_readiness/CYCLE_50417281221_audit_readiness.json"
PROBE = ROOT / "results/product/counter_content_family/CYCLE_50417281221.json"


def load(p):
    return json.loads(p.read_text())


def test_state_records_resume_and_posture():
    s = load(STATE)
    # Monotonic, not equality: current_cycle_run_id names the *executing*
    # cycle and legitimately advances on every later run (the convention every
    # cycle since 50341527624 pins as ``>=``; this file predates it). The
    # block below is the durable record of THIS cycle and is asserted exactly.
    assert int(s["current_cycle_run_id"]) >= 50423852308
    assert s["continue_recommended"] is True
    c = s["cycle_50423852308_operational_resume"]
    assert c["resumed_run_id"] == "50422219888"
    assert c["direction_version"] == 68
    assert c["posture"]["continue_recommended"] is True
    assert c["posture"]["human_gate_ready"] is False
    assert c["posture"]["machine_gate_ready"] is False
    assert c["posture"]["ready_for_owner_session"] is False
    assert c["adjudication"]["status"] == "UNADJUDICATED"
    assert c["adjudication"]["product_defect"] is False
    assert c["adjudication"]["verdict_written"] is False
    assert c["adjudication"]["gate_file_present"] is False
    assert c["adjudication"]["accept_commit"] is None


def test_orchestration_failure_observed_from_public_snapshot():
    s = load(STATE)["cycle_50423852308_operational_resume"]["orchestration_failure_of_record"]
    raw = load(RAW)
    assert raw["run"]["id"] == 50422219888
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_steps = {st["name"]: st for st in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    assert s["run_id"] == "50422219888"
    assert s["failed_job"] == "audit"
    assert s["failed_step"] == "Independent audit"
    assert s["exit_code"] == 1
    assert s["mechanism"] == "UNOBSERVED"
    assert s["team_all_steps_green"] is True
    assert s["gate_file_written"] is False


def test_fast_fail_is_observed_not_log_backed():
    ff = load(FAST)
    assert ff["schema"] == "product-audit-fast-fail/1"
    assert ff["run_id"] == "50422219888"
    assert ff["fast_fail"] is True
    assert ff["exit_code"] == 1
    assert ff["independent_audit_step_seconds"] == 17.0
    assert ff["mechanism_status"] == "UNOBSERVED"
    assert ff["logs_endpoint_status"] == 403
    assert ff["gate_file_written"] is False
    assert ff["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    claim = ff["claim"].lower()
    assert "not a log-backed cause" in claim or "no log body was read" in claim
    assert "no provider, auth, timeout, quota or model cause is asserted" in claim


def test_resume_diagnosis_unadjudicated():
    d = load(DIAG)
    assert d["run_id"] == "50422219888"
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False
    assert d["adjudication"]["accepted"] is False
    mech = d["orchestration"]["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False


def test_audit_readiness_still_pass():
    r = load(READINESS)
    assert r["run_id"] == "50417281221"
    assert r["overall_status"] == "PASS"
    assert r["failed_checks"] == []
    assert r["skipped_checks"] == []


def test_content_family_zero_defects_preserved():
    p = load(PROBE)
    fp = p["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 72
    assert fp["n_decisions"] == 7200
    assert fp["n_verified"] == 78
    assert fp["n_verified_defective"] == 0
    assert p["false_reject_count"] == 0
    hist = fp["defect_histogram"]
    assert all(hist[k] == 0 for k in ("D1_empty_evidence", "D2_letterhead_zone", "D3_markup_residue", "D4_language_marker_mismatch"))
    ac = p["all_committed"]["totals"]
    assert ac["n_bundles"] == 171
    assert ac["n_decisions"] == 17100
    assert ac["n_verified_defective"] == 75
    assert ac["defect_histogram"]["D2_letterhead_zone"] == 44
    assert ac["defect_histogram"]["D3_markup_residue"] == 31


def test_no_audit_namespace_written():
    # producer must not write auditor-owned namespaces
    assert not (ROOT / "results/audit/product/CYCLE_50423852308_GATE.json").exists()
    assert not (ROOT / "reports/audit/product/CYCLE_50423852308.md").exists()
