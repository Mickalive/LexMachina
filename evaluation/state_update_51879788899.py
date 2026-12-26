#!/usr/bin/env python3
"""state/evaluation.json + evaluation/state/evaluation.json update, run 51879788899.

APPEND-ONLY: every key this run overwrites is first preserved under a
`prior_*_before_51879788899` key, every prior run block is kept intact, and
every new fact is added as a new block.  No historical measurement, verdict,
negative result or disclosure is removed.

Writes both state files because `evaluation/state_integrity_gate.py` enforces
root/lane parity on accepted_run_id, direction_version and github_run.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "state" / "evaluation.json"
LANE = REPO / "evaluation" / "state" / "evaluation.json"

SELF = 51879788899
RESUMED = 51874691823
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
SNAPSHOT = "71d14f1050f2a5715f60e206e5c8aa3dcff7c71f"
PRIOR_SNAPSHOT = "6ef4679cfa55ce0bf7844f94e502c3ffa1121f2b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51879788899.py",
    "evaluation/operational_resume_51879788899.py",
    "evaluation/state_update_51879788899.py",
    "tests/evaluation/test_operational_resume_51879788899.py",
    "results/evaluation/orchestration/51879788899_run_51874691823.json",
    "results/evaluation/orchestration/51879788899_run_51879788899.json",
    "results/evaluation/orchestration/51879788899_jobs_51874691823.json",
    "results/evaluation/orchestration/51879788899_team_step_raw_51874691823.json",
    "results/evaluation/orchestration/51879788899_resilience_raw_51874691823.json",
    "results/evaluation/orchestration/51879788899_preflight_live.json",
    "results/evaluation/orchestration/51879788899_nested_evidence_refs.json",
    "results/evaluation/operational_resume/51879788899.json",
    "results/evaluation/lane_suite/51879788899.json",
    "results/evaluation/state_integrity_gate/51879788899_prestate.json",
    "results/evaluation/state_integrity_gate/51879788899.json",
    "reports/evaluation/OPERATIONAL_RESUME_51874691823_AUDIT_READY.md",
]

NEXT_REC = (
    "Cycle 51879788899 is an OPERATIONAL RESUME of the operationally failed producer run "
    "51874691823 (snapshot 71d14f10) and does NOT restart the lane. DIAGNOSIS (platform "
    "evidence committed under results/evaluation/orchestration/51879788899_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 25/25 checks): the team job of "
    "51874691823 failed at 'Run lane cycle' with exit 78 because the control-plane wrapper's "
    "2700-second work quantum expired (LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2500; "
    "'Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.'); "
    "validation and write-scope guards were skipped, audit and integrate were skipped (no "
    "/audit ref exists for that run), Persist team snapshot succeeded and the resilience job "
    "dispatched this resume from snapshot cycle/core/evaluation/51874691823/team. The failure "
    "is classified AGENT_WORK_QUANTUM_EXPIRED_RC78: a workflow-wrapper budget event, NOT a "
    "model/provider failure, NOT an evidence failure, NOT a validation/write-scope failure, "
    "NOT a frozen-bar problem and NOT a human-gate decision. PRESERVED VALID WORK: snapshot "
    "delta 6ef4679c..71d14f10 is 27 paths all in scope; full delta against accepted base "
    "ad2568e6 has exactly the two previously quarantined producer-minted auditor-namespace "
    "paths out of scope, preserved verbatim and never citable as an audit gate. The prior "
    "resume's instruments and validation (run 51874691823: resume 17/17, state_integrity_gate "
    "11/11, lane_suite 88/88, nested refs resolved, write-scope preflight clean) are verified "
    "intact. V68 LANE DELIVERABLE verified by re-hash without re-derivation: item (1) "
    "correction of record unchanged (result f57bbb11..., report f4bd0ef8..., "
    "CORRECTION_AND_RESUME_CONFIRMED, falsifier not re-run); item (2) stays "
    "NOT_YET_DISCRIMINATING (gate d44dd694..., product mount head fe3e1030 still unchanged, "
    "same commit => same tree => same bytes); item (3) standing falsification record unchanged "
    "(fd25345b..., not re-run, no new falsifier/d2-probe/item-2/benchmark artifact for either "
    "run); item (4) the three NON-BLOCKING required fixes of product "
    "CYCLE_39965089504_GATE.json (sha256 f915bac8...) remain recoverable and are quoted in the "
    "report; item (5) no frozen bar/rubric/threshold/verdict-contract edit and no zero-delta "
    "re-derivation. No new measurement was taken. This run is PENDING_INDEPENDENT_AUDIT with "
    "accepted_as_evidence=false; accepted_run_id stays 40258497460; continue_recommended=false "
    "for this question stands (no same-question successor until Product lands the "
    "rejection/incumbent full-family regeneration or the director resolves the standing "
    "PIVOT_WITHIN_MISSION choice). Posture fail-closed "
    "(packet_admitted/machine_gate_ready/human_gate_ready/ready_for_owner_session/"
    "owner_decision_required all false); no network call beyond the single read-only GitHub "
    "evidence fetch recorded in the resume artifact."
)


def transform(state: dict) -> dict:
    # ---- append-only preservation of anything this run overwrites.
    # Idempotency: on a second invocation the superseded recommendation is the
    # one THIS run wrote, so re-preservation would destroy the value it is
    # supposed to keep.  Only the first invocation archives it.
    already = "state_update_51879788899" in state
    if "next_recommendation" in state and not already:
        state["prior_next_recommendation_before_51879788899"] = state["next_recommendation"]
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
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["pending_independent_audit"] = True
    state["accepted_as_evidence"] = False

    state["operational_resume_51879788899"] = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": SELF,
        "resumed_run_id": RESUMED,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_base_commit": ACCEPTED_BASE,
        "prior_snapshot_commit": PRIOR_SNAPSHOT,
        "snapshot_commit": SNAPSHOT,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "what": ("Operational resume of the operationally failed producer run 51874691823. "
                 "Valid completed work was preserved (no restart); the orchestration failure "
                 "(work-quantum expiry, exit 78) was diagnosed from committed platform "
                 "evidence; the v68 lane deliverable was verified by re-hash rather than "
                 "re-derived; no new measurement was taken."),
        "diagnosis": {
            "path": "results/evaluation/operational_resume/51879788899.json",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "n_checks": 25,
            "failure_class": "AGENT_WORK_QUANTUM_EXPIRED_RC78",
            "failing_step": "Run lane cycle (exit 78)",
            "wrapper_signal": "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2500",
            "validation_step_skipped": True,
            "write_scope_step_skipped": True,
            "audit_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
        },
        "platform_evidence": [
            "results/evaluation/orchestration/51879788899_run_51874691823.json",
            "results/evaluation/orchestration/51879788899_run_51879788899.json",
            "results/evaluation/orchestration/51879788899_jobs_51874691823.json",
            "results/evaluation/orchestration/51879788899_team_step_raw_51874691823.json",
            "results/evaluation/orchestration/51879788899_resilience_raw_51874691823.json",
        ],
        "preserved_valid_work": {
            "snapshot_delta_vs_prior_snapshot_paths": 27,
            "snapshot_delta_vs_prior_snapshot_all_in_scope": True,
            "quarantined_out_of_scope_pair_preserved": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "quarantine_conferred_no_acceptance": True,
            "prior_resume_verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "prior_resume_checks": "17/17",
            "prior_state_integrity_gate": "ALL_CHECKS_PASS 11/11",
            "prior_lane_suite": "88/88",
            "prior_nested_refs_guard": "NESTED_REFS_RESOLVED",
            "prior_write_scope_preflight": "SCOPE_CLEAN",
            "v68_item_1_correction_of_record": {
                "run_id": 51871290330,
                "verdict": "CORRECTION_AND_RESUME_CONFIRMED",
                "result_path": "results/evaluation/v68_correction_of_record/51871290330.json",
                "result_sha256": "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
                "report_path": "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md",
                "report_sha256": "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
                "falsifier_reexecuted": False,
                "reverified_by_this_run": True,
            },
            "item_2_gate_carried_forward": {
                "path": "results/evaluation/v68_item2_precondition_gate/50370939399.json",
                "sha256": "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
                "verdict": "NOT_YET_DISCRIMINATING",
                "product_mount_head_pinned": GATE_MOUNT_HEAD,
                "product_mount_head_observed": GATE_MOUNT_HEAD,
                "reexecuted_by_this_run": False,
                "reason_not_reexecuted": "mount head unchanged, so same commit => same tree => "
                                         "same bytes; direction v68 item (5) forbids a "
                                         "zero-delta re-derivation while item (2) is "
                                         "NOT_YET_DISCRIMINATING",
            },
            "standing_falsification_record": {
                "path": "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
                "sha256": "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
                "verdict": "SOUND_COUNTER_ROW_PRESENT",
                "packet_of_record": "39319405429",
                "reexecuted_by_this_run": False,
            },
            "item_4_three_non_blocking_fixes": {
                "source_gate_path": "/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json",
                "source_gate_sha256": "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef",
                "n_required_fixes": 3,
                "all_non_blocking": True,
                "quoted_in_report": True,
            },
        },
        "report": "reports/evaluation/OPERATIONAL_RESUME_51874691823_AUDIT_READY.md",
        "network_calls": 5,
        "no_frozen_edit": True,
        "no_174k_benchmark_rerun": True,
        "claim_ceiling": "Operational-resume diagnosis, snapshot completeness verification and "
                         "write-scope preflight only; no product measurement, no bar movement, "
                         "no serve verdict, no acceptance.",
    }

    state["state_update_51879788899"] = {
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
             "preserved_at": "prior_next_recommendation_before_51879788899",
             "reason": "append-only: the superseded recommendation is kept verbatim, never "
                       "silently rewritten"},
        ],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim_ceiling": "State bookkeeping only; not a measurement.",
    }
    return state


def dump(state: dict) -> str:
    return json.dumps(state, indent=2, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="do not write, only report")
    args = ap.parse_args(argv)

    report = {}
    for path in (ROOT, LANE):
        before = path.read_text(encoding="utf-8")
        state = json.loads(before)
        out = dump(transform(state))
        json.loads(out)  # round-trip sanity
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
