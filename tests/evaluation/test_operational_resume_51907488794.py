#!/usr/bin/env python3
"""Regression tests for the run-51907488794 operational resume artifacts.

Run 51903568090 resumed snapshot de1e11ed and committed 7f1298dd (19 in-scope
files, all operational resume + validation bookkeeping: append-only state, the
resume record and report for 51901941982, six platform-evidence fetches, its
lane-suite / state-integrity / nested-refs / preflight artifacts -- no
measurement, no frozen edit).  Its team job succeeded (validation, cleanup,
write-scope and persist all passed) and its audit job failed only at
Independent audit with the provider's "Free usage limit reached." message
followed by unclassified rc=1 (pool slot opencode/big-pickle this round, a
different slot than the 51901941982 round, so the class is slot-independent);
no audit gate/ref/promotion is observable for it.  Run 51907488794 was
dispatched as the operational resume from snapshot
cycle/core/evaluation/51903568090/team and confirms the diagnosis from
committed platform bytes (14/14 checks).

These tests pin the committed machine artifacts, append-only state bookkeeping
and fail-closed posture.  No network, no measurement rerun.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51907488794
RESUMED = 51903568090
PRIOR_RESUME = 51901941982
ORCH = REPO / "results" / "evaluation" / "orchestration"
SNAPSHOT = "7f1298ddf3f898c5e38623fc3a77dbdf022861ad"
PARENT_SNAPSHOT = "de1e11ed96636480280a7555b9f1502a7e5ca4a7"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
PRIOR_RECORD_SHA = "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"
PRIOR_PRIOR_RECORD_SHA = "f102f5352eafe55241016f838ecfaa531c631dcb72d3f74a9d8cbbd72576bb11"
ITEM4_GATE = Path("/tmp/lex_accepted/product/results/audit/product/"
                  "CYCLE_39965089504_GATE.json")
ITEM4_GATE_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]

PINS = {
    "results/evaluation/v68_correction_of_record/51871290330.json":
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
    "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md":
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
    "results/evaluation/v68_item2_precondition_gate/50370939399.json":
        "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json":
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
    "results/evaluation/minimal_rc_benchmark/3950000001.json":
        "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7",
    "results/audit/evaluation/CYCLE_40104007478_GATE.json":
        "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f",
}

EXPECTED_CHECK_IDS = [
    "D1_resumed_run_team_succeeded_all_required_steps",
    "D2_resumed_run_audit_failed_only_at_independent_audit",
    "D3_audit_log_shows_free_usage_limit_and_unclassified_rc1",
    "D4_no_audit_gate_or_report_for_resumed_run",
    "D5_current_head_is_resumed_snapshot_commit",
    "D6_delta_vs_accepted_base_only_quarantined_oos",
    "D7_pinned_v68_deliverables_unchanged",
    "D8_state_fail_closed_and_points_to_resumed_snapshot",
    "D9_prior_resume_block_and_record_present_and_complete",
    "D10_resilience_dispatched_this_resume_from_snapshot",
    "D11_latest_committed_validation_artifacts_pass",
    "D12_this_resume_produced_a_durable_in_scope_delta",
    "D13_item2_conditional_remeasure_still_not_discriminating",
    "D14_item4_three_non_blocking_fixes_recoverable_reported_only",
]


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 14
    assert rec["n_failed"] == 0 and rec["failed_checks"] == []
    assert rec["failure_class"]["name"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert rec["failure_class"]["platform_logs_available"] is True
    assert rec["resumed_run_id"] == RESUMED
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    assert rec["direction_version"] == 68
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert rec["posture"][key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True
    assert rec["falsifier_reexecuted_by_this_resume"] is False
    snap = rec["resumed_snapshot"]
    assert snap["commit"] == SNAPSHOT
    assert snap["parent_snapshot"] == PARENT_SNAPSHOT
    assert snap["accepted_base"] == ACCEPTED_BASE
    assert snap["team_snapshot_ref"] == f"cycle/core/evaluation/{RESUMED}/team"
    assert snap["delta_paths_vs_accepted_base"] == 218
    assert snap["delta_vs_parent_snapshot"] == 19
    assert snap["out_of_scope"] == QUARANTINED


def test_all_checks_pass_and_are_the_expected_fourteen() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    assert list(by_id) == EXPECTED_CHECK_IDS, list(by_id)
    for cid in EXPECTED_CHECK_IDS:
        assert by_id[cid]["pass"] is True, cid


def test_platform_evidence_committed_with_expected_signals() -> None:
    raw = _load(ORCH / f"{RUN}_audit_step_raw_{RESUMED}.json")
    joined = "\n".join(raw.get("matching_lines", []))
    assert "Free usage limit reached" in joined
    assert "OpenCode failed without transient/auth signature (rc=1)" in joined
    assert "Process completed with exit code 1" in joined
    assert "selected=opencode/big-pickle" in joined
    assert "requested=opencode/x-preview-f-free" in joined
    assert raw["needle_offset"] >= 0 and raw["log_bytes"] > 0
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    assert raw["step_file"] == "audit/5_Independent audit.txt"
    assert raw["log_sha256"] and raw["archive_sha256"]
    assert "independent_auditor" in raw["excerpt"]

    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    rjoined = "\n".join(resil.get("matching_lines", []))
    assert f"Operational recovery dispatched from snapshot cycle/core/evaluation/" \
           f"{RESUMED}/team" in rjoined
    assert "Core finalizer: team=success audit=failure integrate=skipped" in rjoined
    assert f"https://github.com/Mickalive/LexMachina/actions/runs/{RUN}" in rjoined

    jobs = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s["conclusion"] for s in by_name["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    team_steps = {s["name"]: s["conclusion"] for s in by_name["team"]["steps"]}
    for step in ("Run lane cycle", "Validate active MVP producer state",
                 "Clean generated junk", "Enforce lane write scope",
                 "Persist team snapshot"):
        assert team_steps[step] == "success", step

    run_rec = _load(ORCH / f"{RUN}_run_{RESUMED}.json")["run"]
    assert run_rec["conclusion"] == "failure" and run_rec["id"] == RESUMED
    self_rec = _load(ORCH / f"{RUN}_run_{RUN}.json")["run"]
    assert self_rec["id"] == RUN


def test_prior_resume_record_verified_by_rehash_and_history_preserved() -> None:
    prior = REPO / "results" / "evaluation" / "operational_resume" / f"{RESUMED}.json"
    assert _sha(prior) == PRIOR_RECORD_SHA
    rec = json.loads(prior.read_text(encoding="utf-8"))
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["n_checks"] == rec["n_passed"] == 12 and rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    for rel in rec["failure_class"]["evidence"]:
        assert (REPO / rel).is_file(), rel

    # the 12/12 verification of 51901941982 stays readable at its own snapshot
    # (parent of this run's snapshot), byte-for-byte
    out = subprocess.run(
        ["git", "show",
         f"{PARENT_SNAPSHOT}:results/evaluation/operational_resume/{PRIOR_RESUME}.json"],
        cwd=REPO, capture_output=True, check=True).stdout
    assert hashlib.sha256(out).hexdigest() == PRIOR_PRIOR_RECORD_SHA
    parent_rec = json.loads(out)
    assert parent_rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert parent_rec["n_checks"] == parent_rec["n_passed"] == 12
    assert parent_rec["n_failed"] == 0 and parent_rec["exit_code"] == 0


def test_validation_artifacts_of_this_cycle_pass() -> None:
    integ = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{RUN}.json")
    assert integ["verdict"] == "ALL_CHECKS_PASS" and integ["n_failed"] == 0
    assert str(integ.get("run_id")) == str(RUN)
    pre = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                / f"{RUN}_prestate.json")
    assert pre["verdict"] == "ALL_CHECKS_PASS" and pre["n_failed"] == 0
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RUN}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    assert suite["n_passed"] == 88 and suite["n_skipped"] == 1
    nested = _load(ORCH / f"{RUN}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"
    assert nested["n_unresolved"] == 0
    for suffix in ("preflight_live", "preflight_final"):
        pf = _load(ORCH / f"{RUN}_{suffix}.json")
        assert pf["verdict"] == "SCOPE_CLEAN" and pf["n_violations"] == 0, suffix
        assert pf["workflow_rule_current"] is True
    # the latest committed validation artifacts of the resumed run still pass
    prior_integ = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                        / f"{RESUMED}.json")
    assert prior_integ["verdict"] == "ALL_CHECKS_PASS"
    prior_suite = _load(REPO / "results" / "evaluation" / "lane_suite"
                        / f"{RESUMED}.json")
    assert prior_suite["overall_pass"] is True


def test_state_append_only_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["proposed_run_id"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["cycle_status"] == "COMPLETE"
    for key in ("accepted_as_evidence", "continue_recommended", "packet_admitted",
                "machine_gate_ready", "human_gate_ready", "owner_decision_required",
                "ready_for_owner_session"):
        assert state[key] is False, key
    assert state["no_universal_174k_benchmarks"] is True

    for prior_run in (51871290330, 51874691823, 51879788899, 51881282084,
                      51886336530, 51889945393, 51891621989, 51894140315,
                      51897611594, PRIOR_RESUME, RESUMED):
        block = state.get(f"operational_resume_{prior_run}")
        assert block and block.get("run_id") == prior_run, prior_run
        assert block.get("accepted_as_evidence") is False, prior_run

    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["resumed_snapshot_commit"] == SNAPSHOT
    assert cur["parent_snapshot_commit"] == PARENT_SNAPSHOT
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert cur["diagnosis"]["failure_class"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert cur["diagnosis"]["platform_logs_available"] is True
    assert cur["diagnosis"]["model_pool_selected"] == "opencode/big-pickle"
    assert "slot-independent" in cur["diagnosis"]["slot_independence_note"].lower()
    assert cur["resumed_snapshot_verification"]["delta_vs_parent_snapshot"] == 19
    assert cur["resumed_snapshot_verification"]["out_of_scope"] == QUARANTINED
    assert cur["resumed_snapshot_verification"]["cited_in_evidence_refs"] is False
    assert cur["prior_deliverable"]["resume_record_sha256"] == PRIOR_RECORD_SHA
    assert cur["prior_deliverable"]["prior_resume_record_sha256"] == (
        PRIOR_PRIOR_RECORD_SHA)
    assert cur["deliverable_verification"]["item2_gate"] == (
        "NOT_YET_DISCRIMINATING_UNCHANGED")
    assert cur["deliverable_verification"]["item5_no_new_same_question_evidence"] == (
        "CONFIRMED_NO_RERUN")
    assert "provenance" in json.dumps(cur).lower()

    assert state[f"prior_github_run_before_{RUN}"] == RESUMED
    assert state[f"prior_proposed_run_id_before_{RUN}"] == RESUMED
    assert str(RESUMED) in state[f"prior_next_recommendation_before_{RUN}"]
    assert str(RUN) in state["next_recommendation"]
    assert "14/14 checks" in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    upd = state.get(f"state_update_{RUN}")
    assert upd and upd["operational_only"] is True
    assert upd["accepted_as_evidence"] is False
    assert upd["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert upd["accepted_run_id_unchanged"] == 40258497460
    for rel in upd["appended_evidence_refs"]:
        assert rel not in ("results/audit/evaluation/CYCLE_51873947997_GATE.json",
                           "reports/audit/evaluation/CYCLE_51873947997.md")
        assert (REPO / rel).is_file(), rel
        assert rel in state["evidence_refs"], rel


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run",
                "proposed_run_id", "audit_status", "evidence_refs_n"):
        assert root[key] == lane[key], key
    assert root[f"operational_resume_{RUN}"] == lane[f"operational_resume_{RUN}"]
    assert root[f"state_update_{RUN}"] == lane[f"state_update_{RUN}"]
    assert root["evidence_refs"] == lane["evidence_refs"]


def test_deliverable_pins_unchanged() -> None:
    for rel, want in PINS.items():
        assert _sha(REPO / rel) == want, rel
    # item (4) lives on the accepted product mount (cross-lane read)
    assert ITEM4_GATE.is_file()
    assert _sha(ITEM4_GATE) == ITEM4_GATE_SHA
    gate4 = json.loads(ITEM4_GATE.read_text(encoding="utf-8"))
    assert gate4["gate"] == "PASS" and gate4["safe_to_integrate"] is True
    assert len(gate4["required_fixes"]) == 3
    assert all(str(f).startswith("NON-BLOCKING") for f in gate4["required_fixes"])


def test_no_measurement_rerun_for_these_cycles() -> None:
    for run in (PRIOR_RESUME, RESUMED, RUN):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)
    mf_dir = REPO / "results" / "evaluation" / "minimal_falsifier_v68"
    assert sorted(p.name for p in mf_dir.glob("*") if p.is_file()) == [
        "test_51897611594.json", "test_51897611594.md"]
    state = _load(REPO / "state" / "evaluation.json")
    for rel in ("results/evaluation/minimal_falsifier_v68/test_51897611594.json",
                "results/evaluation/minimal_falsifier_v68/test_51897611594.md"):
        assert rel not in state["evidence_refs"], rel
    # the standing falsification record of record is byte-identical
    assert _sha(REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier"
                "/40105794124.json") == PINS[
        "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json"]


def test_no_audit_artifacts_for_resumed_run() -> None:
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md").exists()
    out = subprocess.run(["git", "ls-remote", "--heads", "origin"],
                         cwd=REPO, capture_output=True, check=True,
                         text=True).stdout
    assert f"/cycle/core/evaluation/{RESUMED}/audit" not in out
    lab = subprocess.run(["git", "ls-remote", "--heads", "origin",
                          "refs/heads/lab/evaluation"], cwd=REPO,
                         capture_output=True, check=True, text=True).stdout
    assert lab.split()[0] == ACCEPTED_BASE
    # snapshot ref exists and matches the commit this resume verified
    team = subprocess.run(["git", "ls-remote", "--heads", "origin",
                           f"refs/heads/cycle/core/evaluation/{RESUMED}/team"],
                          cwd=REPO, capture_output=True, check=True,
                          text=True).stdout
    assert team.split()[0] == SNAPSHOT


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51903568090_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "Claim ceiling" in text or "claim ceiling" in text.lower()
    assert "51871290330" in text
    assert "14/14 checks" in text
    assert "f102f535" in text  # the preserved 12/12 record at parent snapshot
    assert "506f92f0" in text  # the resumed run's own record, re-hashed
    assert "Provenance" in text
    assert "never cited as an audit gate" in text
    assert "no acceptance" in text.lower()
