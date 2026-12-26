#!/usr/bin/env python3
"""Regression tests for the run-51894140315 operational resume artifacts.

Run 51893327853 resumed the prior audit-ready snapshot c1c3cce2 and committed
9fcd18b6 (team snapshot ref exists) with exactly one new in-scope file,
results/evaluation/bypass_clause_correction/test_verify_bypass/test_verify_bypass.json.
Its team job succeeded and its audit job failed only at Independent audit with
the provider's "Free usage limit reached." message followed by unclassified rc=1;
no audit gate/ref/promotion is observable for it. Run 51894140315 was dispatched
as the operational resume from that snapshot and confirms the diagnosis from
committed platform log bytes while disclosing test_verify_bypass as a
non-canonical mount-pinned exploratory artifact and preserving all prior work.

These tests pin the committed machine artifacts, append-only state bookkeeping
and fail-closed posture. No network, no measurement rerun.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51894140315
RESUMED = 51893327853
PRIOR_RESUME = 51891621989
PRIOR_AUDIT_LEG = 51889945393
ORCH = REPO / "results" / "evaluation" / "orchestration"
BYPASS = "results/evaluation/bypass_clause_correction/test_verify_bypass/test_verify_bypass.json"
BYPASS_SHA = "f120cc13b344ecfe9478a5bf86861c8618d64c611d4345f8d8d3712d895f2671"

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
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert rec["failure_class"]["platform_logs_available"] is True
    assert rec["resumed_run_id"] == RESUMED
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    assert rec["direction_version"] == 68
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True
    assert rec["resumed_snapshot"]["commit"] == (
        "9fcd18b603eb21e25b736901a7b5b0e450006abe")
    assert rec["resumed_snapshot"]["delta_paths"] == [BYPASS]


def test_platform_evidence_checks_hold() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    assert len(by_id) == 30
    for cid in (
        "D1_team_job_succeeded_all_steps_including_validation_and_scope",
        "D2_audit_job_failed_at_independent_audit_only",
        "D3_audit_scope_and_persist_steps_skipped_and_integrate_skipped",
        "D4_audit_log_shows_free_usage_limit_and_unclassified_rc1",
        "D5_no_audit_gate_file_or_audit_ref_for_failed_run",
        "D6_persist_step_committed_snapshot_head_of_this_worktree",
        "D7_resilience_dispatched_this_resume_from_the_snapshot",
        "D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
        "D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
        "C1_prior_audit_ready_resume_record_complete",
        "C2_prior_report_of_record_complete_with_claim_ceiling",
        "C3_resumed_snapshot_new_artifact_is_disclosed_exploratory_mount_pinned",
        "C4_canonical_correction_of_record_remains_51871290330_not_superseded",
        "C5_prior_resume_snapshot_validation_artifacts_intact",
        "A1_prior_audit_leg_failure_still_evidenced_from_committed_bytes",
        "A2_no_gate_file_and_no_audit_ref_for_the_unpromoted_runs",
        "A3_accepted_branch_unmoved_no_promotion_happened",
        "Q1_state_does_not_cite_minted_gate_as_audit",
        "Q2_state_is_fail_closed_and_prior_resume_block_present",
        "V1_pinned_deliverable_artifacts_unchanged",
        "V2_item1_correction_verdict_still_confirmed",
        "V3_item2_gate_carried_forward_on_unchanged_mount",
        "V4_no_falsifier_probe_or_benchmark_rerun_by_these_cycles",
        "V5_item4_three_non_blocking_fixes_recoverable",
        "V6_state_does_not_cite_bypass_artifact_as_correction_or_gate",
        "P1_live_write_scope_preflight_clean",
        "P2_state_satisfies_the_workflow_validate_predicate",
        "N1_this_resume_produced_a_durable_in_scope_delta",
        "N2_prior_ci_pytest_list_disclosure_reused_and_environment_restored",
        "N3_failure_class_recorded_and_scoped_to_control_plane",
    ):
        assert by_id[cid]["pass"] is True, cid


def test_platform_log_evidence_committed_with_expected_signals() -> None:
    raw = _load(ORCH / f"{RUN}_audit_step_raw_{RESUMED}.json")
    joined = "\n".join(raw.get("matching_lines", []))
    assert "Free usage limit reached" in joined
    assert "OpenCode failed without transient/auth signature (rc=1)" in joined
    assert "Process completed with exit code 1" in joined
    assert "selected=opencode/deepseek-v4.1-flash-free" in joined
    assert "requested=opencode/x-preview-f-free" in joined
    assert raw["needle_offset"] >= 0 and raw["log_bytes"] > 0
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    rjoined = "\n".join(resil.get("matching_lines", []))
    assert "Operational recovery dispatched from snapshot cycle/core/evaluation/" \
           f"{RESUMED}/team" in rjoined
    assert "Core finalizer: team=success audit=failure integrate=skipped" in rjoined
    jobs = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["conclusion"] == "skipped"


def test_bypass_artifact_preserved_verbatim_and_disclosed() -> None:
    p = REPO / BYPASS
    assert p.is_file()
    assert hashlib.sha256(p.read_bytes()).hexdigest() == BYPASS_SHA
    d = _load(p)
    assert d["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert d["exit_code"] == 1
    assert d["n_claims"] == 11 and d["n_claims_ok"] == 8
    assert d["n_controls"] == 5 and d["n_controls_holding"] == 5
    assert sorted(d["failed_claims"]) == [
        "CC11_item2_gate_status",
        "CC6_accepted_code_path_file_line",
        "CC7_51d306c_diff_provenance",
    ]
    assert d["failed_controls"] == []
    assert d["product_mount_head"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
    assert d["measurement_unchanged"] is True
    assert d["falsifier_reexecuted"] is False
    assert d["no_174k_benchmark_rerun"] is True
    assert d["no_bar_movement"] is True
    assert d["no_frozen_edit"] is True
    assert d["serve_verdict_issued"] is False
    assert all(v is False for v in d["posture"].values())
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["resumed_snapshot"]["only_new_artifact"] == BYPASS
    assert "non-canonical" in rec["resumed_snapshot"]["disclosure"]


def test_prior_deliverable_and_prior_snapshot_validation_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{PRIOR_RESUME}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 30 and prior["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51889945393_AUDIT_READY.md"
    assert report.is_file() and "PENDING_INDEPENDENT_AUDIT" in report.read_text()
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{PRIOR_RESUME}.json")
    assert gate["verdict"] == "ALL_CHECKS_PASS" and gate["n_failed"] == 0
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{PRIOR_AUDIT_LEG}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    nested = _load(ORCH / f"{PRIOR_AUDIT_LEG}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"


def test_state_append_only_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    assert state["continue_recommended"] is False
    for prior_run in (51874691823, 51879788899, 51881282084, 51886336530,
                      PRIOR_AUDIT_LEG, PRIOR_RESUME):
        block = state.get(f"operational_resume_{prior_run}")
        assert block and block.get("run_id") == prior_run, prior_run
        assert block.get("accepted_as_evidence") is False, prior_run
    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert cur["diagnosis"]["failure_class"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert cur["diagnosis"]["platform_logs_available"] is True
    assert f"prior_next_recommendation_before_{RUN}" in state
    assert "test_verify_bypass" in json.dumps(cur)
    assert str(RUN) in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    upd = state.get(f"state_update_{RUN}")
    assert upd and upd["operational_only"] is True
    assert upd["accepted_as_evidence"] is False
    assert upd["audit_status"] == "PENDING_INDEPENDENT_AUDIT"


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane[f"operational_resume_{RUN}"]["run_id"] == RUN
    assert root[f"operational_resume_{RUN}"] == lane[f"operational_resume_{RUN}"]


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
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51893327853_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "Claim ceiling" in text
    assert BYPASS in text
    assert "non-canonical" in text.lower()
    assert "51871290330" in text
