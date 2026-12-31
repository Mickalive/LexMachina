"""Operational resume 52919354170: snapshot 52916286453 audit-step failure.

Run 52916286453's team job succeeded (all validation, write-scope and persist
steps green) and persisted snapshot ``32c244f3``; the Independent audit step
failed with exit code 1 after 16 s, observed from the public check-run
annotation, while the gate and persist-audit steps were skipped. Job logs need
admin rights (HTTP 403), so no provider/auth/timeout/token cause is claimed.

This cycle preserves the snapshot's 123-file delta over ``origin/lab/product``
(restored 52897305327..52911051806 chain plus answer uncertainty disclosure),
re-verifies the deliverable, records the fail-closed posture, and adds the
fifth audit-readiness mechanism kind (``observed_exit``). No gate was minted
and the snapshot remains UNADJUDICATED.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / "CYCLE_52916286453_team_step_raw.json"
DIAG = ORCH / "CYCLE_52916286453_audit_step_diagnosis.json"
RESUME_OLD = ORCH / "CYCLE_52916286453_resume_diagnosis.json"
RESUME = ORCH / "CYCLE_52919354170_resume_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / "CYCLE_52919354170_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_52919354170.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_audit_step_failure_is_observed_exit_and_unadjudicated():
    raw = _load(RAW)
    assert raw["run"]["id"] == 52916286453
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    steps = {s["name"]: s["conclusion"]
             for j in raw["jobs"] for s in j["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["team"]["conclusion"] == "success"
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
    assert d["run_id"] == "52916286453"
    assert d["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert d["team"]["conclusion"] == "success"
    assert d["team"]["team_snapshot_persisted"] is True
    assert d["audit"]["failed_step"] == "Independent audit"
    assert d["audit"]["independent_audit_step_seconds"] == 16.0
    assert d["audit"]["gate_file_written"] is False
    assert d["mechanism"]["status"] == "UNOBSERVED"  # internal cause, not step
    assert d["mechanism"]["logs_available"] is False
    assert d["mechanism"]["annotations_available"] is True
    assert d["mechanism"]["exit_code"] == 1
    assert d["mechanism"]["quantum_expired"] is False
    assert d["observed_failure"]["source"] == (
        "github_actions_check_run_annotations")
    assert d["observed_failure"]["exit_code"] == 1
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False
    # no cause invented beyond the observed annotation
    claim = d["mechanism"]["claim"].lower()
    assert "provider" in claim
    assert "token" in claim


def test_resume_diagnosis_records_123_file_delta_and_no_gate():
    old = _load(RESUME_OLD)
    assert old["orchestration"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert old["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert old["durable_delta"]["snapshot_head"].startswith("32c244f3")
    assert old["durable_delta"]["predecessor_head"].startswith("1bae5661")
    assert old["durable_delta"]["changed_files"] == 123
    assert old["adjudication"]["status"] == "UNADJUDICATED"
    assert old["adjudication"]["product_defect"] is False
    assert old["adjudication"]["verdict_written"] is False

    r = _load(RESUME)
    assert r["run_id"] == "52919354170"
    assert r["resumed_snapshot_run_id"] == "52916286453"
    assert r["classification"] == (
        "OPERATIONAL_RESUME_OF_AUDIT_STEP_FAILED_SNAPSHOT")
    assert r["preserved_snapshot"]["team_head"].startswith("32c244f3")
    assert r["preserved_snapshot"]["durable_delta"]["changed_files"] == 123
    assert r["adjudication"]["status"] == "UNADJUDICATED"
    assert r["adjudication"]["audit_ref_present"] is False
    assert r["adjudication"]["gate_file_present"] is False
    assert r["adjudication"]["accept_commit"] is None
    assert r["adjudication"]["product_defect"] is False
    assert r["product_defect"] is False


def test_state_preserves_snapshot_work_and_fail_closed_posture():
    s = _load(STATE)
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert isinstance(s["current_cycle_run_id"], int)
    assert s["current_cycle_run_id"] >= 52919354170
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
        "cycle_52919354170_operational_resume",
    ):
        assert key in s, key
    block = s["cycle_52919354170_operational_resume"]
    assert block["resumed_snapshot_run_id"] == "52916286453"
    assert block["resumed_snapshot_head"].startswith("32c244f3")
    assert block["snapshot_diagnosis"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["snapshot_diagnosis"]["exit_code"] == 1
    assert block["snapshot_diagnosis"]["product_defect"] is False
    assert "UNADJUDICATED" in block["adjudication"]
    assert block["preserved_snapshot_deliverable"]["adjudication"] == (
        "UNADJUDICATED")
    assert any(h.get("run_id") == 52919354170
               for h in s["run_history"] if isinstance(h, dict))
    assert "no human gate" in s["next_recommendation"].lower()


def test_preserved_snapshot_deliverable_files_exist():
    # Four preserved deliverables verified by the resume's re-verification.
    for rel in (
        "product/static/query.html",
        "product/answer_uncertainty_disclosure_probe.js",
        "product/answer_audit_linkage_probe.js",
        "product/verify_query_page.js",
        "product/tests/test_answer_uncertainty_disclosure_52916286453.py",
        "product/tests/test_answer_audit_linkage_52897305327.py",
    ):
        assert (ROOT / rel).is_file(), rel
    html = (ROOT / "product" / "static" / "query.html").read_text(
        encoding="utf-8")
    for marker in ("answerGapCoverage", "answerCompleteness", "answerCounters",
                   "resetView"):
        assert marker in html, marker


def test_audit_readiness_profile_selects_observed_exit_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile("52916286453")
    assert prof["mechanism_kind"] == "observed_exit"
    assert prof["exit_code"] == 1
    assert prof["audit_step_seconds"] == 16.0
    assert prof["changed_files"] == 123
    assert prof["cycle_test"] == "product/tests/test_cycle_52919354170_resume.py"
    alias = ar.select_profile("52919354170")
    assert alias["resumed_run_id"] == "52916286453"
    assert alias["mechanism_kind"] == "observed_exit"
    # unknown run ids still fail closed
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed for unknown ids")
    if DOSSIER.is_file():
        d = _load(DOSSIER)
        assert d["resumed_run_id"] == "52916286453"
        assert d["overall_status"] == "PASS"


def test_report_states_unadjudicated_and_claims_no_gate():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "52916286453" in text
    assert "unadjudicated" in text
    assert "audit_job_independent_audit_step_failed_no_gate" in text
    assert "exit code 1" in text
    assert "123 changed files" in text
    assert "pass 130 assertions" in text
    assert "pass 23/23" in text
    assert "gate=pass" not in text
    assert "safe_to_integrate" not in text
