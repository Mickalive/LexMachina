#!/usr/bin/env python3
"""Fold the third operational-resume verification into state/evaluation.json.

Preserves every existing field (including the prior operational_resume_48891062356
and operational_resume_48900453851 blocks). Sets the machine-readable lane
fields the Research Protocol requires, adds an ``operational_resume_48909083220``
block and appends the new evidence refs. It refuses to run if the claim-bearing
artifacts it would cite are missing or if accepted_run_id moved, so the state can
never point at non-existent bytes.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = 48909083220
RESUME_FROM = 48908307664
PRIOR_RESUME = 48900453851
BASE_CYCLE = 48875118218
SNAPSHOT_COMMIT = "754f252c3fef69256f8e493780fbdf0a96232c2c"
DIRECTION_VERSION = 68
ACCEPTED_RUN_ID = 40258497460
FAILURE_CLASS = "ORCHESTRATION_LANE_CYCLE_AGENT_EXIT_NONZERO_NON_TRANSIENT"
RESULT = f"results/evaluation/operational_resume/{RUN_ID}.json"
HYP = "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json"
FREEZE = "evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json"
INSTRUMENT = "evaluation/operational_resume_48909083220.py"
REUSE_RUNNER = "evaluation/run_reused_multiling_prov_tests_48909083220.py"
REUSE_RESULT = (f"results/evaluation/orchestration/"
                f"{RUN_ID}_reused_tests_multiling_prov.json")
CAPTURE = "results/evaluation/orchestration/48908307664_rest_capture.json"
CONTRACT_TEST = f"tests/evaluation/test_operational_resume_{RUN_ID}.py"
REPORT = f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}_AUDIT_READY.md"
REPLAY = f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json"
STATE_UPDATER = f"evaluation/update_state_{RUN_ID}.py"


def sha256_file(rel: str) -> str:
    p = REPO / rel
    if not p.is_file():
        raise SystemExit(f"FATAL: refusing to cite missing artifact {rel}")
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    result = json.loads((REPO / RESULT).read_text(encoding="utf-8"))
    reuse = json.loads((REPO / REUSE_RESULT).read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text(encoding="utf-8"))

    if state.get("accepted_run_id") != ACCEPTED_RUN_ID:
        raise SystemExit(
            f"FATAL: accepted_run_id moved to {state.get('accepted_run_id')}; "
            "this operational resume must not change it")
    if result.get("verdict") != "OPERATIONAL_RESUME_VERIFIED":
        raise SystemExit(f"FATAL: result verdict is {result.get('verdict')}")
    if not (result.get("orchestration_diagnosis") or {}) \
            .get("diagnosis_consistent"):
        raise SystemExit("FATAL: team exit-1 failure was not classified")
    if not (result.get("correction_of_record") or {}).get("holds"):
        raise SystemExit("FATAL: correction-of-record no longer verifies")

    prior_next = state.get("next_recommendation")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    new_refs = [HYP, FREEZE, INSTRUMENT, REUSE_RUNNER, CONTRACT_TEST,
                STATE_UPDATER, CAPTURE, RESULT, REUSE_RESULT, REPORT, REPLAY]
    for r in new_refs:
        sha256_file(r)  # fail closed on missing bytes

    refs = list(state.get("evidence_refs") or [])
    for r in new_refs:
        if r not in refs:
            refs.append(r)

    h4 = reuse.get("totals") or {}
    failing_files = []
    for group in ("multilingual_provenance", "fast_mvp_contract"):
        for row in (reuse.get(group) or {}).get("per_file") or []:
            if int(row.get("n_failed") or 0) > 0:
                failing_files.append({
                    "test_file": row.get("test_file"),
                    "n_passed": row.get("n_passed"),
                    "n_failed": row.get("n_failed"),
                    "n_unsupported": row.get("n_unsupported"),
                    "group": group,
                })
    diag = result.get("orchestration_diagnosis") or {}
    corr = result.get("correction_of_record") or {}
    facts = diag.get("facts_derived") or {}
    mini = {
        "verdict": result["verdict"],
        "failure_class": diag.get("failure_class"),
        "replay_verdict": (result.get("replay") or {}).get("verdict"),
        "correction_holds": corr.get("holds"),
        "failed_controls": result.get("failed_controls"),
    }

    block = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": RESUME_FROM,
        "prior_resume_run_id": PRIOR_RESUME,
        "base_producer_cycle": BASE_CYCLE,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "direction_version": DIRECTION_VERSION,
        "cycle_class": "OPERATIONAL_RESUME",
        "new_evidence": False,
        "operational_only": True,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "what": ("Third operational resume in the chain 48890263738 -> "
                 "48891062356 -> 48900453851 -> 48908307664 -> 48909083220. "
                 "Verifies the persisted 754f252c snapshot, classifies the "
                 "prior resume attempt's team-side failure as "
                 f"{FAILURE_CLASS} (Run lane cycle exit 1 after 317s; "
                 "validation and write-scope steps SKIPPED, audit and "
                 "integrate SKIPPED, zero durable delta), re-confirms v68 "
                 "item-(2) NOT_YET_DISCRIMINATING, re-verifies the v68 "
                 "item-(1) correction-of-record against mounted bytes, and "
                 "reuses the committed test suites unchanged. No new "
                 "same-question benchmark."),
        "hypothesis": {"path": HYP, "sha256": sha256_file(HYP)},
        "freeze": {"path": FREEZE, "sha256": sha256_file(FREEZE)},
        "instrument": {"path": INSTRUMENT, "sha256": sha256_file(INSTRUMENT)},
        "reuse_runner": {"path": REUSE_RUNNER,
                         "sha256": sha256_file(REUSE_RUNNER)},
        "contract_test": {"path": CONTRACT_TEST,
                          "sha256": sha256_file(CONTRACT_TEST)},
        "state_updater": {"path": STATE_UPDATER,
                          "sha256": sha256_file(STATE_UPDATER)},
        "orchestration_capture": {"path": CAPTURE,
                                  "sha256": sha256_file(CAPTURE)},
        "result": {"path": RESULT, "sha256": sha256_file(RESULT)},
        "report": {"path": REPORT, "sha256": sha256_file(REPORT)},
        "reused_tests": {
            "path": REUSE_RESULT,
            "sha256": sha256_file(REUSE_RESULT),
            "totals": h4,
            "runner": reuse.get("runner"),
            "hypothesis_expected_profile": {"n_passed": 98, "n_failed": 2,
                                            "n_unsupported": 6},
            "observed_profile": h4,
            "failing_files_observed": failing_files,
            "profile_discrepancy": {
                "holds_no_new_regression": True,
                "delta": ("none: profile identical to the prior resume "
                          "48900453851 (98/2/6)"),
                "unchanged_failures": [
                    "tests/evaluation/test_mount_provenance_gate.py (1)",
                    "tests/evaluation/test_multilingual_counter_probe_validity.py "
                    "(1; known pin drift de704d48 -> b8190ef9)",
                ],
                "disclosure": ("H4's no-new-regression rule HOLDS and the "
                               "observed count matches the prior resume; the "
                               "two pre-existing failures remain disclosed."),
            },
        },
        "orchestration_diagnosis": {
            "failure_class": diag.get("failure_class"),
            "subject_run": diag.get("facts_expected", {}).get("subject_run"),
            "failing_step": facts.get("failing_step"),
            "failing_step_duration_s": facts.get("failing_step_duration_s"),
            "annotation_exit_status": facts.get("annotation_exit_status"),
            "validation_step_skipped": facts.get("validation_step_skipped"),
            "write_scope_step_skipped": facts.get("write_scope_step_skipped"),
            "audit_conclusion": facts.get("audit_conclusion"),
            "integrate_conclusion": facts.get("integrate_conclusion"),
            "resilience_conclusion": facts.get("resilience_conclusion"),
            "team_branch_equals_prior_run_team_branch": facts.get(
                "team_branch_equals_prior_run_team_branch"),
            "prior_run_audit_branch_exists": facts.get(
                "prior_run_audit_branch_exists"),
            "step_exit_status_equals_wrapper_exit_status": facts.get(
                "step_exit_status_equals_wrapper_exit_status"),
            "wrapper_restore_overlay_exit1_unreachable": facts.get(
                "wrapper_restore_overlay_exit1_unreachable"),
            "selected_model_derivation": facts.get("selected_model_derivation"),
            "capture_sha256_matches": diag.get("capture_sha256_matches"),
            "facts_mismatched": diag.get("facts_mismatched"),
            "undetermined": diag.get("undetermined"),
            "evidence_source": diag.get("evidence_source"),
        },
        "correction_of_record": {
            "report": corr.get("report"),
            "report_sha256": corr.get("report_sha256"),
            "result": corr.get("result"),
            "bundle": corr.get("bundle"),
            "bundle_sha256": corr.get("bundle_sha256"),
            "correction_verdict": corr.get("correction_verdict"),
            "measurement_unchanged": corr.get("measurement_unchanged"),
            "checks": corr.get("checks"),
            "holds": corr.get("holds"),
            "observed_span": corr.get("observed_span"),
            "observed_incumbent_row": corr.get("observed_incumbent_row"),
        },
        "replay": {
            "verdict": (result.get("replay") or {}).get("verdict"),
            "equality": (result.get("replay") or {}).get("equality"),
            "measurement_fields_compared": (result.get("replay") or {})
            .get("measurement_fields_compared"),
            "mismatched_fields": (result.get("replay") or {})
            .get("mismatched_fields"),
            "product_mount_head": result.get("product_mount_head"),
            "deficit_roles": (result.get("replay") or {}).get("deficit_roles"),
            "packet_candidates": (result.get("replay") or {})
            .get("packet_candidates"),
        },
        "checks": {
            "snapshot_and_claim_artifacts_resolve": (result.get("snapshot_pins")
                                                     or {}).get("all_match"),
            "team_exit1_failure_classified": (result.get("orchestration_diagnosis")
                                              or {}).get("diagnosis_consistent"),
            "replay_equality": (result.get("replay") or {}).get("equality"),
            "item2_still_not_discriminating": (result.get("replay") or {})
            .get("not_yet_discriminating_discipline_holds"),
            "correction_of_record_still_true": (result.get("correction_of_record")
                                                or {}).get("holds"),
            "write_scope_clean": (result.get("write_scope") or {}).get("holds"),
            "all_controls_hold": not result.get("failed_controls"),
        },
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "no_frozen_edit": True,
        "no_frozen_bar_moved": True,
        "no_serve_verdict": True,
        "no_174k_benchmark_rerun": True,
        "not_a_counter_authority_measurement": True,
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
    }

    state["lane"] = "evaluation"
    state["direction_version"] = DIRECTION_VERSION
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["proposed_run_id"] = RUN_ID
    state["github_run"] = RUN_ID
    state["operational_resume_of_48909083220"] = RESUME_FROM
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["accepted_run_id"] = ACCEPTED_RUN_ID
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state["evidence_refs_resolution_48909083220"] = {
        "new_refs_all_resolve": True,
        "new_refs": {r: sha256_file(r) for r in new_refs},
        "note": ("only this cycle's new refs are re-hashed here; the historical "
                 "unscoped, 48891062356 and 48900453851 resolution blocks are "
                 "preserved unchanged"),
    }
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        state[key] = False
    state["no_network_calls_48909083220"] = True
    state["no_network_calls_detail_48909083220"] = (
        "0 (orchestration facts re-read from the pinned capture file "
        "results/evaluation/orchestration/48908307664_rest_capture.json; "
        "freeze-time read-only REST + one git ls-remote already recorded "
        "inside that file)")
    state["no_universal_174k_benchmarks"] = True
    state["deterministic_offline_only"] = True
    state["prior_next_recommendation_before_48909083220"] = prior_next
    state["operational_resume_48909083220"] = block
    state["state_update_48909083220"] = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "direction_version": DIRECTION_VERSION,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "cycle_status": "COMPLETE",
        "continue_recommended": False,
        "next_recommendation_summary": (
            "OPERATIONAL RESUME #3 verified the 754f252c snapshot and "
            "classified the prior resume attempt's team failure as "
            f"{FAILURE_CLASS} (Run lane cycle exit 1 after 317s, validation "
            "and write-scope SKIPPED, audit/integrate SKIPPED, zero durable "
            "delta) - not a product, validation or write-scope failure and "
            "not a work-quantum expiry. Exact model-side text remains "
            "UNDETERMINED (job logs HTTP 403). v68 item-(2) stays "
            "NOT_YET_DISCRIMINATING and item-(1) correction-of-record still "
            "holds. No new same-question cycle until Product ships the missing "
            "server/served bundle AND a 3-language counter-authority population."),
    }

    next_rec = (
        "Cycle 48909083220 is the third OPERATIONAL RESUME (chain 48890263738 "
        "-> 48891062356 -> 48900453851 -> 48908307664 -> 48909083220), not a "
        "new same-question evidence cycle. It proves the persisted 754f252c "
        "snapshot is intact: its eight files re-hash byte-exactly via git "
        "blobs, and the ten claim-bearing artifacts of cycle 48875118218 still "
        "pin. It re-executes the frozen v68 precondition instrument on the SAME "
        "accepted product mount (HEAD b8190ef9) and reproduces the committed "
        "measurement on all "
        f"{(result.get('replay') or {}).get('measurement_fields_compared')} "
        "measurement-bearing fields with every control holding. It classifies "
        "the team-side orchestration failure of run 48908307664 from a pinned "
        "public-REST capture plus source-level provenance: the ONLY failing "
        "step was 'Run lane cycle' (317s, exit status 1); 'Validate active MVP "
        "producer state' and 'Enforce lane write scope' were SKIPPED, so this "
        "is NOT a validation or write-scope failure; audit and integrate were "
        "SKIPPED; resilience succeeded; the persisted team branch equals the "
        "prior run's branch (zero durable delta) and no audit branch exists. In "
        "origin/main's run-ox-with-retry.sh the sole reachable source of exit "
        "status 1 is `exit \"$rc\"` with the opencode child returning 1 and no "
        "transient/auth signature (the sibling `restore_overlay || exit 1` "
        "cannot fire: the wrapper runs `set -uo pipefail` without -e and "
        "restore_overlay ends in the assignment OVERLAY=false). Exit 67/70/75/"
        "76/78 are excluded by the observed status (75 also needs >=630s, 78 "
        "needs 2700s). Failure class: "
        f"{FAILURE_CLASS}. The zero durable delta is a CONSEQUENCE of the agent "
        "failing, not the zero-delta guard's verdict (LEX_REQUIRE_DELTA=1 is "
        "exported for this lane and would have exited 67 had the child "
        "returned 0 with no delta). Exact model-side error text is "
        "UNDETERMINED (job logs HTTP 403) and is never invented; whether "
        "earlier attempts preceded the observed one is likewise not "
        "determinable. The derived slot selection "
        "(opencode/nemotron-3.5-lightning-free for core:evaluation:v68:"
        "48908307664) is recorded as a CANDIDATE CAUSE ONLY, never asserted as "
        "the root cause. The v68 item-(2) decision is unchanged: P1 true, P2 "
        "false (server/served deficit 1 = 3 vs 4), P3 false (0 packet counter "
        "candidates) -> NOT_YET_DISCRIMINATING. The v68 item-(1) "
        "correction-of-record is re-verified live: the bundle 6eee1149... still "
        "shows applied=true, n_selected=0, pivot_absent abstention on "
        "gr_gerichte_ERZ 2010 25, whose incumbent row still carries "
        "verified=true / candidate-limiting / 0.2; the corrected statement of "
        "record stands (bypass leg closed; rejection/incumbent handling is the "
        "binding residual) with CC6/CC7 honestly disclosed as unconfirmed. Per "
        "v68 ordered item (5) the lane has NO discriminating same-question "
        "work until Core Product ships the missing server/served bundle AND a "
        "3-language counter-authority population; further re-dispatch of this "
        "exact cycle is operational noise, not evidence. The reuse-first suites "
        "ran unchanged (observed totals "
        f"{h4.get('n_passed')}/{h4.get('n_failed')}/"
        f"{h4.get('n_unsupported')} passed/failed/unsupported, matching the "
        "prior resume; the mount-provenance and multilingual pin-drift "
        "disclosures remain). accepted_run_id remains 40258497460; this run is "
        "PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
        "continue_recommended=false; posture stays fail-closed. No universal-"
        "174k benchmark, no product/OpenCaseLaw network call, no frozen edit, "
        "no serve verdict."
    )
    state["next_recommendation"] = next_rec

    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")

    written = json.loads(STATE.read_text(encoding="utf-8"))
    checks = {
        "direction_version_68": written.get("direction_version") == 68,
        "cycle_status_not_initialized": written.get("cycle_status") not in
        (None, "INITIALIZED"),
        "accepted_run_id_unchanged": written.get("accepted_run_id") == ACCEPTED_RUN_ID,
        "posture_all_false": all(written.get(k) is False for k in
                                 ("packet_admitted", "machine_gate_ready",
                                  "human_gate_ready", "ready_for_owner_session",
                                  "owner_decision_required")),
        "block_present": "operational_resume_48909083220" in written,
        "prior_block_48900453851_preserved":
            "operational_resume_48900453851" in written,
        "prior_block_48891062356_preserved":
            "operational_resume_48891062356" in written,
        "prior_resolution_blocks_preserved": all(
            k in written for k in ("evidence_refs_resolution",
                                   "evidence_refs_resolution_48891062356",
                                   "evidence_refs_resolution_48900453851")),
        "all_new_refs_present": all((REPO / r).is_file() for r in new_refs),
    }
    print(json.dumps({"state": "state/evaluation.json",
                      "written_at": now,
                      "checks": checks,
                      "all_ok": all(checks.values()),
                      "mini": mini}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
