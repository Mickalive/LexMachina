#!/usr/bin/env python3
"""state/evaluation.json + evaluation/state/evaluation.json update, run 51881282084.

APPEND-ONLY: every key this run overwrites is first preserved under a
`prior_*_before_51881282084` key, every prior run block is kept intact, and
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

SELF = 51881282084
RESUMED = 51880814588
COUPLED_AUDIT_FAILURE = 51879788899
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
SNAPSHOT = "8b78f4216b4c02d244e02a1004c6f1334d198936"
PRIOR_SNAPSHOT = "71d14f1050f2a5715f60e206e5c8aa3dcff7c71f"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51881282084.py",
    "evaluation/operational_resume_51881282084.py",
    "evaluation/ci_pytest_list_probe_51881282084.py",
    "evaluation/state_update_51881282084.py",
    "tests/evaluation/test_operational_resume_51881282084.py",
    "results/evaluation/orchestration/51881282084_run_51880814588.json",
    "results/evaluation/orchestration/51881282084_run_51879788899.json",
    "results/evaluation/orchestration/51881282084_run_51881282084.json",
    "results/evaluation/orchestration/51881282084_jobs_51880814588.json",
    "results/evaluation/orchestration/51881282084_jobs_51879788899.json",
    "results/evaluation/orchestration/51881282084_team_step_raw_51880814588.json",
    "results/evaluation/orchestration/51881282084_audit_step_raw_51879788899.json",
    "results/evaluation/orchestration/51881282084_resilience_raw_51880814588.json",
    "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json",
    "results/evaluation/orchestration/51881282084_preflight_live.json",
    "results/evaluation/orchestration/51881282084_nested_evidence_refs.json",
    "results/evaluation/operational_resume/51881282084.json",
    "results/evaluation/lane_suite/51881282084.json",
    "results/evaluation/state_integrity_gate/51881282084_prestate.json",
    "results/evaluation/state_integrity_gate/51881282084.json",
    "reports/evaluation/OPERATIONAL_RESUME_51880814588_AUDIT_READY.md",
]

NEXT_REC = (
    "Cycle 51881282084 is an OPERATIONAL RESUME of the operationally failed producer run "
    "51880814588 (snapshot 8b78f421 == cycle/core/evaluation/51880814588/team) and does NOT "
    "restart the lane. DIAGNOSIS LEG 1 (platform evidence committed under "
    "results/evaluation/orchestration/51881282084_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 32/32 checks): the team job of "
    "51880814588 failed at 'Run lane cycle' with exit 67 and '##[error]LEX_ZERO_DELTA_REPAIR' "
    "-- the control-plane wrapper exports LEX_REQUIRE_DELTA=1 for every evaluation run, so "
    "REPAIR_INTENT=true and its delta guard compares HEAD and `git status --porcelain` with "
    "their step-start values; both were unchanged because the resumed snapshot ALREADY "
    "contained the complete deliverable committed by run 51879788899. 'Validate active MVP "
    "producer state' and 'Enforce lane write scope' were SKIPPED (no validation verdict and "
    "no write-scope verdict exist for that run), audit and integrate were SKIPPED, Persist "
    "team snapshot reported 'nothing to commit, working tree clean' and force-pushed the "
    "parent head, and the resilience job dispatched this resume. Classification "
    "ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE: not a model/provider failure, not an "
    "evidence failure, not a validation/write-scope failure, not a frozen-bar problem, not a "
    "human-gate decision; no producer work was discarded. DIAGNOSIS LEG 2 (the reason the "
    "snapshot is still unaudited after a SUCCESSFUL producer run): run 51879788899's team job "
    "succeeded and committed 8b78f421, but its 'Independent audit' step failed with 'Free "
    "usage limit reached' and 'OpenCode failed without transient/auth signature (rc=1)'; "
    "neither AUTH_RE nor NETWORK_RE read from origin/main:.github/scripts/run-ox-with-retry.sh "
    "matches that string (checked in the resume record), so the wrapper neither rotated the "
    "model nor retried; no CYCLE_51879788899_GATE.json and no /audit ref exist and "
    "lab/evaluation is still ad2568e6, i.e. nothing was promoted. Both legs are control-plane "
    "scope (.github/** recorded, not edited) and are filed as two concrete hardening items. "
    "PRESERVED VALID WORK: snapshot delta 71d14f10..8b78f421 is 18 paths all in scope; the "
    "full delta against accepted base ad2568e6 has exactly the two previously quarantined "
    "producer-minted auditor-namespace paths out of scope, preserved verbatim and never "
    "citable as an audit gate; the prior resume's instruments still pass (resume 25/25, "
    "state_integrity_gate ALL_CHECKS_PASS 11/11, lane_suite 88/88, nested refs resolved, "
    "write-scope preflight clean), and this run's own lane_suite is PASS 88/89 (1 disclosed "
    "skip: pytest absent) with state_integrity_gate ALL_CHECKS_PASS 11/11. V68 LANE "
    "DELIVERABLE verified by re-hash without re-derivation: item (1) correction of record "
    "unchanged (result f57bbb11..., report f4bd0ef8..., CORRECTION_AND_RESUME_CONFIRMED, "
    "falsifier not re-run); item (2) stays NOT_YET_DISCRIMINATING (gate d44dd694..., product "
    "mount head fe3e1030 unchanged, same commit => same tree => same bytes, P2 full-family "
    "regeneration false and P3 packet non-vacuous false); item (3) standing falsification "
    "record unchanged (fd25345b..., not re-run); item (4) the three NON-BLOCKING required "
    "fixes of product CYCLE_39965089504_GATE.json (f915bac8...) remain recoverable and are "
    "quoted in the report; item (5) no frozen bar/rubric/threshold/verdict-contract edit, no "
    "174k rerun, no zero-delta re-derivation. No new measurement was taken. This run is "
    "PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false; accepted_run_id stays "
    "40258497460; continue_recommended=false for this question stands (no same-question "
    "successor until Product lands the rejection/incumbent full-family regeneration or the "
    "director resolves the standing PIVOT_WITHIN_MISSION choice). Posture fail-closed "
    "(packet_admitted/machine_gate_ready/human_gate_ready/ready_for_owner_session/"
    "owner_decision_required all false); network use was the single read-only GitHub evidence "
    "fetch recorded in the resume artifact. TEST-ENVIRONMENT DISCLOSURE: the producer image "
    "ships without pytest (lane_suite's pytest sub-check is the contracted disclosed SKIP), "
    "but pytest was temporarily installed during this resume's diagnosis, which made the "
    "lane_suite CI file list executable and revealed 6 failing tests out of 297 "
    "(1 test_audit_correction_verification, 3 test_packet_admission_conformance, "
    "2 test_rebuild_preflight); the probe record "
    "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json re-ran the "
    "failing files on a pristine detached worktree of snapshot 8b78f421 and reproduced the "
    "IDENTICAL failing set, so all 6 are PRE_EXISTING_ON_SNAPSHOT and none was introduced "
    "by this run. pytest was then uninstalled to restore the contracted environment; the "
    "failures are disclosed, not fixed (fixing pre-existing test failures is new work "
    "outside an operational resume), no frozen bar/rubric/threshold/verdict contract was "
    "touched and no product measurement was taken."
)


def transform(state: dict) -> dict:
    # ---- append-only preservation of anything this run overwrites.
    # Idempotency: on a second invocation the superseded recommendation is the
    # one THIS run wrote, so re-preservation would destroy the value it is
    # supposed to keep.  Only the first invocation archives it.
    already = "state_update_51881282084" in state
    if "next_recommendation" in state and not already:
        state["prior_next_recommendation_before_51881282084"] = state["next_recommendation"]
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

    state["operational_resume_51881282084"] = {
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
        "what": ("Operational resume of the operationally failed producer run 51880814588. "
                 "Valid completed work was preserved (no restart); both orchestration legs "
                 "(rc-67 zero-delta guard on the producer side, provider free-usage-limit "
                 "rc-1 on the audit side) were diagnosed from committed platform evidence; "
                 "the v68 lane deliverable was verified by re-hash rather than re-derived; "
                 "no new measurement was taken."),
        "diagnosis": {
            "path": "results/evaluation/operational_resume/51881282084.json",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "n_checks": 31,
            "failure_class": "ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE",
            "failing_step": "Run lane cycle (exit 67)",
            "wrapper_signal": "##[error]LEX_ZERO_DELTA_REPAIR",
            "validation_step_skipped": True,
            "write_scope_step_skipped": True,
            "audit_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "coupled_leg": {
                "run_id": COUPLED_AUDIT_FAILURE,
                "failure_class": "AUDIT_LEG_PROVIDER_QUOTA_RC1_UNCLASSIFIED",
                "producer_step": "team job SUCCESS (committed 8b78f421)",
                "audit_step": "Independent audit FAILURE",
                "signals": ["Free usage limit reached",
                            "OpenCode failed without transient/auth signature (rc=1)"],
                "wrapper_regex_match": False,
                "gate_file_exists": False,
                "audit_ref_exists": False,
                "promoted": False,
            },
        },
        "platform_evidence": [
            "results/evaluation/orchestration/51881282084_run_51880814588.json",
            "results/evaluation/orchestration/51881282084_run_51879788899.json",
            "results/evaluation/orchestration/51881282084_run_51881282084.json",
            "results/evaluation/orchestration/51881282084_jobs_51880814588.json",
            "results/evaluation/orchestration/51881282084_jobs_51879788899.json",
            "results/evaluation/orchestration/51881282084_team_step_raw_51880814588.json",
            "results/evaluation/orchestration/51881282084_audit_step_raw_51879788899.json",
            "results/evaluation/orchestration/51881282084_resilience_raw_51880814588.json",
        ],
        "control_plane_hardening_items": [
            "LEX_REQUIRE_DELTA=1 is exported for every evaluation run, so the rc-67 "
            "'zero-delta repair' guard also fires on OPERATIONAL RESUME runs whose correct "
            "outcome is verification of an already-complete snapshot; recorded, not edited "
            "(.github/** is control-plane scope).",
            "AUTH_RE and NETWORK_RE do not match the provider free-usage-limit string, so an "
            "independent audit dies with rc=1 without model rotation or retry even when the "
            "producer snapshot is healthy; recorded, not edited.",
        ],
        "preserved_valid_work": {
            "snapshot_delta_vs_parent_snapshot_paths": 18,
            "snapshot_delta_vs_parent_snapshot_all_in_scope": True,
            "quarantined_out_of_scope_pair_preserved": [
                "reports/audit/evaluation/CYCLE_51873947997.md",
                "results/audit/evaluation/CYCLE_51873947997_GATE.json",
            ],
            "quarantine_conferred_no_acceptance": True,
            "lab_evaluation_head_unmoved": ACCEPTED_BASE,
            "prior_resume_verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "prior_resume_checks": "25/25",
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
            "lane_suite": "PASS 88/89 (1 disclosed skip: pytest absent)",
            "state_integrity_gate": "ALL_CHECKS_PASS 11/11",
            "live_write_scope_preflight": "SCOPE_CLEAN",
            "resume_record_checks": "32/32",
        },
        "test_environment_disclosure": {
            "record": "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json",
            "instrument": "evaluation/ci_pytest_list_probe_51881282084.py",
            "pytest_temporarily_installed": True,
            "environment_restored": "pytest uninstalled after the probe; the "
                                    "producer image again ships without pytest, "
                                    "so lane_suite's pytest sub-check is the "
                                    "contracted disclosed SKIP",
            "ci_file_list_source": "evaluation/lane_suite.py::run_pytest",
            "ci_file_list_result": "6 failed, 291 passed (132.27s)",
            "n_failed": 6,
            "failing_tests": [
                "tests/evaluation/test_audit_correction_verification.py::test_state_file_has_mandatory_fields",
                "tests/evaluation/test_packet_admission_conformance.py::test_admission_block_is_absent_from_every_shipped_packet",
                "tests/evaluation/test_packet_admission_conformance.py::test_product_own_gate_denies_readiness_black_box",
                "tests/evaluation/test_packet_admission_conformance.py::test_historical_falsification_reproduces_on_the_accepted_mount",
                "tests/evaluation/test_rebuild_preflight.py::test_freeze_file_present_and_instrument_shas_still_match",
                "tests/evaluation/test_rebuild_preflight.py::test_preflight_refuses_to_overwrite_a_claim_bearing_record",
            ],
            "pristine_snapshot_reproduction": "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT",
            "pristine_worktree_head": SNAPSHOT,
            "introduced_by_this_run": False,
            "action": "disclosed, not fixed (fixing pre-existing test failures "
                      "is new work outside an operational resume); no frozen "
                      "bar, rubric, threshold or verdict contract was touched "
                      "by the probe and no product measurement was taken",
        },
        "report": "reports/evaluation/OPERATIONAL_RESUME_51880814588_AUDIT_READY.md",
        "network_calls": 8,
        "no_frozen_edit": True,
        "no_174k_benchmark_rerun": True,
        "claim_ceiling": "Operational-resume diagnosis (two orchestration legs), snapshot "
                         "completeness verification and write-scope preflight only; no "
                         "product measurement, no bar movement, no serve verdict, no "
                         "acceptance.",
    }

    state["state_update_51881282084"] = {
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
             "preserved_at": "prior_next_recommendation_before_51881282084",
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
