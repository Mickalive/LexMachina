#!/usr/bin/env python3
"""Regression tests for the run-51928037698 operational resume artifacts.

Run 51927592740 (team job failed at step 6 Run lane cycle on the rc-67
LEX_ZERO_DELTA_REPAIR guard; zero durable repo delta; audit and integrate
skipped) persisted unchanged snapshot 3009f7da.  This run diagnoses that
zero-delta failure (existing class
TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE,
class_is_new=false), verifies and preserves the complete resumed deliverable
of 51925660919 without overwriting or re-deriving any of it, and re-executes
only the deterministic v68 item-(2) precondition gate on unchanged inputs
(NOT_YET_DISCRIMINATING).

Run under the lane's committed evaluation.no_pytest_runner shim (this producer
image has no pytest) or under pytest when available.  Takes no product
measurement; the standing falsifier is re-hashed, never re-executed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ORCH = REPO / "results" / "evaluation" / "orchestration"

RUN = 51928037698
RESUMED = 51927592740
PRIOR_RESUME = 51925660919
PRIOR_PRIOR_RESUME = 51922194968
SNAPSHOT = "3009f7da7385cd4bc903e8a9ab570c6028d8c6f7"
PARENT_SNAPSHOT = "3009f7da7385cd4bc903e8a9ab570c6028d8c6f7"
GRANDPARENT_SNAPSHOT = "55facb6601b845fca4d61a3b16fba30bc35bbac7"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
FAILURE_CLASS = "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE"
MODEL_REQUESTED = "opencode/x-preview-f-free"
MODEL_SELECTED = "opencode/big-pickle"
TEAM_LOG_SHA = "3d2ebc0b33f638e29a87988284b3dbd2d453a9ecb5deae60eb048928ce65d88c"
ZIP_SHA = "0b0ac3a51fd25ee371e07f1da39dd8a06212f1da61c2c634c41e97e1dccbaec6"
RESIL_LOG_SHA = "3343f839620766d86e1636ba5431d632f6338de73a36328de7454639459189f1"
RESUMED_RECORD = f"results/evaluation/operational_resume/{PRIOR_RESUME}.json"
RESUMED_RECORD_SHA = "dc4419466e03ccb754f156c17b2ef7146f82ff630b222a17be9bd90b3611ba1e"
RESUMED_REPORT = ("reports/evaluation/"
                  "OPERATIONAL_RESUME_51922194968_AUDIT_READY.md")
RESUMED_REPORT_SHA = "4acaadaff62682c96b3add56594a0dbaff9ef76071a5c980a4d0e8243fcc88c5"
RESUMED_GATE = f"results/evaluation/state_integrity_gate/{PRIOR_RESUME}.json"
RESUMED_GATE_SHA = "1f83b7bc6b34f26fa140b58e82a5a7e36c327e6bfd14d6a66cabb3c23f879548"
ITEM4_GATE = Path("/tmp/lex_accepted/product/results/audit/product/"
                  "CYCLE_39965089504_GATE.json")
ITEM4_GATE_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]
OWN_SHIM = f"results/evaluation/no_pytest_runner/{RUN}_operational_resume.json"

EXPECTED_CHECK_IDS = [
    "platform_evidence_present",
    "resumed_run_record",
    "team_job_failed_step6_rc67_zero_delta",
    "team_step_zero_delta_guard_verbatim",
    "model_pool_slot_recorded",
    "resilience_dispatched_this_resume",
    "audit_and_integrate_skipped",
    "failure_class_existing_not_new",
    "snapshot_chain_zero_delta_proven",
    "snapshot_delta_scope",
    "resumed_snapshot_complete_audit_ready",
    "nothing_promoted",
    "v68_pins_unchanged",
    "item4_gate_reported_only",
    "item2_precondition_gate_reexecuted",
    "resumed_snapshot_prestate_integrity_clean",
    "posture_fail_closed_and_accepted_untouched",
    "write_scope_clean",
]

PINS = {
    "results/evaluation/v68_correction_of_record/51871290330.json":
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
    "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md":
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json":
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
    "results/evaluation/minimal_rc_benchmark/3950000001.json":
        "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7",
    "results/evaluation/operational_resume/51925660919.json":
        RESUMED_RECORD_SHA,
    "reports/evaluation/OPERATIONAL_RESUME_51922194968_AUDIT_READY.md":
        RESUMED_REPORT_SHA,
    "results/evaluation/state_integrity_gate/51925660919.json":
        RESUMED_GATE_SHA,
    "results/audit/evaluation/CYCLE_40104007478_GATE.json":
        "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def test_record_verdict_and_eighteen_checks() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    assert rec["run_id"] == RUN and rec["resumed_run_id"] == RESUMED
    assert rec["direction_version"] == 68
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["n_checks"] == 18 and rec["n_failed"] == 0, rec["failed_checks"]
    by_id = {c["id"]: c for c in rec["checks"]}
    assert list(by_id) == EXPECTED_CHECK_IDS, list(by_id)
    for cid in EXPECTED_CHECK_IDS:
        assert by_id[cid]["pass"] is True, cid
    assert rec["exit_code"] == 0
    assert rec["serve_verdict_issued"] is False
    assert rec["falsifier_reexecuted_by_this_resume"] is False
    assert rec["no_frozen_edits"] and rec["no_bar_movement"]
    assert rec["no_universal_174k_benchmarks"] is True
    for rel in rec["evidence_refs"]:
        assert (REPO / rel).is_file(), rel


def test_platform_evidence_and_failure_signals() -> None:
    raw = _load(ORCH / f"{RUN}_team_step_raw_{RESUMED}.json")
    assert raw["step_file"] == "team/6_Run lane cycle.txt"
    assert raw["needle"] == "LEX_ZERO_DELTA_REPAIR"
    assert raw["needle_found"] is True and raw["needle_offset"] >= 0
    assert raw["excerpt_is_verbatim_slice"] is True
    assert raw["excerpt_is_tail_fallback"] is False
    assert raw["log_bytes"] == 190093
    assert raw["log_sha256"] == TEAM_LOG_SHA
    assert raw["archive_sha256"] == ZIP_SHA
    joined = "\n".join(raw["matching_lines"])
    assert "LEX_ZERO_DELTA_REPAIR" in joined
    assert "Process completed with exit code 67" in joined
    assert f"requested={MODEL_REQUESTED}" in joined
    assert f"selected={MODEL_SELECTED}" in joined
    assert f"index=2" in joined
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    txt = ORCH / f"{RUN}_team_6_Run_lane_cycle.txt"
    assert txt.is_file() and _sha(txt) == raw["log_sha256"]

    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    assert resil["needle"] == "Operational recovery dispatched"
    assert resil["needle_found"] is True
    assert any(f"cycle/core/evaluation/{RESUMED}/team" in ln
               for ln in resil["matching_lines"])
    assert resil["log_sha256"] == RESIL_LOG_SHA
    assert _sha(ORCH / f"{RUN}_resilience_3_Recover_failed_chain_and_wake_supervisor.txt") == \
        resil["log_sha256"]

    summary = _load(ORCH / f"{RUN}_fetch_summary.json")
    assert summary["n_step_txt_written"] == 19
    assert summary["n_step_txt_skipped_collision"] == 0
    assert summary["target_run_status"] == "completed"
    assert summary["target_run_conclusion"] == "failure"
    assert summary["team_step_extracted"] is True
    jobs = {j["name"]: j for j in summary["jobs_target"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    rc67 = _load(ORCH / f"{RUN}_team_rc67_{RESUMED}.json")
    assert rc67["failing_step"] == "Run lane cycle (team job step 6)"
    assert rc67["audit_job_conclusion"] == "skipped"
    assert rc67["integrate_job_conclusion"] == "skipped"


def test_failure_class_existing_not_new_and_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    fc = rec["failure_class"]
    assert fc["name"] == FAILURE_CLASS
    assert fc["class_is_new"] is False
    assert fc["platform_logs_available"] is True
    assert rec["resumed_snapshot"]["commit"] == SNAPSHOT
    assert rec["resumed_snapshot"]["parent_snapshot"] == PARENT_SNAPSHOT
    assert rec["resumed_snapshot"]["snapshot_equals_parent"] is True
    assert rec["resumed_snapshot"]["delta_paths_vs_parent_snapshot"] == 0
    assert rec["resumed_snapshot"]["delta_paths_vs_accepted_base"] == 423
    assert sorted(rec["resumed_snapshot"]["out_of_scope"]) == sorted(QUARANTINED)
    assert rec["resumed_run"]["audit_job"] == "skipped"
    assert rec["resumed_run"]["integrate_job"] == "skipped"
    assert rec["resumed_run"]["audit_gate_or_ref_exists"] is False
    assert rec["resumed_run"]["producer_work_discarded"] is False
    assert rec["resumed_run"]["producer_work_incomplete"] is False
    assert rec["posture"] == {
        "packet_admitted": False, "machine_gate_ready": False,
        "human_gate_ready": False, "ready_for_owner_session": False,
        "owner_decision_required": False,
    }


def test_snapshot_chain_scope_and_no_audit_artifacts() -> None:
    assert _git("rev-parse", "HEAD").strip() == SNAPSHOT
    assert SNAPSHOT == PARENT_SNAPSHOT
    assert _git("rev-parse", f"{SNAPSHOT}^").strip() == GRANDPARENT_SNAPSHOT
    assert _git("rev-parse", f"{GRANDPARENT_SNAPSHOT}^").strip() == \
        "c65eb81434a2eb7007d6845b5796138c2b1b2dd1"
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT, "HEAD"],
        cwd=REPO).returncode == 0
    child_diff = _git("diff", "--name-only",
                      f"{PARENT_SNAPSHOT}..{SNAPSHOT}").splitlines()
    assert child_diff == []
    diff = _git("diff", "--name-only",
                f"{ACCEPTED_BASE}..{SNAPSHOT}").splitlines()
    assert len(diff) == 423
    oos = sorted(p for p in diff
                 if not p.startswith(("evaluation/", "tests/evaluation/",
                                      "results/evaluation/",
                                      "reports/evaluation/",
                                      "state/evaluation.json",
                                      "data/evaluation/")))
    assert oos == sorted(QUARANTINED), oos
    lab = _git("ls-remote", "origin", "refs/heads/lab/evaluation").split()
    assert lab and lab[0] == ACCEPTED_BASE
    for run in (RESUMED, RUN):
        assert not (REPO / f"results/audit/evaluation/CYCLE_{run}_GATE.json").exists()
        assert not (REPO / f"reports/audit/evaluation/CYCLE_{run}.md").exists()
    branches = _git("ls-remote", "--heads", "origin")
    assert f"/cycle/core/evaluation/{RESUMED}/audit" not in branches
    assert f"/cycle/core/evaluation/{RUN}/audit" not in branches


def test_resumed_snapshot_deliverable_is_complete_and_preserved() -> None:
    assert _sha(REPO / RESUMED_RECORD) == RESUMED_RECORD_SHA
    rr = _load(REPO / RESUMED_RECORD)
    assert rr["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rr["n_checks"] == 18 and rr["n_failed"] == 0
    assert rr["resumed_run_id"] == PRIOR_PRIOR_RESUME
    assert _sha(REPO / RESUMED_REPORT) == RESUMED_REPORT_SHA
    report = (REPO / RESUMED_REPORT).read_text(encoding="utf-8")
    assert str(PRIOR_RESUME) in report and "18/18 checks" in report
    assert "PENDING_INDEPENDENT_AUDIT" in report
    assert "accepted_as_evidence=false" in report
    assert _sha(REPO / RESUMED_GATE) == RESUMED_GATE_SHA
    rg = _load(REPO / RESUMED_GATE)
    assert rg["verdict"] == "ALL_CHECKS_PASS"
    assert rg["n_checks"] == 11 and rg["n_failed"] == 0
    assert rg["run_id"] == str(PRIOR_RESUME)
    rl = _load(REPO / f"results/evaluation/lane_suite/{PRIOR_RESUME}.json")
    assert rl["overall_pass"] is True and rl["n_passed"] == 88
    assert rl["n_failed"] == 0 and rl["n_skipped"] == 1
    rs = _load(REPO / f"results/evaluation/no_pytest_runner/"
               f"{PRIOR_RESUME}_operational_resume.json")
    assert rs["verdict"] == "SHIM_PASS"
    assert rs["results"][0]["n_passed"] == 8
    assert rs["results"][0]["n_failed"] == 0
    rn = _load(REPO / f"results/evaluation/orchestration/"
               f"{PRIOR_RESUME}_nested_evidence_refs.json")
    assert rn["verdict"] == "NESTED_REFS_RESOLVED"
    assert rn["n_unresolved"] == 0 and rn["n_top_level_unresolved"] == 0
    rp = _load(REPO / f"results/evaluation/orchestration/"
               f"{PRIOR_RESUME}_preflight_final.json")
    assert rp["verdict"] == "SCOPE_CLEAN" and rp["n_violations"] == 0

    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    assert rec["resumed_snapshot_deliverable"]["evidence_record_sha256"] == \
        RESUMED_RECORD_SHA
    assert rec["resumed_snapshot_deliverable"]["report_sha256"] == \
        RESUMED_REPORT_SHA


def test_v68_pins_and_item2_gate() -> None:
    for rel, want in PINS.items():
        assert _sha(REPO / rel) == want, rel
    assert ITEM4_GATE.is_file() and _sha(ITEM4_GATE) == ITEM4_GATE_SHA
    g = _load(REPO / "results" / "evaluation" / "v68_item2_precondition_gate"
              / f"{RUN}.json")
    assert g["schema"] == "lex-evaluation-v68-item2-precondition-gate/3"
    assert g["verdict"] == "NOT_YET_DISCRIMINATING"
    assert g["exit_code"] == 0
    assert g["product_mount_head"] == GATE_MOUNT_HEAD
    pre = g["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert g["failed_controls"] == []


def test_state_update_and_integrity_records() -> None:
    state_bytes = (REPO / "state" / "evaluation.json").read_bytes()
    assert state_bytes == (REPO / "evaluation" / "state" / "evaluation.json").read_bytes()
    state = json.loads(state_bytes)
    assert state["github_run"] == RUN and state["proposed_run_id"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["pending_independent_audit"] is True
    assert state["accepted_as_evidence"] is False
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is False
    assert state["no_universal_174k_benchmarks"] is True
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert state[key] is False, key
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    assert state[f"prior_github_run_before_{RUN}"] == PRIOR_RESUME
    assert f"prior_next_recommendation_before_{RUN}" in state
    assert f"operational_resume_{PRIOR_RESUME}" in state
    assert f"state_update_{PRIOR_RESUME}" in state

    cur = state[f"operational_resume_{RUN}"]
    assert cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["accepted_as_evidence"] is False
    assert cur["diagnosis"]["failure_class"] == FAILURE_CLASS
    assert cur["diagnosis"]["class_is_new"] is False
    assert cur["resumed_snapshot_verification"]["snapshot_equals_parent"] is True
    assert cur["resumed_snapshot_verification"]["delta_vs_parent_snapshot"] == 0
    upd = state[f"state_update_{RUN}"]
    assert upd["operational_only"] is True
    assert upd["claim_bearing_run"] == RUN
    assert upd["accepted_as_evidence"] is False
    for rel in upd["appended_evidence_refs"]:
        assert rel in state["evidence_refs"], rel
        if rel == OWN_SHIM:
            continue
        assert (REPO / rel).is_file(), rel
    snap_state = json.loads(_git("show", f"{SNAPSHOT}:state/evaluation.json"))
    assert snap_state["evidence_refs_n"] == 839
    for rel in snap_state["evidence_refs"]:
        assert (REPO / str(rel).split(" ")[0].rstrip(",")).is_file(), rel

    pre = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                / f"{RUN}_prestate.json")
    assert pre["verdict"] == "ALL_CHECKS_PASS"
    assert pre["n_checks"] == 11 and pre["n_failed"] == 0
    assert pre["failed_checks"] == []

    final = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                  / f"{RUN}.json")
    assert final["schema"] == "lex-evaluation-state-integrity-gate/1"
    assert final["run_id"] == str(RUN)
    assert final["verdict"] == "ALL_CHECKS_PASS"
    assert final["exit_code"] == 0
    assert final["n_checks"] == 11 and final["n_failed"] == 0
    assert final["failed_checks"] == []
    assert all(c["passed"] for c in final["checks"])


def test_lane_suite_and_report_disclosed() -> None:
    lane = _load(REPO / "results" / "evaluation" / "lane_suite"
                 / f"{RUN}.json")
    assert lane["schema"] == "lex-evaluation-lane-suite/2"
    assert lane["overall_pass"] is True
    assert lane["n_passed"] == 88 and lane["n_failed"] == 0
    assert lane["n_skipped"] == 1
    assert any("pytest" in json.dumps(x).lower()
               for x in (lane.get("skipped_checks") or []))
    report = (REPO / "reports/evaluation"
              / "OPERATIONAL_RESUME_51927592740_AUDIT_READY.md").read_text(
                  encoding="utf-8")
    assert "Provenance" in report and str(RUN) in report
    assert str(RESUMED) in report and str(PRIOR_RESUME) in report
    assert FAILURE_CLASS in report and "class_is_new=false" in report
    assert "18/18 checks" in report
    assert "PENDING_INDEPENDENT_AUDIT" in report
    assert "accepted_as_evidence=false" in report
    assert "claim ceiling" in report.lower()
    assert "423 paths" in report and "0 paths" in report
    assert "ALL_CHECKS_PASS" in report and "11/11" in report
    assert "NESTED_REFS_RESOLVED" in report
