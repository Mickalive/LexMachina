#!/usr/bin/env python3
"""Regression tests for the run-51891621989 operational resume artifacts.

Run 51889945393 committed the completed operational-resume deliverable as
edbb32b2 (team snapshot ref exists) but no audit gate/ref/promotion is
observable for it, and this run (51891621989) was dispatched as an operational
resume from that snapshot. Platform job logs could not be fetched in this
execution environment (GitHub API 403 rate limit, no token), so the failure
class is bounded to observable evidence only. The prior 51889945393 resume
record (30/30, AUDIT_READY) remains intact.

These tests pin the committed machine artifacts, append-only state bookkeeping
and fail-closed posture. No network, no measurement rerun.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51891621989
RESUMED = 51889945393
PRIOR_RESUME = 51886336530
PRIOR_AUDIT_LEG = 51879788899
ORCH = REPO / "results" / "evaluation" / "orchestration"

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


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 30
    assert rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == (
        "AUDIT_LEG_NON_PROMOTING_TERMINAL_STATE_UNCONFIRMED_CAUSE_OBSERVABLES_ONLY")
    assert rec["resumed_run_id"] == RESUMED
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True


def test_observable_evidence_checks_hold() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    for cid in (
        "D1_team_snapshot_ref_exists_for_resumed_run",
        "D2_no_audit_gate_file_or_audit_ref_for_resumed_run",
        "D3_platform_job_logs_unavailable_due_to_api_rate_limit_and_no_token",
        "D5_failure_class_bounded_to_observable_evidence",
        "D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
        "D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
        "C1_resumed_deliverable_resume_record_complete",
        "C2_resumed_report_of_record_complete_with_claim_ceiling",
        "C3_resumed_state_integrity_gate_passed",
        "C4_resumed_lane_suite_passed",
        "C5_resumed_nested_refs_guard_resolved",
        "C6_resumed_write_scope_preflight_clean",
        "A2_no_gate_file_and_no_audit_ref_for_the_unpromoted_runs",
        "A3_accepted_branch_unmoved_no_promotion_happened",
        "Q1_state_does_not_cite_minted_gate_as_audit",
        "P1_live_write_scope_preflight_clean",
        "P2_state_satisfies_the_workflow_validate_predicate",
        "V1_pinned_deliverable_artifacts_unchanged",
        "V4_no_falsifier_probe_or_benchmark_rerun_by_these_cycles",
    ):
        assert by_id[cid]["pass"] is True, cid


def test_resumed_51889945393_record_and_artifacts_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RESUMED}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 30 and prior["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51886336530_AUDIT_READY.md"
    assert report.is_file() and "PENDING_INDEPENDENT_AUDIT" in report.read_text()
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{RESUMED}.json")
    assert gate["verdict"] == "ALL_CHECKS_PASS" and gate["n_failed"] == 0
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RESUMED}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0


def test_state_append_only_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    assert state["continue_recommended"] is False
    for prior_run in (51874691823, PRIOR_AUDIT_LEG, 51881282084, 51886336530, RESUMED):
        block = state.get(f"operational_resume_{prior_run}")
        assert block and block.get("run_id") == prior_run, prior_run
        assert block.get("accepted_as_evidence") is False, prior_run
    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["diagnosis"]["failure_class"] == (
        "AUDIT_LEG_NON_PROMOTING_TERMINAL_STATE_UNCONFIRMED_CAUSE_OBSERVABLES_ONLY")
    assert cur["diagnosis"]["platform_logs_available"] is False
    assert f"prior_next_recommendation_before_{RUN}" in state
    assert str(RUN) in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane[f"operational_resume_{RUN}"]["run_id"] == RUN


def test_deliverable_pins_unchanged() -> None:
    for rel, want in PINS.items():
        got = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        assert got == want, rel


def test_no_measurement_rerun_for_these_runs() -> None:
    for run in (RESUMED, RUN):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)


def test_no_audit_artifacts_for_resumed_run() -> None:
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md").exists()


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51889945393_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert "AUDIT_LEG_NON_PROMOTING_TERMINAL_STATE_UNCONFIRMED_CAUSE_OBSERVABLES_ONLY" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "Claim ceiling" in text
