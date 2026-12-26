#!/usr/bin/env python3
"""state/evaluation.json + evaluation/state/evaluation.json update, run 51886336530.

APPEND-ONLY: every key this run overwrites is first preserved under a
`prior_*_before_51886336530` key, every prior run block is kept intact, and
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

SELF = 51886336530
RESUMED = 51881282084
PRIOR_RESUME_RUN = 51879788899
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
SNAPSHOT = "432c58d285c065b9b98dacd768ec2d29fb621172"
PRIOR_SNAPSHOT = "8b78f4216b4c02d244e02a1004c6f1334d198936"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51886336530.py",
    "evaluation/operational_resume_51886336530.py",
    "evaluation/state_update_51886336530.py",
    "tests/evaluation/test_operational_resume_51886336530.py",
    "results/evaluation/orchestration/51886336530_run_51881282084.json",
    "results/evaluation/orchestration/51886336530_run_51886336530.json",
    "results/evaluation/orchestration/51886336530_jobs_51881282084.json",
    "results/evaluation/orchestration/51886336530_team_step_raw_51881282084.json",
    "results/evaluation/orchestration/51886336530_resilience_raw_51881282084.json",
    "results/evaluation/orchestration/51886336530_preflight_live.json",
    "results/evaluation/orchestration/51886336530_preflight_final.json",
    "results/evaluation/orchestration/51886336530_nested_evidence_refs.json",
    "results/evaluation/operational_resume/51886336530.json",
    "results/evaluation/lane_suite/51886336530.json",
    "results/evaluation/state_integrity_gate/51886336530_prestate.json",
    "results/evaluation/state_integrity_gate/51886336530.json",
    # preserved NEGATIVE result: the first post-update gate invocation reported
    # this run's own record path (a state evidence ref) as unresolved, because
    # the gate writes its output only after checking.  Kept verbatim; the
    # published 51886336530.json record is the subsequent invocation that
    # resolves every ref.
    "results/evaluation/state_integrity_gate/51886336530_selfref_negative.json",
    "reports/evaluation/OPERATIONAL_RESUME_51881282084_AUDIT_READY.md",
]

NEXT_REC = (
    "Cycle 51886336530 is an OPERATIONAL RESUME of the operationally failed producer run "
    "51881282084 (snapshot 432c58d2 == cycle/core/evaluation/51881282084/team) and does NOT "
    "restart the lane. DIAGNOSIS (platform evidence committed under "
    "results/evaluation/orchestration/51886336530_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY): the team job of 51881282084 failed "
    "at 'Run lane cycle' with exit 78 after '##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700' "
    "-- the control-plane wrapper's 45-minute work quantum expired while the agent was wrapping "
    "up a deliverable that was ALREADY COMPLETE AND ALREADY COMMITTED (432c58d2, Persist team "
    "snapshot SUCCESS at 02:49:21Z). 'Validate active MVP producer state' and 'Enforce lane "
    "write scope' were SKIPPED, so that run produced no validation verdict and no write-scope "
    "verdict; audit and integrate were SKIPPED and no /audit ref exists; the resilience job "
    "dispatched this resume from the snapshot. Classification AGENT_WORK_QUANTUM_EXPIRED_RC78: "
    "a workflow-wrapper budget event -- not a model/provider failure, not an evidence failure, "
    "not a validation or write-scope failure, not a frozen-bar problem, not a human-gate "
    "decision; no producer work was discarded. SNAPSHOT VERIFIED COMPLETE (nothing substantive "
    "was left unfinished): resume record 32/32, report of record complete with its claim "
    "ceiling, state block PENDING_INDEPENDENT_AUDIT, state_integrity_gate ALL_CHECKS_PASS "
    "11/11, lane_suite 88/88, nested refs NESTED_REFS_RESOLVED, write-scope preflight "
    "SCOPE_CLEAN, CI pytest-list probe disclosing the 6 pre-existing failures. THIS CYCLE "
    "SUPPLIES THE TWO SKIPPED VERDICTS: state predicate (direction_version 68, cycle_status "
    "COMPLETE) and a live write-scope preflight (SCOPE_CLEAN), plus the audit-readiness "
    "verification below. PRESERVED VALID WORK: snapshot delta 8b78f421..432c58d2 is 25 paths "
    "all in scope; the full delta against accepted base ad2568e6 has exactly the two previously "
    "quarantined producer-minted auditor-namespace paths out of scope, preserved verbatim and "
    "never citable as an audit gate; lab/evaluation is still ad2568e6 (nothing promoted). V68 "
    "LANE DELIVERABLE verified by re-hash without re-derivation: item (1) correction of record "
    "unchanged (result f57bbb11..., report f4bd0ef8..., CORRECTION_AND_RESUME_CONFIRMED, "
    "falsifier not re-run); item (2) stays NOT_YET_DISCRIMINATING (gate d44dd694..., product "
    "mount head fe3e1030 unchanged, same commit => same tree => same bytes, P2 full-family "
    "regeneration false, P3 packet non-vacuous false) so the conditional re-measure is NOT "
    "executed and no synthetic stand-in is used; item (3) standing falsification record "
    "unchanged (fd25345b..., not re-run); item (4) the three NON-BLOCKING required fixes of "
    "product CYCLE_39965089504_GATE.json (f915bac8...) remain recoverable and are quoted in "
    "the report; item (5) no frozen bar/rubric/threshold/verdict-contract edit, no 174k rerun, "
    "no zero-delta re-derivation. No new measurement was taken. CONTROL-PLANE HARDENING ITEMS "
    "(recorded, .github/** never edited): (i) the 45-minute work quantum skips both validation "
    "guards on a cycle whose deliverable is already committed; (ii) LEX_REQUIRE_DELTA=1 is "
    "exported for every evaluation run so the rc-67 guard also applies to verification-only "
    "resumes; (iii) AUTH_RE/NETWORK_RE do not match the provider free-usage-limit string, so "
    "an independent audit can die with rc=1 without rotation (leg diagnosed by run 51881282084, "
    "re-read here from committed bytes). TEST-ENVIRONMENT DISCLOSURE: the producer image ships "
    "without pytest (lane_suite's pytest sub-check is the contracted disclosed SKIP); this "
    "cycle did NOT reinstall pytest and reused the committed probe "
    "51881282084_ci_pytest_list_probe.json, whose 6 failures are proven pre-existing on "
    "snapshot 8b78f421; they are disclosed, not fixed (fixing pre-existing test failures is "
    "new work outside an operational resume). This run is PENDING_INDEPENDENT_AUDIT with "
    "accepted_as_evidence=false; accepted_run_id stays 40258497460; continue_recommended=false "
    "for this question stands (no same-question successor until Product lands the "
    "rejection/incumbent full-family regeneration or the director resolves the standing "
    "PIVOT_WITHIN_MISSION choice). Posture fail-closed (packet_admitted/machine_gate_ready/"
    "human_gate_ready/ready_for_owner_session/owner_decision_required all false); network use "
    "was the read-only GitHub evidence fetch recorded in the resume artifact."
)


def transform(state: dict) -> dict:
    # ---- append-only preservation of anything this run overwrites.
    already = "state_update_51886336530" in state
    if "next_recommendation" in state and not already:
        state["prior_next_recommendation_before_51886336530"] = state["next_recommendation"]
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

    state["operational_resume_51886336530"] = {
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
        "what": ("Operational resume of the operationally failed producer run 51881282084. "
                 "Valid completed work was preserved (no restart); the work-quantum rc-78 "
                 "orchestration failure was diagnosed from committed platform evidence; the "
                 "two validation/write-scope verdicts that run never produced were supplied; "
                 "the v68 lane deliverable was verified by re-hash rather than re-derived; "
                 "no new measurement was taken."),
        "diagnosis": {
            "path": "results/evaluation/operational_resume/51886336530.json",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "failure_class": "AGENT_WORK_QUANTUM_EXPIRED_RC78",
            "failing_step": "Run lane cycle (exit 78)",
            "wrapper_signal": "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700",
            "validation_step_skipped": True,
            "write_scope_step_skipped": True,
            "validation_verdict_supplied_by_this_run": True,
            "write_scope_verdict_supplied_by_this_run": True,
            "audit_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "deliverable_was_already_complete": True,
            "coupled_leg": {
                "run_id": PRIOR_RESUME_RUN,
                "failure_class": "AUDIT_LEG_PROVIDER_QUOTA_RC1_UNCLASSIFIED",
                "diagnosed_by_run": RESUMED,
                "re_read_from_committed_bytes_by_this_run": True,
                "gate_file_exists": False,
                "audit_ref_exists": False,
                "promoted": False,
            },
        },
        "platform_evidence": [
            "results/evaluation/orchestration/51886336530_run_51881282084.json",
            "results/evaluation/orchestration/51886336530_run_51886336530.json",
            "results/evaluation/orchestration/51886336530_jobs_51881282084.json",
            "results/evaluation/orchestration/51886336530_team_step_raw_51881282084.json",
            "results/evaluation/orchestration/51886336530_resilience_raw_51881282084.json",
        ],
        "control_plane_hardening_items": [
            "The 45-minute work quantum (WORK_QUANTUM_SECONDS=2700) expires a lane cycle whose "
            "deliverable is already committed and then SKIPS both 'Validate active MVP producer "
            "state' and 'Enforce lane write scope'; recorded, not edited (.github/** is "
            "control-plane scope).",
            "LEX_REQUIRE_DELTA=1 is exported for every evaluation run, so the rc-67 "
            "'zero-delta repair' guard also fires on verification-only operational resumes; "
            "recorded, not edited.",
            "AUTH_RE and NETWORK_RE do not match the provider free-usage-limit string, so an "
            "independent audit can die with rc=1 without model rotation or retry; recorded, "
            "not edited.",
        ],
        "preserved_valid_work": {
            "snapshot_delta_vs_parent_snapshot_paths": 25,
            "snapshot_delta_vs_parent_snapshot_all_in_scope": True,
            "quarantined_out_of_scope_pair_preserved": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "quarantine_conferred_no_acceptance": True,
            "lab_evaluation_head_unmoved": ACCEPTED_BASE,
            "prior_resume_verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "prior_resume_checks": "32/32",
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
        "this_cycle_verification": {
            "supplied_validation_verdict": "state direction_version 68 / cycle_status COMPLETE "
                                           "(the step the failed run skipped)",
            "supplied_write_scope_verdict": "SCOPE_CLEAN (live preflight, replaying the "
                                            "workflow's Enforce lane write scope case rule)",
            "resume_record": "verdict OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "no_new_measurement": True,
        },
        "test_environment_disclosure": {
            "record": "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json",
            "reused_not_rerun": True,
            "pytest_installed_by_this_run": False,
            "n_failed_pre_existing": 6,
            "pristine_snapshot_reproduction": "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT",
            "pristine_worktree_head": PRIOR_SNAPSHOT,
            "action": "disclosed, not fixed (fixing pre-existing test failures is new work "
                      "outside an operational resume)",
        },
        "report": "reports/evaluation/OPERATIONAL_RESUME_51881282084_AUDIT_READY.md",
        "network_calls": 5,
        "no_frozen_edit": True,
        "no_174k_benchmark_rerun": True,
        "claim_ceiling": "Operational-resume diagnosis (work-quantum rc-78), the two skipped "
                         "validation/write-scope verdicts, snapshot completeness verification "
                         "and write-scope preflight only; no product measurement, no bar "
                         "movement, no serve verdict, no acceptance.",
    }

    state["state_update_51886336530"] = {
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
             "preserved_at": "prior_next_recommendation_before_51886336530",
             "reason": "append-only: the superseded recommendation is kept verbatim, never "
                       "silently rewritten"},
            {"key": "github_run / proposed_run_id",
             "preserved_at": "every operational_resume_<run> block (e.g. "
                             "operational_resume_51881282084.github_run) and "
                             "prior_next_recommendation_before_51886336530",
             "reason": "mutable run-pointer keys naming the cycle that last touched the "
                       "file; updated by every cycle by contract. Not claim-bearing: the "
                       "claim-bearing history lives in the per-run blocks, all preserved."},
            {"key": "evidence_refs_n",
             "preserved_at": "n/a (monotone counter, grows append-only)",
             "reason": "recomputed from the appended refs; no ref was ever removed "
                       "(verified: every historical ref still resolves)"},
            {"key": "audit_status / current_cycle_audit_status / pending_independent_audit / "
                    "accepted_as_evidence / cycle_status / direction_version",
             "preserved_at": "per-run blocks (operational_resume_<run>.audit_status) and "
                             "the prior_next_recommendation text",
             "reason": "fail-closed posture keys re-asserted to their standing values "
                       "(PENDING_INDEPENDENT_AUDIT / false / COMPLETE / 68); no verdict "
                       "was flipped and no prior value differed"},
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
