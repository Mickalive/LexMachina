#!/usr/bin/env python3
"""Append-only state update for product operational-resume run 51926016621.

Writes exactly one new cycle block, one run_history entry, the current-cycle
pointer fields and new evidence_refs.  Every historical block, every prior
run_history entry, the accepted pointer and the fail-closed posture are left
byte-identical; the script asserts that before writing.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state" / "product.json"

RUN_ID = 51926016621
RESUMED_RUN_ID = 51921996670
PREDECESSOR_RUN_ID = 51919680384
SNAPSHOT_HEAD = "d4e29266afa2ef32cf92a536e592cfd88659ce71"
PREDECESSOR_HEAD = "0bc2b78023acc2f6007039f30cc4f6848e08dcb3"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

POSTURE_TRUE = ("continue_recommended",)
POSTURE_FALSE = ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session")


def main() -> int:
    state = json.loads(STATE.read_text(encoding="utf-8"))

    # ---- fail-closed invariants the update must not move ----------------
    assert state["lane"] == "product"
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    for key in POSTURE_TRUE:
        assert state[key] is True, key
    for key in POSTURE_FALSE:
        assert state[key] is False, key
    assert state["v68_delivery"]["status"] == "LANDED"
    assert f"cycle_{RUN_ID}_operational_resume" not in state
    history_before = json.dumps(state.get("run_history"), sort_keys=True)
    blocks_before = {k: json.dumps(v, sort_keys=True)
                     for k, v in state.items() if k.startswith("cycle_")}

    block = {
        "schema": "product-operational-resume/1",
        "run_id": RUN_ID,
        "repair_round": 0,
        "direction_version": 68,
        "mode": (
            "OPERATIONAL RESUME from persisted producer snapshot of run "
            f"{RESUMED_RUN_ID}; 14-file durable delta preserved, the "
            "independent-audit job's provider-quota failure diagnosed from its "
            "own HTTP-200 job log and re-checked against the remote refs, the "
            "runnable vertical slice re-verified and the snapshot made "
            "audit-ready"
        ),
        "resumed_snapshot": {
            "run_id": RESUMED_RUN_ID,
            "team_ref_head": SNAPSHOT_HEAD,
            "predecessor_run_id": PREDECESSOR_RUN_ID,
            "predecessor_head": PREDECESSOR_HEAD,
            "delta_files": 14,
            "delta_breakdown": {
                "added": 11,
                "modified": 3,
                "added_paths": [
                    "product/state_update_51921996670.py",
                    "product/tests/test_cycle_51921996670_resume.py",
                    "product/tests/test_dossier_51919680384.py",
                    "reports/product/CYCLE_51919680384.md",
                    "results/product/audit_readiness/CYCLE_51919680384_audit_readiness.json",
                    "results/product/orchestration/CYCLE_51919680384_{team_step_raw,job_logs,resume_diagnosis}.json",
                    "results/product/server_slice/51919680384/{first_page.bundle,served.bundle,summary}.json",
                ],
                "modified_paths": [
                    "product/audit_readiness.py",
                    "product/tests/test_cycle_51919680384_resume.py",
                    "state/product.json",
                ],
                "snapshot_kind": (
                    "COMMITTED_DELTA: run 51921996670's team job succeeded "
                    "end to end (Run lane cycle 1983 s of a 2700 s quantum, "
                    "Validate active MVP producer state success, Enforce lane "
                    "write scope success) and the persist step committed "
                    "d4e29266 over predecessor 0bc2b780"
                ),
            },
            "failure": (
                "audit job 160543058123 failed inside 'Independent audit' "
                "2026-12-26T09:06:59Z-09:07:15Z (16.0 s, wrapper rc=1); its "
                "HTTP-200 job log (sha256 9728c257a72abbc736ce159b50100d6013"
                "c85c5f9f9e7024d2b3547d3afe3fb2) carries 'Error: Free usage "
                "limit reached. Connect a provider or subscribe to OpenCode Go "
                "to keep going, or switch models.' at 09:07:07.0080025Z, with "
                "model-pool context LEX_MODEL_POOL size=4 "
                "slot=core:product:v68:51921996670 "
                "requested=opencode/x-preview-f-free "
                "selected=opencode/mimo-v2.6-flash-free index=0; LEX_OX_ATTEMPT "
                "=1/8 quantum=2700s; 'Enforce audit scope and read gate' and "
                "'Persist audit snapshot' skipped, so no gate file and no audit "
                "ref exist (re-checked against git ls-remote this cycle); "
                "integrate 160543912911 skipped (log HTTP 404, observation "
                "gap); resilience 160543911835 success dispatched 51926016621"
            ),
        },
        "orchestration_of_record": {
            "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
            "mechanism": "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM",
            "failed_job": "audit",
            "failed_step": "Independent audit",
            "independent_audit_step_seconds": 16.0,
            "quantum_expired": False,
            "quantum_seconds": None,
            "exit_code": 1,
            "log_cause": "FREE_USAGE_LIMIT_REACHED",
            "log_cause_kind": "provider_quota",
            "log_sha256": "9728c257a72abbc736ce159b50100d6013c85c5f9f9e7024d2b3547d3afe3fb2",
            "selected_model": "opencode/mimo-v2.6-flash-free",
            "ox_attempt": "1/8",
            "team_conclusion": "success",
            "team_lane_cycle_seconds": 1983,
            "team_snapshot_persisted": True,
            "producer_state_validation_step_conclusion": "success",
            "write_scope_step_conclusion": "success",
            "audit_conclusion": "failure",
            "audit_gate": "NONE",
            "audit_ref_present": False,
            "audit_ref_rechecked_against_remote": True,
            "integrate_conclusion": "skipped",
            "accepted": False,
            "adjudication": "UNADJUDICATED",
            "product_defect": False,
            "verdict_written": False,
            "consecutive_audit_quota_deaths": 2,
            "requirement_20": (
                "a provider-quota death of the independent-audit agent is not "
                "a product defect, not an audit verdict and not a human-gate "
                "problem; the required next step is a workflow re-run of the "
                "independent audit against this snapshot"
            ),
        },
        "diagnosis": f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json",
        "raw_snapshot": f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_team_step_raw.json",
        "job_logs": f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_job_logs.json",
        "predecessor_diagnosis": f"results/product/orchestration/CYCLE_{PREDECESSOR_RUN_ID}_resume_diagnosis.json",
        "audit_readiness_profile": (
            "product/audit_readiness.py PROFILES['51921996670'] "
            "(mechanism_kind observed_audit_log, delta_kind committed, "
            "changed_files 14, cycle_test test_cycle_51926016621_resume.py). "
            "DISCLOSED SHAPE FACT: no provisional alias existed for this run id "
            "- select_profile('51921996670') would have failed closed - so this "
            "is a first registration, not an alias supersession; nothing "
            "historical was rewritten to create it"
        ),
        "audit_readiness_dossier": (
            f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}_audit_readiness.json"
        ),
        "report": f"reports/product/CYCLE_{RESUMED_RUN_ID}.md",
        "cycle_test": "product/tests/test_cycle_51926016621_resume.py",
        "dossier_test": "product/tests/test_dossier_51921996670.py",
        "deliverable_verification": {
            "server_slice": (
                "results/product/server_slice/51921996670/summary.json — "
                "PASS 10/10: loopback trap armed, fixture health, query.html "
                "byte-identical, first page 100 decisions / 8 clusters, "
                "expansion stable, sourced answer citing 2 decisions, "
                "enrichment preserved geometry, bundle round-trip, both "
                "counter definitions, page contract 82 assertions / 100 of "
                "100 rows with source URLs; start 0.234 s, expand 0.261 s, "
                "enrich job 0.255 s, page 1.216 s, total 1.988 s, zero network"
            ),
            "runtime_preflight": (
                "fresh runner had no numpy/scipy/sklearn/pytest; "
                "product/bootstrap_query_env.sh installed the lane's free "
                "pins (numpy 2.5.4, scipy 1.18.1, scikit-learn 1.9.1, "
                "pytest 9.1.1); the core-lane team job installing nothing is "
                "the already-recorded control-plane gap, not edited here"
            ),
            "v68_ordered_work": (
                "consumed, not re-derived: v68_delivery.status=LANDED "
                "(rejection/incumbent leg, landed e840de1d, first accepted "
                "40125024681, re-verified 40247189361) and fixed-path family "
                "CYCLE_40257275384.json = 49 bundles / 4900 decisions / 55 "
                "verified rows / 0 verified-and-defective / 0 false rejects "
                "with bstger_SK.2023.49 retained (REPORTED-ONLY)"
            ),
            "full_suite_negative_evidence": (
                "python3 -m pytest product/tests -q on this cycle's final "
                "tree = 215 failed / 1683 passed / 23 skipped (1921 "
                "collected) against a clean worktree baseline at the snapshot "
                "commit d4e29266 of 214 failed / 1670 passed / 23 skipped "
                "(1907 collected); the +14 collected are exactly this cycle's "
                "14 new tests, all green; the failure sets are identical "
                "except path prefixes and EXACTLY ONE real difference - "
                "test_cycle_40234815780's write-scope guard, which inspects "
                "uncommitted changes and therefore flags this cycle's new "
                "results/product/server_slice/51921996670 bytes until they "
                "are persisted (verified green on a temporary commit of the "
                "same bytes: 21 passed, then reset so the workflow persist "
                "step stays the committer of record); the other 214 are "
                "pre-existing missing legacy 174k/fractal-map data plus "
                "superseded historical state pins, none in MVP_CORE_TESTS"
            ),
        },
        "test_change_disclosure": (
            "ONE existing assertion was repaired, disclosed here: "
            "product/tests/test_cycle_51921996670_resume.py:270 asserted "
            "current_cycle_run_id == EXECUTING_RUN_ID, which cannot survive "
            "the append-only state contract - every later operational resume "
            "advances that pointer - and is the measured reason "
            "test_cycle_40259640985_resume sits in the report's pre-existing "
            "red list. It now uses the monotone form "
            "current_cycle_run_id >= EXECUTING_RUN_ID already used by "
            "test_cycle_51919680384_resume.py:444, "
            "test_cycle_51903862402_resume.py:298, "
            "test_cycle_40284658455.py:138 and "
            "test_cycle_47617844948.py:93; the block and run_history "
            "assertions that prove the 51921996670 update landed are "
            "untouched. The new cycle test "
            "product/tests/test_cycle_51926016621_resume.py uses the same "
            "monotone form from the start. No claim, posture, measurement, "
            "frozen-bar or verdict assertion was changed; the cycle test and "
            "the dossier test of this cycle are new files. Separately (no "
            "existing test touched): the cycle test "
            "product/tests/test_cycle_51926016621_resume.py asserts profile, "
            "diagnosis, state block, report, runnable slice and content pins "
            "but deliberately NOT the dossier it would be run inside; dossier "
            "assertions live in product/tests/test_dossier_51921996670.py, "
            "which no dossier generation executes (the self-reference deadlock "
            "recorded in the previous report, measured, not hypothesised)"
        ),
        "posture": {
            "continue_recommended": True,
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "packet_admitted": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "date": NOW,
    }

    state[f"cycle_{RUN_ID}_operational_resume"] = block

    state["run_history"].append({
        "run_id": str(RUN_ID),
        "repair_round": 0,
        "status": "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR",
        "audit_gate": "NONE_YET",
        "summary": (
            f"Operational resume of snapshot {RESUMED_RUN_ID} "
            f"({SNAPSHOT_HEAD}; 14-file durable delta over predecessor "
            f"{PREDECESSOR_RUN_ID}/{PREDECESSOR_HEAD}), executing this run. "
            "The snapshot's own run_history entry above was written by that "
            "run about its producer work; its independent audit subsequently "
            "FAILED on provider quota (16.0 s, FREE_USAGE_LIMIT_REACHED, "
            "rc=1, selected opencode/mimo-v2.6-flash-free), so no audit ref "
            "and no gate exist and the run is UNADJUDICATED - recorded here "
            "from the public run/jobs snapshot plus the audit job's HTTP-200 "
            "log, with the absence of the audit ref re-checked against "
            "git ls-remote. This resume preserved the snapshot bytes, "
            "generated the raw/jobs/log evidence and diagnosis for "
            "51921996670, registered a real observed_audit_log profile with "
            "its dossier, re-verified the served fixture slice PASS 10/10 and "
            "the pinned query runtime bootstrap, measured the full-suite "
            "negative evidence against a clean worktree of the snapshot, "
            "added the cycle test + report, and updated state attribution to "
            f"{RUN_ID} with appended chain history. Accepted pointer "
            "CYCLE_40284658455/7be4480e unchanged; posture fail-closed; no "
            "frozen bar, rubric, threshold or verdict contract touched; no "
            "audit gate minted. UNADJUDICATED pending independent audit."
        ),
        "report": f"reports/product/CYCLE_{RESUMED_RUN_ID}.md",
        "diagnosis": f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json",
        "date": NOW,
    })

    state["current_cycle_run_id"] = RUN_ID
    state["last_repair_round"] = 0
    state["last_updated"] = NOW
    state["next_recommendation"] = (
        "Direction v68 / FAST MVP, executing cycle "
        f"{RUN_ID} (OPERATIONAL RESUME of snapshot {RESUMED_RUN_ID}; "
        "UNADJUDICATED pending independent audit). WHAT THIS CYCLE DID: "
        f"preserved snapshot {SNAPSHOT_HEAD} (14-file committed delta over "
        f"{PREDECESSOR_HEAD}); diagnosed the stopped chain from the public "
        "run/jobs snapshot and the audit job's HTTP-200 log - the team job "
        "SUCCEEDED (Run lane cycle 1983 s, state validation and write scope "
        "green, persist committed the 14 files) and the independent-audit job "
        "died after 16.0 s on FREE_USAGE_LIMIT_REACHED (selected "
        "opencode/mimo-v2.6-flash-free, OX_ATTEMPT 1/8, rc=1), gate step "
        "skipped, so no audit ref and no gate exist (absence re-checked with "
        "git ls-remote); classification "
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE / mechanism "
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM / delta COMMITTED_DELTA / "
        "adjudication UNADJUDICATED / product_defect=false. Re-verified the "
        "lane deliverable rather than re-deriving it: served fixture slice "
        "PASS 10/10 (100 decisions, 8 clusters, sourced answer citing 2 "
        "decisions, page contract 82 assertions, total 1.988 s, zero "
        "network), pinned query runtime bootstrapped on a fresh runner, "
        "bounded MVP core pytest set and cycle tests green, dossier "
        f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json produced from a real "
        "observed_audit_log profile registered first-time for 51921996670, "
        "and the full-suite red (215 failed) reproduced identically in a "
        "clean worktree at the snapshot commit so the negative evidence is "
        "attributed, not asserted. The next step is the workflow's own "
        "re-run of the independent audit against this snapshot; no product "
        "repair, no re-diagnosis of the closed routing leg, no frozen edit, "
        "no serve verdict and no owner question."
    )

    refs = [
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_team_step_raw.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_job_logs.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json",
        "results/product/server_slice/51921996670/summary.json",
        f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}_audit_readiness.json",
        "product/tests/test_cycle_51926016621_resume.py",
        "product/tests/test_dossier_51921996670.py",
        f"reports/product/CYCLE_{RESUMED_RUN_ID}.md",
        "product/bootstrap_query_env.sh -> pinned numpy 2.5.4 / scipy 1.18.1 / scikit-learn 1.9.1 / pytest 9.1.1 on a fresh runner",
    ]
    for ref in refs:
        if ref not in state["evidence_refs"]:
            state["evidence_refs"].append(ref)

    # ---- invariants re-checked AFTER the edit --------------------------
    for key in POSTURE_TRUE:
        assert state[key] is True, key
    for key in POSTURE_FALSE:
        assert state[key] is False, key
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["v68_delivery"]["status"] == "LANDED"
    assert json.dumps(state.get("run_history")[:-1], sort_keys=True) == history_before
    for key, value in blocks_before.items():
        if key == f"cycle_{RUN_ID}_operational_resume":
            continue
        assert json.dumps(state[key], sort_keys=True) == value, key
    assert f"cycle_{RUN_ID}_operational_resume" not in blocks_before

    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(f"state/product.json updated: run {RUN_ID}, block + run_history "
          f"entry appended at {NOW}; historical blocks and run_history "
          "prefix byte-identical")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
