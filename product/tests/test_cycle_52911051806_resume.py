"""Operational resume 52911051806: diagnose audit-step failure of 52907392382.

Run 52907392382's team job succeeded and persisted snapshot 5b1c6214
(origin/cycle/core/product/52907392382/team) with all state/write-scope/persist
steps green, but the Independent audit step failed after ~112s; the gate/read and
persist-audit steps were skipped and integrate was skipped, so no audit ref, no
gate file and no accept commit exist for 52907392382. Requirement 4 therefore has
neither half and the snapshot is UNADJUDICATED.

This test locks the recorded diagnosis (from the public run/jobs API snapshot,
no logs available) and the fail-closed posture. It asserts no cause beyond the
observed step outcome and writes/claims no gate.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIAG = ROOT / "results" / "product" / "orchestration" / "CYCLE_52907392382_audit_step_diagnosis.json"
RESUME = ROOT / "results" / "product" / "orchestration" / "CYCLE_52911051806_resume_diagnosis.json"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_52911051806.md"


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def test_audit_step_failure_diagnosis_is_observed_and_unadjudicated():
    d = _load(DIAG)
    assert d["run_id"] == "52907392382"
    assert d["classification"] == "AUDIT_JOB_AUDIT_STEP_FAILED_NO_GATE"
    assert d["mechanism"] == "OBSERVED_AUDIT_STEP_FAILED_NO_LOGS"
    assert d["product_defect"] is False
    assert d["adjudication"] == {
        "status": "UNADJUDICATED",
        "audit_ref_present": False,
        "gate_file_present": False,
        "accept_commit": None,
    }
    steps = {s["name"]: s["conclusion"] for j in d["jobs"] for s in j["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    assert steps["Independent audit"] == "failure"
    assert steps["Enforce audit scope and read gate"] == "skipped"
    assert steps["Persist audit snapshot"] == "skipped"
    # no invented cause: mechanism is observed-step-only; no provider/quantum strings
    assert d["mechanism"] == "OBSERVED_AUDIT_STEP_FAILED_NO_LOGS"
    assert "QUANTUM" not in d["classification"]
    assert "PROVIDER" not in d["classification"]
    assert "provider" not in d["mechanism"].lower()
    assert "quantum" not in d["mechanism"].lower()
    assert "401" not in json.dumps(d["observed_facts"])


def test_resume_diagnosis_points_at_preserved_snapshot_and_keeps_posture():
    r = _load(RESUME)
    assert r["run_id"] == "52911051806"
    assert r["resumed_snapshot_run_id"] == "52907392382"
    assert r["classification"] == "OPERATIONAL_RESUME_OF_AUDIT_STEP_FAILED_SNAPSHOT"
    assert r["product_defect"] is False
    assert r["adjudication"]["status"] == "UNADJUDICATED"
    assert r["preserved_snapshot"]["team_head"] == "5b1c62149adfaafca99eed0116c5df400dd3fe28"
    assert r["verification"]["preservation_checks_rerun_this_cycle"]["answer_audit_linkage_probe"] == "failed_invariants=[] n_decisions=105 n_clusters=8"


def test_state_records_resume_and_keeps_fail_closed_flags():
    s = _load(STATE)
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    # later cycles advance the mutable current pointer; this run's own record
    # below must remain preserved untouched.
    assert s["current_cycle_run_id"] >= 52911051806
    assert s["accepted_run_id"] == "CYCLE_40284658455"
    assert s["human_gate_ready"] is False
    assert s["machine_gate_ready"] is False
    assert s["continue_recommended"] is True
    block = s["cycle_52911051806_operational_resume"]
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["gate_file_present"] is False
    assert block["adjudication"]["product_defect"] is False
    assert block["orchestration"]["provider_auth_cause_claimed"] is False
    assert block["orchestration"]["quantum_expired_claimed"] is False


def test_report_names_unadjudicated_and_no_gate_claim():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "unadjudicated" in text
    assert "5b1c6214" in text
    assert "pass 117 assertions" in text
    assert "failed_invariants: []" in text
    # must not launder as a verdict
    assert "gate=pass" not in text
    assert "safe_to_integrate" not in text
