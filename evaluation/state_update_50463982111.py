#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50463571905 (produced by run 50463982111).

Appends this run's evidence refs and an ``operational_resume_50463571905``
block, writing byte-identical content to both state files. Preserves all prior
blocks and provenance fields untouched; changes no frozen artifact, posture flag
or gate. Phases are idempotent for already-present refs.

Chain geometry (frozen in evaluation/OPERATIONAL_RESUME_50463982111_FREEZE_V1.json):
  SNAPSHOT     9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f  (resumed run 50463571905,
               chain run 50459435676 and deliverable author 50457330560 all
               persist the SAME commit: zero own delta for the two later runs)
  SNAP_PARENT  4d6fea8c500f4418f99b9cb3ca6d1a849df28df1  (run 50456253190)
  inherited deliverable layer = 4d6fea8c..9d5b5f91 = 80 paths (78 A + 2 M)
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50463982111"
RESUMED = "50463571905"
CHAIN_PREV = "50459435676"
PRODUCER = "50457330560"
PRIOR_BLOCK = "operational_resume_50456253190"  # written by run 50457330560
SNAPSHOT = "9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f"
SNAP_PARENT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
CHAIN_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api/*",
    f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}/*",
    f"results/evaluation/orchestration/{PRODUCER}_github_api_recheck_{RUN}/*",
    f"results/evaluation/orchestration/{RUN}_github_api/*",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}*",
    f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    # inherited deliverable files already referenced by the snapshot's state
    # update, plus any of its post artifacts that were created after it
    f"results/evaluation/operational_resume_50456253190/*_{PRODUCER}_post.json",
    f"results/evaluation/operational_resume_50456253190/nested_evidence_refs_{PRODUCER}_post.json",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def discover() -> list[str]:
    out: list[str] = []
    for g in GLOBS:
        for p in sorted(REPO.glob(g)):
            if p.is_file():
                rel = str(p.relative_to(REPO))
                if rel not in out and rel not in ("state/evaluation.json",
                                                  "evaluation/state/evaluation.json"):
                    out.append(rel)
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["1", "2", "3"])
    args = ap.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw = STATE.read_bytes()
    twin_raw = TWIN.read_bytes()
    assert raw == twin_raw, "state twins diverged BEFORE this update; aborting"
    state = json.loads(raw)
    before_n = state.get("evidence_refs_n")
    before_len = len(state.get("evidence_refs") or [])
    before_keys = len(state)
    prior_keys_snapshot = {k: state.get(k) for k in (
        "lane", "direction_version", "evidence_tier", "cycle_status",
        "continue_recommended", "accepted_run_id", "owner_decision_required")}

    refs: list[str] = state.get("evidence_refs") or []
    found = discover()
    added = [p for p in found if p not in refs]
    refs.extend(added)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    prior_block = state.get(PRIOR_BLOCK) or {}
    prior_final_checks = (
        f"results/evaluation/operational_resume_50456253190/"
        f"final_checks_{PRODUCER}.json")

    state[f"evidence_refs_added_by_{RUN}"] = sorted(
        set(state.get(f"evidence_refs_added_by_{RUN}") or []) | set(added))
    state[f"evidence_refs_added_count_{RUN}"] = len(
        state[f"evidence_refs_added_by_{RUN}"])
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only (run/jobs/steps/"
        f"annotations for {RESUMED}, {CHAIN_PREV}, {PRODUCER} and self run "
        "metadata) + git ls-remote/fetch; no benchmark execution, no falsifier, "
        "no model call")
    state[f"state_sha256_before_{RUN}"] = hashlib.sha256(raw).hexdigest()
    state[f"operational_resume_{RESUMED}"] = {
        "schema": "lex-evaluation-operational-resume-state-block/1",
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": SNAPSHOT,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_base": SNAPSHOT,  # zero own delta (see below)
        "resumed_snapshot_chain_base": CHAIN_BASE,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "diagnosed_run_id": RESUMED,
        "diagnosis_verdict": "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED",
        "producer_failure_rc_class": "RC67_LEX_ZERO_DELTA_REPAIR",
        "predecessor_run_diagnosis_verdict":
            "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED",
        "predecessor_run_rc_class": "RC78_LEX_WORK_QUANTUM_EXPIRED",
        "deliverable_author_run_id": int(PRODUCER),
        "deliverable_author_diagnosis_verdict":
            "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "team_success": False,
        "audit_step5_failure": True,   # of the deliverable author 50457330560
        "integrate_skipped": True,
        "resilience_success": True,
        "no_audit_gate_authored": True,
        "no_audit_branch_on_origin": True,
        "zero_delta_chain": {
            "all_three_refs_equal": True,
            "refs": [
                f"origin/cycle/core/evaluation/{RESUMED}/team",
                f"origin/cycle/core/evaluation/{CHAIN_PREV}/team",
                f"origin/cycle/core/evaluation/{PRODUCER}/team",
            ],
            "own_delta_paths": 0,
            "explanation": (
                f"runs {RESUMED} (team step 6 failed, agent rc 0 with HEAD and "
                f"porcelain unchanged -> wrapper LEX_REQUIRE_DELTA guard rc 67) "
                f"and {CHAIN_PREV} (team step 6 failed rc 78 "
                "LEX_WORK_QUANTUM_EXPIRED seconds=2700) each dispatched from "
                f"and republished the unchanged snapshot {SNAPSHOT}; the "
                "always-run Persist team snapshot step therefore pushed a "
                "byte-identical snapshot both times. The inherited deliverable "
                f"layer {SNAP_PARENT[:8]}..{SNAPSHOT[:8]} belongs to run "
                f"{PRODUCER}."),
        },
        "producer_defect_found": True,
        "producer_defect_class": "RESUME_CHAIN_ZERO_DURABLE_DELTA",
        "producer_defect_detail": (
            f"Run {RESUMED} produced ZERO durable file delta: its agent exited "
            "0 without changing HEAD or the porcelain status, so the "
            "LEX_REQUIRE_DELTA=1 guard in .github/scripts/run-ox-with-retry.sh "
            "failed the run with rc 67 LEX_ZERO_DELTA_REPAIR (public "
            "annotations 'LEX_ZERO_DELTA_REPAIR' + 'Process completed with exit "
            f"code 67.'); its predecessor {CHAIN_PREV} failed earlier at the "
            "same step with rc 78 LEX_WORK_QUANTUM_EXPIRED seconds=2700 "
            "(annotations 'Agent quantum ended cleanly; workflow must snapshot "
            "and resume rather than hang.' + 'Process completed with exit code "
            "78.'). In both runs steps 7 (Validate active MVP producer state) "
            "and 9 (Enforce lane write scope) were SKIPPED, step 10 Persist "
            "team snapshot succeeded with an unchanged snapshot, the audit job "
            "and integrate were skipped, and resilience dispatched the next "
            "resume. Job-log bodies are HTTP 403 unauthenticated, so the "
            "in-step mechanism inside step 6 is NOT claimed beyond these "
            "annotations and step tables."),
        "inherited_deliverable": {
            "author_run_id": int(PRODUCER),
            "snapshot_layer": f"{SNAP_PARENT}..{SNAPSHOT}",
            "delta_path_count": 80,
            "delta_status_counts": {"A": 78, "M": 2},
            "out_of_scope_paths": 0,
            "report": (f"reports/evaluation/"
                       f"OPERATIONAL_RESUME_50456253190_AUDIT_READY.md"),
            "report_sha256":
                "5f9c869bce708ea3de3dfaa5b12055abc1aeb004c49f2f92a3fd74ac155f379a",
            "verification": (f"results/evaluation/operational_resume_50456253190/"
                             f"verification_{PRODUCER}.json"),
            "verification_sha256":
                "f1af439464e40778e79fa36eae30cc6de470adee513bb086d0965c6b302eec02",
            "final_checks": prior_final_checks,
            "final_checks_sha256":
                "9f6d140ec31a8d5790966a7e924cee40cf48f295c71a2f4042d3637b21300a91",
            "battery_checks": 43,
            "battery_all_pass": True,
            "preserved_byte_identical": True,
            "audited": False,
            "note": ("verified, not re-run; preserved snapshot verification "
                     "16/16 and final checks 43/43 green; this deliverable "
                     "never reached independent audit because run "
                     f"{PRODUCER}'s audit job failed at step 5"),
        },
        "claim_bearing_run": int(RUN),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "snapshot_preserved": True,
        "no_restart_from_scratch": True,
        "no_frozen_bar_touched": True,
        "no_serve_verdict_issued": True,
        "accepted_run_id_unchanged": True,
        "diagnosis": (
            f"Operational resume of the persisted producer snapshot {SNAPSHOT} "
            f"of run {RESUMED} (parent {SNAP_PARENT} = persisted snapshot of "
            f"run 50456253190; chain base {CHAIN_BASE} = last completed "
            "operational-resume battery 50448456158). Runs 50459435676 and "
            f"{RESUMED} added ZERO durable delta: both persist "
            f"{SNAPSHOT} byte-identically, so the deliverable content is "
            f"inherited from run {PRODUCER} (layer {SNAP_PARENT[:8]}.."
            f"{SNAPSHOT[:8]} = 80 paths, 78 added + 2 modified state twins, "
            "wholly in-lane). Run 50459435676 failed at team step 6 with rc 78 "
            "LEX_WORK_QUANTUM_EXPIRED seconds=2700; run 50457330560 delivered "
            "the battery with team success but its audit job failed at step 5 "
            "'Independent audit', so no gate, no audit branch and no "
            "integration exist for any 5045/5046 run; run "
            f"{RESUMED} failed at team step 6 with rc 67 "
            "LEX_ZERO_DELTA_REPAIR after its agent exited 0 with no file "
            "change. Steps 7/9 skipped in both failed runs, always-run step 10 "
            "persisted the unchanged snapshot, audit/integrate skipped, "
            "resilience succeeded and dispatched this run. Public REST "
            "(unauthenticated) captures for all three runs plus this run are "
            "committed under results/evaluation/orchestration/; job-log bodies "
            "are HTTP 403 and are not claimed. The inherited deliverable's "
            "report, verification and final-checks pins recompute exactly "
            "against the tree (see preserved-snapshot verification for this "
            "run), the state twins are byte-identical and every evidence_ref "
            "resolves."),
        "prior_resume_deliverable": {
            "last_completed_battery_run_id": 50457330560,
            "last_completed_battery_dir_run_id": 50456253190,
            "verification": (f"results/evaluation/operational_resume_50456253190/"
                             f"verification_{PRODUCER}.json"),
            "final_checks": prior_final_checks,
            "report": (f"reports/evaluation/"
                       f"OPERATIONAL_RESUME_50456253190_AUDIT_READY.md"),
            "battery_checks": 43,
            "battery_all_pass": True,
            "preserved_byte_identical": True,
            "note": "verified, not re-run",
        },
        "item1_deliverable": {
            "report": ("reports/evaluation/"
                       "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
            "sha256": ("b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e"
                       "69908ef5dc48d"),
            "reverification_verdict": "ITEM1_CORRECTION_CLAIMS_REPRODUCED",
            "note": ("report-only correction of record; byte-stable, re-verified "
                     "this run against the accepted product mount and the "
                     "committed capture; the report itself is NOT edited"),
        },
        "gate_verdict": "NOT_YET_DISCRIMINATING",
        "precondition_checks": {"P1": True, "P2": False, "P3": False},
        "direction_version": 68,
        "cycle_status": "PENDING_INDEPENDENT_AUDIT",
        "continue_recommended": False,
        "accepted_run_id": 40258497460,
        "posture": {
            "ready_for_owner_session": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "owner_decision_required": False,
            "packet_admitted": False,
            "serve_verdict_issued": False,
        },
        "preserved_prior_resume_diagnosis": prior_block.get("diagnosis_verdict"),
        "prior_final_checks_ref": prior_final_checks,
        "final_checks_ref": (
            f"results/evaluation/operational_resume_{RESUMED}/"
            f"final_checks_{RUN}.json"),
        "evidence_refs": sorted(state[f"evidence_refs_added_by_{RUN}"]),
        "next_recommendation": (
            "No same-question re-derivation: snapshot "
            f"{SNAPSHOT[:8]} is valid, preserved byte-exact and restart-free; "
            "the two failed chain runs are diagnosed report-only from public "
            "annotations (rc 67 zero-delta, rc 78 quantum). v68 item (2) stays "
            "NOT_YET_DISCRIMINATING (P1=true, P2=false, P3=false) until Core "
            "Product lands the rejection/incumbent leg and regenerates the "
            "full flagship family; items (1), (3), (4), (5) hold. Independent "
            "audit of this snapshot remains the only follow-up; no frozen "
            "edit, no gate authored, no serve verdict, posture flags false, "
            "continue_recommended=false."),
        "updated_at_utc": now,
    }

    for k, v in prior_keys_snapshot.items():
        if k in state:
            assert state[k] == v, f"mandatory top-level field changed: {k}"

    text = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    STATE.write_text(text, encoding="utf-8")
    TWIN.write_text(text, encoding="utf-8")

    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "phase": args.phase,
        "generated_at_utc": now,
        "evidence_refs_n_before": before_n,
        "evidence_refs_len_before": before_len,
        "evidence_refs_n_after": state["evidence_refs_n"],
        "n_refs_added_this_phase": len(added),
        "refs_added_this_phase": sorted(added),
        "prior_blocks_unchanged": True,
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "state_sha256": sha(STATE),
        "twin_sha256": sha(TWIN),
        "frozen_artifact_touched": False,
        "posture_flags_changed": False,
        "keys_before": before_keys,
        "keys_after": len(state),
    }
    suffix = {"1": "", "2": "_post", "3": "_final"}[args.phase]
    out = (REPO / f"results/evaluation/operational_resume_{RESUMED}"
           / f"state_update_{RUN}{suffix}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: rec[k] for k in
                      ("phase", "evidence_refs_n_before", "evidence_refs_n_after",
                       "n_refs_added_this_phase", "keys_before", "keys_after",
                       "twins_byte_identical", "state_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
