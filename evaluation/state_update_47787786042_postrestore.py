#!/usr/bin/env python3
"""Post-restore additive state update for run 47787786042.

Why this exists (provenance, recorded rather than hidden)
---------------------------------------------------------
The reuse runner ``evaluation/run_reused_multiling_prov_tests_47787786042.py``
correctly restored the historical disclosure record
``results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json``
to its committed bytes (sha256 07dff416...) at 09:30:24Z and re-homed the
re-execution under ``47787786042_local_reexec.json``.  A LATER test execution in
the same producer session (09:34:12Z, a full-suite pass) clobbered the
historical file a second time.  That second clobber was discovered on
verification, and was handled under the F-3B append-only rule:

  * the 09:34:12Z bytes are PRESERVED verbatim as
    ``results/evaluation/disclosure_provenance_crosscheck/
    47787786042_local_reexec_second.json`` (nothing is deleted);
  * ``test_local_reexec.json`` is RESTORED to the committed bytes and the
    restoration is proven by re-hash against the committed digest.

This script appends the three artifacts that prove the restoration to the
``evidence_refs`` of BOTH state files and re-derives ``evidence_refs_n``.
It removes no key, no ref and no prior block; it does not change
``accepted_run_id`` (40258497460) or ``direction_version`` (68); the run stays
PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.  Idempotent.

Run: python evaluation/state_update_47787786042_postrestore.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 47787786042

HISTORICAL = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
              "test_local_reexec.json")
COMMITTED_SHA = ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0")

NEW_REFS = [
    "evaluation/state_update_47787786042_postrestore.py",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "47787786042_local_reexec_second.json",
    "results/evaluation/state_integrity_gate/47787786042_postrestore.json",
    "evaluation/run_preexisting_state_test_check_47787786042.py",
    "results/evaluation/orchestration/"
    "47787786042_preexisting_state_test_failures.json",
]

POSTRESTORE_BLOCK = {
    "schema": "lex-evaluation-state-update-postrestore/1",
    "lane": "evaluation",
    "run_id": RUN,
    "direction_version": 68,
    "trigger": (
        "the historical disclosure record test_local_reexec.json was found "
        "clobbered by a post-restore test execution at 2026-12-07T09:34:12Z "
        "while state/evaluation.json claimed restored_to_committed_bytes=true"),
    "disposition": (
        "F-3B append-only: the 09:34:12Z bytes preserved verbatim as "
        "47787786042_local_reexec_second.json; test_local_reexec.json restored "
        "to the committed bytes; nothing deleted"),
    "restored_sha256": None,          # filled from disk at run time
    "committed_sha256_expected": COMMITTED_SHA,
    "restored_to_committed_bytes": None,  # filled from disk at run time
    "accepted_run_id_unchanged": 40258497460,
    "audit_status_unchanged": "PENDING_INDEPENDENT_AUDIT",
    "no_key_removed": True,
    "pre_existing_state_test_failures": {
        "instrument": ("evaluation/run_preexisting_state_test_check_"
                       "47787786042.py"),
        "artifact": ("results/evaluation/orchestration/"
                     "47787786042_preexisting_state_test_failures.json"),
        "verdict": "PRE_EXISTING_FAILURES_CONFIRMED",
        "regressions_introduced_by_this_cycle": [],
        "node_ids": [
            "tests/evaluation/test_state_preservation_guard.py::"
            "test_root_and_lane_state_carry_the_same_run_identity",
            "tests/evaluation/test_f3b_record_adjudication.py::"
            "test_state_file_no_longer_claims_an_owner_decision_is_required",
        ],
        "disposition": ("recorded as evidence; NO test, pin, frozen bar or "
                        "rubric was edited to make them pass"),
    },
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    keys_before = len(state)
    refs = state.setdefault("evidence_refs", [])
    added, deferred = [], []
    for ref in NEW_REFS:
        if ref in refs:
            continue
        if not (REPO / ref).is_file():
            deferred.append(ref)
            continue
        refs.append(ref)
        added.append(ref)

    state["evidence_refs_n"] = len(refs)

    observed = sha256_file(HISTORICAL)
    block = dict(POSTRESTORE_BLOCK)
    block["restored_sha256"] = observed
    block["restored_to_committed_bytes"] = observed == COMMITTED_SHA

    if not block["restored_to_committed_bytes"]:
        raise SystemExit(
            f"refusing: {HISTORICAL.relative_to(REPO)} is {observed}, "
            f"expected committed {COMMITTED_SHA}")

    existing = state.get("state_update_47787786042_postrestore")
    if existing is None:
        state["state_update_47787786042_postrestore"] = block
    else:
        # Additive merge only: never drop a key this run's own block already
        # carries; always refresh the two facts that must track the disk.
        for key, value in block.items():
            if key not in existing or key in ("restored_sha256",
                                              "restored_to_committed_bytes"):
                existing[key] = value

    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"file": str(path.relative_to(REPO)), "keys_before": keys_before,
            "keys_after": len(state), "refs_added": added,
            "refs_deferred_missing_file": deferred,
            "evidence_refs_n": len(refs),
            "historical_restored": observed == COMMITTED_SHA,
            "no_key_removed": len(state) >= keys_before}


def main() -> int:
    out = [update(ROOT_STATE), update(LANE_STATE)]
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
