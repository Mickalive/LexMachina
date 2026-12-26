#!/usr/bin/env python3
"""Regression tests for the run-51895751749 operational resume.

Run 51894140315 (team success, audit failed at Independent audit, no audit
gate/ref, integrate skipped) produced a complete audit-ready producer snapshot
(2b67bd31, cycle/core/evaluation/51894140315/team). Platform logs were not
available from this checkout (HTTP 403 unauthenticated), so the diagnosis is
bounded to observable job/step/ref/state facts; the provider-quota cause is a
non-confirming pattern match to confirmed earlier runs. This resume verifies
snapshot completeness and fail-closed posture without re-deriving any
measurement. No network, no measurement rerun.
"""
from __future__ import annotations
import json, hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51895751749
FAILED = 51894140315

PINS = {
    "results/evaluation/v68_correction_of_record/51871290330.json":
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
    "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md":
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
    "results/evaluation/v68_item2_precondition_gate/50370939399.json":
        "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json":
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
}


def _load(path: Path):
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results/evaluation/operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_failed"] == 0
    assert rec["n_passed"] == rec["n_checks"] == 29
    assert rec["resumed_run_id"] == FAILED
    assert rec["direction_version"] == 68
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    fc = rec["failure_class"]
    assert fc["platform_logs_available"] is False
    assert fc["bounded"] is True
    assert fc["producer_work_discarded"] is False
    assert fc["not_validation_or_write_scope_failure"] is True
    posture = rec["posture"]
    for k in ("packet_admitted","machine_gate_ready","human_gate_ready","ready_for_owner_session","owner_decision_required"):
        assert posture[k] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True
    assert rec["falsifier_reexecuted"] is False


def test_observable_evidence_and_refs() -> None:
    rec = _load(REPO / "results/evaluation/operational_resume" / f"{RUN}.json")
    obs = rec["observable_evidence"]
    assert obs["run"]["id"] == FAILED
    assert obs["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in obs["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    failed_steps = [s["name"] for s in jobs["audit"]["steps"] if s["conclusion"] == "failure"]
    assert failed_steps == ["Independent audit"]
    # refs show team snapshot, no audit ref
    refs = obs["refs"]
    assert any("/team" in r for r in refs)
    assert not any("/audit" in r for r in refs)
    assert obs["lab_evaluation_head"] == "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
    # no gate files
    assert not (REPO / f"results/audit/evaluation/CYCLE_{FAILED}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{FAILED}.md").exists()


def test_pinned_artifacts_unchanged() -> None:
    for rel, expected in PINS.items():
        b = (REPO / rel).read_bytes()
        assert hashlib.sha256(b).hexdigest() == expected, rel
    rec = _load(REPO / "results/evaluation/operational_resume" / f"{RUN}.json")
    assert rec["deliverable_verification"]["item1_correction_of_record"] == "CONFIRMED_UNCHANGED_BY_SHA256"
    assert rec["deliverable_verification"]["item2_gate"] == "NOT_YET_DISCRIMINATING_UNCHANGED"
    assert rec["deliverable_verification"]["item3_standing_falsifier"] == "UNCHANGED_NOT_RERUN"
    assert rec["deliverable_verification"]["item5_no_rerun_no_frozen_edit"] == "CONFIRMED"


def test_non_canonical_and_quarantine_disclosed() -> None:
    rec = _load(REPO / "results/evaluation/operational_resume" / f"{RUN}.json")
    bypass = rec["non_canonical_artifacts_preserved"][0]
    assert bypass["canonical"] is False
    assert bypass["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert bypass["sha256"] == "f120cc13b344ecfe9478a5bf86861c8618d64c611d4345f8d8d3712d895f2671"
    q = rec["resumed_snapshot"]["out_of_scope_vs_base"]
    assert "results/audit/evaluation/CYCLE_51873947997_GATE.json" in q
    assert "reports/audit/evaluation/CYCLE_51873947997.md" in q
    # claim ceiling mentions non-canonical and quarantine
    ceiling = rec["claim_ceiling"].lower()
    assert "non-canonical" in ceiling
    assert "confers nothing" in ceiling
    assert "no acceptance" in ceiling


def test_state_fail_closed_unchanged() -> None:
    state = _load(REPO / "state/evaluation.json")
    assert state["direction_version"] == 68
    assert state["cycle_status"] != "INITIALIZED"
    assert state["accepted_run_id"] == 40258497460
    # fail-closed flags (ready_for_owner_session may be absent in historical state shape; our resume record asserts it False)
    for k in ("packet_admitted","machine_gate_ready","human_gate_ready"):
        assert state.get(k) is False
    assert state.get("ready_for_owner_session") in (False, None)
    # does not cite bypass as correction/gate
    dumped = json.dumps(state)
    assert "test_verify_bypass.json" not in dumped or "non-canonical" in dumped.lower()
