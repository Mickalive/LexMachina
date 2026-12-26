#!/usr/bin/env python3
"""Append-only state update for operational resume run 51916444765.

Records the platform-log-confirmed diagnosis of resumed run 51911582052
(NEW class TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_PRODUCER_DELTA_PERSISTED_
VALIDATION_SKIPPED -- distinct from both standing classes), the snapshot chain
(snapshot c6704b3d != parent 35f19f378 because the resumed run DID commit 37
in-scope files before its rc-78 quantum expiry), the BACKFILL of the five
artifacts 51911582052 declared but never wrote (each disclosed as produced by
51916444765), the re-hash verification of the v68 ordered deliverable items
(1)-(5), the re-execution of the conditional item-(2) precondition gate
(NOT_YET_DISCRIMINATING, inputs unchanged), and the audit-ready verification
record 16/16 -- without mutating any prior measurement field.
Writes both state/evaluation.json and evaluation/state/evaluation.json.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "state" / "evaluation.json"
LANE = REPO / "evaluation" / "state" / "evaluation.json"

SELF = 51916444765
RESUMED = 51911582052
PRIOR_RESUME = 51911082237
PRIOR_PRIOR_RESUME = 51907488794
SNAPSHOT = "c6704b3dca6f4f3804df547f11c30858c2741da0"
PRIOR_SNAPSHOT = "35f19f378eb7abe96ceb6cfa928c2b90cd11dcfb"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_SELECTED = "opencode/mimo-v2.6-flash-free"
FAILURE_CLASS = ("TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_"
                 "PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED")
RESUMED_RECORD_SHA = "a981ed1d428f326fc7509c3ca10e740e1a9a11982b41523a36f543b7405a4afc"
PRIOR_RECORD_SHA = "5c27ac82b8aadc520e8c057256a892d95031232a160de0925163d5a8f8cedbfe"
PRIOR_PRIOR_RECORD_SHA = "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"
ACCEPTED_RECORD = "results/evaluation/minimal_rc_benchmark/3950000001.json"
ACCEPTED_RECORD_SHA = "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40104007478_GATE.json"
ACCEPTED_GATE_SHA = "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"

STEP_TXT = [
    "0_resilience", "3_team",
    "resilience_1_Set_up_job", "resilience_2_Run_actions_checkout@v6",
    "resilience_3_Recover_failed_chain_and_wake_supervisor",
    "resilience_6_Post_Run_actions_checkout@v6", "resilience_7_Complete_job",
    "resilience_system",
    "team_1_Set_up_job", "team_2_Run_actions_checkout@v6",
    "team_3_Validate_lane_and_initialize_working_base",
    "team_4_Mount_accepted_peer_evidence", "team_5_Install_Ox_OpenCode",
    "team_6_Run_lane_cycle", "team_8_Clean_generated_junk",
    "team_10_Persist_team_snapshot", "team_20_Post_Run_actions_checkout@v6",
    "team_21_Complete_job", "team_system",
]

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51916444765.py",
    "evaluation/operational_resume_51916444765.py",
    "evaluation/state_update_51916444765.py",
    "tests/evaluation/test_operational_resume_51916444765.py",
    "reports/evaluation/OPERATIONAL_RESUME_51911582052_AUDIT_READY.md",
    f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_team_step_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_resilience_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_audit_job_skipped_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
    f"results/evaluation/orchestration/{SELF}_logs_{RESUMED}.zip.sha256",
    f"results/evaluation/orchestration/{SELF}_step_extract_manifest.json",
    f"results/evaluation/orchestration/{SELF}_preflight_final.json",
    f"results/evaluation/orchestration/{SELF}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume/{SELF}.json",
    f"results/evaluation/v68_item2_precondition_gate/{SELF}.json",
    f"results/evaluation/lane_suite/{SELF}.json",
    f"results/evaluation/state_integrity_gate/{SELF}.json",
    f"results/evaluation/no_pytest_runner/{SELF}_operational_resume.json",
] + [f"results/evaluation/orchestration/{SELF}_{n}.txt"
     for n in STEP_TXT]

NEXT_REC = (
    f"Cycle {SELF} is an OPERATIONAL RESUME of the quantum-failed run "
    f"{RESUMED} (snapshot {SNAPSHOT[:8]} == cycle/core/evaluation/"
    f"{RESUMED}/team; parent snapshot {PRIOR_SNAPSHOT[:8]} == "
    f"cycle/core/evaluation/{PRIOR_RESUME}/team; HEAD == {SNAPSHOT[:8]}) "
    "and does NOT restart the lane. DIAGNOSIS (confirmed from committed "
    "platform log bytes under "
    f"results/evaluation/orchestration/{SELF}_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 16/16 checks): "
    f"run {RESUMED}'s team job FAILED at step 6 'Run lane cycle' with rc 78 "
    "'##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2548' then "
    "'##[error]Process completed with exit code 78' (needle at byte offset "
    "432307 of the 432550-byte step log, verbatim slice, step log sha256 "
    "3c991838..., zip sha256 a9535cca...); consequently step 7 'Validate "
    "active MVP producer state' and step 9 'Enforce lane write scope' were "
    "SKIPPED while step 8 'Clean generated junk' and step 10 'Persist team "
    "snapshot' SUCCEEDED -- the resumed run HAD committed durable delta "
    f"({SNAPSHOT[:8]}, 37 in-scope files) before expiring, so this class is "
    "NOT the rc-67 zero-delta class; the audit and integrate jobs never ran "
    "(needs.team != success), no CYCLE_"
    f"{RESUMED}_GATE.json/report and no /audit ref exist, nothing was "
    "promoted; the resilience job dispatched this resume ('Operational "
    "recovery dispatched from snapshot cycle/core/evaluation/"
    f"{RESUMED}/team'). Classification {FAILURE_CLASS} -- a NEW class, "
    "distinct from AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED "
    "(audit leg, rc 1, provider quota string) and from "
    "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE (team leg, "
    "rc 67, no repository write): this round the failure is on the TEAM leg "
    "with rc 78 (45-minute wrapper wall-clock quantum), the pool requested "
    "opencode/x-preview-f-free and selected "
    f"{MODEL_SELECTED} (slot index 0), and the agent DID write repository "
    "bytes but ran out of budget before writing its report -- so five "
    "evidence_refs it had declared in state/evaluation.json had no file on "
    "disk and the lane's own state-integrity gate failed on that snapshot "
    "(evidence_refs_resolve on both state files, 2/11). BACKFILL (each "
    "disclosed as produced by this run, never passed off as the resumed "
    "run's own output; no prior committed byte modified): "
    "reports/evaluation/OPERATIONAL_RESUME_51911082237_AUDIT_READY.md, "
    "results/evaluation/orchestration/51911582052_preflight_final.json "
    "(SCOPE_CLEAN), .../51911582052_nested_evidence_refs.json "
    "(NESTED_REFS_RESOLVED), "
    "results/evaluation/state_integrity_gate/51911582052.json "
    "(ALL_CHECKS_PASS 11/11), "
    "results/evaluation/no_pytest_runner/51911582052_operational_resume.json "
    "(the resumed run's test file's FIRST execution: 9 passed / 2 failed, "
    "both failures pre-existing and disclosed -- a derived matching_lines "
    "gap in its committed resilience record whose string is present in the "
    "byte-identical step extract, and a stale head==35f19f378 assertion "
    "that its own commit made false by construction). SNAPSHOT "
    "COMPLETENESS: delta "
    f"{ACCEPTED_BASE[:8]}..{SNAPSHOT[:8]} is 270 paths whose out-of-scope "
    "set is exactly the two previously quarantined producer-minted "
    "auditor-namespace paths (results/audit/evaluation/"
    "CYCLE_51873947997_GATE.json and reports/audit/evaluation/"
    "CYCLE_51873947997.md), preserved verbatim and never citable as an "
    "audit gate. PROVENANCE FACTS: (a) the step-log .txt extracts in "
    f"results/evaluation/orchestration/{SELF}_*.txt are byte-identical to "
    "the corresponding step files of the run-level logs zip (team step "
    "verified: sha256 3c991838... == team_step_raw.log_sha256; zip sha256 "
    "a9535cca...); (b) job-level /actions/jobs/<id>/logs answered 401/403 "
    "for this checkout token, so the run-level logs zip was used; (c) the "
    f"resumed run's v1 item-(2) gate attempt (C8 INTEGRITY_FAILURE) remains "
    f"preserved as {RESUMED}_v1_INTEGRITY_FAILURE_C8.json, and the current "
    "committed instrument (v3, schema /3) was re-executed this run clean. "
    "V68 LANE DELIVERABLE verified by re-hash without re-derivation: item "
    "(1) correction of record unchanged and confirmed (f57bbb11... / "
    "f4bd0ef8...); item (2) stays NOT_YET_DISCRIMINATING on unchanged "
    f"product mount head {GATE_MOUNT_HEAD[:8]} (gate re-executed this run, "
    "P1 true / P2 false / P3 false -- server/served still 3<4 and the packet "
    "of record still vacuous with 0 scored counter candidates -- so no "
    "re-measure, no synthetic stand-in, standing falsification never re-run "
    "by the gate); item (3) standing falsification record unchanged "
    "(fd25345b..., not superseded: 5 enriched bundles, 4 defective, 1 sound "
    "row bstger_SK.2023.49, never re-executed by this resume); item (4) the "
    "three NON-BLOCKING required fixes of /tmp/lex_accepted/product/results/"
    "audit/product/CYCLE_39965089504_GATE.json (sha f915bac8...) remain "
    "recoverable and are reported only, never silently; item (5) no frozen "
    "bar/rubric/threshold/verdict-contract edit, no 174k rerun, no "
    "same-question measurement repeated this cycle. This resume took no "
    "product measurement. CONTROL-PLANE GAP (recorded, .github/** never "
    "edited): a rc-78 quantum expiry at team step 6 skips steps 7 and 9 and "
    "kills the audit/integrate legs even though the producer's delta "
    "persisted -- a resume from such a snapshot must backfill the declared "
    "refs (as this cycle did) or the snapshot stays gate-failing. "
    "TEST-ENVIRONMENT DISCLOSURE: pytest absent; the lane suite ran its "
    "stdlib checks (88 passed / 1 skipped) and the committed pytest-list "
    "probe 51881282084 (6 pre-existing failures, reused, not re-run) stands. "
    "This run is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false; "
    "accepted_run_id stays 40258497460; continue_recommended=false for this "
    "question stands (no same-question successor until Product lands the "
    "rejection/incumbent full-family regeneration or the director resolves "
    "the standing PIVOT_WITHIN_MISSION choice). Posture fail-closed "
    "(packet_admitted/machine_gate_ready/human_gate_ready/"
    "ready_for_owner_session/owner_decision_required all false); network use "
    "was the read-only GitHub evidence fetch recorded in the resume artifact."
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
        "parent_snapshot_commit": PRIOR_SNAPSHOT,
        "accepted_base": ACCEPTED_BASE,
        "direction_version": 68,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": FAILURE_CLASS,
            "class_is_new": True,
            "platform_logs_available": True,
            "failing_step": "Run lane cycle (team job step 6, exit 78)",
            "wrapper_signal": "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 "
                              "pid=2548; ##[error]Process completed with exit "
                              "code 78",
            "model_pool_requested": "opencode/x-preview-f-free",
            "model_pool_selected": MODEL_SELECTED,
            "distinct_from_prior_classes": [
                "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED -- "
                "audit-leg rc 1 with a provider quota string",
                "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE "
                "-- team-leg rc 67 with no repository write",
            ],
            "team_job_conclusion": "failure",
            "validation_step_skipped": True,
            "write_scope_step_skipped": True,
            "persist_step_succeeded_with_new_commit": True,
            "audit_job_never_ran": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "producer_work_incomplete": True,
            "incomplete_because": "45-minute wrapper quantum expired "
                                  "mid-report; 5 declared evidence_refs "
                                  "never written, backfilled by this run",
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
            "evidence_record_checks": "16/16",
            "evidence_record_sha256_note": "re-hashed by the committed test suite",
        },
        "backfill": {
            "declared_missing_by": RESUMED,
            "produced_by": SELF,
            "artifacts": [
                "reports/evaluation/OPERATIONAL_RESUME_51911082237_AUDIT_READY.md",
                "results/evaluation/orchestration/51911582052_preflight_final.json",
                "results/evaluation/orchestration/51911582052_nested_evidence_refs.json",
                "results/evaluation/state_integrity_gate/51911582052.json",
                "results/evaluation/no_pytest_runner/51911582052_operational_resume.json",
            ],
            "prior_committed_bytes_modified": False,
            "resumed_run_test_first_execution": "9 passed / 2 failed, both "
                                                "failures pre-existing and "
                                                "disclosed, not repaired",
        },
        "resumed_snapshot_verification": {
            "delta_paths_vs_accepted_base": 270,
            "out_of_scope": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "delta_vs_parent_snapshot": 37,
            "delta_classification": "PRODUCER_DELTA_PERSISTED_THEN_QUANTUM_EXPIRED",
            "state_mutated_by_producer": True,
            "tests_added_by_producer": True,
            "frozen_edits_by_producer": False,
            "provenance_facts": [
                "step-log .txt extracts are byte-identical to the run-level "
                "logs zip step files (team step sha256 3c991838... matches "
                "team_step_raw.log_sha256; zip sha256 a9535cca...)",
                "job-level /actions/jobs/<id>/logs answered 401/403 for "
                "this checkout token; the run-level logs zip (200) was used "
                "and per-step files extracted from it (19 written, 0 "
                "collisions, manifest "
                f"{SELF}_step_extract_manifest.json)",
                f"the resumed run's v1 item-(2) gate attempt (C8 "
                "INTEGRITY_FAILURE) remains preserved as "
                f"{RESUMED}_v1_INTEGRITY_FAILURE_C8.json; the current "
                "committed instrument v3 was re-executed this run clean",
            ],
            "accepted_record": ACCEPTED_RECORD,
            "accepted_record_sha256": ACCEPTED_RECORD_SHA,
            "accepted_audit_gate": ACCEPTED_GATE,
            "accepted_audit_gate_sha256": ACCEPTED_GATE_SHA,
            "cited_in_evidence_refs": False,
            "canonical": False,
            "disclosure": "operational resume bookkeeping only; no "
                          "measurement was produced, re-run or superseded by "
                          "this cycle",
        },
        "prior_deliverable": {
            "resume_record": f"results/evaluation/operational_resume/{RESUMED}.json",
            "resume_record_checks": "15/15",
            "resume_record_sha256": RESUMED_RECORD_SHA,
            "prior_resume_record": f"results/evaluation/operational_resume/{PRIOR_RESUME}.json",
            "prior_resume_record_checks": "14/14",
            "prior_resume_record_sha256": PRIOR_RECORD_SHA,
            "prior_prior_resume_record": f"results/evaluation/operational_resume/{PRIOR_PRIOR_RESUME}.json",
            "prior_prior_resume_record_checks": "12/12",
            "prior_prior_resume_record_sha256": PRIOR_PRIOR_RECORD_SHA,
            "report": f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
            "report_note": "reports are named after the run being resumed and "
                           "are written by the resuming cycle; the prior cycle "
                           f"({RESUMED}) died at the rc-78 quantum before "
                           "writing its report, so this cycle wrote both "
                           f"OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md and "
                           f"the backfilled OPERATIONAL_RESUME_{PRIOR_RESUME}_"
                           "AUDIT_READY.md",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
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
            "n_failed_pre_existing": 6,
            "classification": "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT",
            "action": "disclosed, not fixed",
        },
        "claim_ceiling": "Operational-resume diagnosis confirmed from "
                         "committed platform log bytes plus backfill of the "
                         "resumed run's five missing artifacts (disclosed), "
                         "snapshot completeness and v68 deliverable re-hash "
                         "verification; no product measurement, no bar "
                         "movement, no serve verdict, no acceptance.",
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
             "reason": "append-only: the superseded recommendation is kept verbatim"},
            {"key": "github_run / proposed_run_id",
             "preserved_at": f"prior_github_run_before_{SELF} / prior_proposed_run_id_before_{SELF}",
             "reason": "mutable run-pointer keys naming the cycle that last touched "
                       "the file; updated by every cycle by contract. Not "
                       "claim-bearing: the claim-bearing history lives in the "
                       "per-run blocks, all preserved."},
            {"key": "evidence_refs_n",
             "preserved_at": "n/a (monotone counter, grows append-only)",
             "reason": "recomputed from the appended refs; no ref removed"},
            {"key": "audit_status / pending_independent_audit / "
                    "accepted_as_evidence / cycle_status / direction_version / "
                    "continue_recommended",
             "preserved_at": "per-run blocks and prior_next_recommendation",
             "reason": "fail-closed posture keys re-asserted to their standing "
                       "values; no verdict flipped and no prior value differed"},
        ],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
    print(json.dumps({"verdict": "STATE_UPDATED" if not args.check else "STATE_CHECK",
                      "files": report}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
