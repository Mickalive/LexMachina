"""Operational resume 53119360386 of persisted producer snapshot 53114522577.

Snapshot run 53114522577 committed an 11-file delta (52f2d07c over 2049a79b)
for the 53113911531 operational resume, then hit the workflow work quantum
(LEX_WORK_QUANTUM_EXPIRED seconds=2700, exit 78) at its ``Run lane cycle``
step before writing the audit-readiness dossier its own state block claimed.
This test locks the diagnosis, the completed dossier and the preserved work.
"""
from __future__ import annotations

import json
from pathlib import Path

from product import audit_readiness as ar
from product import audit_step_diagnosis as asd
from product import resume_snapshot_diagnosis as rsd

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
DOSSIERS = ROOT / "results" / "product" / "audit_readiness"
RUN = "53114522577"
PREDECESSOR = "53113911531"


def _load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_raw_snapshot_observes_the_quantum_expiry_and_delta():
    raw = _load(ORCH / f"CYCLE_{RUN}_run_jobs_raw.json")
    assert raw["run"]["id"] == int(RUN)
    assert raw["logs_endpoint_status"] == 403
    out = asd.classify(raw)
    assert out["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = out["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["quantum_expired"] is True
    assert out["team"]["failed_step"] == "Run lane cycle"
    assert out["team"]["failed_step_seconds"] == 2705.0
    assert out["team"]["producer_state_validation_ran"] is False
    assert out["team"]["write_scope_step_ran"] is False
    assert out["audit"]["conclusion"] == "skipped"
    assert out["audit"]["gate_file_written"] is False
    assert out["adjudication"]["product_defect"] is False


def test_resume_diagnosis_proves_11_file_delta_and_no_audit_half():
    diag = _load(ORCH / f"CYCLE_{RUN}_resume_diagnosis.json")
    assert diag["run_id"] == RUN
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 11
    assert delta["snapshot_head"].startswith("52f2d07c")
    assert delta["predecessor_head"].startswith("2049a79b")
    assert "product/audit_startup_probe.py" in delta["changed_paths_sample"]
    assert "state/product.json" in delta["changed_paths_sample"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["product_defect"] is False


def test_validation_findings_show_no_dangling_claims_after_dossier():
    diag = _load(ORCH / f"CYCLE_{RUN}_resume_diagnosis.json")
    vf = diag["validation_findings"]
    assert vf["missing_claimed_cycle_tests"] == []
    assert vf["missing_claimed_state_artifacts"] == []
    assert vf["dossiers_with_skipped_mandatory_reruns"] == []
    paths = {row["path"]: row["present"]
             for row in vf["claimed_state_artifacts"]}
    assert paths.get(
        "results/product/audit_readiness/CYCLE_53113911531_"
        "audit_readiness.json") is True


def test_the_previously_dangling_dossier_now_exists_and_passes():
    dossier = _load(
        DOSSIERS / "CYCLE_53113911531_audit_readiness.json")
    assert dossier["run_id"] == PREDECESSOR
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    by_id = {c["id"]: c["status"] for c in dossier["checks"]}
    assert by_id["state_claimed_artifacts"] == "PASS"


def test_snapshot_profile_resolves_and_preserved_cycle_work_is_green():
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == RUN
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 11
    for key in ("raw", "resume_diag", "cycle_test", "current_report"):
        assert (ROOT / prof[key]).is_file(), key
    # The 53113911531 resume artifacts committed by this snapshot are intact.
    assert (ROOT / "reports/product/CYCLE_53113911531.md").is_file()
    assert (ROOT / "product/tests/test_cycle_53113911531.py").is_file()
    assert (ROOT / "results/product/audit_startup/"
            "CYCLE_53113911531_audit_startup.json").is_file()
    state = _load(ROOT / "state/product.json")
    assert state["cycle_53113911531_operational_resume"]["run_id"] == int(
        PREDECESSOR)
    assert state["cycle_53114522577_operational_resume"]["run_id"] == int(RUN)


def test_producer_wrote_no_audit_namespace_path_for_these_runs():
    for rid in (RUN, PREDECESSOR, "53119360386"):
        assert not (
            ROOT / "results/audit/product" / f"CYCLE_{rid}_GATE.json").exists()
        assert not (
            ROOT / "reports/audit/product" / f"CYCLE_{rid}.md").exists()


def test_claimed_artifact_validator_flags_a_dangling_path(tmp_path, monkeypatch):
    """Discrimination control: an absent artifact claimed by the state block
    must be reported, so the new check is not vacuous."""
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    state_file = state_dir / "product.json"
    state_file.write_text(json.dumps({
        "cycle_99_operational_resume": {
            "artifacts": [
                "results/product/present.json",
                "results/product/absent.json (missing on purpose)",
            ]
        }
    }), encoding="utf-8")
    (tmp_path / "results" / "product").mkdir(parents=True)
    (tmp_path / "results" / "product" / "present.json").write_text("{}",
                                                                   encoding="utf-8")
    monkeypatch.setattr(rsd, "REPO_ROOT", tmp_path)
    out = rsd._claimed_state_artifacts("99", "")
    assert [row["path"] for row in out["claimed_state_artifacts"]] == [
        "results/product/present.json", "results/product/absent.json"]
    assert out["missing_claimed_state_artifacts"] == [
        "results/product/absent.json"]
