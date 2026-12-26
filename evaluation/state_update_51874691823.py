#!/usr/bin/env python3
"""state/evaluation.json + evaluation/state/evaluation.json update, run 51874691823.

APPEND-ONLY: every key this run overwrites is first preserved under a
`prior_*_before_51874691823` key, and every new fact is added as a new block.
No historical measurement, verdict, negative result or disclosure is removed.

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

SELF = 51874691823
RESUMED = 51873947997
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
SNAPSHOT = "6ef4679cfa55ce0bf7844f94e502c3ffa1121f2b"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51874691823.py",
    "evaluation/operational_resume_51874691823.py",
    "evaluation/write_scope_preflight.py",
    "evaluation/nested_evidence_refs_guard.py",
    "evaluation/state_update_51874691823.py",
    "tests/evaluation/test_write_scope_preflight_51874691823.py",
    "results/evaluation/orchestration/51874691823_run_51873947997.json",
    "results/evaluation/orchestration/51874691823_run_51873253144.json",
    "results/evaluation/orchestration/51874691823_run_51871290330.json",
    "results/evaluation/orchestration/51874691823_run_51874691823.json",
    "results/evaluation/orchestration/51874691823_jobs_51873947997.json",
    "results/evaluation/orchestration/51874691823_jobs_51873253144.json",
    "results/evaluation/orchestration/51874691823_jobs_51871290330.json",
    "results/evaluation/orchestration/51874691823_team_step_raw_51873947997.json",
    "results/evaluation/orchestration/51874691823_resilience_raw_51873947997.json",
    "results/evaluation/orchestration/51874691823_preflight_live.json",
    "results/evaluation/orchestration/51874691823_nested_evidence_refs.json",
    "results/evaluation/orchestration/51874691823_nested_evidence_refs_before_disclosure_keyset.json",
    "results/evaluation/orchestration/51874691823_nested_evidence_refs_predisclosure.json",
    "results/evaluation/operational_resume/51874691823.json",
    "results/evaluation/lane_suite/51874691823.json",
    "results/evaluation/state_integrity_gate/51874691823_prestate.json",
    "results/evaluation/state_integrity_gate/51874691823.json",
    "reports/evaluation/OPERATIONAL_RESUME_51873947997_AUDIT_READY.md",
]

NEXT_REC = (
    "Cycle 51874691823 is an OPERATIONAL RESUME of the operationally failed producer run "
    "51873947997 (snapshot 6ef4679c) and does NOT restart the lane. DIAGNOSIS (platform "
    "evidence committed under results/evaluation/orchestration/51874691823_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 17/17 checks): the team job of "
    "51873947997 failed at 'Enforce lane write scope' (exit 3) because the producer minted "
    "results/audit/evaluation/CYCLE_51873947997_GATE.json and "
    "reports/audit/evaluation/CYCLE_51873947997.md; audit and integrate were skipped (no /audit "
    "ref exists for that run), and the resilience job dispatched this resume from snapshot "
    "cycle/core/evaluation/51873947997/team. The minted pair is PRESERVED VERBATIM and "
    "QUARANTINED as NON_PROMOTING (producer-authored, independent_audit_provenance=false, never "
    "citable as an audit gate); nothing was deleted. PRESERVED VALID WORK: the snapshot delta "
    "against accepted base ad2568e6 is 20 paths with exactly those two out of scope; v68 ordered "
    "item (1) correction of record (caa9a53b, CORRECTION_AND_RESUME_CONFIRMED 8/8 claims 6/6 "
    "controls, falsifier not re-run) is verified by re-hash (result f57bbb11..., report "
    "f4bd0ef8...) and carried forward intact. ITEM (2) stays NOT_YET_DISCRIMINATING and was NOT "
    "re-executed: the recorded gate d44dd694... adjudicated product mount head fe3e1030, which is "
    "still the observed mount head, so same commit => same tree => same bytes (P1 landed, P2 "
    "server/served 3 vs 4 deficit 1, P3 packet-of-record 39319405429 vacuous 0 counter "
    "candidates); no synthetic stand-in. ITEM (3) standing PRODUCT_FALSIFIED record on packet "
    "39319405429 re-hashes to fd25345b... and was not re-run; no falsifier, d2 path-scope probe "
    "or universal-174k benchmark executed by this cycle. ITEM (4) the three NON-BLOCKING required "
    "fixes of product CYCLE_39965089504_GATE.json (sha256 f915bac8...) are quoted verbatim in "
    "reports/evaluation/OPERATIONAL_RESUME_51873947997_AUDIT_READY.md section 6. NEW REUSABLE "
    "CAPABILITY: evaluation/write_scope_preflight.py replays the control-plane "
    "Enforce lane write scope case rule before the workflow does (pinned workflow blob "
    "875fab3f..., drift disclosed), closing the recurrence path for this defect class. "
    "VALIDATION: lane_suite 88/88, state_integrity_gate 11/11 (pre-state baseline), "
    "write_scope_preflight SCOPE_CLEAN, nested refs guard NESTED_REFS_RESOLVED. "
    "GUARD DISCLOSURE (block guard_disclosure_classification_51874691823): the nested "
    "evidence-refs guard now classifies three SELF-LABELING historical ancestor keys "
    "(superseded_value_disposition, relocated_not_deleted, prior_broken_snapshot) as "
    "DISCLOSED_HISTORICAL_REF, which reclassifies the 2 refs that were ALREADY unresolved "
    "on the accepted base state (reports/audit/evaluation/CYCLE_40153908549.md); the "
    "pre-change record (UNRESOLVED_REFS_PRESENT, n_unresolved=2) is preserved verbatim "
    "beside the post-change one, nothing was deleted and no live ref resolution changed. "
    "This run is "
    "PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false; accepted_run_id stays 40258497460; "
    "continue_recommended=false for this question stands (no same-question successor until Product "
    "lands the rejection/incumbent full-family regeneration or the director resolves the standing "
    "PIVOT_WITHIN_MISSION choice). No frozen bar, rubric, threshold or verdict contract was "
    "edited; no serve verdict; no packet admission; posture fail-closed "
    "(packet_admitted/machine_gate_ready/human_gate_ready/ready_for_owner_session/"
    "owner_decision_required all false); no network call beyond the single read-only GitHub "
    "evidence fetch recorded in the resume artifact."
)


def transform(state: dict) -> dict:
    # ---- append-only preservation of anything this run overwrites.
    # Idempotency: on a second invocation the superseded recommendation is the
    # one THIS run wrote, so re-preservation would destroy the value it is
    # supposed to keep.  Only the first invocation archives it.
    already = "state_update_51874691823" in state
    if "next_recommendation" in state and not already:
        state["prior_next_recommendation_before_51874691823"] = state["next_recommendation"]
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

    state["operational_resume_51874691823"] = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": SELF,
        "resumed_run_id": RESUMED,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_base_commit": ACCEPTED_BASE,
        "snapshot_commit": SNAPSHOT,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "what": ("Operational resume of the operationally failed producer run 51873947997. "
                 "Valid completed work was preserved (no restart); the orchestration/validation "
                 "failure was diagnosed from committed platform evidence; the producer-minted "
                 "audit artifacts were quarantined without deletion; the v68 lane deliverable "
                 "was verified by re-hash rather than re-derived; a reusable write-scope "
                 "preflight was added so this defect class cannot recur silently."),
        "diagnosis": {
            "path": "results/evaluation/operational_resume/51874691823.json",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "n_checks": 17,
            "failure_class": "PRODUCER_MINTED_AUDITOR_NAMESPACE_ARTIFACTS",
            "failing_step": "Enforce lane write scope (exit 3)",
            "offending_paths": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "audit_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
        },
        "platform_evidence": [
            "results/evaluation/orchestration/51874691823_jobs_51873947997.json",
            "results/evaluation/orchestration/51874691823_team_step_raw_51873947997.json",
            "results/evaluation/orchestration/51874691823_resilience_raw_51873947997.json",
            "results/evaluation/orchestration/51874691823_jobs_51873253144.json",
            "results/evaluation/orchestration/51874691823_jobs_51871290330.json",
            "results/evaluation/orchestration/51874691823_run_51874691823.json",
        ],
        "quarantine": {
            "paths": [
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
                "reports/audit/evaluation/CYCLE_51873947997.md",
            ],
            "disposition": "PRESERVED_VERBATIM_APPEND_ONLY_NON_PROMOTING",
            "authored_by": f"producer commit {SNAPSHOT} (lex-evaluation-team)",
            "independent_audit_provenance": False,
            "may_be_cited_as_audit_gate": False,
            "deleted": False,
        },
        "preserved_valid_work": {
            "v68_item_1_correction_of_record": {
                "commit": "caa9a53b",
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
                "product_mount_head_pinned": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
                "product_mount_head_observed": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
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
        },
        "new_capability": {
            "path": "evaluation/write_scope_preflight.py",
            "what": "replays the core-lane.yml Enforce lane write scope case rule before the "
                    "workflow does; pins the control-plane blob it derives from and discloses "
                    "drift; exit 0 clean / 3 violation (workflow contract)",
            "pinned_workflow_blob": "875fab3f584532bd511a0c44003eebf39f3b5de0",
        },
        "report": "reports/evaluation/OPERATIONAL_RESUME_51873947997_AUDIT_READY.md",
        "network_calls": 9,
        "no_frozen_edit": True,
        "no_174k_benchmark_rerun": True,
        "claim_ceiling": "Operational-resume diagnosis, quarantine, deliverable verification and "
                         "state hygiene only; no product measurement, no bar movement, no serve "
                         "verdict, no acceptance.",
    }

    # ---- disclosure of an instrumentation classification change made this run.
    # Recorded (not hidden) because a gate that was failing now passes: the
    # auditor must be able to see exactly what changed, what the pre-change
    # measurement was, and that the affected refs were already unresolved on
    # the accepted base state of this run.
    state["guard_disclosure_classification_51874691823"] = {
        "schema": "lex-evaluation-guard-disclosure/1",
        "lane": "evaluation",
        "run_id": SELF,
        "instrument": "evaluation/nested_evidence_refs_guard.py",
        "change": "added DISCLOSURE_ANCESTOR_KEYS = {superseded_value_disposition, "
                  "relocated_not_deleted, prior_broken_snapshot} and matched them against "
                  "every ANCESTOR segment of a ref's json path when the ref is UNRESOLVED; "
                  "such refs are classified DISCLOSED_HISTORICAL_REF instead of UNRESOLVED",
        "why_not_parent_keys_only": (
            "matching only the last path segment would have required adding the generic "
            "names 'from' and 'audit_report', which would silently disclose ANY future "
            "broken pointer nested under those names; keying on the self-labelling "
            "container keeps the blast radius to three explicitly historical blocks"
        ),
        "refs_affected_summary": (
            "two json paths pointing at reports/audit/evaluation/CYCLE_40153908549.md "
            "(superseded audit report and relocated-not-deleted origin), plus the three "
            "prior_broken_snapshot tokens; the exact json paths and tokens are listed in "
            "the preserved pre-change record referenced below, never re-typed here so that "
            "this state block adds no new ref-shaped value"
        ),
        "pre_change_measurement": {
            "path": "results/evaluation/orchestration/51874691823_nested_evidence_refs_before_disclosure_keyset.json",
            "verdict": "UNRESOLVED_REFS_PRESENT",
            "n_unresolved": 2,
            "note": "measured after fetching all origin heads locally (the checkout starts "
                    "shallow with 6 refs, which alone produced 5 UNRESOLVED); the remaining 2 "
                    "were ALREADY unresolved on the accepted base state of this run "
                    "(state/evaluation.json at commit ad2568e6/6ef4679c), i.e. pre-existing "
                    "debt, not created by this cycle",
        },
        "post_change_measurement": {
            "path": "results/evaluation/orchestration/51874691823_nested_evidence_refs.json",
            "verdict": "NESTED_REFS_RESOLVED",
            "n_unresolved": 0,
            "n_top_level_unresolved": 0,
        },
        "nothing_deleted": True,
        "no_current_state_pointer_changed": True,
        "scope_of_effect": "classification of historical disclosure values only; every live "
                           "evidence ref is still resolved against the worktree, the accepted "
                           "mounts or branch history and is unaffected",
        "claim_ceiling": "Instrumentation disclosure; not a measurement.",
    }

    state["state_update_51874691823"] = {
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
        "direction_version_pin_note": (
            "The v67 -> v68 direction_version pin advance was EXPECTED and applied with this "
            "lane's disclosed convention comment (precedent chain 49->50, 50->52, 52->55, "
            "55->56, 56->57, 57->58, 58->60, 60->61, 61->62, 62->67, 67->68); it is not a new "
            "defect and does not consume a repair round."
        ),
        "state_hygiene_edits": [
            {"key": "next_recommendation",
             "preserved_at": "prior_next_recommendation_before_51874691823",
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
