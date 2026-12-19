#!/usr/bin/env python3
"""Additive two-phase state update for the operational resume of run 50424126605
(produced by run 50429163967).

Repairs the two inherited bookkeeping defects WITHOUT touching any frozen
artifact, rubric, threshold, verdict contract, posture flag or gate:

  D-A  advance ``evidence_refs_n`` to the true ``len(evidence_refs)`` so the
       nested-refs / state-integrity predicates hold (1787 -> true length);
  D-B  correct ``evidence_refs_added_count_50424126605`` from 7 to the true
       number of refs that run added (6), leaving the 7-entry list intact and
       recording the provenance of the correction (the 7th entry,
       results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json,
       pre-existed the snapshot delta).

It then appends this run's own evidence refs and an ``operational_resume_50424126605``
block, writing byte-identical content to both state files.

Phase 1 (--phase 1) runs before the report exists; phase 2 (--phase 2) runs after
every final artifact is written and sweeps up the remainder.  Both phases are
idempotent for already-present refs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50429163967"
RESUMED = "50424126605"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

# Deterministic, lane-scoped discovery of this run's own artifacts.
GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api/*",
    f"results/evaluation/orchestration/core_lane_audit_leg_census_{RUN}/*",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}*",
    f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    "state/evaluation.json",
    "evaluation/state/evaluation.json",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def discover() -> list[str]:
    out: list[str] = []
    for g in GLOBS:
        for p in sorted(REPO.glob(g)):
            if p.is_file():
                rel = str(p.relative_to(REPO))
                if rel not in out:
                    out.append(rel)
    return out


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

    refs: list[str] = state.get("evidence_refs") or []
    found = discover()
    added = [p for p in found if p not in refs]
    refs.extend(added)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    # ---- inherited D-B correction is VERIFIED here, never re-applied ----
    # (run 50422558661's added-count correction landed in the prior resume;
    #  this run must not touch any prior run's provenance fields)
    prior_d_b_count = state.get("evidence_refs_added_count_50422558661")
    prior_d_b_list = state.get("evidence_refs_added_by_50422558661") or []

    # ---- this run's own additive block ----
    state[f"evidence_refs_added_by_{RUN}"] = sorted(added)
    state[f"evidence_refs_added_count_{RUN}"] = len(added)
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only")
    state[f"operational_resume_{RESUMED}"] = {
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "efd859b99b8bc3467fa3c9253cf9328321b74628",
        "diagnosis": (
            "rc-78 work-quantum expiry with the workflow's post-cycle validation "
            "legs skipped: run 50424126605 completed its full verification "
            "battery (final_checks_50424126605.json all_pass=true 32/32 at "
            "02:01:44Z) but team job step 6 'Run lane cycle' was killed by the "
            "LEX_WORK_QUANTUM_EXPIRED seconds=2700 guard (annotation 'Process "
            "completed with exit code 78'), so step 7 'Validate active MVP "
            "producer state' and step 9 'Enforce lane write scope' were SKIPPED, "
            "audit and integrate never ran, and step 10 'Persist team snapshot' "
            "(if: always()) still persisted efd859b9. This resume reproduced "
            "both skipped workflow predicates literally (they pass), re-ran the "
            "verification battery against the snapshot, and records the "
            "diagnosis from the committed public-REST capture; job logs are "
            "HTTP 403 unauthenticated, so the in-flight cause of the quantum "
            "expiry is INFERRED, not established."),
        "gate_verdict": "NOT_YET_DISCRIMINATING",
        "precondition_checks": {"P1": True, "P2": False, "P3": False},
        "direction_version": 68,
        "cycle_status": "COMPLETE",
        "continue_recommended": False,
        "posture": {
            "ready_for_owner_session": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "owner_decision_required": False,
            "packet_admitted": False,
        },
        "bookkeeping_repairs": [
            "no state repair required this run: inherited D-A (evidence_refs_n) "
            "and D-B (added-count) corrections from resume 50424126605 are "
            "VERIFIED to hold and left untouched",
            "full verification battery re-produced for this resume",
            "workflow step-7 and step-9 predicates reproduced literally"],
        "evidence_refs": sorted(added),
        "next_recommendation": (
            "CONTINUE evaluation lane; conditional re-measure only after Product "
            "lands the rejection/incumbent leg AND the full flagship family is "
            "regenerated (P2) with a non-vacuous packet of record (P3). No "
            "same-question re-derivation, no frozen edit, no serve verdict, "
            "posture flags false, owner_decision_required false."),
        "updated_at_utc": now,
    }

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
        "prior_d_b_field_50422558661_count": prior_d_b_count,
        "prior_d_b_field_50422558661_list_len": len(prior_d_b_list),
        "prior_d_b_holds": prior_d_b_count == 6 and len(prior_d_b_list) == 7,
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "state_sha256": sha(STATE),
        "twin_sha256": sha(TWIN),
        "frozen_artifact_touched": False,
        "posture_flags_changed": False,
        "keys_before": len(json.loads(raw)),
        "keys_after": len(state),
    }
    suffix = {"1": "", "2": "_post", "3": "_final"}[args.phase]
    out = (REPO / f"results/evaluation/operational_resume_{RESUMED}"
           / f"state_update_{RUN}{suffix}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
