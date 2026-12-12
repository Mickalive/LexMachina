"""Operational resume of run 48957622780 (executing run 48963524682) — pins.

Run 48957622780 was itself a resume of 48951438676.  Its TEAM lane-cycle step
consumed the workflow's 2700 s work quantum (exit 78) after a model auth
failure, a rotation and a network stall; the state-validation and write-scope
steps were skipped, and the always-run persist step published the 7-file
audit-readiness delta ``f0af9551``.  This cycle (48963524682) resumes that
snapshot, verifies the v68 P0 rejection/incumbent deliverable on its own
committed bytes, and makes the snapshot audit-ready.

These tests pin the facts a future auditor would otherwise have to rediscover.
They read committed artifacts only and never touch the network.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN = "48963524682"
RESUMED_RUN = "48957622780"
PREDECESSOR_RUN = "48951438676"
SNAPSHOT_HEAD = "f0af9551d78b6600ca450e577e9aa1a95e42ff5d"
ACCEPTED_RUN = "CYCLE_40284658455"
ACCEPTED_COMMIT = "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN}_run_jobs_raw.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED_RUN}_resume_diagnosis.json"
AUDIT_STEP_DIAG = ORCH / f"CYCLE_{RESUMED_RUN}_audit_step_diagnosis.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
STATE = ROOT / "state" / "product.json"
FAMILY = (ROOT / "results" / "product" / "counter_content_family"
          / "CYCLE_48947297884.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice"
          / "20261024T142517Z" / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice"
         / "20261025T070356Z" / "rent-default.bundle.json")
D2_DECISION = "gr_gerichte_ERZ 2010 25"
SOUND_ROW = "bstger_SK.2023.49"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _row(bundle: dict, decision_id: str) -> dict | None:
    return next((r for r in bundle.get("decisions") or []
                 if r.get("decision_id") == decision_id), None)


def test_resume_diagnosis_classifies_the_team_quantum_stop() -> None:
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"


def test_resume_diagnosis_proves_a_committed_delta_over_its_own_base() -> None:
    delta = _load(RESUME_DIAG)["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == "7f8dada4ee91a938b637acbaec424a00f4668ddf"
    assert delta["changed_files"] == 7
    assert "product/audit_readiness.py" in delta["changed_paths_sample"]


def test_adjudication_is_unadjudicated_both_halves_absent() -> None:
    adj = _load(RESUME_DIAG)["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


def test_audit_step_diagnosis_observed_from_public_annotations() -> None:
    diag = _load(AUDIT_STEP_DIAG)
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    obs = diag["observed_failure"]
    assert obs["annotations_available"] is True
    assert obs["exit_code"] == 78
    assert obs["quantum_expired"] is True
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m
               for m in obs["messages"])


def test_p0_rejection_incumbent_leg_on_committed_bundles() -> None:
    before = _row(_load(BEFORE), D2_DECISION)
    after = _row(_load(AFTER), D2_DECISION)
    assert before is not None and after is not None
    assert before["counter_evidence_verified"] is True
    assert after["counter_evidence_verified"] is False
    assert after["counter_evidence_unevidenced_reason"] == "pivot_absent"
    # The seam applied on both and selected no candidate on the defective row.
    for bundle in (BEFORE, AFTER):
        prov = _load(bundle)["provenance"]["counter_evidence_span"]
        assert prov["applied"] is True
        assert prov["n_selected"] == 0


def test_family_deliverable_is_defect_free_and_keeps_the_sound_row() -> None:
    fam = _load(FAMILY)
    totals = fam["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 53
    assert totals["n_decisions"] == 5300
    assert totals["n_verified"] == 64
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert fam["false_reject_count"] == 0
    assert fam["before_after"]["per_row"]["defect_free_downgrades"] == []
    assert fam["before_after"]["per_row"]["all_four_after_unevidenced"] is True
    sound = fam["confirmed_set"]
    assert sound["decision_id"] == SOUND_ROW
    assert sound["still_verified"] is True
    assert sound["defects"] == []


def test_citation_only_diagnosis_matches_committed_bytes() -> None:
    diag_p = (ROOT / "results" / "product" / "content_rejection_diagnosis"
              / f"CYCLE_{RUN}.json")
    assert diag_p.is_file()
    diag = _load(diag_p)
    assert diag["run_id"] == RUN
    assert diag["routing_leg"]["status"] == "LANDED"
    span = diag["routing_leg"]["evidence"]["counter_evidence_span"]
    assert span["applied"] is True and span["n_selected"] == 0
    rej = diag["rejection_incumbent_leg"]
    assert rej["status"] == "LANDED_IN_THIS_SNAPSHOT_LINEAGE"
    assert rej["evidence"]["before"]["counter_evidence_verified"] is True
    assert rej["evidence"]["after"]["counter_evidence_verified"] is False
    assert rej["evidence"]["after"]["counter_evidence_unevidenced_reason"] == "pivot_absent"
    assert rej["evidence"]["false_reject_count"] == 0
    # The cited evaluation runs are explicitly not re-derived here.
    assert all(c["independently_reread_in_this_product_checkout"] is False
               for c in diag["accepted_findings_cited"])


def test_state_pointer_hygiene_and_fail_closed_posture() -> None:
    state = _load(STATE)
    assert state["current_cycle_run_id"] == RUN
    assert state["direction_version"] == 68
    assert state["accepted_run_id"] == ACCEPTED_RUN
    assert state["accepted_commit"] == ACCEPTED_COMMIT
    block = state["cycle_48963524682_operational_resume"]
    assert block["resumed_run_id"] == RESUMED_RUN
    posture = block["posture"]
    assert posture["continue_recommended"] is True
    assert posture["human_gate_ready"] is False
    assert posture["machine_gate_ready"] is False
    assert posture["packet_admitted"] is False
    assert posture["ready_for_owner_session"] is False
    assert block["bundle_bytes_written"] is False
    assert block["frozen_bar_scored"] is False


def test_audit_readiness_profile_targets_this_resume() -> None:
    from product import audit_readiness as ar

    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == RESUMED_RUN
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "team"
    assert prof["changed_files"] == 7
    assert Path(prof["raw"]).name == RAW.name
    assert Path(prof["resume_diag"]).name == RESUME_DIAG.name
    # The prior run's alias must remain intact (valid completed work).
    assert ar.select_profile(RESUMED_RUN) == ar.select_profile(PREDECESSOR_RUN)


def test_report_of_record_exists_and_names_the_run() -> None:
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert f"Run:** {RUN}" in text
    assert RESUMED_RUN in text
    assert "UNADJUDICATED" in text


def test_producer_minted_no_gate_for_this_run() -> None:
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN}_GATE.json"
    report = ROOT / "reports" / "audit" / "product" / f"CYCLE_{RUN}.md"
    assert not gate.exists()
    assert not report.exists()
