#!/usr/bin/env python3
"""Append-only state update for operational-resume run 51928037698.

Records the platform-log-confirmed diagnosis of resumed run 51927592740
(existing team-leg class TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE,
class_is_new=false: its producer wrote zero files, so step 6 Run lane cycle
exited rc 67 on LEX_ZERO_DELTA_REPAIR; steps 7/9 skipped; step 10 persisted
unchanged HEAD 3009f7da, byte-identical to parent 3009f7da; audit and
integrate skipped; no audit gate, report or ref exists and nothing was
promoted), verifies the resumed snapshot deliverable of 51925660919 by
committed-byte re-hash (no backfill was needed: all 839 top-level refs already
resolve and the prestate state-integrity gate is 11/11 ALL_CHECKS_PASS), and
re-executes only the deterministic v68 item-(2) precondition gate on unchanged
inputs (NOT_YET_DISCRIMINATING).

Writes both state/evaluation.json and evaluation/state/evaluation.json with
identical bytes. Never touches a frozen file or prior claim-bearing result.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SELF_RECORD_SHA = hashlib.sha256(
    (REPO / "results" / "evaluation" / "operational_resume" /
     "51928037698.json").read_bytes()).hexdigest()
ROOT = REPO / "state" / "evaluation.json"
LANE = REPO / "evaluation" / "state" / "evaluation.json"

SELF = 51928037698
RESUMED = 51927592740
PRIOR_RESUME = 51925660919
PRIOR_PRIOR_RESUME = 51922194968
SNAPSHOT = "3009f7da7385cd4bc903e8a9ab570c6028d8c6f7"
PARENT_SNAPSHOT = "3009f7da7385cd4bc903e8a9ab570c6028d8c6f7"
GRANDPARENT_SNAPSHOT = "55facb6601b845fca4d61a3b16fba30bc35bbac7"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_REQUESTED = "opencode/x-preview-f-free"
MODEL_SELECTED = "opencode/big-pickle"
FAILURE_CLASS = "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE"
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
PRIOR_RESUME_RECORD_SHA = "9a31927cf8ee25a9ba330f09e56ccd34d09455452fbfd11abcc5cd267d258dc8"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]
OWN_SHIM = f"results/evaluation/no_pytest_runner/{SELF}_operational_resume.json"

STEP_TXT = [
    "0_resilience", "3_team",
    "resilience_1_Set_up_job",
    "resilience_2_Run_actions_checkout@v6",
    "resilience_3_Recover_failed_chain_and_wake_supervisor",
    "resilience_6_Post_Run_actions_checkout@v6", "resilience_7_Complete_job",
    "resilience_system",
    "team_10_Persist_team_snapshot", "team_1_Set_up_job",
    "team_20_Post_Run_actions_checkout@v6", "team_21_Complete_job",
    "team_2_Run_actions_checkout@v6",
    "team_3_Validate_lane_and_initialize_working_base",
    "team_4_Mount_accepted_peer_evidence", "team_5_Install_Ox_OpenCode",
    "team_6_Run_lane_cycle", "team_8_Clean_generated_junk",
    "team_system",
]

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51928037698.py",
    "evaluation/operational_resume_51928037698.py",
    "evaluation/state_update_51928037698.py",
    "tests/evaluation/test_operational_resume_51928037698.py",
    "reports/evaluation/OPERATIONAL_RESUME_51927592740_AUDIT_READY.md",
    f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_team_step_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_resilience_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_team_rc67_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
    f"results/evaluation/orchestration/{SELF}_logs_{RESUMED}.zip.sha256",
    f"results/evaluation/orchestration/{SELF}_step_extract_manifest.json",
    f"results/evaluation/orchestration/{SELF}_verification_constant_correction.json",
    f"results/evaluation/orchestration/{SELF}_preflight_final.json",
    f"results/evaluation/orchestration/{SELF}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume/{SELF}.json",
    f"results/evaluation/v68_item2_precondition_gate/{SELF}.json",
    f"results/evaluation/lane_suite/{SELF}.json",
    f"results/evaluation/state_integrity_gate/{SELF}_prestate.json",
    f"results/evaluation/state_integrity_gate/{SELF}_selfref_negative.json",
    f"results/evaluation/state_integrity_gate/{SELF}.json",
    f"results/evaluation/no_pytest_runner/{SELF}_operational_resume.json",
] + [f"results/evaluation/orchestration/{SELF}_{n}.txt" for n in STEP_TXT]

NEXT_REC = (
    f"Cycle {SELF} is an OPERATIONAL RESUME of the zero-delta run {RESUMED} "
    f"(snapshot {SNAPSHOT[:8]} == cycle/core/evaluation/{RESUMED}/team == "
    f"parent snapshot {PARENT_SNAPSHOT[:8]} == cycle/core/evaluation/"
    f"{PRIOR_RESUME}/team) and does NOT restart the lane. DIAGNOSIS (confirmed "
    "from committed platform log bytes under "
    f"results/evaluation/orchestration/{SELF}_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 18/18 checks): "
    f"run {RESUMED}'s producer requested {MODEL_REQUESTED} and selected "
    f"{MODEL_SELECTED} (slot index 2), ran only read-only verification of "
    "already-committed artifacts and emitted prose, writing ZERO files. Step 6 "
    "\"Run lane cycle\" ended with `##[error]LEX_ZERO_DELTA_REPAIR` and "
    "`##[error]Process completed with exit code 67` (the rc-67 guard in "
    ".github/scripts/run-ox-with-retry.sh:213-216 fires on repair rounds when "
    "HEAD is unchanged AND `git status --porcelain` is empty; team step log "
    f"sha256 {TEAM_LOG_SHA[:8]}..., 190093 bytes; run-level logs zip sha256 "
    f"{ZIP_SHA[:8]}...; job-level logs answered 401/403 so the run-level zip "
    "was used, 19 step extracts written, 0 collisions). Steps 7 (Validate "
    "active MVP producer state) and 9 (Enforce lane write scope) were SKIPPED; "
    "step 10 (Persist team snapshot) force-pushed unchanged HEAD "
    f"{SNAPSHOT[:8]}; audit and integrate were SKIPPED; no audit gate, report "
    f"or ref exists for {RESUMED} or {SELF} and nothing was promoted "
    f"(lab/evaluation == {ACCEPTED_BASE[:8]}). The resilience job logged "
    "\"Core finalizer: team=failure audit=skipped integrate=skipped\" and "
    f"\"Operational recovery dispatched from snapshot cycle/core/evaluation/"
    f"{RESUMED}/team\" (step sha256 {RESIL_LOG_SHA[:8]}...), dispatching THIS "
    f"resume. Classification {FAILURE_CLASS} is an EXISTING class "
    "(class_is_new=false; factory-wide requirement 10), distinct from the "
    "audit-leg provider-quota rc-1 class "
    "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED and from "
    "TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED; "
    "not a model-quality finding, not an evidence failure, not a "
    "validation/write-scope failure, not a frozen-bar problem and not a "
    "human-gate decision; no valid completed producer work was discarded or "
    "incomplete. The route-around is a concrete durable delta delivered by "
    "this cycle, not a bar relaxation. PRESERVATION AND VERIFICATION: no prior "
    "committed byte was modified and NO backfill was required (all 839 "
    "top-level refs on the resumed snapshot resolve; the real prestate "
    f"state-integrity gate results/evaluation/state_integrity_gate/{SELF}_"
    "prestate.json is ALL_CHECKS_PASS 11/11 with 0 failed). SNAPSHOT DELTA: "
    f"{SNAPSHOT[:8]} is byte-identical to its parent ({GRANDPARENT_SNAPSHOT[:8]}"
    " -> 0 paths), proving the rc-67 zero-delta guard; "
    f"{ACCEPTED_BASE[:8]}..{SNAPSHOT[:8]} is 423 paths (369 on "
    f"{GRANDPARENT_SNAPSHOT[:8]} + 56 on {SNAPSHOT[:8]}: 54 added, 2 state "
    "modified) whose out-of-scope set is exactly the two quarantined "
    "producer-minted auditor-namespace paths (reports/audit/evaluation/"
    "CYCLE_51873947997.md and results/audit/evaluation/"
    "CYCLE_51873947997_GATE.json), preserved verbatim and never citable as an "
    "audit gate. RESUMED SNAPSHOT DELIVERABLE of 51925660919 verified by "
    "committed-byte re-hash only: evidence record "
    f"results/evaluation/operational_resume/{PRIOR_RESUME}.json sha "
    f"{RESUMED_RECORD_SHA[:8]}... (18/18), audit-ready report "
    "reports/evaluation/OPERATIONAL_RESUME_51922194968_AUDIT_READY.md sha "
    f"{RESUMED_REPORT_SHA[:8]}..., state-integrity gate "
    f"results/evaluation/state_integrity_gate/{PRIOR_RESUME}.json sha "
    f"{RESUMED_GATE_SHA[:8]}... (11/11), lane suite 88 passed/1 skipped, own "
    "no-pytest shim 8 passed/0 failed, nested refs resolved, preflight "
    "SCOPE_CLEAN, state parity, 839/839 top-level refs resolving. V68 LANE "
    "DELIVERABLE verified by re-hash without re-derivation: item (1) "
    "correction of record unchanged and confirmed (f57bbb11... / f4bd0ef8...); "
    "item (2) stays NOT_YET_DISCRIMINATING on unchanged product mount head "
    f"{GATE_MOUNT_HEAD[:8]} (v3 gate re-executed this run: P1 true / P2 false "
    "/ P3 false, failed_controls []); item (3) standing falsification record "
    "unchanged (fd25345b..., minimal benchmark ab4f9c0d..., never re-run by "
    "this resume); item (4) the three NON-BLOCKING fixes of "
    "/tmp/lex_accepted/product/results/audit/product/"
    "CYCLE_39965089504_GATE.json (sha f915bac8...) remain recoverable and are "
    "REPORTED ONLY; item (5) no new same-question re-derivation, no frozen "
    "bar/rubric/threshold/verdict-contract edit, no 174k benchmark rerun, no "
    "serve verdict, no product measurement taken. FIRST-PASS NEGATIVE "
    "PRESERVED: the first verification-script invocation failed 1/18 only "
    "because its expected accepted-base delta constant was copied from the "
    "prior cycle (369) instead of 423; preserved verbatim at "
    f"results/evaluation/orchestration/{SELF}_verification_constant_correction.json. "
    "TEST-ENVIRONMENT DISCLOSURE: pytest absent and not installed; lane suite "
    "ran its stdlib checks (88 passed / 1 skipped, pytest absent; record "
    f"results/evaluation/lane_suite/{SELF}.json), and the new test file was "
    "exercised under evaluation.no_pytest_runner. This run's genuine "
    "state-integrity gate record after state update and all writes is "
    f"results/evaluation/state_integrity_gate/{SELF}.json (produced by "
    "evaluation/state_integrity_gate.py; prestate is separate). The first "
    "instrument invocation after the state update legitimately failed 2/11 "
    "checks only because the state had just been made to cite its own final "
    "gate output before that output existed; that exact first-pass record is "
    f"preserved at results/evaluation/state_integrity_gate/{SELF}_"
    "selfref_negative.json. Posture is fail-closed: "
    "packet_admitted/machine_gate_ready/human_gate_ready/"
    "ready_for_owner_session/owner_decision_required/accepted_as_evidence "
    "false; continue_recommended=false stands; accepted_run_id stays "
    "40258497460; direction_version 68; audit_status "
    "PENDING_INDEPENDENT_AUDIT; pending_independent_audit=true; cycle_status "
    f"COMPLETE; github_run=proposed_run_id={SELF}. Network use was the "
    "read-only GitHub evidence fetch recorded in the resume artifact."
)


def transform(state: dict) -> dict:
    already = f"state_update_{SELF}" in state
    if "next_recommendation" in state and not already:
        state[f"prior_next_recommendation_before_{SELF}"] = state["next_recommendation"]
    if "proposed_run_id" in state and not already:
        state[f"prior_proposed_run_id_before_{SELF}"] = state["proposed_run_id"]
    if "github_run" in state and not already:
        state[f"prior_github_run_before_{SELF}"] = state["github_run"]
    state["next_recommendation"] = NEXT_REC

    refs = state.get("evidence_refs") or []
    seen = set(refs)
    for r in NEW_REFS:
        if r not in seen:
            refs.append(r)
            seen.add(r)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    state["github_run"] = SELF
    if "proposed_run_id" in state:
        state["proposed_run_id"] = SELF
    state["direction_version"] = 68
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["accepted_run_id"] = 40258497460
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["pending_independent_audit"] = True
    state["accepted_as_evidence"] = False
    state["owner_decision_required"] = False
    state["human_gate_ready"] = False
    state["machine_gate_ready"] = False
    state["packet_admitted"] = False
    state["ready_for_owner_session"] = False
    state["no_universal_174k_benchmarks"] = True

    state[f"operational_resume_{SELF}"] = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": SELF,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": SNAPSHOT,
        "parent_snapshot_commit": PARENT_SNAPSHOT,
        "grandparent_snapshot_commit": GRANDPARENT_SNAPSHOT,
        "accepted_base": ACCEPTED_BASE,
        "direction_version": 68,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": FAILURE_CLASS,
            "class_is_new": False,
            "platform_logs_available": True,
            "failing_step": "Run lane cycle (team job step 6)",
            "step_exit": "##[error]LEX_ZERO_DELTA_REPAIR / "
                         "##[error]Process completed with exit code 67",
            "zero_delta_guard": ".github/scripts/run-ox-with-retry.sh:213-216 "
                                "exits 67 when REPAIR_INTENT is true, HEAD is "
                                "unchanged and `git status --porcelain` is empty",
            "model_pool_requested": MODEL_REQUESTED,
            "model_pool_selected": MODEL_SELECTED,
            "model_pool_slot_index": 2,
            "team_job_conclusion": "failure",
            "validation_step_skipped": True,
            "write_scope_step_skipped": True,
            "persist_step": f"success (force-pushed unchanged HEAD {SNAPSHOT[:8]})",
            "audit_job_conclusion": "skipped",
            "integrate_job_conclusion": "skipped",
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "producer_work_incomplete": False,
            "producer_work_incomplete_note": "no new producer work existed in "
                f"{RESUMED} (zero-delta replay of {PRIOR_RESUME}); the parent "
                f"snapshot {SNAPSHOT[:8]} IS a complete audit-ready deliverable "
                f"of run {PRIOR_RESUME}, preserved and re-hashed here without "
                "modification.",
            "distinct_from": [
                "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
                "TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_PRODUCER_DELTA_"
                "PERSISTED_VALIDATION_SKIPPED",
            ],
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
            "evidence_record_checks": "18/18",
            "evidence_record_sha256": SELF_RECORD_SHA,
        },
        "resumed_snapshot_verification": {
            "snapshot_equals_parent": True,
            "delta_vs_parent_snapshot": 0,
            "delta_paths_vs_accepted_base": 423,
            "delta_composition": "369 on 55facb66 + 56 on 3009f7da "
                                 "(54 added, 2 state modified)",
            "out_of_scope": QUARANTINED,
            "state_mutated_by_producer": False,
            "frozen_edits_by_producer": False,
            "resumed_deliverable_verification": {
                "evidence_record": RESUMED_RECORD,
                "evidence_record_sha256": RESUMED_RECORD_SHA,
                "evidence_record_verdict":
                    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
                "evidence_record_checks": "18/18",
                "report": RESUMED_REPORT,
                "report_sha256": RESUMED_REPORT_SHA,
                "state_integrity_gate": RESUMED_GATE,
                "state_integrity_gate_sha256": RESUMED_GATE_SHA,
                "state_integrity_gate_verdict": "ALL_CHECKS_PASS 11/11",
                "prior_deliverable_state_integrity_gate":
                    f"results/evaluation/state_integrity_gate/{PRIOR_PRIOR_RESUME}.json",
                "lane_suite": f"results/evaluation/lane_suite/{PRIOR_RESUME}.json",
                "lane_suite_result": "88 passed / 1 skipped",
                "own_test_shim":
                    f"results/evaluation/no_pytest_runner/"
                    f"{PRIOR_RESUME}_operational_resume.json",
                "own_test_shim_result": "SHIM_PASS 8 passed / 0 failed",
                "item2_gate":
                    f"results/evaluation/v68_item2_precondition_gate/"
                    f"{PRIOR_RESUME}.json",
                "nested_refs":
                    f"results/evaluation/orchestration/"
                    f"{PRIOR_RESUME}_nested_evidence_refs.json",
                "preflight":
                    f"results/evaluation/orchestration/"
                    f"{PRIOR_RESUME}_preflight_final.json",
                "preflight_verdict": "SCOPE_CLEAN",
                "n_top_level_refs": 839,
                "all_top_level_refs_resolve": True,
                "backfill_needed_by_this_cycle": False,
            },
            "provenance_facts": [
                "step-log .txt extracts are byte-identical to the run-level "
                "logs zip step files (team step sha256 3d2ebc0b... matches "
                "team_step_raw.log_sha256; resilience step sha256 3343f839... "
                "matches resilience_raw.log_sha256; zip sha256 0b0ac3a5...)",
                "job-level /actions/jobs/<id>/logs answered 401/403 for this "
                "checkout token; the run-level logs zip (200) was used and "
                "per-step files extracted from it (19 written, 0 collisions, "
                f"manifest {SELF}_step_extract_manifest.json)",
                "the read-only token was never written to any artifact",
                "no prior committed byte was modified by this cycle",
            ],
            "accepted_record": "results/evaluation/minimal_rc_benchmark/3950000001.json",
            "accepted_record_sha256":
                "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7",
            "selfref_bootstrap_negative_record":
                f"results/evaluation/state_integrity_gate/{SELF}_selfref_negative.json",
            "selfref_bootstrap_negative_note": "the first real "
                "state_integrity_gate.py invocation after the state update "
                "legitimately failed 2/11 checks only because the state had "
                "just been made to cite its own final gate output, which did "
                "not yet exist; that exact first-pass record is preserved at "
                f"results/evaluation/state_integrity_gate/{SELF}_"
                "selfref_negative.json. The subsequent invocation (self-ref "
                "now present) is the final 11/11 record.",
            "verification_constant_correction_record":
                f"results/evaluation/orchestration/{SELF}_verification_constant_correction.json",
            "verification_constant_correction_note": "the first verification "
                "script invocation failed 1/18 on snapshot_delta_scope only "
                "because the expected accepted-base delta constant was copied "
                "from the prior cycle (369) instead of 423; the negative "
                "first pass is preserved separately and the corrected record "
                "passed 18/18.",
            "accepted_audit_gate":
                "results/audit/evaluation/CYCLE_40104007478_GATE.json",
            "accepted_audit_gate_sha256":
                "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f",
            "disclosure": "operational resume bookkeeping and re-hash "
                          "verification only; no measurement was produced, "
                          "re-run or superseded by this cycle",
        },
        "defects_disclosed": {
            "no_new_defect_found_in_resumed_snapshot": "the resumed snapshot "
                "is internally consistent: state parity holds, 839/839 "
                "top-level refs resolve, prestate state-integrity gate 11/11 "
                "pass, nested refs guard NESTED_REFS_RESOLVED with 0 "
                "unresolved refs.",
            "prior_defects_preserved_verbatim": "prior run's disclosures "
                "(bogus hand-written 51916444765 gate, historical "
                "51916444765 nested record, dangling pointer "
                "51911082237.json, two historical out-of-scope auditor-"
                "namespace files) remain untouched in history.",
            "full_snapshot_integrity_claim": "the real instrument gate record "
                f"results/evaluation/state_integrity_gate/{SELF}.json is this "
                "cycle's state-integrity record; the prestate record "
                f"results/evaluation/state_integrity_gate/{SELF}_prestate.json "
                "is the real gate on the resumed snapshot before this state "
                "update.",
        },
        "prior_deliverable": {
            "prior_resume_record": RESUMED_RECORD,
            "prior_resume_record_sha256": RESUMED_RECORD_SHA,
            "prior_resume_report": RESUMED_REPORT,
            "prior_resume_report_sha256": RESUMED_REPORT_SHA,
            "prior_prior_resume_record":
                f"results/evaluation/operational_resume/{PRIOR_PRIOR_RESUME}.json",
            "prior_prior_resume_record_sha256": PRIOR_RESUME_RECORD_SHA,
            "report": "reports/evaluation/"
                      "OPERATIONAL_RESUME_51927592740_AUDIT_READY.md",
            "report_note": "reports are named after the run being resumed and "
                           "are written by the resuming cycle.",
            "correction_of_record":
                "results/evaluation/v68_correction_of_record/51871290330.json",
            "correction_of_record_sha256":
                "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_REEXECUTED_INPUTS_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED_NOT_RE_RUN",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_new_same_question_evidence": "CONFIRMED_NO_RERUN",
        },
        "test_environment_disclosure": {
            "record": "results/evaluation/orchestration/"
                      "51881282084_ci_pytest_list_probe.json",
            "reused_not_rerun": True,
            "pytest_installed_by_this_run": False,
            "lane_suite_pytest_subcheck": "SKIPPED_PYTEST_ABSENT",
            "lane_suite_record": f"results/evaluation/lane_suite/{SELF}.json",
            "lane_suite_result": "88 passed / 1 skipped (pytest absent)",
            "own_test_file":
                f"tests/evaluation/test_operational_resume_{SELF}.py",
            "own_test_shim_record": OWN_SHIM,
        },
        "claim_ceiling": "Operational-resume diagnosis confirmed from "
                         "committed platform log bytes; preservation and "
                         "re-hash verification of the complete resumed "
                         "snapshot deliverable; deterministic re-execution of "
                         "the v68 item-(2) precondition gate with unchanged "
                         "inputs; no product measurement, no bar movement, no "
                         "serve verdict, no acceptance.",
    }

    state[f"state_update_{SELF}"] = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "run_id": SELF,
        "claim_bearing_run": SELF,
        "operational_only": True,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": state.get("accepted_run_id"),
        "github_run": SELF,
        "proposed_run_id": SELF,
        "cycle_status": "COMPLETE",
        "continue_recommended": state.get("continue_recommended"),
        "appended_evidence_refs": list(NEW_REFS),
        "evidence_refs_n_after": len(refs),
        "state_hygiene_edits": [
            {"key": "next_recommendation",
             "preserved_at": f"prior_next_recommendation_before_{SELF}",
             "reason": "append-only: the superseded recommendation is kept "
                       "verbatim"},
            {"key": "github_run / proposed_run_id",
             "preserved_at": f"prior_github_run_before_{SELF} / "
                             f"prior_proposed_run_id_before_{SELF}",
             "reason": "mutable run-pointer keys naming the cycle that last "
                       "touched the file; updated by every cycle by contract. "
                       "Not claim-bearing: the claim-bearing history lives in "
                       "the per-run blocks, all preserved."},
            {"key": "evidence_refs_n",
             "preserved_at": "n/a (monotone counter, grows append-only)",
             "reason": "recomputed from the appended refs; no ref removed"},
            {"key": "audit_status / pending_independent_audit / "
                    "accepted_as_evidence / cycle_status / direction_version / "
                    "continue_recommended",
             "preserved_at": "per-run blocks and prior_next_recommendation",
             "reason": "fail-closed posture keys re-asserted to their "
                       "standing values; no verdict flipped and no prior "
                       "value differed"},
        ],
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "claim_ceiling": "State bookkeeping only; not a measurement.",
    }
    return state


def dump(state: dict) -> str:
    return json.dumps(state, indent=2, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    report = {}
    for path in (ROOT, LANE):
        before = path.read_text(encoding="utf-8")
        state = json.loads(before)
        out = dump(transform(state))
        json.loads(out)
        report[str(path.relative_to(REPO))] = {
            "bytes_before": len(before),
            "bytes_after": len(out),
            "evidence_refs_n": json.loads(out)["evidence_refs_n"],
            "github_run": json.loads(out)["github_run"],
        }
        if not args.check:
            path.write_text(out, encoding="utf-8")
    print(json.dumps({
        "verdict": "STATE_UPDATED" if not args.check else "STATE_CHECK",
        "files": report,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
