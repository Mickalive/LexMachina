#!/usr/bin/env python3
"""Additive state addendum for run 47323519861: index the multilingual /
provenance / boilerplate suite-reuse artifacts produced by
evaluation/run_reused_multiling_prov_tests_47323519861.py.

Scope and guarantees (same contract as evaluation/state_update_47323519861.py):
  * appends this run's addendum refs to BOTH state files (each only once its
    file exists on disk, so every evidence_ref resolves) and re-derives
    evidence_refs_n from the list;
  * adds one new block `reused_tests_multiling_prov_47323519861` to BOTH files;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id, direction_version, evidence_tier,
    cycle_status, continue_recommended, human_gate_ready, machine_gate_ready,
    packet_admitted, owner_decision_required or next_recommendation.
Idempotent.

Run: python evaluation/state_update_47323519861_addendum.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

NEW_REFS = [
    "evaluation/run_reused_multiling_prov_tests_47323519861.py",
    "evaluation/state_update_47323519861_addendum.py",
    "results/evaluation/orchestration/47323519861_reused_tests_multiling_prov.json",
    "results/evaluation/disclosure_provenance_crosscheck/47323519861_local_reexec.json",
    "results/evaluation/state_integrity_gate/47323519861_post_addendum.json",
]

BLOCK = {
    "schema": "lex-evaluation-reused-tests-multiling-prov-state/1",
    "lane": "evaluation",
    "run_id": 47323519861,
    "claim_bearing_run": 47323519861,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "instrument": "evaluation/run_reused_multiling_prov_tests_47323519861.py",
    "artifact": ("results/evaluation/orchestration/"
                 "47323519861_reused_tests_multiling_prov.json"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five ALREADY-COMMITTED suites executed unchanged; "
             "complements 47323519861_reused_tests.json (52/52 FAST-MVP), "
             "replaces nothing"),
    "totals": {"executed": 72, "passed": 71, "failed": 1, "skipped": 0},
    "failures": [
        {
            "nodeid": ("tests/evaluation/test_mount_provenance_gate.py::"
                       "test_check_provenance_on_the_committed_tree_does_not_"
                       "re_derive"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "measured": "n_do_not_re_derive=3 vs len(PROVENANCE_SOURCES)=4",
            "why": ("state/evaluation.json pointer "
                    "mapping_free_recall_falsifier.product_mount_head is "
                    "ABSENT before and after this run's commit and this run "
                    "touched none of the four PROVENANCE_SOURCES files"),
        }
    ],
    "disclosure_clobber_restore": {
        "historical_file": ("results/evaluation/disclosure_provenance_"
                            "crosscheck/test_local_reexec.json"),
        "restored_to_committed_bytes": True,
        "restored_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14b"
                            "af5c9024fbd3ca0"),
        "re_homed_artifact": ("results/evaluation/disclosure_provenance_"
                              "crosscheck/47323519861_local_reexec.json"),
        "rule": ("F-3B append-only: the disclosure suite's side-effect "
                 "re-execution is re-homed under this run id, never written "
                 "in place over run 39516448683's record"),
    },
    "no_frozen_edit": True,
    "no_benchmark_rerun": True,
    "no_174k_benchmark_rerun": True,
    "network_calls": 0,
}


def update(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    refs = state.setdefault("evidence_refs", [])
    added, deferred = [], []
    for ref in NEW_REFS:
        if ref in refs:
            continue
        # A ref may only be indexed once its file exists (requirement 38:
        # every evidence_ref must resolve), so the gate artifact is picked up
        # on the run after it is written, exactly like the parent script.
        if not (REPO / ref).is_file():
            deferred.append(ref)
            continue
        refs.append(ref)
        added.append(ref)
    if not (REPO / "results/evaluation/orchestration/"
                   "47323519861_reused_tests_multiling_prov.json").is_file():
        raise SystemExit(f"refusing: artifact missing for {path}")
    state["evidence_refs_n"] = len(refs)
    prior = state.get("reused_tests_multiling_prov_47323519861")
    if prior is None:
        state["reused_tests_multiling_prov_47323519861"] = BLOCK
        block_added = True
    else:
        block_added = False
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"file": str(path.relative_to(REPO)), "refs_added": added,
            "refs_deferred_missing_file": deferred,
            "block_added": block_added, "evidence_refs_n": len(refs)}


def main() -> int:
    out = [update(ROOT_STATE), update(LANE_STATE)]
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
