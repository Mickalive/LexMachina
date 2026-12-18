"""Audit-ready pin for operational resume of run 50292431522 (exec 50294048746).

Proves the diagnosis artifact is well-formed, records the unadjudicated
cache-only snapshot honestly, and references the re-verified vertical-slice
evidence artifacts. No gate is minted, no frozen bar touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIAG = ROOT / "results/product/orchestration/CYCLE_50292431522_resume_diagnosis.json"
VS = ROOT / "results/product/vertical_slice/CYCLE_50294048746_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50294048746_query_bundle_adapter.json"


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_resume_diagnosis_records_unadjudicated_cache_only_snapshot():
    d = _load(DIAG)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["resumed_run_id"] == "50292431522"
    assert d["executing_run_id"] == "50294048746"
    assert d["direction_version"] == 68
    obs = d["observed_snapshot"]
    assert obs["commit_file_count"] == 15
    assert obs["all_changes_under_query_cache"] is True
    assert all(f.startswith("results/product/query_cache/") for f in obs["commit_files"])
    fail = d["orchestration_failure"]
    assert fail["status"] == "UNADJUDICATED"
    assert fail["product_defect"] is False
    adj = d["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["audit_ref_exists"] is False
    assert adj["gate_file_exists"] is False
    assert adj["accept_commit_observed"] is False
    # no gate minted by this resume
    assert not (ROOT / "results/audit/product/CYCLE_50292431522_GATE.json").exists()
    assert not (ROOT / "reports/audit/product/CYCLE_50292431522.md").exists()


def test_resume_diagnosis_points_to_passing_vertical_slice_evidence():
    d = _load(DIAG)
    vs = _load(VS)
    ad = _load(AD)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert vs["failures"] == []
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert ad["failures"] == []
    # diagnosis evidence hashes match the actual artifacts
    import hashlib
    assert d["evidence"]["vertical_slice_e2e_sha256"] == hashlib.sha256(VS.read_bytes()).hexdigest()
    assert d["evidence"]["adapter_e2e_sha256"] == hashlib.sha256(AD.read_bytes()).hexdigest()


def test_claim_ceiling_is_fixture_only():
    for p in (VS, AD, DIAG):
        text = p.read_text(encoding="utf-8").lower()
        assert "no live opencaselaw" in text or "no live" in text
    d = _load(DIAG)
    assert d["posture"]["human_gate_ready"] is False
    assert d["posture"]["ready_for_owner_session"] is False
    assert d["posture"]["machine_gate_ready"] is False
    assert d["posture"]["packet_admitted"] is False
    assert d["posture"]["continue_recommended"] is True
