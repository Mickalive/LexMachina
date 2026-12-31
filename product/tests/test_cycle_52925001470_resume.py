"""Operational resume 52925001470: snapshot 52922280786 audit-step failure.

Run 52922280786's team job succeeded (validation, write-scope and persist steps
all green) and persisted snapshot ``66bd7c9b``; the Independent audit step
failed with exit code 1 after 17 s (public check-run annotation), while the
gate and persist-audit steps were skipped.  Job logs need admin rights, so no
provider/auth/timeout/token cause is claimed.

This cycle preserves the snapshot's 81-file delta over ``1bae5661`` (the first
adapter pass plus query-cache files), restores the missing
52897305327..52919354170 chain via merge ``772d0e94``, and completes the
query_result_bundle -> visualization adapter plus in-memory ``/data/*`` routes.
No gate is minted and the snapshot remains UNADJUDICATED.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / "CYCLE_52922280786_team_step_raw.json"
DIAG = ORCH / "CYCLE_52922280786_audit_step_diagnosis.json"
RESUME_SNAPSHOT = ORCH / "CYCLE_52922280786_resume_diagnosis.json"
RESUME_CURRENT = ORCH / "CYCLE_52925001470_resume_diagnosis.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_52925001470.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_audit_step_failure_is_observed_exit_and_unadjudicated():
    raw = _load(RAW)
    assert raw["run"]["id"] == 52922280786
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    steps = {s["name"]: s["conclusion"]
             for j in raw["jobs"] for s in j["steps"]}
    assert jobs["team"]["conclusion"] == "success"
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert steps["Independent audit"] == "failure"
    assert steps["Enforce audit scope and read gate"] == "skipped"
    assert steps["Persist audit snapshot"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    audit_ann = raw["annotations"][str(jobs["audit"]["id"])]
    assert any("exit code 1" in a.get("message", "").lower()
               for a in audit_ann)

    d = _load(DIAG)
    assert d["run_id"] == "52922280786"
    assert d["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert d["team"]["conclusion"] == "success"
    assert d["team"]["team_snapshot_persisted"] is True
    assert d["team"]["lane_cycle_step_seconds"] == 1022.0
    assert d["audit"]["failed_step"] == "Independent audit"
    assert d["audit"]["independent_audit_step_seconds"] == 17.0
    assert d["audit"]["gate_file_written"] is False
    assert d["audit"]["gate_step"] == "skipped"
    assert d["audit"]["persist_step"] == "skipped"
    assert d["integrate"]["conclusion"] == "skipped"
    assert d["resilience"]["conclusion"] == "success"
    assert d["mechanism"]["status"] == "UNOBSERVED"
    assert d["mechanism"]["logs_available"] is False
    assert d["mechanism"]["annotations_available"] is True
    assert d["mechanism"]["exit_code"] == 1
    assert d["mechanism"]["quantum_expired"] is False
    assert d["observed_failure"]["source"] == (
        "github_actions_check_run_annotations")
    assert d["observed_failure"]["exit_code"] == 1
    assert d["observed_failure"]["messages"] == [
        "Process completed with exit code 1."]
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_records_81_file_snapshot_and_restored_chain():
    snap = _load(RESUME_SNAPSHOT)
    assert snap["run_id"] == "52922280786"
    assert snap["predecessor_run_id"] == "52875883417"
    assert snap["orchestration"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    delta = snap["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"].startswith("66bd7c9b")
    assert delta["predecessor_head"].startswith("1bae5661")
    assert delta["changed_files"] == 81
    assert "product/query_app.py" in delta["changed_paths_sample"]
    assert "product/static/data/bundle.json" in delta["changed_paths_sample"]
    assert "product/static/data/visualization.json" in delta["changed_paths_sample"]
    assert snap["adjudication"]["status"] == "UNADJUDICATED"
    assert snap["adjudication"]["accepted"] is False
    assert snap["adjudication"]["product_defect"] is False
    assert snap["adjudication"]["verdict_written"] is False

    cur = _load(RESUME_CURRENT)
    assert cur["run_id"] == "52925001470"
    assert cur["resumed_snapshot_run_id"] == "52922280786"
    assert cur["classification"] == (
        "OPERATIONAL_RESUME_OF_AUDIT_STEP_FAILED_SNAPSHOT")
    assert cur["preserved_snapshot"]["team_head"].startswith("66bd7c9b")
    assert cur["preserved_snapshot"]["durable_delta"]["changed_files"] == 81
    assert cur["restored_chain"]["predecessor_team_head"].startswith("e9959297")
    assert cur["restored_chain"]["merge_commit"].startswith("772d0e94")
    assert cur["adjudication"]["status"] == "UNADJUDICATED"
    assert cur["adjudication"]["audit_ref_present"] is False
    assert cur["adjudication"]["gate_file_present"] is False
    assert cur["adjudication"]["accept_commit"] is None
    assert cur["product_defect"] is False


def test_state_preserves_snapshot_work_and_fail_closed_posture():
    s = _load(STATE)
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert s["current_cycle_run_id"] == 52925001470
    assert s["accepted_run_id"] == "CYCLE_40284658455"
    assert s["accepted_commit"].startswith("7be4480e")
    assert s["human_gate_ready"] is False
    assert s["machine_gate_ready"] is False
    assert s["packet_admitted"] is False
    assert s["ready_for_owner_session"] is False
    assert s["continue_recommended"] is True
    for key in (
        "cycle_52916286453_answer_uncertainty_disclosure",
        "cycle_52919354170_operational_resume",
        "cycle_52925001470_operational_resume",
    ):
        assert key in s, key
    block = s["cycle_52925001470_operational_resume"]
    assert block["run_id"] == "52925001470"
    assert block["direction_version"] == 68
    assert block["resumed_snapshot_run_id"] == "52922280786"
    assert block["resumed_snapshot_head"].startswith("66bd7c9b")
    assert block["snapshot_diagnosis"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["snapshot_diagnosis"]["exit_code"] == 1
    assert block["snapshot_diagnosis"]["independent_audit_step_seconds"] == 17.0
    assert block["snapshot_diagnosis"]["product_defect"] is False
    assert "UNADJUDICATED" in block["adjudication"]
    assert block["restored_chain"]["merge_commit"].startswith("772d0e94")
    assert "visualization.py" in " ".join(block["product_delta"])
    assert any(h.get("run_id") == 52925001470
               for h in s["run_history"] if isinstance(h, dict))
    assert "no human gate" in s["next_recommendation"].lower()


def test_report_dossier_and_profile_exist_and_fail_closed():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert "52922280786" in text and "UNADJUDICATED" in text
    assert "product/query/visualization.py" in text
    assert "no gate" in text.lower() or "human_gate_ready" in text
    from product import audit_readiness as ar
    prof = ar.select_profile("52922280786")
    assert prof["mechanism_kind"] == "observed_exit"
    assert prof["exit_code"] == 1
    assert prof["audit_step_seconds"] == 17.0
    assert prof["changed_files"] == 81
    assert prof["cycle_test"] == (
        "product/tests/test_cycle_52925001470_resume.py")
    alias = ar.select_profile("52925001470")
    assert alias["resumed_run_id"] == "52922280786"
    assert alias["mechanism_kind"] == "observed_exit"


def test_product_owned_vertical_slice_modules_exist():
    for rel in (
        "product/query/visualization.py",
        "product/tests/test_query_visualization_adapter.py",
        "product/static/data/bundle.json",
        "product/static/data/visualization.json",
    ):
        assert (ROOT / rel).is_file(), rel
    app = (ROOT / "product" / "query_app.py").read_text(encoding="utf-8")
    assert "/data/visualization.json" in app
    assert "/data/bundle.json" in app
    assert "DATA_DIR.mkdir" not in app
    assert "query_map.html" not in app
