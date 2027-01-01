"""Operational resume 53112548707 of persisted producer snapshot 53107716711.

Snapshot 53107716711's team job was stopped by the workflow work quantum
(LEX_WORK_QUANTUM_EXPIRED seconds=2700, exit 78) after committing a 7-file
audit-readiness delta over run 53106669795.  This test locks the resume's
diagnosis, completed snapshot deliverables, profile registration and unchanged
fail-closed posture.
"""
from __future__ import annotations

import json
from pathlib import Path

from product import audit_readiness as ar
from product import audit_step_diagnosis as asd

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
RUN = "53112548707"
SNAPSHOT = "53107716711"
PREDECESSOR = "53106669795"


def _load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_raw_snapshot_records_quantum_expiry():
    raw = _load(ORCH / f"CYCLE_{SNAPSHOT}_run_jobs_raw.json")
    assert raw["run"]["id"] == int(SNAPSHOT)
    assert raw["logs_endpoint_status"] == 403
    out = asd.classify(raw)
    assert out["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert out["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert out["mechanism"]["quantum_expired"] is True
    assert out["mechanism"]["quantum_seconds"] == 2700
    assert out["mechanism"]["exit_code"] == 78
    assert out["team"]["failed_step"] == "Run lane cycle"
    assert out["audit"]["conclusion"] == "skipped"
    assert out["audit"]["gate_file_written"] is False
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in (
        " ".join(out["observed_failure"]["messages"]))


def test_team_quantum_diagnosis_proves_committed_delta_unadjudicated():
    diag = _load(ORCH / f"CYCLE_{SNAPSHOT}_team_quantum_diagnosis.json")
    assert diag["run_id"] == SNAPSHOT
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["mechanism"]["quantum_seconds"] == 2700
    assert orch["mechanism"]["exit_code"] == 78
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 7
    assert any("accepted_branch_drift.py" in p
               for p in delta["changed_paths_sample"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_resume_profile_and_snapshot_profile_resolve():
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == SNAPSHOT
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 7
    assert (ROOT / prof["raw"]).is_file()
    assert (ROOT / prof["resume_diag"]).is_file()
    assert (ROOT / prof["cycle_test"]).is_file()
    assert (ROOT / prof["current_report"]).is_file()
    # The snapshot's own profile must still resolve for an auditor auditing it.
    snap = ar.select_profile(SNAPSHOT)
    assert snap["resumed_run_id"] == PREDECESSOR
    assert snap["mechanism_kind"] == "observed_exit"


def test_state_attribution_and_posture_fail_closed():
    state = _load(ROOT / "state" / "product.json")
    # current_cycle_run_id names the *executing* cycle and advances on every
    # later run (established by the cycle-47617844948/40284658455 tests), so
    # this historical cycle pins it monotonically instead of by equality.
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["current_cycle_run_id"] >= int(RUN), (
        "current_cycle_run_id regressed below this cycle's executing run",
        state["current_cycle_run_id"], RUN)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    for key in ("human_gate_ready", "machine_gate_ready",
                "packet_admitted", "ready_for_owner_session"):
        assert state[key] is False, key
    # The accepted pointer is not advanced by an unadjudicated resume.
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    for block_name in ("cycle_53107716711_operational_resume",
                       "cycle_53112548707_operational_resume"):
        assert block_name in state, block_name
    block = state["cycle_53112548707_operational_resume"]
    assert block["run_id"] == 53112548707
    assert block["report"] == "reports/product/CYCLE_53112548707.md"
    assert (ROOT / block["report"]).is_file()
    assert (ROOT / block["cycle_test"]).is_file()


def test_resume_profiles_carry_no_skipped_reruns_and_honest_ceiling():
    for rid in (SNAPSHOT, RUN):
        prof = ar.select_profile(rid)
        assert prof["mechanism_kind"] in ("observed", "observed_exit")
        assert prof["cycle_test"].startswith("product/tests/test_cycle_")
        assert prof["state_block"] in _load(ROOT / "state" / "product.json")


def test_resume_producer_wrote_no_audit_namespace_path():
    for rid in (SNAPSHOT, RUN):
        assert not (
            ROOT / "results" / "audit" / "product"
            / f"CYCLE_{rid}_GATE.json").exists()
        assert not (
            ROOT / "reports" / "audit" / "product"
            / f"CYCLE_{rid}.md").exists()


def test_resume_drift_artifact_discloses_unadjudicated_tail():
    art = _load(ORCH / f"CYCLE_{RUN}_accepted_branch_drift.json")
    assert art["verdict"] == "ACCEPTED_BRANCH_CARRIES_UNADJUDICATED_COMMITS"
    assert art["head_is_accept_commit"] is False
    assert art["post_accept_unadjudicated_count"] >= 10
    assert art["state_pointer_names_last_accept"] is True
    assert art["state_pointer_names_head"] is False
