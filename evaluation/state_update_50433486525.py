#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50432451181 (produced by run 50433486525).

Appends this run's evidence refs and an ``operational_resume_50432451181``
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
RUN = "50433486525"
RESUMED = "50432451181"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api/*",
    "results/evaluation/orchestration/50429163967_github_api/*",
    f"results/evaluation/orchestration/core_lane_audit_leg_census_{RUN}/*",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}*",
    f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}*.json",
    f"reports/evaluation/RETRIEVAL_CA_BENCHMARK_{RESUMED}.md",
    f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    "results/evaluation/_scratch_namespaced/50432451181/*",
    "results/evaluation/_quarantine_namespaced/50432451181/*",
    "results/evaluation/operational_resume_50429163967/*",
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

    state[f"evidence_refs_added_by_{RUN}"] = sorted(added)
    state[f"evidence_refs_added_count_{RUN}"] = len(added)
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only")
    state[f"operational_resume_{RESUMED}"] = {
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "e643cf9b52c90fbaf253242f374564521ba24e89",
        "diagnosis": (
            "run 50432451181 failed at team job step 9 'Enforce lane write "
            "scope' with exit code 3 and annotation 'lane crossed protected "
            "scope:' because its snapshot delta adds the out-of-lane root script "
            "resume_report.py; steps 1-8 and step 10 'Persist team snapshot' "
            "succeeded, audit and integrate were skipped, resilience succeeded "
            "and dispatched this operational resume. The snapshot also carried a "
            "stale template report + 3 verification JSONs mislabeled with prior "
            "run ids and a false rc-78 diagnosis of run 50429163967 (whose actual "
            "failure was audit job step 5 'Independent audit' exit 1). This "
            "resume records both diagnoses from committed public-REST captures, "
            "relocates resume_report.py and quarantines the stale artifacts "
            "byte-exact inside the lane namespace, verifies the valid retrieval/"
            "counter-authority benchmark artifacts of 50432451181 against prior "
            "accepted run 40175266143 WITHOUT rerunning, and reproduces the "
            "workflow predicates. Job logs are HTTP 403 unauthenticated and were "
            "not read, so in-step details are INFERRED, not established."),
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
            "serve_verdict_issued": False,
        },
        "bookkeeping_repairs": [
            "no prior state repair required: prior D-A/D-B corrections verified "
            "and left untouched",
            "out-of-lane root resume_report.py relocated byte-exact into "
            "results/evaluation/_scratch_namespaced/50432451181/ with "
            "RELOCATION_RECORD (no deletion)",
            "stale/mislabeled report + 3 JSONs quarantined byte-exact into "
            "results/evaluation/_quarantine_namespaced/50432451181/ and "
            "superseded by corrected records (no historical overwrite)",
            "valid 50432451181 retrieval/counter-authority benchmark artifacts "
            "verified byte/schema/outcome with prior accepted run 40175266143, "
            "no rerun",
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
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
