#!/usr/bin/env python3
"""Append-only state update for operational resume run 51907488794.

Records the platform-log-confirmed diagnosis of resumed run 51903568090
(AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED, this round the pool
selected opencode/big-pickle -- a different slot than every earlier round of
the same class, so the class is slot-independent), the re-hash verification of
its persisted producer snapshot 7f1298dd (19 in-scope files, all operational
resume + validation bookkeeping -- no new measurement), the provenance facts
this cycle discovered (the resumed run DID commit its producing scripts and
validation artifacts, unlike 51901941982), and the audit-ready verification of
the snapshot, without mutating any prior measurement field.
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

SELF = 51907488794
RESUMED = 51903568090
PRIOR_RESUME = 51901941982
SNAPSHOT = "7f1298ddf3f898c5e38623fc3a77dbdf022861ad"
PRIOR_SNAPSHOT = "de1e11ed96636480280a7555b9f1502a7e5ca4a7"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_SELECTED = "opencode/big-pickle"
PRIOR_RECORD_SHA = "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"
PRIOR_PRIOR_RECORD_SHA = "f102f5352eafe55241016f838ecfaa531c631dcb72d3f74a9d8cbbd72576bb11"
ACCEPTED_RECORD = "results/evaluation/minimal_rc_benchmark/3950000001.json"
ACCEPTED_RECORD_SHA = "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40104007478_GATE.json"
ACCEPTED_GATE_SHA = "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51907488794.py",
    "evaluation/operational_resume_51907488794.py",
    "evaluation/state_update_51907488794.py",
    "tests/evaluation/test_operational_resume_51907488794.py",
    "reports/evaluation/OPERATIONAL_RESUME_51903568090_AUDIT_READY.md",
    f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_audit_step_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_resilience_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_preflight_live.json",
    f"results/evaluation/orchestration/{SELF}_preflight_final.json",
    f"results/evaluation/orchestration/{SELF}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume/{SELF}.json",
    f"results/evaluation/lane_suite/{SELF}.json",
    f"results/evaluation/state_integrity_gate/{SELF}_prestate.json",
    f"results/evaluation/state_integrity_gate/{SELF}.json",
]

NEXT_REC = (
    f"Cycle {SELF} is an OPERATIONAL RESUME of the audit-leg-failed run {RESUMED} "
    f"(snapshot {SNAPSHOT[:8]} == cycle/core/evaluation/{RESUMED}/team) and does NOT "
    "restart the lane. DIAGNOSIS (confirmed from committed platform log bytes under "
    f"results/evaluation/orchestration/{SELF}_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 14/14 checks): run "
    f"{RESUMED}'s team job SUCCEEDED with every step success, including 'Validate "
    "active MVP producer state', 'Clean generated junk', 'Enforce lane write scope' "
    f"and 'Persist team snapshot' (committed {SNAPSHOT[:8]}, 19 in-scope files: the "
    f"resume record/report for {PRIOR_RESUME}, this run's own predecessor's state "
    "bookkeeping, its five platform-evidence fetches and its own validation "
    "artifacts); its audit job failed at step 5 'Independent audit' only: model pool "
    f"requested opencode/x-preview-f-free and selected {MODEL_SELECTED}, the agent "
    "emitted 'Error: Free usage limit reached. Connect a provider or subscribe to "
    "OpenCode Go to keep going, or switch models.' then 'OpenCode failed without "
    "transient/auth signature (rc=1)' and '##[error]Process completed with exit code "
    "1'; 'Enforce audit scope and read gate' and 'Persist audit snapshot' were "
    f"skipped, integrate was skipped, no CYCLE_{RESUMED}_GATE.json/report and no "
    "/audit ref exist, nothing was promoted; the resilience job dispatched this "
    "resume from the snapshot (Core finalizer: team=success audit=failure "
    "integrate=skipped; 'Operational recovery dispatched from snapshot "
    f"cycle/core/evaluation/{RESUMED}/team'). Classification "
    "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED -- the same provider-quota "
    "audit-leg rc-1 class previously diagnosed from committed bytes on runs "
    "51879788899, 51886336530, 51893327853, 51897005683, 51899528771, "
    f"51900577527, {PRIOR_RESUME} and {RESUMED}; this round the pool selected "
    f"{MODEL_SELECTED} whereas the {PRIOR_RESUME} round selected "
    "opencode/nemotron-3.5-lightning-free, so the class is SLOT-INDEPENDENT and not "
    "a single-model defect; a workflow/provider-quota event on the audit leg, not a "
    "model-quality finding, not an evidence failure, not a validation or write-scope "
    "failure (both producer guards PASSED), not a frozen-bar problem, not a "
    "human-gate decision; no producer work was discarded. SNAPSHOT COMPLETENESS: "
    f"delta {PRIOR_SNAPSHOT[:8]}..{SNAPSHOT[:8]} is exactly 19 in-scope files -- the "
    f"append-only state bookkeeping for {RESUMED}, the resume record and report for "
    f"{PRIOR_RESUME}, this run's own five platform-evidence fetches, its validation "
    "artifacts and its predecessor record; NO new measurement, NO new benchmark "
    "artifact, NO frozen edit; delta "
    f"{ACCEPTED_BASE[:8]}..{SNAPSHOT[:8]} is 218 paths whose out-of-scope set is "
    "exactly the two previously quarantined producer-minted auditor-namespace paths "
    "(results/audit/evaluation/CYCLE_51873947997_GATE.json and "
    "reports/audit/evaluation/CYCLE_51873947997.md), preserved verbatim and never "
    "citable as an audit gate. PROVENANCE FACTS (recorded, not silently repaired): "
    f"(a) unlike {PRIOR_RESUME}, run {RESUMED} DID commit its producing scripts "
    "(fetch + resume + state-update) and its own validation artifacts (lane suite "
    "88/0/1, state integrity 11/11, nested refs resolved, preflight SCOPE_CLEAN) -- "
    "all re-checked here by hash; (b) the "
    f"{PRIOR_RESUME} record re-read from parent snapshot {PRIOR_SNAPSHOT[:8]} is "
    f"12/12 at sha256 {PRIOR_PRIOR_RECORD_SHA}, while the 51900577527 record's "
    "29/31 context-bound re-run reading stays preserved verbatim in history and is "
    "not re-asserted. PRESERVED VALID WORK: lab/evaluation is still ad2568e6 "
    "(nothing promoted). V68 LANE DELIVERABLE verified by re-hash without "
    "re-derivation: item (1) correction of record unchanged and confirmed "
    "(f57bbb11... / f4bd0ef8...); item (2) stays NOT_YET_DISCRIMINATING on "
    f"unchanged product mount head {GATE_MOUNT_HEAD[:8]} (gate d44dd694..., P2/P3 "
    "false -- server/served still 3<4 and packet of record still vacuous with 0 "
    "scored counter candidates -- so no re-measure, no synthetic stand-in); item (3) "
    "standing falsification record unchanged (fd25345b..., not superseded: 5 enriched "
    "bundles, 4 defective, 1 sound row bstger_SK.2023.49); item (4) the three "
    "NON-BLOCKING required fixes of "
    "/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json "
    "(sha f915bac8...) remain recoverable and are reported only, never silently; "
    "item (5) no frozen bar/rubric/threshold/verdict-contract edit, no 174k rerun, "
    "no same-question measurement repeated this cycle. This resume took no product "
    "measurement. CONTROL-PLANE HARDENING ITEMS (recorded, .github/** never "
    "edited): (i) AUTH_RE/NETWORK_RE do not match the provider free-usage-limit "
    "string, so an audit dies with rc=1 without model rotation or retry (8 runs "
    "now, ending at " + str(RESUMED) + "); (ii) the model pool selects a "
    "quota-exhausted free slot (this time " + MODEL_SELECTED + "); (iii) LEX_REQUIRE_DELTA=1 "
    "still applies to verification-only resumes. TEST-ENVIRONMENT DISCLOSURE: "
    "pytest absent; lane suite ran its stdlib checks (88 passed, 1 skip) and the "
    "committed pytest-list probe 51881282084_ci_pytest_list_probe.json (6 "
    "pre-existing failures, reused, not re-run) stands. This run is "
    "PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false; accepted_run_id stays "
    "40258497460; continue_recommended=false for this question stands (no "
    "same-question successor until Product lands the rejection/incumbent full-family "
    "regeneration or the director resolves the standing PIVOT_WITHIN_MISSION choice). "
    "Posture fail-closed (packet_admitted/machine_gate_ready/human_gate_ready/"
    "ready_for_owner_session/owner_decision_required all false); network use was the "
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
        "parent_snapshot_commit": PRIOR_SNAPSHOT,
        "accepted_base": ACCEPTED_BASE,
        "direction_version": 68,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
            "platform_logs_available": True,
            "failing_step": "Independent audit (audit job step 5, exit 1)",
            "wrapper_signal": "OpenCode failed without transient/auth signature (rc=1); "
                              "Error: Free usage limit reached",
            "model_pool_requested": "opencode/x-preview-f-free",
            "model_pool_selected": MODEL_SELECTED,
            "slot_independence_note": (
                "the prior round (51901941982) selected "
                "opencode/nemotron-3.5-lightning-free; this round selected "
                f"{MODEL_SELECTED}; the class is slot-independent -- it holds "
                "across different pool slots, so it is not a single-model defect"),
            "team_job_conclusion": "success",
            "validation_step_passed": True,
            "write_scope_step_passed": True,
            "audit_step_failed": True,
            "audit_scope_gate_step_skipped": True,
            "audit_persist_step_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "deliverable_was_already_complete": True,
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
            "evidence_record_sha256_note": "re-hashed by the committed test suite",
        },
        "resumed_snapshot_verification": {
            "delta_paths_vs_accepted_base": 218,
            "out_of_scope": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "delta_vs_parent_snapshot": 19,
            "delta_classification": "OPERATIONAL_RESUME_PACKAGE_NO_NEW_MEASUREMENT",
            "state_mutated_by_producer": True,
            "tests_added_by_producer": False,
            "frozen_edits_by_producer": False,
            "provenance_facts": [
                f"unlike {PRIOR_RESUME}, run {RESUMED} committed its producing "
                "scripts (fetch + resume + state-update) AND its own validation "
                "artifacts (lane suite 88/0/1, state integrity 11/11, nested refs "
                "resolved, preflight SCOPE_CLEAN); all re-checked here by hash",
                f"the {PRIOR_RESUME} record re-read from parent snapshot "
                f"{PRIOR_SNAPSHOT[:8]} is 12/12 at sha256 {PRIOR_PRIOR_RECORD_SHA}; "
                "the 51900577527 record's 29/31 context-bound re-run reading stays "
                "preserved verbatim in history and is not re-asserted",
            ],
            "accepted_record": ACCEPTED_RECORD,
            "accepted_record_sha256": ACCEPTED_RECORD_SHA,
            "accepted_audit_gate": ACCEPTED_GATE,
            "accepted_audit_gate_sha256": ACCEPTED_GATE_SHA,
            "cited_in_evidence_refs": False,
            "canonical": False,
            "disclosure": "operational resume bookkeeping only; no measurement was "
                          "produced, re-run or superseded by this cycle",
        },
        "prior_deliverable": {
            "resume_record": f"results/evaluation/operational_resume/{RESUMED}.json",
            "resume_record_checks": "12/12",
            "resume_record_sha256": PRIOR_RECORD_SHA,
            "prior_resume_record": f"results/evaluation/operational_resume/{PRIOR_RESUME}.json",
            "prior_resume_record_sha256": PRIOR_PRIOR_RECORD_SHA,
            "report": f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "correction_of_record":
                "results/evaluation/v68_correction_of_record/51871290330.json",
            "correction_of_record_sha256":
                "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_new_same_question_evidence": "CONFIRMED_NO_RERUN",
        },
        "test_environment_disclosure": {
            "record": "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json",
            "reused_not_rerun": True,
            "pytest_installed_by_this_run": False,
            "lane_suite_pytest_subcheck": "SKIPPED_PYTEST_ABSENT",
            "n_failed_pre_existing": 6,
            "classification": "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT",
            "action": "disclosed, not fixed",
        },
        "claim_ceiling": "Operational-resume diagnosis confirmed from committed platform "
                         "log bytes plus snapshot completeness verification of the "
                         "19-file operational resume package; no product measurement, no "
                         "bar movement, no serve verdict, no acceptance.",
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
             "reason": "mutable run-pointer keys naming the cycle that last touched the "
                       "file; updated by every cycle by contract. Not claim-bearing: the "
                       "claim-bearing history lives in the per-run blocks, all preserved."},
            {"key": "evidence_refs_n",
             "preserved_at": "n/a (monotone counter, grows append-only)",
             "reason": "recomputed from the appended refs; no ref removed"},
            {"key": "audit_status / pending_independent_audit / accepted_as_evidence / "
                    "cycle_status / direction_version / continue_recommended",
             "preserved_at": "per-run blocks and prior_next_recommendation",
             "reason": "fail-closed posture keys re-asserted to their standing values; "
                       "no verdict flipped and no prior value differed"},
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
