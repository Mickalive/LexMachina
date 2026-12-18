"""Audit-ready pin for operational resume of run 50296614392 (exec 50296963192).

Proves ref-evidence diagnosis is honest (team ref present, no audit ref, no
gate in any ref, no accept commit), preserves the 50292431522 resume package,
and confirms no gate was minted. No gate is minted, no frozen bar touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIAG = ROOT / "results/product/orchestration/CYCLE_50296614392_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50296614392_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50296614392.md"
VS = ROOT / "results/product/vertical_slice/CYCLE_50294048746_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50294048746_query_bundle_adapter.json"
PREV_DIAG = ROOT / "results/product/orchestration/CYCLE_50292431522_resume_diagnosis.json"


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_unadjudicated_no_gate():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50296614392"
    assert d["executing_run_id"] == "50296963192"
    assert d["direction_version"] == 68
    for obj in (d["ref_evidence"], d["adjudication"], raw):
        # ref evidence proves no acceptance
        pass
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50296614392"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert d["ref_evidence"]["team_snapshot_present"] is True
    assert d["ref_evidence"]["audit_ref_present"] is False
    assert d["ref_evidence"]["gate_file_in_any_ref"] is False
    assert d["ref_evidence"]["accept_commit_on_lab_product"] is False
    adj = d["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["gate_minted_by_this_resume"] is False
    assert adj["audit_ref_exists"] is False
    assert adj["gate_file_exists"] is False
    assert adj["accept_commit_observed"] is False
    orch = d["orchestration_failure"]
    assert orch["classification"] == "TEAM_SNAPSHOT_PERSISTED_NO_AUDIT_NO_GATE"
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert orch["mechanism"]["cause_observed"] is False
    assert orch["product_defect"] is False
    # no gate minted
    assert not (ROOT / "results/audit/product/CYCLE_50296614392_GATE.json").exists()
    assert not (ROOT / "reports/audit/product/CYCLE_50296614392.md").exists()


def test_preserved_snapshot_delta_is_real_and_named():
    d = _load(DIAG)
    obs = d["observed_snapshot"]
    assert obs["commit_file_count"] == 6
    assert obs["all_changes_under_query_cache"] is False
    files = set(obs["commit_files"])
    assert "results/product/orchestration/CYCLE_50292431522_resume_diagnosis.json" in files
    assert "results/product/vertical_slice/CYCLE_50294048746_vertical_slice_e2e.json" in files
    assert "results/product/vertical_slice/CYCLE_50294048746_query_bundle_adapter.json" in files
    assert "reports/product/CYCLE_50292431522.md" in files
    assert "state/product.json" in files
    # preserved package exists
    assert PREV_DIAG.is_file()
    prev = _load(PREV_DIAG)
    assert prev.get("run_id") == "50292431522" or prev.get("resumed_run_id") == "50292431522"
    assert prev["adjudication"]["status"] == "UNADJUDICATED"


def test_vertical_slice_evidence_pass_and_report_present():
    vs = _load(VS)
    ad = _load(AD)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert vs["failures"] == []
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert ad["failures"] == []
    report = REPORT.read_text(encoding="utf-8")
    assert "UNADJUDICATED" in report
    assert "UNOBSERVED" in report
    assert "fail-closed" in report.lower()
    assert "50296614392" in report


def test_claim_ceiling_and_posture():
    d = _load(DIAG)
    assert d["posture"] == {
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "continue_recommended": True,
    }
    ceiling = d["claim_ceiling"].lower()
    assert "no gate minted" in ceiling
    assert "unadjudicated" in ceiling or "no run accepted/rejected" in ceiling
    for p in (VS, AD):
        text = p.read_text(encoding="utf-8").lower()
        assert "no live" in text
