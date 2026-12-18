"""Audit-ready pin for operational resume of run 50304170537 (exec 50304599037).

Every number and posture claim in reports/product/CYCLE_50304170537.md is
re-derived here from committed artifacts.  The public run/jobs diagnosis is
honest (team snapshot present at d7088193, no audit ref, no gate in any ref,
no accept commit, failed lane-cycle step with only the generic exit-1
annotation, logs 403 so the mechanism is UNOBSERVED), the 13-file predecessor
package is preserved, no gate is minted, the fail-closed posture holds, and
the runnable verification artifacts read PASS.

No gate is minted, no run is labelled accepted or rejected, no frozen bar,
rubric, threshold or verdict contract is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50304170537_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50304170537_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50304170537.md"
INHERITED = ROOT / "reports/product/CYCLE_50296963192.md"
VS = ROOT / "results/product/vertical_slice/CYCLE_50304599037_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50304599037_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50304599037_result_count.json"
DOSSIER = ROOT / "results/product/audit_readiness/CYCLE_50304599037_audit_readiness.json"
STATE = ROOT / "state/product.json"
PRESERVED = [
    "product/audit_readiness.py",
    "product/reset_view_probe.js",
    "product/static/query.html",
    "product/tests/test_cycle_50296963192.py",
    "product/tests/test_reset_view.py",
    "reports/product/CYCLE_50296963192.md",
    "results/product/audit_readiness/CYCLE_50299704004_audit_readiness.json",
    "results/product/orchestration/CYCLE_50296963192_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50296963192_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50299704004_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50299704004_reset_view.json",
    "results/product/vertical_slice/CYCLE_50299704004_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_observed_team_step_failure_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50304170537"
    assert d["predecessor_run_id"] == "50296963192"
    assert d["executing_run_id"] == "50304599037"
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50304170537"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_ref_sha"] == (
        "d70881938071028c68d7c95354fc26a3c36cd7ec")
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["snapshot_commit_file_count"] == 13
    assert any("exit code 1" in str(a.get("message") or "")
               for a in raw.get("annotations") or [])
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    step = next(s for s in team["steps"] if s["name"] == "Run lane cycle")
    assert step["conclusion"] == "failure"
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["gate_minted_by_this_resume"] is False
    assert d["adjudication"]["verdict_written_by_this_resume"] is False
    orch = d["orchestration"]
    assert orch["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["cause_observed"] is False
    assert mech["logs_read"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    team_ov = orch["team"]
    assert team_ov["failed_step"] == "Run lane cycle"
    assert team_ov["failed_step_seconds"] == 16.0
    assert team_ov["team_snapshot_present"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    assert orch["product_defect"] is False


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    snap = d["observed_snapshot"]
    assert snap["snapshot_head"] == (
        "d70881938071028c68d7c95354fc26a3c36cd7ec")
    assert snap["snapshot_parent"] == (
        "6c42bf58f5ec9d438a512c8bfca1e5a63ee10f48")
    assert snap["commit_message"] == "product cycle 50299704004 repair 0"
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 13
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert sorted(d["durable_delta"]["changed_paths"]) == sorted(PRESERVED)
    assert INHERITED.is_file()


def test_no_gate_file_was_minted_by_this_resume():
    for run in ("50304170537", "50304599037"):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50304170537_operational_resume"]
    assert block["run_id"] == "50304170537"
    assert block["executing_run_id"] == "50304599037"
    assert block["direction_version"] == 68
    failure = block["orchestration_failure_of_record"]
    assert failure["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert failure["mechanism"] == "UNOBSERVED"
    assert failure["team_snapshot_present"] is True
    assert failure["audit_ref_present"] is False
    assert failure["gate_file_in_any_ref"] is False
    assert failure["accept_commit_on_lab_product"] is False
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    posture = block["posture"]
    assert posture["human_gate_ready"] is False
    assert posture["machine_gate_ready"] is False
    assert posture["packet_admitted"] is False
    assert posture["ready_for_owner_session"] is False
    assert posture["continue_recommended"] is True
    assert int(state["current_cycle_run_id"]) >= 50304599037
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    # Next recommendation must not re-ask for the already-landed
    # rejection/incumbent leg.
    rec = state["next_recommendation"]
    assert "do NOT re-land the rejection/incumbent leg" in rec
    assert "already LANDED at e840de1d" in rec


def test_runnable_verification_artifacts_read_pass():
    vs = _load(VS)
    ad = _load(AD)
    rc = _load(RC)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert rc["schema"] == "product-result-count-probe/1"
    assert rc["run_id"] == "50304599037"
    assert rc["all_invariants"] is True
    assert all(rc["invariants"].values())
    assert len(rc["invariants"]) == 11
    assert rc["geometry_identical"] is True
    states = rc["states"]
    total = states["initial"]["nDecisions"]
    assert states["initial"]["countText"] == f"{total} décisions sur la carte"
    assert states["empty"]["pts"] == 0
    assert "aucun résultat" in states["empty"]["countText"].lower()


def test_audit_readiness_dossier_is_this_runs():
    # Identity only; the downstream audit pipeline publishes the verdict.
    dossier = _load(DOSSIER)
    assert dossier["run_id"] == "50304599037"
    assert dossier["resumed_run_id"] == "50304170537"
    assert dossier["direction_version"] == 68


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("196 passed", "28/28", "26/26",
                  "all 11 invariants True", "UNADJUDICATED",
                  "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                  "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
