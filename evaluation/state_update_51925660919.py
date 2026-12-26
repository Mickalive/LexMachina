#!/usr/bin/env python3
"""Append-only state update for operational-resume run 51925660919.

Records the platform-log-confirmed diagnosis of resumed run 51922194968
(existing audit-leg class AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED,
class_is_new=false: the team job succeeded all 12 steps and persisted 55facb66,
a complete audit-ready deliverable of 58 in-scope files; then the audit job
failed at step 5 Independent audit on provider free-usage quota with rc=1;
audit steps 6/7 and integrate were skipped, no audit gate, report or ref exists
and nothing was promoted), verifies the resumed snapshot deliverable by
committed-byte re-hash (no backfill was needed: all 785 top-level refs already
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
     "51925660919.json").read_bytes()).hexdigest()
ROOT = REPO / "state" / "evaluation.json"
LANE = REPO / "evaluation" / "state" / "evaluation.json"

SELF = 51925660919
RESUMED = 51922194968
PRIOR_RESUME = 51921296925
PRIOR_PRIOR_RESUME = 51916444765
SNAPSHOT = "55facb6601b845fca4d61a3b16fba30bc35bbac7"
PARENT_SNAPSHOT = "c65eb81434a2eb7007d6845b5796138c2b1b2dd1"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_REQUESTED = "opencode/x-preview-f-free"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"
FAILURE_CLASS = "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
AUDIT_LOG_SHA = "6a5580c5e9d482e164b469a3f215a46c1137865d487ebe8c1dd0c8b3321c143d"
ZIP_SHA = "9d14e9c65e66512ecc8cc7c1a72021e38c4acb204e17a9abdcde00d1a4761952"
RESIL_LOG_SHA = "16b6dcab3139c8d5bb29f22e18472d56f1beaccb3e989e731d08ad49f1e9751e"
RESUMED_RECORD_SHA = "9a31927cf8ee25a9ba330f09e56ccd34d09455452fbfd11abcc5cd267d258dc8"
RESUMED_REPORT_SHA = "328815939fa6d72b32971030454b00d4fc2301e6fb291470a9fac157bb088214"
RESUMED_GATE_SHA = "17a950194adeeb58c49cd8fdb1c57c1f6c04b09940ca3af8163e19e4f04a6c33"
PRIOR_RESUME_RECORD_SHA = "caf9d99aad4b3aa1c1e99e1978ee3958756d9f3d9fa6d68d77804cec81ed50c4"
QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]

STEP_TXT = [
    "0_resilience", "2_audit", "3_team",
    "audit_14_Post_Run_actions_checkout@v6", "audit_15_Complete_job",
    "audit_1_Set_up_job", "audit_2_Run_actions_checkout@v6",
    "audit_3_Checkout_accepted_base_and_mount_team",
    "audit_4_Install_Ox_OpenCode", "audit_5_Independent_audit",
    "audit_system",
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
    "team_6_Run_lane_cycle", "team_7_Validate_active_MVP_producer_state",
    "team_8_Clean_generated_junk", "team_9_Enforce_lane_write_scope",
    "team_system",
]

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51925660919.py",
    "evaluation/operational_resume_51925660919.py",
    "evaluation/state_update_51925660919.py",
    "tests/evaluation/test_operational_resume_51925660919.py",
    "reports/evaluation/OPERATIONAL_RESUME_51922194968_AUDIT_READY.md",
    f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_audit_step_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_resilience_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_audit_job_failed_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
    f"results/evaluation/orchestration/{SELF}_logs_{RESUMED}.zip.sha256",
    f"results/evaluation/orchestration/{SELF}_step_extract_manifest.json",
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
    f"Cycle {SELF} is an OPERATIONAL RESUME of the audit-leg-quota-failed run "
    f"{RESUMED} (snapshot {SNAPSHOT[:8]} == cycle/core/evaluation/"
    f"{RESUMED}/team; parent snapshot {PARENT_SNAPSHOT[:8]} == "
    f"cycle/core/evaluation/{PRIOR_RESUME}/team) and does NOT restart the "
    "lane. DIAGNOSIS (confirmed from committed platform log bytes under "
    f"results/evaluation/orchestration/{SELF}_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 18/18 checks): "
    f"run {RESUMED}'s team job SUCCEEDED all 12 steps (including Validate "
    "active MVP producer state, Enforce lane write scope and Persist team "
    f"snapshot) and persisted {SNAPSHOT[:8]} with 58 in-scope files on top of "
    f"parent snapshot {PARENT_SNAPSHOT[:8]}; that snapshot is a COMPLETE "
    "audit-ready deliverable of the prior operational resume (evidence record "
    f"{RESUMED_RECORD_SHA[:8]}..., audit-ready report {RESUMED_REPORT_SHA[:8]}..."
    f", real state-integrity gate {RESUMED_GATE_SHA[:8]}... 11/11 pass, lane "
    "suite 88 passed/1 skipped, own no-pytest shim 9 passed/0 failed, nested "
    "refs resolved, preflight SCOPE_CLEAN, state parity, 785 top-level refs "
    f"all resolving). Run {RESUMED}'s audit job FAILED at step 5 'Independent "
    f"audit': the model pool requested {MODEL_REQUESTED} and selected "
    f"{MODEL_SELECTED} (slot index 1), the provider returned 'Free usage "
    "limit reached', the OpenCode process exited rc=1 ('OpenCode failed "
    "without transient/auth signature (rc=1)') and the step ended with "
    "'Process completed with exit code 1' (audit step log sha256 "
    f"{AUDIT_LOG_SHA[:8]}..., 3702 bytes; run-level logs zip sha256 "
    f"{ZIP_SHA[:8]}...; job-level logs answered 401/403 so the run-level zip "
    "was used). Audit steps 6/7 (Enforce audit scope and read gate, Persist "
    "audit snapshot) and the integrate job were SKIPPED; no audit gate, "
    f"report or ref exists for {RESUMED} or {SELF} and nothing was promoted "
    f"(lab/evaluation == {ACCEPTED_BASE[:8]}). The resilience job succeeded "
    "and logged 'Operational recovery dispatched from snapshot "
    f"cycle/core/evaluation/{RESUMED}/team' (step sha256 "
    f"{RESIL_LOG_SHA[:8]}...). Classification {FAILURE_CLASS} is an EXISTING "
    "class (class_is_new=false; same provider quota rc-1 audit-leg class as "
    "51879788899, 51886336530, 51893327853, 51897005683, 51899528771, "
    "51900577527, 51901941982, 51903568090, 51921296925 and 51922194968), "
    "distinct from the team-leg classes TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_"
    "READ_ONLY_NO_REPO_WRITE and TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_"
    "PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED; not a model-quality "
    "finding, not an evidence failure, not a validation/write-scope failure, "
    "not a frozen-bar problem, not a human-gate decision; no producer work "
    "discarded. PRESERVATION AND VERIFICATION: no prior committed byte was "
    "modified and NO backfill was required (all 785 top-level refs on the "
    "resumed snapshot resolve; the real prestate state-integrity gate "
    f"results/evaluation/state_integrity_gate/{SELF}_prestate.json is "
    "ALL_CHECKS_PASS 11/11 with 0 failed). SNAPSHOT DELTA: "
    f"{ACCEPTED_BASE[:8]}..{SNAPSHOT[:8]} is 369 paths whose out-of-scope "
    "set is exactly the two quarantined producer-minted auditor-namespace "
    "paths (reports/audit/evaluation/CYCLE_51873947997.md and results/audit/"
    "evaluation/CYCLE_51873947997_GATE.json), preserved verbatim and never "
    "citable as an audit gate; parent delta is 58 all-in-scope files. V68 "
    "LANE DELIVERABLE verified by re-hash without re-derivation: item (1) "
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
    "serve verdict, no product measurement taken. TEST-ENVIRONMENT "
    "DISCLOSURE: pytest absent and not installed; lane suite ran its stdlib "
    "checks (88 passed / 1 skipped, pytest absent; record "
    f"results/evaluation/lane_suite/{SELF}.json), and the new test file was "
    "exercised under evaluation.no_pytest_runner. This run's genuine "
    "state-integrity gate record after state update and all writes is "
    f"results/evaluation/state_integrity_gate/{SELF}.json (produced by "
    "evaluation/state_integrity_gate.py; prestate is separate). Posture is "
    "fail-closed: packet_admitted/machine_gate_ready/human_gate_ready/"
    "ready_for_owner_session/owner_decision_required/accepted_as_evidence "
    "false; continue_recommended=false stands; accepted_run_id stays "
    "40258497460; direction_version 68; audit_status "
    "PENDING_INDEPENDENT_AUDIT; pending_independent_audit=true; cycle_status "
    "COMPLETE; github_run=proposed_run_id=SELF. Network use was the read-only "
    "GitHub evidence fetch recorded in the resume artifact."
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
        "accepted_base": ACCEPTED_BASE,
        "direction_version": 68,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": FAILURE_CLASS,
            "class_is_new": False,
            "platform_logs_available": True,
            "failing_step": "Independent audit (audit job step 5)",
            "provider_error": "Error: Free usage limit reached. Connect a "
                              "provider or subscribe to OpenCode Go to keep "
                              "going, or switch models.",
            "opencode_rc1": "OpenCode failed without transient/auth "
                            "signature (rc=1)",
            "step_exit": "Process completed with exit code 1",
            "model_pool_requested": MODEL_REQUESTED,
            "model_pool_selected": MODEL_SELECTED,
            "model_pool_slot_index": 1,
            "distinct_from_team_leg_classes": [
                "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE",
                "TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_PRODUCER_DELTA_"
                "PERSISTED_VALIDATION_SKIPPED",
            ],
            "team_job_conclusion": "success",
            "audit_job_conclusion": "failure",
            "audit_write_gate_step_skipped": True,
            "persist_audit_snapshot_step_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "producer_work_incomplete": False,
            "producer_work_complete_note": "the resumed snapshot is a "
                "complete audit-ready deliverable: evidence record 18/18, "
                "report, state update, real state-integrity gate 11/11, lane "
                "suite 88 passed/1 skipped, own shim 9/0, nested refs "
                "resolved, preflight SCOPE_CLEAN, all 785 top-level refs "
                "resolving. Only the independent audit leg died on provider "
                "quota.",
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
            "evidence_record_checks": "18/18",
            "evidence_record_sha256": SELF_RECORD_SHA,
        },
        "resumed_snapshot_verification": {
            "delta_paths_vs_accepted_base": 369,
            "out_of_scope": QUARANTINED,
            "delta_vs_parent_snapshot": 58,
            "parent_delta_all_in_scope": True,
            "state_mutated_by_producer": False,
            "frozen_edits_by_producer": False,
            "resumed_deliverable_verification": {
                "evidence_record": f"results/evaluation/operational_resume/{RESUMED}.json",
                "evidence_record_sha256": RESUMED_RECORD_SHA,
                "evidence_record_verdict":
                    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
                "evidence_record_checks": "18/18",
                "report": "reports/evaluation/"
                          "OPERATIONAL_RESUME_51921296925_AUDIT_READY.md",
                "report_sha256": RESUMED_REPORT_SHA,
                "state_integrity_gate":
                    "results/evaluation/state_integrity_gate/51922194968.json",
                "state_integrity_gate_sha256": RESUMED_GATE_SHA,
                "state_integrity_gate_verdict": "ALL_CHECKS_PASS 11/11",
                "lane_suite":
                    "results/evaluation/lane_suite/51922194968.json",
                "lane_suite_result": "88 passed / 1 skipped",
                "own_test_shim":
                    "results/evaluation/no_pytest_runner/"
                    "51922194968_operational_resume.json",
                "own_test_shim_result": "SHIM_PASS 9 passed / 0 failed",
                "item2_gate":
                    "results/evaluation/v68_item2_precondition_gate/"
                    "51922194968.json",
                "nested_refs":
                    "results/evaluation/orchestration/"
                    "51922194968_nested_evidence_refs.json",
                "preflight":
                    "results/evaluation/orchestration/"
                    "51922194968_preflight_final.json",
                "preflight_verdict": "SCOPE_CLEAN",
                "n_top_level_refs": 785,
                "all_top_level_refs_resolve": True,
                "backfill_needed_by_this_cycle": False,
            },
            "provenance_facts": [
                "step-log .txt extracts are byte-identical to the run-level "
                "logs zip step files (audit step sha256 6a5580c5... matches "
                "audit_step_raw.log_sha256; resilience step sha256 16b6dcab... "
                "matches resilience_raw.log_sha256; zip sha256 9d14e9c6...)",
                "job-level /actions/jobs/<id>/logs answered 401/403 for this "
                "checkout token; the run-level logs zip (200) was used and "
                "per-step files extracted from it (30 written, 0 collisions, "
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
                "results/evaluation/state_integrity_gate/"
                f"{SELF}_selfref_negative.json" "."
                " The subsequent invocation (self-ref now present) is the "
                "final 11/11 record.",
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
                "is internally consistent: state parity holds, 785/785 "
                "top-level refs resolve, prestate state-integrity gate 11/11 "
                "pass, nested refs guard NESTED_REFS_RESOLVED with 0 "
                "undisclosed unresolved refs (the two UNRESOLVED occurrences "
                "are the previously disclosed historical pointer "
                "results/evaluation/operational_resume/51911082237.json "
                "preserved verbatim in "
                "DISCLOSED_KNOWN_UNRESOLVABLE).",
            "prior_defects_preserved_verbatim": "prior run's disclosures "
                "(bogus hand-written 51916444765 gate preserved, historical "
                "51916444765 nested record disclosed, dangling pointer "
                "51911082237.json preserved) remain untouched in history.",
            "full_snapshot_integrity_claim": "the real instrument gate record "
                f"results/evaluation/state_integrity_gate/{SELF}.json is this "
                "cycle's state-integrity record; the prestate record "
                f"results/evaluation/state_integrity_gate/{SELF}_prestate.json "
                "is the real gate on the resumed snapshot before this state "
                "update.",
        },
        "prior_deliverable": {
            "prior_resume_record":
                f"results/evaluation/operational_resume/{RESUMED}.json",
            "prior_resume_record_sha256": RESUMED_RECORD_SHA,
            "prior_resume_report":
                "reports/evaluation/"
                "OPERATIONAL_RESUME_51921296925_AUDIT_READY.md",
            "prior_resume_report_sha256": RESUMED_REPORT_SHA,
            "prior_prior_resume_record_note": "run 51921296925 died on audit "
                "provider quota before writing its own record (no "
                "operational_resume/51921296925.json exists); the record of "
                "the resuming run is "
                "results/evaluation/operational_resume/51922194968.json",
            "prior_prior_prior_resume_record":
                f"results/evaluation/operational_resume/{PRIOR_PRIOR_RESUME}.json",
            "prior_prior_prior_resume_record_sha256":
                PRIOR_RESUME_RECORD_SHA,
            "report": "reports/evaluation/"
                      "OPERATIONAL_RESUME_51922194968_AUDIT_READY.md",
            "report_note": "reports are named after the run being resumed and "
                           "are written by the resuming cycle; the resumed "
                           "cycle 51922194968 died on audit provider quota "
                           "before its audit could complete, so this cycle "
                           "wrote OPERATIONAL_RESUME_51922194968_AUDIT_READY.md.",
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
            "own_test_shim_record":
                f"results/evaluation/no_pytest_runner/"
                f"{SELF}_operational_resume.json",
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
