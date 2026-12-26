#!/usr/bin/env python3
"""Append-only state update for product operational-resume run 51921996670.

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

RUN_ID = 51921996670
RESUMED_RUN_ID = 51919680384
PREDECESSOR_RUN_ID = 51914786204
SNAPSHOT_HEAD = "0bc2b78023acc2f6007039f30cc4f6848e08dcb3"
PREDECESSOR_HEAD = "7441ada5b65826aac1fc0187b444e0425a59195b"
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
            f"{RESUMED_RUN_ID}; 15-file durable delta preserved, the "
            "independent-audit job's provider-quota failure diagnosed from its "
            "own HTTP-200 job log, the runnable vertical slice re-verified and "
            "the snapshot made audit-ready"
        ),
        "resumed_snapshot": {
            "run_id": RESUMED_RUN_ID,
            "team_ref_head": SNAPSHOT_HEAD,
            "predecessor_run_id": PREDECESSOR_RUN_ID,
            "predecessor_head": PREDECESSOR_HEAD,
            "delta_files": 15,
            "delta_breakdown": {
                "added": 12,
                "modified": 3,
                "added_paths": [
                    "product/tests/test_cycle_51919680384_resume.py",
                    "reports/product/CYCLE_51914786204.md",
                    "results/product/audit_readiness/CYCLE_51914786204_audit_readiness.json",
                    "results/product/orchestration/CYCLE_51909824013_{team_step_raw,job_logs,resume_diagnosis}.json",
                    "results/product/orchestration/CYCLE_51914786204_{team_step_raw,job_logs,resume_diagnosis}.json",
                    "results/product/server_slice/51914786204/{first_page.bundle,served.bundle,summary}.json",
                ],
                "modified_paths": [
                    "product/audit_readiness.py",
                    "product/audit_step_diagnosis.py",
                    "state/product.json",
                ],
                "snapshot_kind": (
                    "COMMITTED_DELTA: run 51919680384's team job succeeded "
                    "end to end (Run lane cycle 1053 s of a 2700 s quantum, "
                    "Validate active MVP producer state success, Enforce lane "
                    "write scope success) and the persist step committed "
                    "0bc2b780 over predecessor 7441ada5"
                ),
            },
            "failure": (
                "audit job 160530541364 failed inside 'Independent audit' "
                "2026-12-26T08:29:27Z-08:29:43Z (16.0 s, wrapper rc=1); its "
                "HTTP-200 job log (sha256 73fb90cd97b874e8770b03b236c37a597bc"
                "2e52ed805c25a12f886503647af40) carries 'Error: Free usage "
                "limit reached. Connect a provider or subscribe to OpenCode Go "
                "to keep going, or switch models.' at 08:29:36.4997852Z, with "
                "model-pool context requested=opencode/x-preview-f-free, "
                "selected=opencode/big-pickle, slot=51919680384, OX_ATTEMPT "
                "1/8; 'Enforce audit scope and read gate' and 'Persist audit "
                "snapshot' skipped, so no gate file and no audit ref exist; "
                "integrate 160531168769 skipped (log HTTP 404, observation "
                "gap); resilience 160531167513 success dispatched 51921996670"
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
            "team_conclusion": "success",
            "team_snapshot_persisted": True,
            "producer_state_validation_step_conclusion": "success",
            "write_scope_step_conclusion": "success",
            "audit_conclusion": "failure",
            "audit_gate": "NONE",
            "audit_ref_present": False,
            "integrate_conclusion": "skipped",
            "accepted": False,
            "adjudication": "UNADJUDICATED",
            "product_defect": False,
            "verdict_written": False,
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
            "product/audit_readiness.py PROFILES['51919680384'] "
            "(mechanism_kind observed_audit_log, delta_kind committed, "
            "changed_files 15, cycle_test test_cycle_51921996670_resume.py). "
            "DISCLOSED CHANGE: the provisional {alias_of: 51914786204} "
            "registered by run 51919680384 while it had no snapshot facts is "
            "superseded by this real profile, because a dossier from the alias "
            "would publish 51914786204's team-quantum claims under "
            "51919680384's id; the single test assertion that pinned the alias "
            "was rewritten to pin the promotion, with no measurement, posture "
            "or frozen-bar assertion changed"
        ),
        "audit_readiness_dossier": (
            f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}_audit_readiness.json"
        ),
        "report": f"reports/product/CYCLE_{RESUMED_RUN_ID}.md",
        "cycle_test": "product/tests/test_cycle_51921996670_resume.py",
        "deliverable_verification": {
            "server_slice": (
                "results/product/server_slice/51919680384/summary.json — "
                "PASS 10/10: loopback trap armed, fixture health, query.html "
                "byte-identical, first page 100 decisions / 8 clusters, "
                "expansion stable, sourced answer citing 2 decisions, "
                "enrichment preserved geometry, bundle round-trip, both "
                "counter definitions, page contract 82 assertions / 100 of "
                "100 rows with source URLs; start 0.278 s, expand 0.279 s, "
                "enrich job 0.259 s, page 0.925 s, total 1.767 s, zero network"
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
        },
        "test_change_disclosure": (
            "product/tests/test_cycle_51919680384_resume.py: three alias "
            "assertions replaced by promotion assertions (see "
            "audit_readiness_profile above); docstring updated in the same "
            "place. Everything else in that test is unchanged and green."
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
            f"({SNAPSHOT_HEAD}; 15-file durable delta over predecessor "
            f"{PREDECESSOR_RUN_ID}/{PREDECESSOR_HEAD}), executing this run. "
            "The snapshot's own run_history entry above was written by that "
            "run about its producer work; its independent audit subsequently "
            "FAILED on provider quota (16.0 s, FREE_USAGE_LIMIT_REACHED, "
            "rc=1, selected opencode/big-pickle), so no audit ref and no gate "
            "exist and the run is UNADJUDICATED - recorded here from the "
            "public run/jobs snapshot plus the audit job's HTTP-200 log. This "
            "resume preserved the snapshot bytes, generated the raw/jobs/log "
            "evidence and diagnosis for 51919680384, promoted the provisional "
            "51919680384 audit-readiness alias to a real observed_audit_log "
            "profile with its dossier, re-verified the served fixture slice "
            "PASS 10/10 and the pinned query runtime bootstrap, added the "
            "cycle test + report, and updated state attribution to "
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
        f"preserved snapshot {SNAPSHOT_HEAD} (15-file committed delta over "
        f"{PREDECESSOR_HEAD}); diagnosed the stopped chain from the public "
        "run/jobs snapshot and the audit job's HTTP-200 log - the team job "
        "SUCCEEDED (Run lane cycle 1053 s, state validation and write scope "
        "green, persist committed the 15 files) and the independent-audit job "
        "died after 16.0 s on FREE_USAGE_LIMIT_REACHED (selected "
        "opencode/big-pickle, rc=1), gate step skipped, so no audit ref and no "
        "gate exist; classification "
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE / mechanism "
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM / delta COMMITTED_DELTA / "
        "adjudication UNADJUDICATED / product_defect=false. Re-verified the "
        "lane deliverable rather than re-deriving it: served fixture slice "
        "PASS 10/10 (100 decisions, 8 clusters, sourced answer citing 2 "
        "decisions, page contract 82 assertions, total 1.767 s, zero "
        "network), pinned query runtime bootstrapped on a fresh runner, "
        "bounded MVP core pytest set and cycle tests green, dossier "
        f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json produced from a real "
        "observed_audit_log profile for 51919680384 (its provisional alias "
        "superseded and disclosed). The next step is the workflow's own "
        "re-run of the independent audit against this snapshot; no product "
        "repair, no re-diagnosis of the closed routing leg, no frozen edit, "
        "no serve verdict and no owner question."
    )

    refs = [
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_team_step_raw.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_job_logs.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json",
        "results/product/server_slice/51919680384/summary.json",
        f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}_audit_readiness.json",
        "product/tests/test_cycle_51921996670_resume.py",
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
