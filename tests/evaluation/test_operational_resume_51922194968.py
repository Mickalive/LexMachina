#!/usr/bin/env python3
"""Regression tests for the run-51922194968 operational resume artifacts.

Run 51921296925 (team job success, audit job failure at step 5 Independence
audit with provider free-usage quota error rc=1) committed exactly one file on
top of parent snapshot a30ed2ff: a hand-written
results/evaluation/state_integrity_gate/51916444765.json claiming
ALL_CHECKS_PASS while the real instrument gate fails 2/11 because two refs
declared by 51916444765 never existed.  This run diagnoses the audit-leg quota
failure (existing class AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED,
class_is_new=false), preserves and discloses the prior defective gate, and
backfills those two missing refs, disclosed as produced by 51922194968.

Run under the lane's committed evaluation.no_pytest_runner shim (this producer
image has no pytest) or under pytest when available.  Takes no product
measurement; the standing falsifier is re-hashed, never re-executed, and the
conditional item-(2) precondition gate is asserted at its committed
NOT_YET_DISCRIMINATING result.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ORCH = REPO / "results" / "evaluation" / "orchestration"

RUN = 51922194968
RESUMED = 51921296925
PRIOR_RESUME = 51916444765
PRIOR_PRIOR_RESUME = 51911582052
SNAPSHOT = "c65eb81434a2eb7007d6845b5796138c2b1b2dd1"
PARENT_SNAPSHOT = "a30ed2ffec696758c1b236690268548227fb83ad"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
FAILURE_CLASS = "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
MODEL_REQUESTED = "opencode/x-preview-f-free"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"
BOGUS_GATE = "results/evaluation/state_integrity_gate/51916444765.json"
BOGUS_GATE_SHA = "b5219968a575cd9ca2f0191481327c68b2dee0811f4bbb755895d57ee55120c3"
PRESTATE = "results/evaluation/state_integrity_gate/51922194968_prestate.json"
PRESTATE_SHA = "7418ee908c8a42636b1277c03f950f4e3fd5634d1a21e0324a3da2e76454c385"
ITEM4_GATE = Path("/tmp/lex_accepted/product/results/audit/product/"
                  "CYCLE_39965089504_GATE.json")
ITEM4_GATE_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]
BACKFILL = {
    "results/evaluation/orchestration/51916444765_preflight_final.json":
        "376f6c4cc50aa0c1d75c5d0939bd8e0c9cb678b9834fdfde1b04c4903264452c",
    "results/evaluation/no_pytest_runner/51916444765_operational_resume.json":
        "54ed7bd231c6374d3b65dde87a7d2f7f76328c62a652252ad71873e7a2d9a847",
}

EXPECTED_CHECK_IDS = [
    "platform_evidence_present",
    "resumed_run_record",
    "team_job_succeeded_all_steps",
    "audit_step_provider_quota_rc1",
    "model_pool_slot_recorded",
    "resilience_dispatched_this_resume",
    "audit_job_failed_integrate_skipped",
    "failure_class_existing_not_new",
    "snapshot_chain",
    "snapshot_delta_scope",
    "nothing_promoted",
    "v68_pins_unchanged",
    "item4_gate_reported_only",
    "item2_precondition_gate_reexecuted",
    "backfill_of_prior_missing_refs_complete",
    "prior_bogus_gate_defect_preserved_and_disclosed",
    "posture_fail_closed_and_accepted_untouched",
    "write_scope_clean",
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
    "results/evaluation/operational_resume/51916444765.json":
        "caf9d99aad4b3aa1c1e99e1978ee3958756d9f3d9fa6d68d77804cec81ed50c4",
    "results/evaluation/operational_resume/51911582052.json":
        "a981ed1d428f326fc7509c3ca10e740e1a9a11982b41523a36f543b7405a4afc",
    "results/evaluation/operational_resume/51907488794.json":
        "5c27ac82b8aadc520e8c057256a892d95031232a160de0925163d5a8f8cedbfe",
    "results/evaluation/operational_resume/51903568090.json":
        "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271",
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
    raw = _load(ORCH / f"{RUN}_audit_step_raw_{RESUMED}.json")
    assert raw["step_file"] == "audit/5_Independent audit.txt"
    assert raw["needle"] == "Free usage limit reached"
    assert raw["needle_found"] is True and raw["needle_offset"] >= 0
    assert raw["needle_offset_bytes"] >= 0
    assert raw["excerpt_is_verbatim_slice"] is True
    assert raw["excerpt_is_tail_fallback"] is False
    assert raw["log_bytes"] == 3702
    assert raw["log_sha256"] == (
        "7dbf380a2e5d29e23ad7d7a19f8dfe358f3ec3353ed5141f593490698c98affe")
    assert raw["archive_sha256"] == (
        "6662e0c19a2c3b16efeac268c5d78b4acbede5c6b7ca0a28969ef8ff0adf212c")
    joined = "\n".join(raw["matching_lines"])
    assert "Free usage limit reached" in joined
    assert "OpenCode failed without transient/auth signature (rc=1)" in joined
    assert "Process completed with exit code 1" in joined
    assert f"requested={MODEL_REQUESTED}" in joined
    assert f"selected={MODEL_SELECTED}" in joined
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    txt = ORCH / f"{RUN}_audit_5_Independent_audit.txt"
    assert txt.is_file() and _sha(txt) == raw["log_sha256"]

    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    assert resil["needle"] == "Operational recovery dispatched"
    assert resil["needle_found"] is True
    assert any(f"cycle/core/evaluation/{RESUMED}/team" in ln
               for ln in resil["matching_lines"])
    assert resil["log_sha256"] == (
        "fe0c0a38dc3a635631ee2911dbd3185be409bf38e2eaa89a3cb9f1361b9dbfcb")
    assert _sha(ORCH / f"{RUN}_resilience_3_Recover_failed_chain_and_wake_supervisor.txt") == \
        resil["log_sha256"]

    summary = _load(ORCH / f"{RUN}_fetch_summary.json")
    assert summary["n_step_txt_written"] == 30
    assert summary["n_step_txt_skipped_collision"] == 0
    assert summary["target_run_status"] == "completed"
    assert summary["target_run_conclusion"] == "failure"
    assert summary["audit_step_extracted"] is True
    jobs = {j["name"]: j for j in summary["jobs_target"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert all(s["conclusion"] == "success" for s in jobs["team"]["steps"])
    asteps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert asteps["Independent audit"] == "failure"
    assert asteps["Enforce audit scope and read gate"] == "skipped"
    assert asteps["Persist audit snapshot"] == "skipped"
    af = _load(ORCH / f"{RUN}_audit_job_failed_{RESUMED}.json")
    assert af["conclusion"] == "failure"
    assert af["write_gate_step"] == "skipped"
    assert af["integrate_job_conclusion"] == "skipped"


def test_failure_class_existing_not_new_and_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    fc = rec["failure_class"]
    assert fc["name"] == FAILURE_CLASS
    assert fc["class_is_new"] is False
    assert fc["platform_logs_available"] is True
    assert rec["failure_class_note"].find("class_is_new=false") >= 0
    assert rec["resumed_snapshot"]["commit"] == SNAPSHOT
    assert rec["resumed_snapshot"]["parent_snapshot"] == PARENT_SNAPSHOT
    assert rec["resumed_snapshot"]["delta_vs_parent_snapshot"] == 1
    assert rec["resumed_snapshot"]["delta_paths_vs_parent_snapshot"] == [BOGUS_GATE]
    assert rec["resumed_snapshot"]["delta_paths_vs_accepted_base"] == 314
    assert sorted(rec["resumed_snapshot"]["out_of_scope"]) == sorted(QUARANTINED)
    assert rec["resumed_run"]["audit_gate_or_ref_exists"] is False
    assert rec["resumed_run"]["integrate_job"] == "skipped"
    assert rec["resumed_run"]["producer_work_discarded"] is False
    assert rec["posture"] == {
        "packet_admitted": False, "machine_gate_ready": False,
        "human_gate_ready": False, "ready_for_owner_session": False,
        "owner_decision_required": False,
    }


def test_snapshot_chain_scope_and_no_audit_artifacts() -> None:
    assert _git("rev-parse", f"{SNAPSHOT}^").strip() == PARENT_SNAPSHOT
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT, "HEAD"],
        cwd=REPO).returncode == 0
    child_diff = _git("diff", "--name-only",
                      f"{PARENT_SNAPSHOT}..{SNAPSHOT}").splitlines()
    assert child_diff == [BOGUS_GATE]
    diff = _git("diff", "--name-only",
                f"{ACCEPTED_BASE}..{SNAPSHOT}").splitlines()
    assert len(diff) == 314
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


def test_backfill_disclosure_and_bogus_gate_preserved() -> None:
    for rel, want in BACKFILL.items():
        assert (REPO / rel).is_file() and _sha(REPO / rel) == want, rel
    pf = _load(REPO / "results/evaluation/orchestration/51916444765_preflight_final.json")
    assert pf["verdict"] == "SCOPE_CLEAN" and pf["n_violations"] == 0
    shim = _load(REPO / "results/evaluation/no_pytest_runner"
                 / "51916444765_operational_resume.json")
    res0 = shim["results"][0]
    assert res0["test_file"].endswith("test_operational_resume_51916444765.py")
    assert res0["n_passed"] == 9 and res0["n_failed"] == 2
    fails = [c["test"] for c in res0["cases"] if c["status"] != "PASS"]
    assert sorted(fails) == [
        "test_snapshot_chain_scope_and_no_promotion",
        "test_state_integrity_and_nested_gates_green_for_this_run",
    ]

    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    bf = rec["backfill"]
    assert bf["produced_by"] == RUN
    assert bf["declared_missing_by"] == PRIOR_RESUME
    assert bf["prior_committed_bytes_modified"] is False
    assert bf["preflight_verdict"] == "SCOPE_CLEAN"
    assert bf["pytest_shim_n_passed"] == 9 and bf["pytest_shim_n_failed"] == 2
    assert bf["top_level_refs_missing_after_backfill"] == []

    assert _sha(REPO / BOGUS_GATE) == BOGUS_GATE_SHA
    bogus = _load(REPO / BOGUS_GATE)
    assert bogus["verdict"] == "ALL_CHECKS_PASS"
    assert bogus["run_id"] == str(PRIOR_RESUME)
    rc = {c["file"]: c for c in bogus["checks"]
          if c["check"] == "evidence_refs_resolve"}
    assert {k: v["observed"]["non_file_refs"] for k, v in rc.items()} == {
        "state/evaluation.json": [],
        "evaluation/state/evaluation.json": [],
    }
    assert rc["evaluation/state/evaluation.json"]["observed"]["n_refs"] == 691
    assert rc["state/evaluation.json"]["observed"]["n_refs"] == 732

    assert _sha(REPO / PRESTATE) == PRESTATE_SHA
    pre = _load(REPO / PRESTATE)
    assert pre["verdict"] == "AT_LEAST_ONE_CHECK_FAILED"
    assert pre["exit_code"] == 1 and pre["n_checks"] == 11
    assert pre["n_failed"] == 2
    assert sorted(pre["failed_checks"]) == [
        "evidence_refs_resolve@evaluation/state/evaluation.json",
        "evidence_refs_resolve@state/evaluation.json",
    ]
    missing = set()
    for c in pre["checks"]:
        if c["check"] == "evidence_refs_resolve" and not c["passed"]:
            missing.update(c["observed"]["non_file_refs"])
    assert missing == set(BACKFILL)

    report = (REPO / "reports/evaluation"
              / "OPERATIONAL_RESUME_51921296925_AUDIT_READY.md").read_text(
                  encoding="utf-8")
    assert "Provenance" in report and "51922194968" in report
    assert "51921296925" in report and "51916444765" in report
    assert FAILURE_CLASS in report and "class_is_new=false" in report
    assert "18/18 checks" in report
    assert BOGUS_GATE_SHA in report and PRESTATE_SHA in report
    assert "PENDING_INDEPENDENT_AUDIT" in report
    assert "accepted_as_evidence=false" in report
    assert "claim ceiling" in report.lower()
    assert "314 paths" in report
    assert "ALL_CHECKS_PASS" in report and "11/11" in report
    assert "NESTED_REFS_RESOLVED" in report
    assert "51911082237.json" in report
    assert "DISCLOSED_KNOWN_UNRESOLVABLE" in report


def test_historical_nested_record_preserved_and_current_nested_green() -> None:
    old = _load(ORCH / "51916444765_nested_evidence_refs.json")
    assert old["verdict"] == "UNRESOLVED_REFS_PRESENT"
    assert old["n_unresolved"] == 10 and old["n_top_level_unresolved"] == 5
    assert old["generated_at_utc"] == "2026-12-26T07:47:06Z"
    cur = _load(ORCH / f"{RUN}_nested_evidence_refs.json")
    assert cur["verdict"] == "NESTED_REFS_RESOLVED"
    assert cur["n_unresolved"] == 0 and cur["n_top_level_unresolved"] == 0
    assert cur["disclosed_known_unresolvable"] == [
        "results/evaluation/operational_resume/51911082237.json"]
    assert cur["exit_code"] == 0
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    assert rec["defects_disclosed"]["prior_nested_dangling_pointer"][
        "value"] == "results/evaluation/operational_resume/51911082237.json"


def test_state_integrity_gate_green_and_state_parity() -> None:
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                 / f"{RUN}.json")
    assert gate["schema"] == "lex-evaluation-state-integrity-gate/1"
    assert gate["run_id"] == str(RUN)
    assert gate["verdict"] == "ALL_CHECKS_PASS"
    assert gate["exit_code"] == 0
    assert gate["n_checks"] == 11 and gate["n_failed"] == 0
    assert gate["failed_checks"] == []
    assert all(c["passed"] for c in gate["checks"])

    root_bytes = (REPO / "state" / "evaluation.json").read_bytes()
    lane_bytes = (REPO / "evaluation" / "state" / "evaluation.json").read_bytes()
    assert root_bytes == lane_bytes
    state = json.loads(root_bytes)
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    for rel in state["evidence_refs"]:
        assert (REPO / rel).is_file(), rel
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

    cur = state[f"operational_resume_{RUN}"]
    assert cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["accepted_as_evidence"] is False
    upd = state[f"state_update_{RUN}"]
    assert upd["operational_only"] is True
    assert upd["claim_bearing_run"] == RUN
    assert upd["accepted_as_evidence"] is False
    for rel in upd["appended_evidence_refs"]:
        assert rel in state["evidence_refs"], rel
        assert (REPO / rel).is_file(), rel
    assert f"operational_resume_{PRIOR_RESUME}" in state
    assert state[f"prior_github_run_before_{RUN}"] == PRIOR_RESUME
    assert f"prior_next_recommendation_before_{RUN}" in state


def test_lane_suite_and_own_test_shim_ref_disclosed() -> None:
    lane = _load(REPO / "results" / "evaluation" / "lane_suite"
                 / f"{RUN}.json")
    assert lane["schema"] == "lex-evaluation-lane-suite/2"
    assert lane["overall_pass"] is True
    assert lane["n_passed"] == 88 and lane["n_failed"] == 0
    assert lane["n_skipped"] == 1
    skipped = lane.get("skipped_checks") or []
    assert any("pytest" in json.dumps(x).lower() for x in skipped)

    # the test file itself is run under the committed no-pytest shim; its
    # record ref is declared in the state update (not self-read here to
    # avoid a circular self-output assertion during its own execution).
    state = _load(REPO / "state" / "evaluation.json")
    upd = state[f"state_update_{RUN}"]
    own = f"results/evaluation/no_pytest_runner/{RUN}_operational_resume.json"
    assert own in upd["appended_evidence_refs"]
    assert own in state["evidence_refs"]
