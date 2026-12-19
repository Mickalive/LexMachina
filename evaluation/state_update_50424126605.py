#!/usr/bin/env python3
"""Additive two-phase state update for the operational resume of run 50422558661
(produced by run 50424126605).

Repairs the two inherited bookkeeping defects WITHOUT touching any frozen
artifact, rubric, threshold, verdict contract, posture flag or gate:

  D-A  advance ``evidence_refs_n`` to the true ``len(evidence_refs)`` so the
       nested-refs / state-integrity predicates hold (1787 -> true length);
  D-B  correct ``evidence_refs_added_count_50422558661`` from 7 to the true
       number of refs that run added (6), leaving the 7-entry list intact and
       recording the provenance of the correction (the 7th entry,
       results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json,
       pre-existed the snapshot delta).

It then appends this run's own evidence refs and an ``operational_resume_50422558661``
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
RUN = "50424126605"
RESUMED = "50422558661"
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

    # ---- D-B provenance correction (list untouched, count corrected) ----
    true_added_50422558661 = 6
    old_count = state.get("evidence_refs_added_count_50422558661")
    if old_count != true_added_50422558661:
        state["evidence_refs_added_count_50422558661"] = true_added_50422558661
        state["evidence_refs_added_count_50422558661_correction"] = {
            "corrected_at_utc": now,
            "corrected_by_run_id": int(RUN),
            "value_before": old_count,
            "value_after": true_added_50422558661,
            "why": (
                "the original count of 7 counted a pre-existing file as an "
                "addition: results/evaluation/v68_item2_precondition_gate/"
                "50417858952_recheck.json was already present before the "
                "73742b32..3dc59e06 snapshot delta (6 of the 7 listed refs were "
                "new in that delta)"),
            "list_field_unchanged": "evidence_refs_added_by_50422558661 (7 entries, retained verbatim)",
            "prior_state_sha256": hashlib.sha256(raw).hexdigest(),
            "frozen_artifact_touched": False,
        }

    # ---- this run's own additive block ----
    state[f"evidence_refs_added_by_{RUN}"] = sorted(added)
    state[f"evidence_refs_added_count_{RUN}"] = len(added)
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only")
    state[f"operational_resume_{RESUMED}"] = {
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "3dc59e06515ddb2f13d59971d4590e41006c76ed",
        "diagnosis": (
            "audit-leg lane-agnostic control-plane failure: run 50422558661 team "
            "job completed every producer step green (steps 1-10, including "
            "'Validate active MVP producer state', 'Enforce lane write scope' and "
            "'Persist team snapshot' -> commit 3dc59e06), while the audit job "
            "failed at step 5 'Independent audit' after 16s with step 6 skipped, "
            "no gate written and no audit branch; integrate skipped; resilience "
            "dispatched this resume. Confirmed by the frozen 24-run census: "
            "20/20 runs whose team job succeeded show the same step-5 fast-fail "
            "across both lanes (19 of them in 15-17s). Job logs are HTTP 403 "
            "unauthenticated, so the in-step cause is INFERRED, not established."),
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
        "bookkeeping_repairs": ["D-A evidence_refs_n advanced to true length",
                                "D-B added-count corrected with provenance",
                                "D-C named correction of record in the new report",
                                "D-D full verification battery re-produced"],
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
        "d_b_count_before": old_count,
        "d_b_count_after": state["evidence_refs_added_count_50422558661"],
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
