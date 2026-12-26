#!/usr/bin/env python3
"""Regression tests for the run-51916444765 operational resume artifacts.

Run 51911582052 resumed snapshot 35f19f378 (== cycle/core/evaluation/
51911082237/team) and COMMITTED durable delta (c6704b3d, 37 in-scope files),
but its team job then FAILED at step 6 "Run lane cycle" with rc 78 after the
45-minute wrapper quantum (``##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700``
then ``##[error]Process completed with exit code 78``); steps 7 (Validate
active MVP producer state) and 9 (Enforce lane write scope) were SKIPPED,
persist succeeded with the commit landing, audit and integrate never ran, and
the resilience job dispatched run 51916444765 from the snapshot.  Because the
quantum hit while the agent was mid-report, 5 evidence_refs declared in
state/evaluation.json had no file on disk and the lane's own state-integrity
gate failed on that snapshot -- this run BACKFILLS exactly those five
artifacts, each disclosed as produced by 51916444765, never passed off as
51911582052's own output.

These tests pin the committed machine artifacts, append-on state and
re-hashed v68 deliverable pins of this operational resume (verdict
OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 16/16 checks).  They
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

RUN = 51916444765
RESUMED = 51911582052
PRIOR_RESUME = 51911082237
PRIOR_PRIOR_RESUME = 51907488794
SNAPSHOT = "c6704b3dca6f4f3804df547f11c30858c2741da0"
PRIOR_SNAPSHOT = "35f19f378eb7abe96ceb6cfa928c2b90cd11dcfb"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
FAILURE_CLASS = ("TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_"
                 "PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED")
MODEL_SELECTED = "opencode/mimo-v2.6-flash-free"
ITEM4_GATE = Path("/tmp/lex_accepted/product/results/audit/product/"
                  "CYCLE_39965089504_GATE.json")
ITEM4_GATE_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]

EXPECTED_CHECK_IDS = [
    "platform_evidence_present",
    "resumed_run_record",
    "team_step_conclusions",
    "rc78_quantum_evidence",
    "model_pool_slot_recorded",
    "resilience_dispatched_this_resume",
    "audit_job_never_ran_distinct_from_prior_classes",
    "snapshot_chain",
    "snapshot_delta_scope",
    "nothing_promoted",
    "v68_pins_unchanged",
    "item4_gate_reported_only",
    "item2_precondition_gate_reexecuted",
    "backfill_of_resumed_run_complete",
    "posture_fail_closed_and_accepted_untouched",
    "write_scope_clean",
]

# the five artifacts 51911582052 declared but never wrote, backfilled here
BACKFILL_PINS = {
    "reports/evaluation/OPERATIONAL_RESUME_51911082237_AUDIT_READY.md":
        "4d41d5214a6ad9bf0efe67d4074277800a75c63e8f4020aef894a5220965a109",
    "results/evaluation/orchestration/51911582052_preflight_final.json":
        "f0296782aac19986aadb9e3f9b4bfdc0accacb344de0e7485b7dc3388b0f72cb",
    "results/evaluation/orchestration/51911582052_nested_evidence_refs.json":
        "3b45413751e0a96e2c9c870bf0a48876976fa37d4086e5e0c29c528e0c26b3d8",
    "results/evaluation/state_integrity_gate/51911582052.json":
        "38089921e924f7d9a4a5c723d28ae00b0adc688df10dbc38a45a7f373d6bdc32",
    "results/evaluation/no_pytest_runner/51911582052_operational_resume.json":
        "d34ffa448d68372c9fba732c84499674479252b17481c11640955650ee397ca5",
}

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


def test_record_verdict_and_expected_sixteen_checks() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    assert rec["run_id"] == RUN and rec["resumed_run_id"] == RESUMED
    assert rec["direction_version"] == 68
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["n_checks"] == 16 and rec["n_failed"] == 0, rec["failed_checks"]
    by_id = {c["id"]: c for c in rec["checks"]}
    assert list(by_id) == EXPECTED_CHECK_IDS, list(by_id)
    for cid in EXPECTED_CHECK_IDS:
        assert by_id[cid]["pass"] is True, cid
    assert rec["exit_code"] == 0
    assert rec["serve_verdict_issued"] is False
    assert rec["falsifier_reexecuted_by_this_resume"] is False
    assert rec["no_frozen_edits"] and rec["no_bar_movement"]
    assert rec["no_universal_174k_benchmarks"] is True
    # every evidence ref of the record resolves on disk
    for rel in rec["evidence_refs"]:
        assert (REPO / rel).is_file(), rel


def test_platform_evidence_committed_with_expected_signals() -> None:
    raw = _load(ORCH / f"{RUN}_team_step_raw_{RESUMED}.json")
    assert raw["needle"] == "LEX_WORK_QUANTUM_EXPIRED"
    assert raw["needle_found"] is True and raw["needle_offset"] >= 0
    assert raw["excerpt_is_verbatim_slice"] is True
    assert raw["excerpt_is_tail_fallback"] is False
    joined = "\n".join(raw.get("matching_lines", []))
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in joined
    assert "Process completed with exit code 78" in joined
    assert "selected=opencode/mimo-v2.6-flash-free" in joined
    assert "requested=opencode/x-preview-f-free" in joined
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    assert raw["step_file"] == "team/6_Run lane cycle.txt"
    assert raw["log_bytes"] == 432550
    assert raw["log_sha256"] == \
        "3c991838888807fcfd61e28adb56f7296bf1458e4670c151f14b5380d754f011"
    assert raw["archive_sha256"] == \
        "a9535cca0324ebbe0c744fe2fd47110a1da1c89bf453caa151e139b454a884b6"
    # the committed step-log extract is byte-identical to the hashed step file
    txt = ORCH / f"{RUN}_team_6_Run_lane_cycle.txt"
    assert txt.is_file() and _sha(txt) == raw["log_sha256"]

    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    assert resil["needle"] == "Operational recovery dispatched"
    assert resil["needle_found"] is True
    rjoined = "\n".join(resil.get("matching_lines", []))
    assert f"cycle/core/evaluation/{RESUMED}/team" in rjoined
    rt = ORCH / f"{RUN}_resilience_3_Recover_failed_chain_and_wake_supervisor.txt"
    assert rt.is_file() and _sha(rt) == resil["log_sha256"]

    run_rec = _load(ORCH / f"{RUN}_run_{RESUMED}.json")["run"]
    assert run_rec["conclusion"] == "failure" and run_rec["id"] == RESUMED
    self_rec = _load(ORCH / f"{RUN}_run_{RUN}.json")["run"]
    assert self_rec["id"] == RUN

    jobs = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")["jobs"]
    team = next(j for j in jobs if j["name"] == "team")
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Clean generated junk"] == "success"
    assert steps["Persist team snapshot"] == "success"
    audit = next(j for j in jobs if j["name"] == "audit")
    assert audit["conclusion"] in (None, "skipped")

    skipped = _load(ORCH / f"{RUN}_audit_job_skipped_{RESUMED}.json")
    assert "needs.team" in skipped["why"]
    assert skipped["step_file_exists_in_archive"] is False

    summary = _load(ORCH / f"{RUN}_fetch_summary.json")
    assert summary["target_run_conclusion"] == "failure"
    assert summary["team_step_extracted"] is True
    assert summary["log_zip_sha256"] == raw["archive_sha256"]

    manifest = _load(ORCH / f"{RUN}_step_extract_manifest.json")
    assert manifest["n_written"] == 19
    assert manifest["n_skipped_collision"] == 0


def test_failure_class_is_new_and_distinct_from_both_prior_classes() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    fc = rec["failure_class"]
    assert fc["name"] == FAILURE_CLASS
    assert fc["class_is_new"] is True
    assert "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED" in fc["distinct_from"]
    assert "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE" \
        in fc["distinct_from"]
    assert rec["resumed_run"]["team_job"].endswith("(rc 78 quantum)")
    assert rec["resumed_run"]["validation_step"] == "skipped"
    assert rec["resumed_run"]["write_scope_step"] == "skipped"
    assert rec["resumed_run"]["persist_step"].startswith("success")
    assert rec["resumed_run"]["snapshot_equals_parent"] is False
    assert rec["resumed_run"]["producer_work_discarded"] is False
    assert rec["resumed_run"]["producer_work_incomplete"] is True
    note = rec["failure_class_note"]
    assert "rc 78" in note and "rc 67" in note and "rc 1" in note
    assert MODEL_SELECTED in note


def test_backfill_five_artifacts_present_disclosed_and_valid() -> None:
    for rel, want in BACKFILL_PINS.items():
        p = REPO / rel
        assert p.is_file(), rel
        assert _sha(p) == want, rel
    integrity = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                      / f"{RESUMED}.json")
    assert integrity["verdict"] == "ALL_CHECKS_PASS"
    assert integrity["n_failed"] == 0 and integrity["n_checks"] == 11
    nested = _load(ORCH / f"{RESUMED}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"
    assert nested["n_unresolved"] == 0 and nested["top_level_unresolved"] == []
    preflight = _load(ORCH / f"{RESUMED}_preflight_final.json")
    assert preflight["verdict"] == "SCOPE_CLEAN" and preflight["n_violations"] == 0
    shim = _load(REPO / "results" / "evaluation" / "no_pytest_runner"
                 / f"{RESUMED}_operational_resume.json")
    res0 = shim["results"][0]
    assert res0["test_file"].endswith(f"test_operational_resume_{RESUMED}.py")
    # 9 passed / 2 failed: the residual failures are DISCLOSED, not repaired
    assert res0["n_passed"] == 9 and res0["n_failed"] == 2
    failed = [c["test"] for c in res0["cases"] if c["status"] == "FAIL"]
    assert failed == ["test_platform_evidence_committed_with_expected_signals",
                      "test_snapshot_chain_zero_delta_and_scope"], failed
    report = REPO / "reports" / "evaluation" / \
        f"OPERATIONAL_RESUME_{PRIOR_RESUME}_AUDIT_READY.md"
    text = report.read_text(encoding="utf-8")
    assert "PROVENANCE OF THIS FILE" in text
    assert str(RUN) in text  # the report discloses who completed it
    assert str(RESUMED) in text and str(PRIOR_RESUME) in text
    # the resume record's own backfill block names this run as producer
    rec = _load(REPO / "results" / "evaluation" / "operational_resume"
                / f"{RUN}.json")
    bf = rec["backfill"]
    assert bf["produced_by"] == RUN and bf["declared_missing_by"] == RESUMED
    assert bf["state_integrity_verdict"] == "ALL_CHECKS_PASS"
    assert bf["nested_refs_verdict"] == "NESTED_REFS_RESOLVED"
    assert bf["preflight_verdict"] == "SCOPE_CLEAN"
    assert bf["pytest_shim_n_failed"] == 2
    assert bf["top_level_refs_missing"] == []
    assert bf["report_discloses_backfill"] is True


def test_state_integrity_and_nested_gates_green_for_this_run() -> None:
    integrity = _load(REPO / "results" / "evaluation" / "state_integrity_gate"
                      / f"{RUN}.json")
    assert integrity["run_id"] == str(RUN)
    assert integrity["verdict"] == "ALL_CHECKS_PASS"
    assert integrity["n_failed"] == 0 and integrity["n_checks"] == 11
    nested = _load(ORCH / f"{RUN}_nested_evidence_refs.json")
    assert nested["run_id"] == str(RUN)
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"
    assert nested["n_unresolved"] == 0 and nested["top_level_unresolved"] == []
    preflight = _load(ORCH / f"{RUN}_preflight_final.json")
    assert preflight["verdict"] == "SCOPE_CLEAN" and preflight["n_violations"] == 0
    assert preflight["lane"] == "evaluation"


def test_lane_suite_record_green() -> None:
    # NOTE: this file's own no_pytest_runner record is deliberately NOT
    # asserted here -- a test file cannot verify the record that is written
    # from its own execution (self-reference).  Its PASS status is observed
    # by the cycle's own runner output and by the state-integrity gate, which
    # requires the record to exist as an evidence ref.
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RUN}.json")
    assert suite["schema"] == "lex-evaluation-lane-suite/2"
    assert suite["overall_pass"] is True
    assert suite["n_failed"] == 0
    assert suite["n_passed"] == 88 and suite["n_skipped"] == 1


def test_v68_pins_unchanged_and_no_rerun() -> None:
    for rel, want in PINS.items():
        p = REPO / rel
        assert p.is_file(), rel
        assert _sha(p) == want, rel
    assert _sha(ITEM4_GATE) == ITEM4_GATE_SHA
    # item (2) stays NOT_YET_DISCRIMINATING: re-executed, never re-measured
    gate = _load(REPO / "results" / "evaluation" /
                 "v68_item2_precondition_gate" / f"{RUN}.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gate["exit_code"] == 0
    assert gate["product_mount_head"] == GATE_MOUNT_HEAD
    assert gate["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert gate["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert gate["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert gate["failed_controls"] == []
    # the v1 C8 negative result of the resumed run is preserved, not deleted
    v1 = _load(REPO / "results" / "evaluation" /
               "v68_item2_precondition_gate" /
               f"{RESUMED}_v1_INTEGRITY_FAILURE_C8.json")
    assert v1["verdict"] == "INTEGRITY_FAILURE"
    assert "C8_hypothesis_and_freeze_pins" in v1["failed_controls"]
    # no same-question measurement artifacts minted by this run
    for run in (RUN,):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)


def test_posture_fail_closed_and_accepted_untouched() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required",
                "accepted_as_evidence", "continue_recommended"):
        assert state[key] is False, key
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["cycle_status"] == "COMPLETE"
    assert state["github_run"] == RUN
    # append-on: this run's block exists and the prior run's block is intact
    assert f"state_update_{RUN}" in state
    assert f"operational_resume_{RUN}" in state
    assert f"operational_resume_{RESUMED}" in state
    assert f"state_update_{RESUMED}" in state
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    assert state["evidence_refs_n"] >= 691
    for rel in state["evidence_refs"]:
        assert (REPO / rel).exists(), rel
    lane_state = _load(REPO / "evaluation" / "state" / "evaluation.json")
    assert lane_state["evidence_refs"] == state["evidence_refs"]


def test_snapshot_chain_scope_and_no_promotion() -> None:
    out = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         f"refs/heads/cycle/core/evaluation/{RESUMED}/team"],
        cwd=REPO, capture_output=True, check=True, text=True).stdout
    assert out.split()[0] == SNAPSHOT
    parent = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         f"refs/heads/cycle/core/evaluation/{PRIOR_RESUME}/team"],
        cwd=REPO, capture_output=True, check=True, text=True).stdout
    assert parent.split()[0] == PRIOR_SNAPSHOT, "resumed run DID commit delta"
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, check=True,
                          text=True).stdout.strip()
    # this resume has not committed yet while the suite runs
    assert head in (SNAPSHOT, ), head
    diff = subprocess.run(["git", "diff", "--name-only",
                           f"{ACCEPTED_BASE}..{SNAPSHOT}"],
                          cwd=REPO, capture_output=True, check=True,
                          text=True).stdout.splitlines()
    assert len(diff) == 270
    oos = sorted(p for p in diff
                 if not p.startswith(("evaluation/", "tests/evaluation/",
                                      "results/evaluation/",
                                      "reports/evaluation/",
                                      "state/evaluation.json",
                                      "data/evaluation/")))
    assert oos == sorted(QUARANTINED), oos
    lab = subprocess.run(["git", "ls-remote", "--heads", "origin",
                          "refs/heads/lab/evaluation"],
                         cwd=REPO, capture_output=True, check=True,
                         text=True).stdout
    assert lab.split()[0] == ACCEPTED_BASE
    # audit leg never ran for the resumed run: no gate, no report, no ref
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md").exists()
    out2 = subprocess.run(["git", "ls-remote", "--heads", "origin"],
                          cwd=REPO, capture_output=True, check=True,
                          text=True).stdout
    assert f"/cycle/core/evaluation/{RESUMED}/audit" not in out2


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
    assert "16/16 checks" in text
    assert "a981ed1d" in text  # the resumed run's own record, re-hashed
    assert "5c27ac82" in text  # the prior resume record, re-hashed
    assert "506f92f0" in text  # the prior-prior resume record, re-hashed
    assert "Provenance" in text
    assert "never cited as an audit gate" in text
    assert "no acceptance" in text.lower()
    assert "backfill" in text.lower()
    assert "QUANTUM" in text or "quantum" in text
    # the report states the claim ceiling explicitly
    assert "no product measurement" in text.lower()


def test_no_audit_artifacts_for_resumed_or_this_run() -> None:
    for run in (RESUMED, RUN):
        assert not (REPO / f"results/audit/evaluation/CYCLE_{run}_GATE.json").exists()
        assert not (REPO / f"reports/audit/evaluation/CYCLE_{run}.md").exists()
    # the quarantined auditor-namespace pair is preserved, never cited as a gate
    assert (REPO / "results/audit/evaluation/CYCLE_51873947997_GATE.json").is_file()
    assert (REPO / "reports/audit/evaluation/CYCLE_51873947997.md").is_file()
