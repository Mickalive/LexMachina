#!/usr/bin/env python3
"""Additive, idempotent state update for operational-resume run 48960375336.

Contract (same as prior lane state-update scripts):
  * appends this run's refs to BOTH state files, each only if the file exists;
    re-derives evidence_refs_n;
  * adds ``operational_resume_48959602334`` and ``state_update_48960375336``
    blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, ref or prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68).

Run: python evaluation/state_update_48960375336.py [--extra-refs path ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48960375336
RESUMED_RUN = 48959602334
VERIFIED_CLAIM_RUN = 48953045494
ACCEPTED_RUN_ID = 40258497460
DIRV = 68

OUT = f"results/evaluation/operational_resume_{RUN}"
HYP_REL = "evaluation/OPERATIONAL_RESUME_48959602334_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/OPERATIONAL_RESUME_48959602334_FREEZE_V1.json"
INSTR_REL = "evaluation/operational_resume_48959602334.py"
TESTRUN_REL = "evaluation/run_reused_tests_48960375336.py"
SHIM_ALL_REL = f"results/evaluation/orchestration/{RUN}_reused_tests.json"
SHIM_ML_REL = f"results/evaluation/orchestration/{RUN}_multiling_prov_shim.json"
SHIM_FM_REL = f"results/evaluation/orchestration/{RUN}_fast_mvp_shim.json"

BASE_REFS = [
    HYP_REL, FRZ_REL, INSTR_REL, TESTRUN_REL,
    SHIM_ALL_REL, SHIM_ML_REL, SHIM_FM_REL,
    f"{OUT}/api/run_{RESUMED_RUN}_api.json",
    f"{OUT}/api/jobs_{RESUMED_RUN}_api.json",
    f"{OUT}/api/run_{VERIFIED_CLAIM_RUN}_api.json",
    f"{OUT}/api/jobs_{VERIFIED_CLAIM_RUN}_api.json",
    f"{OUT}/snapshot_pins.json",
    f"{OUT}/diagnosis_{RESUMED_RUN}.json",
    f"{OUT}/deliverable_verification_{RUN}.json",
    f"{OUT}/benchmark_replay_comparison_{RUN}.json",
    f"{OUT}/replay/{RUN}_v2_replay.json",
    f"{OUT}/summary_{RUN}.json",
    "reports/evaluation/OPERATIONAL_RESUME_48959602334_AUDIT_READY.md",
]

PRIOR_NEXT_KEY = "prior_next_recommendation_before_48960375336"
BLOCK_KEY = "operational_resume_48959602334"
UPDATE_KEY = "state_update_48960375336"


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def build_record(extra_refs: list[str]) -> dict:
    diag = json.loads((REPO / OUT / f"diagnosis_{RESUMED_RUN}.json").read_text(encoding="utf-8"))
    dv = json.loads((REPO / OUT / f"deliverable_verification_{RUN}.json").read_text(encoding="utf-8"))
    replay = json.loads((REPO / OUT / f"benchmark_replay_comparison_{RUN}.json").read_text(encoding="utf-8"))
    shim = json.loads((REPO / SHIM_ALL_REL).read_text(encoding="utf-8"))
    return {
        "schema": "lex-evaluation-operational-resume-block/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED_RUN,
        "verified_claim_bearing_run": VERIFIED_CLAIM_RUN,
        "direction_version": DIRV,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "cycle_status": "COMPLETE",
        "continue_recommended": False,
        "resume_chain": [VERIFIED_CLAIM_RUN, RESUMED_RUN, RUN],
        "resume_chain_meaning": (
            "48953045494 produced the pending benchmark and its audit died at the "
            "45-minute work quantum without a gate; 48959602334 was an operational "
            "resume that produced zero durable delta and failed the producer step; "
            "48960375336 (this run) is the operational resume of that snapshot, "
            "preserves all valid work, verifies it, and makes it audit-ready."),
        "orchestration_failure_class": diag["failure_class"],
        "orchestration_diagnosis": f"{OUT}/diagnosis_{RESUMED_RUN}.json",
        "predecessor_audit_failure_class": diag["predecessor_audit_failure_class"],
        "deliverable": {
            "verdict": dv["verdict"],
            "record": f"{OUT}/deliverable_verification_{RUN}.json",
            "preserved": {
                "v1_result_sha256": "dfc1e7bc7171d65c92c44e445d808118a20c2e618dc1195289ff9109fc212f9c",
                "v2_result_sha256": "1d279f9b449d96546393fc06961870ff80e588ac2fd71851c5638020c1fb340f",
                "v1_verdict": "NOT_MEASURED_VACUOUS",
                "v2_verdict": "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT",
                "retention_R1_holds": True,
                "n_failing_same_set_pairs": 31,
                "n_eligible_same_set_pairs": 242,
            },
            "item_1_correction_of_record": dv["item_1_correction_of_record"],
            "item_2_status": dv["item_2_status"],
        },
        "replay": {
            "verdict": replay["verdict"],
            "record": f"{OUT}/benchmark_replay_comparison_{RUN}.json",
            "replay_record": f"{OUT}/replay/{RUN}_v2_replay.json",
            "body_sha256_matches": replay["body_sha256_matches"],
            "two_runs_structural_identical": replay["two_runs_structural_identical"],
            "committed_file_written_by_this_run": False,
        },
        "tests": {
            "record": SHIM_ALL_REL,
            "shim_verdict": shim.get("verdict") if "verdict" in shim else None,
            "totals": shim.get("totals"),
            "multilingual_provenance_totals": shim.get("multilingual_provenance_totals"),
            "fast_mvp_contract_totals": shim.get("fast_mvp_contract_totals"),
            "runner": shim.get("runner"),
            "known_red_not_rerun": shim.get("known_red_not_rerun"),
        },
        "network_calls_this_resume": 0,
        "network_calls_note": (
            "No network at execution: the two GitHub API records were captured before "
            "the verifier ran and are committed as provenance files."),
        "artifacts": {
            "hypothesis": HYP_REL, "freeze": FRZ_REL, "instrument": INSTR_REL,
            "test_runner": TESTRUN_REL, "summary": f"{OUT}/summary_{RUN}.json",
            "report": "reports/evaluation/OPERATIONAL_RESUME_48959602334_AUDIT_READY.md",
        },
        "extra_refs": extra_refs,
        "claim_ceiling": (
            "Operational-resume verification and orchestration diagnosis only. The "
            "run-48953045494 v2 claim is preserved unchanged; no new measurement, no "
            "bar movement, no serve/admission/human-gate claim."),
    }


def update_file(path: Path, extra_refs: list[str]) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    refs = list(state.get("evidence_refs") or [])
    added = []
    for r in BASE_REFS + extra_refs:
        if r in refs:
            continue
        if not (REPO / r).is_file():
            continue
        refs.append(r)
        added.append(r)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    if "next_recommendation" in state and PRIOR_NEXT_KEY not in state:
        state[PRIOR_NEXT_KEY] = state["next_recommendation"]

    state[BLOCK_KEY] = build_record(extra_refs)
    state[UPDATE_KEY] = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED_RUN,
        "verified_claim_bearing_run": VERIFIED_CLAIM_RUN,
        "direction_version": DIRV,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "github_run": RUN,
        "proposed_run_id": RUN,
        "cycle_status": "COMPLETE",
        "continue_recommended": False,
        "next_recommendation_summary": (
            "Operational resume of 48959602334 -> 48953045494 verified intact and "
            "replayed (REPLAY_REPRODUCES); MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT "
            "stands as pending evidence. PIVOT: Product records commit + clustering "
            "input/seed and makes the partition deterministic; Evaluation re-runs S1 "
            "only after that regeneration. No same-question evaluation cycle is "
            "discriminating before then."),
        "refs_added": added,
    }

    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["direction_version"] = DIRV
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["next_recommendation"] = state[UPDATE_KEY]["next_recommendation_summary"]

    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"path": str(path.relative_to(REPO)), "n_refs": len(refs),
            "added": added}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--extra-refs", nargs="*", default=[])
    args = ap.parse_args(argv)
    extra = [r for r in args.extra_refs if (REPO / r).is_file()]
    out = {"root": update_file(ROOT_STATE, extra),
           "lane": update_file(LANE_STATE, extra)}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
