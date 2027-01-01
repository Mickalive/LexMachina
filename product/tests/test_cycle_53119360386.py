"""Operational resume cycle 53119360386 of persisted snapshot 53114522577."""
from __future__ import annotations

import json
from pathlib import Path

from product import audit_readiness as ar

ROOT = Path(__file__).resolve().parents[2]
RUN = "53119360386"
SNAPSHOT = "53114522577"
DOSSIERS = ROOT / "results" / "product" / "audit_readiness"


def _load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_resume_profile_resolves_for_both_run_ids():
    for key in (RUN, SNAPSHOT):
        prof = ar.select_profile(key)
        assert prof["resumed_run_id"] == SNAPSHOT
        assert prof["predecessor_run_id"] == "53113911531"
        assert prof["classification"] == (
            "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
        assert prof["mechanism_kind"] == "observed"
        assert prof["quantum_seconds"] == 2700
        assert prof["exit_code"] == 78
        assert prof["changed_files"] == 11
    assert ar.select_profile(RUN)["state_block"] == (
        "cycle_53119360386_operational_resume")
    assert ar.select_profile(SNAPSHOT)["state_block"] == (
        "cycle_53114522577_operational_resume")


def test_state_pointer_and_posture_fail_closed():
    st = _load(ROOT / "state/product.json")
    assert st["current_cycle_run_id"] == int(RUN)
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert st["continue_recommended"] is True
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert st[key] is False, key
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")
    hist = {str(row["run_id"]): row for row in st["run_history"]}
    assert SNAPSHOT in hist and RUN in hist
    assert hist[RUN]["status"] == "OPERATIONAL_RESUME_AUDIT_READY"
    assert st["cycle_53119360386_operational_resume"]["run_id"] == int(RUN)
    assert st["cycle_53114522577_operational_resume"]["run_id"] == int(
        SNAPSHOT)


def test_state_claimed_artifacts_check_passes_for_current_profile():
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RUN))
    try:
        rec = ar.check_state_claimed_artifacts()
    finally:
        ar.PROFILE.clear()
    assert rec["status"] == "PASS", rec
    assert rec["detail"]["missing"] == []
    claimed = {row["path"]: row["present"]
               for row in rec["detail"]["claimed"]}
    assert claimed
    assert all(claimed.values())


def test_state_claimed_artifacts_check_flags_missing_file(
        tmp_path, monkeypatch):
    monkeypatch.setattr(ar, "ROOT", tmp_path)
    state_file = tmp_path / "state" / "product.json"
    state_file.parent.mkdir(parents=True)
    state_file.write_text(json.dumps({
        "cycle_x": {"artifacts": ["results/product/nope.json"]}
    }), encoding="utf-8")
    monkeypatch.setattr(ar, "STATE", state_file)
    monkeypatch.setattr(ar, "PROFILE", {"state_block": "cycle_x"})
    rec = ar.check_state_claimed_artifacts()
    assert rec["status"] == "FAIL"
    assert rec["detail"]["missing"] == ["results/product/nope.json"]


def test_dossiers_exist_and_pass():
    # The snapshot dossiers are stable inputs for this cycle's test; the
    # current run's own dossier is produced by the same audit_readiness run
    # that invokes this test, so asserting its own PASS here would be
    # circular. Its self-existence is checked by state_claimed_artifacts.
    for rid in ("53113911531", SNAPSHOT):
        d = _load(DOSSIERS / f"CYCLE_{rid}_audit_readiness.json")
        assert d["overall_status"] == "PASS", rid
        assert d["failed_checks"] == [], rid
        assert d["skipped_checks"] == [], rid
        by_id = {c["id"]: c["status"] for c in d["checks"]}
        assert by_id["state_claimed_artifacts"] == "PASS", rid
    assert (DOSSIERS / f"CYCLE_{RUN}_audit_readiness.json").is_file()


def test_reports_exist():
    for name in ("CYCLE_53114522577.md", "CYCLE_53119360386.md"):
        assert (ROOT / "reports/product" / name).is_file()
