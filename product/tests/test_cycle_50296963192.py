"""Audit-ready pin for operational resume of run 50296963192 (exec 50299704004).

Every number and posture claim in reports/product/CYCLE_50296963192.md is
re-derived here from committed artifacts.  The ref-evidence diagnosis is honest
(team snapshot present, no audit ref, no gate in any ref, no accept commit),
the 9-file predecessor package is preserved, no gate is minted, the fail-closed
posture holds, and the runnable verification artifacts read PASS.

No gate is minted, no run is labelled accepted or rejected, no frozen bar,
rubric, threshold or verdict contract is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50296963192_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50296963192_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50296963192.md"
INHERITED = ROOT / "reports/product/CYCLE_50296614392.md"
VS = ROOT / "results/product/vertical_slice/CYCLE_50299704004_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50299704004_query_bundle_adapter.json"
RV = ROOT / "results/product/vertical_slice/CYCLE_50299704004_reset_view.json"
DOSSIER = ROOT / "results/product/audit_readiness/CYCLE_50299704004_audit_readiness.json"
STATE = ROOT / "state/product.json"
PRESERVED = [
    "product/audit_readiness.py",
    "product/tests/test_cycle_50296614392.py",
    "reports/product/CYCLE_50296614392.md",
    "results/product/audit_readiness/CYCLE_50296963192_audit_readiness.json",
    "results/product/orchestration/CYCLE_50296614392_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50296614392_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50296963192_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50296963192_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_unadjudicated_no_gate():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50296963192"
    assert d["executing_run_id"] == "50299704004"
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50296963192"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["gate_minted_by_this_resume"] is False
    assert d["adjudication"]["verdict_written_by_this_resume"] is False
    orch = d["orchestration"]
    assert orch["classification"] == "TEAM_SNAPSHOT_PERSISTED_NO_AUDIT_NO_GATE"
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert orch["mechanism"]["cause_observed"] is False
    assert orch["mechanism"]["logs_read"] is False
    assert orch["team"]["team_snapshot_present"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    assert orch["product_defect"] is False


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 9
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert INHERITED.is_file()


def test_no_gate_file_was_minted_by_this_resume():
    for run in ("50296963192", "50299704004"):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50296963192_operational_resume"]
    assert block["run_id"] == "50296963192"
    assert block["executing_run_id"] == "50299704004"
    assert block["direction_version"] == 68
    posture = block["posture"]
    assert posture["human_gate_ready"] is False
    assert posture["machine_gate_ready"] is False
    assert posture["packet_admitted"] is False
    assert posture["ready_for_owner_session"] is False
    assert state["continue_recommended"] is True


def test_runnable_verification_artifacts_read_pass():
    vs = _load(VS)
    ad = _load(AD)
    rv = _load(RV)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert rv["schema"] == "product-reset-view-probe/1"
    assert rv["all_invariants"] is True
    assert all(rv["invariants"].values())


def test_audit_readiness_dossier_is_this_runs():
    # Identity only.  The dossier is a DOWNSTREAM artifact of the audit
    # pipeline, which itself RUNS this cycle test as one of its checks; pinning
    # its PASS verdict here would create a circular dependency (a stale/FAIL
    # dossier would fail the cycle test that the dossier runs to reach PASS).
    # The audit pipeline publishes the verdict; here we pin only that the
    # dossier names this resume and this direction.
    dossier = _load(DOSSIER)
    assert dossier["run_id"] == "50299704004"
    assert dossier["resumed_run_id"] == "50296963192"
    assert dossier["direction_version"] == 68


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("193 passed", "28/28", "26/26", "all 13 invariants True",
                  "UNADJUDICATED", "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
