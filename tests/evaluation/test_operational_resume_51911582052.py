#!/usr/bin/env python3
"""Regression tests for the run-51911582052 operational resume artifacts.

Run 51911082237 resumed snapshot 35f19f378 (== cycle/core/evaluation/
51907488794/team) and committed NOTHING: its persisted producer snapshot is
byte-identical to its predecessor's, so HEAD never moved and the wrapper
exited 67 ``LEX_ZERO_DELTA_REPAIR`` at team step 6 "Run lane cycle"; steps 7
(Validate active MVP producer state) and 9 (Enforce lane write scope) were
SKIPPED, persist succeeded with no new commit, audit and integrate never ran,
and the resilience job dispatched run 51911582052 from the snapshot.  The
agent (opencode/nemotron-3.5-lightning-free) did read-only verification and
wrote only control-plane files under /tmp/lex_control/state/ -- a NEW failure
class, distinct from the standing audit-leg
AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED class.

These tests pin the committed machine artifacts, append-on state and
re-hashed v68 deliverable pins of this operational resume (verdict
OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 15/15 checks).  They
take no product measurement: the standing falsifier record is re-hashed, never
re-executed, and the conditional item-(2) precondition gate is asserted at its
committed NOT_YET_DISCRIMINATING result.

Run under the lane's committed evaluation.no_pytest_runner shim (this producer
image has no pytest) or under pytest when available.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ORCH = REPO / "results" / "evaluation" / "orchestration"

RUN = 51911582052
RESUMED = 51911082237
PRIOR_RESUME = 51907488794
PRIOR_PRIOR_RESUME = 51903568090
SNAPSHOT = "35f19f378eb7abe96ceb6cfa928c2b90cd11dcfb"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
FAILURE_CLASS = "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"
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
    "results/evaluation/operational_resume/51907488794.json":
        "5c27ac82b8aadc520e8c057256a892d95031232a160de0925163d5a8f8cedbfe",
    "results/evaluation/operational_resume/51903568090.json":
        "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271",
}

EXPECTED_CHECK_IDS = [
    "platform_evidence_present",
    "resumed_run_record",
    "team_step_conclusions",
    "rc67_zero_delta_evidence",
    "model_pool_slot_recorded",
    "resilience_dispatched_this_resume",
    "audit_job_never_ran_distinct_from_prior_class",
    "snapshot_chain_zero_delta",
    "snapshot_delta_scope",
    "nothing_promoted",
    "v68_pins_unchanged",
    "item4_gate_reported_only",
    "item2_precondition_gate_reexecuted",
    "posture_fail_closed_and_accepted_untouched",
    "write_scope_clean",
]

# these three refs are created by this cycle's final steps, AFTER this test
# runs (the runner writes its own output only once the tests have finished):
# preflight_final, the nested-refs record and the no_pytest_runner output.
PENDING_AT_TEST_TIME = {
    f"results/evaluation/orchestration/{RUN}_preflight_final.json",
    f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
    f"results/evaluation/no_pytest_runner/{RUN}_operational_resume.json",
}


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 15
    assert rec["n_failed"] == 0 and rec["failed_checks"] == []
    assert rec["failure_class"]["name"] == FAILURE_CLASS
    assert rec["failure_class"]["platform_logs_available"] is True
    assert rec["failure_class"]["class_is_new"] is True
    assert rec["failure_class"]["distinct_from"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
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
    assert snap["parent_snapshot"] == SNAPSHOT
    assert snap["accepted_base"] == ACCEPTED_BASE
    assert snap["team_snapshot_ref"] == f"cycle/core/evaluation/{RESUMED}/team"
    assert snap["delta_paths_vs_accepted_base"] == 235
    assert snap["delta_vs_parent_snapshot"] == 0
    assert snap["out_of_scope"] == QUARANTINED
    rv = rec["resumed_run"]
    assert rv["team_job"].startswith("failure at step 6 Run lane cycle (rc 67)")
    assert rv["validation_step"] == "skipped"
    assert rv["write_scope_step"] == "skipped"
    assert rv["persist_step"].startswith("success")
    assert rv["audit_gate_or_ref_exists"] is False
    assert rv["producer_work_discarded"] is False
    assert rv["deliverable_was_already_complete"] is True
    dv = rec["deliverable_verification"]
    assert dv["item1_correction_of_record"] == "CONFIRMED_UNCHANGED_BY_SHA256"
    assert dv["item2_gate"].startswith("NOT_YET_DISCRIMINATING")
    assert dv["item3_standing_falsifier"] == "UNCHANGED_NOT_SUPERSEDED"
    assert dv["item4_three_non_blocking_fixes"] == "RECOVERABLE_REPORTED_ONLY"
    assert dv["item5_no_new_same_question_evidence"] == "CONFIRMED_NO_RERUN"


def test_all_checks_pass_and_are_the_expected_fifteen() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    assert list(by_id) == EXPECTED_CHECK_IDS, list(by_id)
    for cid in EXPECTED_CHECK_IDS:
        assert by_id[cid]["pass"] is True, cid


def test_platform_evidence_committed_with_expected_signals() -> None:
    raw = _load(ORCH / f"{RUN}_team_step_raw_{RESUMED}.json")
    assert raw["needle"] == "LEX_ZERO_DELTA_REPAIR"
    assert raw["needle_found"] is True and raw["needle_offset"] >= 0
    assert raw["excerpt_is_verbatim_slice"] is True
    assert raw["excerpt_is_tail_fallback"] is False
    joined = "\n".join(raw.get("matching_lines", []))
    assert "LEX_ZERO_DELTA_REPAIR" in joined
    assert "Process completed with exit code 67" in joined
    assert "selected=opencode/nemotron-3.5-lightning-free" in joined
    assert "requested=opencode/x-preview-f-free" in joined
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    assert raw["step_file"] == "team/6_Run lane cycle.txt"
    assert raw["log_bytes"] == 273748
    assert raw["log_sha256"] and raw["archive_sha256"]
    # the committed step-log extract is byte-identical to the hashed step file
    txt = ORCH / f"{RUN}_6_Run_lane_cycle.txt"
    assert txt.is_file() and _sha(txt) == raw["log_sha256"]

    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    rjoined = "\n".join(resil.get("matching_lines", []))
    assert resil["needle_found"] is True
    assert f"Operational recovery dispatched from snapshot cycle/core/evaluation/" \
           f"{RESUMED}/team" in rjoined
    assert "Core finalizer: team=failure audit=skipped integrate=skipped" in rjoined

    jobs = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "failure"
    team_steps = {s["name"]: s["conclusion"] for s in by_name["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "failure"
    assert team_steps["Validate active MVP producer state"] == "skipped"
    assert team_steps["Enforce lane write scope"] == "skipped"
    assert team_steps["Clean generated junk"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    # the audit and integrate jobs exist but never executed: needs.team failed
    assert by_name["audit"]["conclusion"] == "skipped"
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"
    audit_steps = {s["name"]: s["conclusion"]
                   for s in by_name["audit"].get("steps", [])}
    assert audit_steps == {}, audit_steps

    run_rec = _load(ORCH / f"{RUN}_run_{RESUMED}.json")["run"]
    assert run_rec["conclusion"] == "failure" and run_rec["id"] == RESUMED
    self_rec = _load(ORCH / f"{RUN}_run_{RUN}.json")["run"]
    assert self_rec["id"] == RUN

    skipped = _load(ORCH / f"{RUN}_audit_job_skipped_{RESUMED}.json")
    assert "needs.team" in skipped["why"]
    assert skipped["step_file_exists_in_archive"] is False

    summary = _load(ORCH / f"{RUN}_fetch_summary.json")
    assert summary["target_run_conclusion"] == "failure"
    assert summary["team_step_extracted"] is True
    assert summary["log_zip_sha256"] == raw["archive_sha256"]


def test_snapshot_chain_zero_delta_and_scope() -> None:
    team = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         f"refs/heads/cycle/core/evaluation/{RESUMED}/team"],
        cwd=REPO, capture_output=True, check=True, text=True).stdout
    assert team.split()[0] == SNAPSHOT
    parent = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         f"refs/heads/cycle/core/evaluation/{PRIOR_RESUME}/team"],
        cwd=REPO, capture_output=True, check=True, text=True).stdout
    assert parent.split()[0] == SNAPSHOT, "zero durable delta: same snapshot"
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, check=True,
                          text=True).stdout.strip()
    assert head == SNAPSHOT
    diff = subprocess.run(["git", "diff", "--name-only",
                           f"{ACCEPTED_BASE}..{SNAPSHOT}"],
                          cwd=REPO, capture_output=True, check=True,
                          text=True).stdout.splitlines()
    assert len(diff) == 235
    oos = sorted(p for p in diff
                 if not p.startswith(("evaluation/", "tests/evaluation/",
                                      "results/evaluation/",
                                      "reports/evaluation/", "state/evaluation.json",
                                      "data/evaluation/")))
    assert oos == QUARANTINED


def test_prior_resume_records_verified_by_rehash() -> None:
    prior = REPO / "results" / "evaluation" / "operational_resume" \
        / f"{PRIOR_RESUME}.json"
    assert _sha(prior) == PINS[str(prior.relative_to(REPO))]
    rec = _load(prior)
    assert rec["run_id"] == PRIOR_RESUME
    assert rec["resumed_run_id"] == PRIOR_PRIOR_RESUME
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["n_checks"] == rec["n_passed"] == 14 and rec["n_failed"] == 0

    prior_prior = REPO / "results" / "evaluation" / "operational_resume" \
        / f"{PRIOR_PRIOR_RESUME}.json"
    assert _sha(prior_prior) == PINS[str(prior_prior.relative_to(REPO))]
    rec2 = _load(prior_prior)
    assert rec2["run_id"] == PRIOR_PRIOR_RESUME
    assert rec2["n_checks"] == rec2["n_passed"] == 12
    assert rec2["n_failed"] == 0 and rec2["exit_code"] == 0
    # byte-for-byte at this run's snapshot (parent of nothing: snapshot == HEAD)
    out = subprocess.run(
        ["git", "show",
         f"{SNAPSHOT}:results/evaluation/operational_resume/{PRIOR_PRIOR_RESUME}.json"],
        cwd=REPO, capture_output=True, check=True).stdout
    assert hashlib.sha256(out).hexdigest() == PINS[
        f"results/evaluation/operational_resume/{PRIOR_PRIOR_RESUME}.json"]


def test_validation_artifacts_of_this_cycle_pass() -> None:
    integ = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                  / f"{RUN}.json")
    assert integ["verdict"] == "ALL_CHECKS_PASS" and integ["n_failed"] == 0
    assert str(integ.get("run_id")) == str(RUN)
    pre = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                / f"{RUN}_prestate.json")
    assert pre["verdict"] == "ALL_CHECKS_PASS" and pre["n_failed"] == 0
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RUN}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    pf = _load(ORCH / f"{RUN}_preflight_live.json")
    assert pf["verdict"] == "SCOPE_CLEAN" and pf["n_violations"] == 0
    assert pf["workflow_rule_current"] is True
    # the latest committed validation artifacts of the resumed run still pass
    prior_integ = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                        / f"{PRIOR_RESUME}.json")
    assert prior_integ["verdict"] == "ALL_CHECKS_PASS"
    prior_suite = _load(REPO / "results" / "evaluation" / "lane_suite"
                        / f"{PRIOR_RESUME}.json")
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
                      51897611594, PRIOR_PRIOR_RESUME, PRIOR_RESUME):
        block = state.get(f"operational_resume_{prior_run}")
        assert block and block.get("run_id") == prior_run, prior_run
        assert block.get("accepted_as_evidence") is False, prior_run

    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["resumed_snapshot_commit"] == SNAPSHOT
    assert cur["parent_snapshot_commit"] == SNAPSHOT
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    diag = cur["diagnosis"]
    assert diag["failure_class"] == FAILURE_CLASS
    assert diag["class_is_new"] is True
    assert diag["platform_logs_available"] is True
    assert diag["failing_step"].startswith("Run lane cycle")
    assert diag["model_pool_selected"] == MODEL_SELECTED
    assert diag["distinct_from_prior_class"].startswith(
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert diag["audit_job_never_ran"] is True
    assert diag["producer_work_discarded"] is False
    snapv = cur["resumed_snapshot_verification"]
    assert snapv["delta_vs_parent_snapshot"] == 0
    assert snapv["out_of_scope"] == QUARANTINED
    assert snapv["cited_in_evidence_refs"] is False
    pd = cur["prior_deliverable"]
    assert pd["resume_record_sha256"] == PINS[
        "results/evaluation/operational_resume/51907488794.json"]
    assert pd["prior_resume_record_sha256"] == PINS[
        "results/evaluation/operational_resume/51903568090.json"]
    dv = cur["deliverable_verification"]
    assert dv["item2_gate"] == "NOT_YET_DISCRIMINATING_REEXECUTED_INPUTS_UNCHANGED"
    assert dv["item5_no_new_same_question_evidence"] == "CONFIRMED_NO_RERUN"
    assert "provenance" in json.dumps(cur).lower()

    assert state[f"prior_github_run_before_{RUN}"] == PRIOR_RESUME
    assert state[f"prior_proposed_run_id_before_{RUN}"] == PRIOR_RESUME
    assert str(PRIOR_RESUME) in state[f"prior_next_recommendation_before_{RUN}"]
    assert str(RUN) in state["next_recommendation"]
    assert "15/15 checks" in state["next_recommendation"]
    assert FAILURE_CLASS in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    upd = state.get(f"state_update_{RUN}")
    assert upd and upd["operational_only"] is True
    assert upd["accepted_as_evidence"] is False
    assert upd["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert upd["accepted_run_id_unchanged"] == 40258497460
    for rel in upd["appended_evidence_refs"]:
        assert rel not in ("results/audit/evaluation/CYCLE_51873947997_GATE.json",
                           "reports/audit/evaluation/CYCLE_51873947997.md")
        assert rel in state["evidence_refs"], rel
        if rel not in PENDING_AT_TEST_TIME:
            assert (REPO / rel).is_file(), rel


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run",
                "proposed_run_id", "audit_status", "evidence_refs_n"):
        assert root[key] == lane[key], key
    assert root[f"operational_resume_{RUN}"] == lane[f"operational_resume_{RUN}"]
    assert root[f"state_update_{RUN}"] == lane[f"state_update_{RUN}"]
    assert root["evidence_refs"] == lane["evidence_refs"]


def test_deliverable_pins_unchanged_and_no_rerun() -> None:
    for rel, want in PINS.items():
        assert _sha(REPO / rel) == want, rel
    # item (4) lives on the accepted product mount (cross-lane read)
    assert ITEM4_GATE.is_file()
    assert _sha(ITEM4_GATE) == ITEM4_GATE_SHA
    gate4 = json.loads(ITEM4_GATE.read_text(encoding="utf-8"))
    assert gate4["gate"] == "PASS" and gate4["safe_to_integrate"] is True
    assert len(gate4["required_fixes"]) == 3
    assert all(str(f).startswith("NON-BLOCKING") for f in gate4["required_fixes"])

    # no measurement re-run for the prior cycles, and none for this one either:
    # the only v68 gate re-executed here is the CONDITIONAL item-(2)
    # precondition gate (sanctioned, deterministic, inputs unchanged).
    for run in (PRIOR_RESUME, RESUMED):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)
    for tmpl in (
        "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
        "results/evaluation/d2_path_scope_probe/{}.json",
        "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
        "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
        "results/evaluation/post_repair_family_ca_falsifier/{}.json",
    ):
        assert not (REPO / tmpl.format(RUN)).exists(), (RUN, tmpl)
    gate = _load(REPO / "results" / "evaluation" / "v68_item2_precondition_gate"
                 / f"{RUN}.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gate["exit_code"] == 0
    assert gate["product_mount_head"] == GATE_MOUNT_HEAD
    assert gate["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert gate["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert gate["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert gate["failed_controls"] == []
    # the v1 C8 negative result is preserved, not deleted
    v1 = _load(REPO / "results" / "evaluation" / "v68_item2_precondition_gate"
               / f"{RUN}_v1_INTEGRITY_FAILURE_C8.json")
    assert v1["verdict"] == "INTEGRITY_FAILURE"
    assert v1["exit_code"] == 2
    assert "C8_hypothesis_and_freeze_pins" in v1["failed_controls"]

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


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / \
        f"OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert FAILURE_CLASS in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "claim ceiling" in text.lower()
    assert "51871290330" in text
    assert "15/15 checks" in text
    assert "5c27ac82" in text  # the prior resume record, re-hashed
    assert "506f92f0" in text  # the prior-prior resume record, re-hashed
    assert "Provenance" in text
    assert "never cited as an audit gate" in text
    assert "no acceptance" in text.lower()
