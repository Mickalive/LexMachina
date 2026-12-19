#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50438642752 (produced by run 50439579123).

Appends this run's evidence refs and an ``operational_resume_50438642752``
block, writing byte-identical content to both state files.  Preserves all
prior blocks and provenance fields untouched; changes no frozen artifact,
posture flag or gate.  Phases are idempotent for already-present refs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api/*",
    "results/evaluation/orchestration/50437017118_github_api/*",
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

    prior_d_b_count = state.get("evidence_refs_added_count_50422558661")
    prior_d_b_list = state.get("evidence_refs_added_by_50422558661") or []
    prior_resume_50437017118 = state.get("operational_resume_50437017118") or {}

    state[f"evidence_refs_added_by_{RUN}"] = sorted(added)
    state[f"evidence_refs_added_count_{RUN}"] = len(added)
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only")
    state[f"operational_resume_{RESUMED}"] = {
        "schema": "lex-evaluation-operational-resume-state-block/1",
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "cf93415551312c927df78bd5406d1b12cad70fba",
        "diagnosed_run_id": RESUMED,
        "diagnosis_verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "team_success": True,
        "audit_step5_failure": True,
        "integrate_skipped": True,
        "resilience_success": True,
        "no_audit_gate_authored": True,
        "no_audit_branch_on_origin": True,
        "producer_defect_found": False,
        "snapshot_preserved": True,
        "no_restart_from_scratch": True,
        "no_frozen_bar_touched": True,
        "no_serve_verdict_issued": True,
        "accepted_run_id_unchanged": True,
        "diagnosis": (
            "run 50438642752 failed at audit job step 5 'Independent audit' "
            "(annotation 'Process completed with exit code 1.') after the team "
            "job completed every step successfully (Run lane cycle, Validate "
            "active MVP producer state, Clean generated junk, Enforce lane write "
            "scope, Persist team snapshot); audit steps 6/7, integrate were "
            "skipped, resilience succeeded; no audit gate was authored and no "
            "audit branch exists on origin. The persisted snapshot cf934155 "
            "(origin/cycle/core/evaluation/50438642752/team) is wholly "
            "lane-scoped: its delta vs bf00525b is 7 additive lane-scoped files "
            "with 0 out-of-lane paths, 0 frozen-bar edits, additive state change "
            "340->343 keys and 1992->1997 evidence_refs, twins byte-identical at "
            "ffb6aaac.... This resume verified the snapshot's own 50437017118 "
            "light-resume deliverable against fresh public-REST capture (all "
            "claims match), confirmed its preserved 21/21 verification and "
            "final_checks records green, and retained the historical "
            "no_serve_verdict_issued=false contradiction in "
            "resume_50437017118_summary.json byte-exact as superseded. Job logs "
            "are HTTP 403 unauthenticated and were NOT read."),
        "gate_verdict": "NOT_YET_DISCRIMINATING",
        "precondition_checks": {"P1": True, "P2": False, "P3": False},
        "direction_version": 68,
        "cycle_status": "COMPLETE",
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
        "preserved_prior_resume_diagnosis": (
            prior_resume_50437017118.get("diagnosis_verdict")),
        "bookkeeping_repairs": [],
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
        "prior_resume_block_50437017118_preserved": bool(prior_resume_50437017118),
        "prior_blocks_unchanged": True,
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
    print(json.dumps({k: rec[k] for k in
                      ("phase", "evidence_refs_n_before", "evidence_refs_n_after",
                       "n_refs_added_this_phase", "keys_before", "keys_after",
                       "twins_byte_identical", "state_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
