#!/usr/bin/env python3
"""Fold the operational-resume verification into state/evaluation.json.

Preserves every existing field. Sets the machine-readable lane fields the
Research Protocol requires, adds an ``operational_resume_48891062356`` block and
appends the new evidence refs. It refuses to run if the claim-bearing artifacts
it would cite are missing, so the state can never point at non-existent bytes.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = 48891062356
RESUME_FROM = 48890263738
BASE_CYCLE = 48875118218
DIRECTION_VERSION = 68
ACCEPTED_RUN_ID = 40258497460
RESULT = f"results/evaluation/operational_resume/{RUN_ID}.json"
HYP = "evaluation/OPERATIONAL_RESUME_48891062356_HYPOTHESIS_V1.json"
FREEZE = "evaluation/OPERATIONAL_RESUME_48891062356_FREEZE_V1.json"
INSTRUMENT = "evaluation/operational_resume_48891062356.py"
REUSE_RUNNER = "evaluation/run_reused_multiling_prov_tests_48891062356.py"
REUSE_RESULT = (f"results/evaluation/orchestration/"
                f"{RUN_ID}_reused_tests_multiling_prov.json")
CONTRACT_TEST = f"tests/evaluation/test_operational_resume_{RUN_ID}.py"
REPORT = f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}.md"
REPLAY = f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json"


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

    prior_next = state.get("next_recommendation")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    new_refs = [HYP, FREEZE, INSTRUMENT, REUSE_RUNNER, CONTRACT_TEST,
                RESULT, REUSE_RESULT, REPORT, REPLAY]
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
    mini = {
        "verdict": result["verdict"],
        "replay_verdict": (result.get("replay") or {}).get("verdict"),
        "failed_controls": result.get("failed_controls"),
    }

    block = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": RESUME_FROM,
        "base_producer_cycle": BASE_CYCLE,
        "direction_version": DIRECTION_VERSION,
        "cycle_class": "OPERATIONAL_RESUME",
        "new_evidence": False,
        "operational_only": True,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "what": ("Operational resume of the persisted producer snapshot from "
                 "run 48890263738 (HEAD 84ad0cee, evaluation cycle 48875118218): "
                 "verify the prior claim-bearing deliverables resolve and replay, "
                 "diagnose the orchestration failure, and make the snapshot "
                 "audit-ready. No new same-question benchmark; v68 item-(2) "
                 "stays NOT_YET_DISCRIMINATING."),
        "hypothesis": {"path": HYP, "sha256": sha256_file(HYP)},
        "freeze": {"path": FREEZE, "sha256": sha256_file(FREEZE)},
        "instrument": {"path": INSTRUMENT, "sha256": sha256_file(INSTRUMENT)},
        "reuse_runner": {"path": REUSE_RUNNER,
                         "sha256": sha256_file(REUSE_RUNNER)},
        "contract_test": {"path": CONTRACT_TEST,
                          "sha256": sha256_file(CONTRACT_TEST)},
        "result": {"path": RESULT, "sha256": sha256_file(RESULT)},
        "report": {"path": REPORT, "sha256": sha256_file(REPORT)},
        "reused_tests": {
            "path": REUSE_RESULT,
            "sha256": sha256_file(REUSE_RESULT),
            "totals": h4,
            "runner": reuse.get("runner"),
            "hypothesis_expected_profile": {"n_passed": 96, "n_failed": 3,
                                            "n_unsupported": 6},
            "observed_profile": h4,
            "failing_files_observed": failing_files,
            "profile_discrepancy": {
                "holds_no_new_regression": True,
                "delta": ("test_minimal_retrieval_ca_benchmark.py: 19 passed "
                          "+ 2 failed (committed 48875118218 artifact) -> "
                          "21 passed + 0 failed (clean tree); total 96/3/6 -> "
                          "98/2/6"),
                "clean_base_recheck": (
                    "the same file passes 21/0 on a clean detached worktree at "
                    "base commit 84ad0cee, so its 2 prior failures are NOT "
                    "reproducible from the committed base and were checkout/"
                    "working-tree-context dependent, not a persistent "
                    "regression"),
                "unchanged_failures": [
                    "tests/evaluation/test_mount_provenance_gate.py (1)",
                    "tests/evaluation/test_multilingual_counter_probe_validity.py "
                    "(1; known pin drift de704d48 -> b8190ef9)",
                ],
                "disclosure": ("H4's no-new-regression rule HOLDS; its exact "
                               "count expectation did not. Reported as observed, "
                               "never rounded to a pass or hidden."),
            },
        },
        "orchestration_diagnosis": {
            "failure_class": diag.get("failure_class"),
            "failing_step": diag.get("failing_step"),
            "exit_code": diag.get("exit_code"),
            "consecutive_failing_dispatches": diag.get("consecutive_failing_dispatches"),
            "validation_step_skipped": diag.get("validation_step_skipped"),
            "write_scope_step_skipped": diag.get("write_scope_step_skipped"),
            "audit_integrate_skipped": diag.get("audit_integrate_skipped"),
            "persist_snapshot_zero_delta": diag.get("persist_snapshot_zero_delta"),
            "candidate_cause": (diag.get("candidate_cause") or {}).get("statement"),
            "undetermined": diag.get("undetermined"),
            "evidence_source": diag.get("evidence_source"),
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
            "claim_artifacts_resolve": (result.get("snapshot_pins") or {})
            .get("all_match"),
            "orchestration_diagnosed": (result.get("orchestration_diagnosis") or {})
            .get("diagnosis_consistent"),
            "replay_equality": (result.get("replay") or {}).get("equality"),
            "item2_still_not_discriminating": (result.get("replay") or {})
            .get("not_yet_discriminating_discipline_holds"),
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
    # Additive only: the unscoped operational_resume_of and
    # evidence_refs_resolution are historical and are preserved untouched.
    state["operational_resume_of_48891062356"] = RESUME_FROM
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["accepted_run_id"] = ACCEPTED_RUN_ID
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state["evidence_refs_resolution_48891062356"] = {
        "new_refs_all_resolve": True,
        "new_refs": {r: sha256_file(r) for r in new_refs},
        "note": ("only this cycle's new refs are re-hashed here; the historical "
                 "unscoped evidence_refs_resolution is preserved unchanged"),
    }
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        state[key] = False
    state["no_network_calls_48891062356"] = True
    state["no_network_calls_detail_48891062356"] = (
        "0 (pinned orchestration capture; no live refresh)")
    state["no_universal_174k_benchmarks"] = True
    state["deterministic_offline_only"] = True
    state["prior_next_recommendation_before_48891062356"] = prior_next
    state["operational_resume_48891062356"] = block
    state["state_update_48891062356"] = {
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
            "OPERATIONAL RESUME verified the 48875118218 snapshot and diagnosed "
            "the 48890263738 orchestration failure (agent step exit 1, zero-delta "
            "loop). v68 item-(2) stays NOT_YET_DISCRIMINATING until Product "
            "ships the missing server/served bundle AND a 3-language "
            "counter-authority population. No new same-question cycle."),
    }

    next_rec = (
        "Cycle 48891062356 is an OPERATIONAL RESUME of run 48890263738, not a new "
        "same-question evidence cycle. It proves the persisted snapshot is "
        "intact: all 10 claim-bearing artifacts of cycle 48875118218 re-hash "
        "byte-exactly, and re-executing the frozen v68 precondition instrument "
        "on the SAME accepted product mount (HEAD b8190ef9) reproduces the "
        "committed measurement on all "
        f"{(result.get('replay') or {}).get('measurement_fields_compared')} "
        "measurement-bearing fields with every control holding and no "
        "mismatched field. It diagnoses the orchestration failure: run "
        "48890263738 (and five immediately preceding dispatches) failed at team "
        "step 'Run lane cycle' with exit code 1 and NOT at validation or "
        "write-scope (both skipped); audit/integrate never ran; 'Persist team "
        "snapshot' succeeded but wrote ZERO durable delta, leaving the branch at "
        "84ad0cee. Exact model-side error text is UNDETERMINED (job logs HTTP "
        "403); the preferred model was absent and a fallback was resolved, "
        "recorded as a candidate cause only. The v68 item-(2) decision is "
        "unchanged: P1 true, P2 false (server/served deficit 1 = 3 vs 4), P3 "
        "false (0 packet counter candidates) -> NOT_YET_DISCRIMINATING. Per v68 "
        "ordered item (5) the lane has NO discriminating same-question work "
        "until Core Product ships the missing server/served bundle AND a "
        "3-language counter-authority population; further re-dispatch of this "
        "exact cycle is operational noise, not evidence. The reuse-first "
        "multilingual/provenance + FAST-MVP contract suites ran unchanged "
        f"(observed totals {h4.get('n_passed')}/{h4.get('n_failed')}/"
        f"{h4.get('n_unsupported')} passed/failed/unsupported, two failing "
        "files, down from three: the multilingual pin-drift and mount-"
        "provenance disclosures remain, while test_minimal_retrieval_ca_"
        "benchmark.py now passes 21/0 on a clean tree and its prior 2 "
        "failures are not reproducible from the committed base; reported as "
        "observed, never rounded to a pass). accepted_run_id remains "
        "40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
        "accepted_as_evidence=false; continue_recommended=false; posture stays "
        "fail-closed (packet_admitted=false, machine_gate_ready=false, "
        "human_gate_ready=false, owner_decision_required=false). No universal-"
        "174k benchmark, no product/OpenCaseLaw network call, no frozen edit, "
        "no serve verdict."
    )
    state["next_recommendation"] = next_rec

    # Preserve the file's existing key order: state/evaluation.json is ordered
    # intentionally, and re-sorting it would bury the real change in a huge
    # reorder diff. Values are identical either way.
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")

    # Post-write self-check for H5.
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
        "block_present": "operational_resume_48891062356" in written,
        "all_new_refs_present": all((REPO / r).is_file() for r in new_refs),
    }
    print(json.dumps({"state": "state/evaluation.json",
                      "checks": checks,
                      "all_ok": all(checks.values()),
                      "mini": mini}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
