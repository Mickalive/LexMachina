#!/usr/bin/env python3
"""Additive state update for run 48875118218 (v68 item-(2) precondition gate).

Same contract as the prior state-update scripts:
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `v68_item2_precondition_gate_48875118218`,
    `reused_tests_multiling_prov_48875118218` and `state_update_48875118218`
    blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.

Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48875118218.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48875118218
ACCEPTED_RUN_ID = 40258497460


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1.json"
AMD_REL = ("evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_"
           "FREEZE_V1_1_AMENDMENT.json")
INSTR_REL = "evaluation/v68_item2_precondition_gate.py"
TEST_REL = "tests/evaluation/test_v68_item2_precondition_gate.py"
RESULT_REL = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
FIRST_EXEC_REL = ("results/evaluation/v68_item2_precondition_gate/"
                  "48875118218_first_execution_integrity_failure.json")
BEFORE_DEEPEN_REL = ("results/evaluation/v68_item2_precondition_gate/"
                     "48875118218_before_deepen.json")
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48875118218.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48875118218_reused_tests_multiling_prov.json")
ML_SHIM_REL = ("results/evaluation/orchestration/"
               "48875118218_multiling_prov_pytest_shim.json")
FM_SHIM_REL = ("results/evaluation/orchestration/"
               "48875118218_fast_mvp_pytest_shim.json")
PYTEST_SHIM_REL = ("results/evaluation/orchestration/"
                   "48875118218_pytest_shim.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48875118218_local_reexec.json")
REPORT_REL = ("reports/evaluation/"
              "V68_ITEM2_PRECONDITION_GATE_48875118218.md")
STATE_UPDATE_REL = "evaluation/state_update_48875118218.py"
GATE_REL = "results/evaluation/state_integrity_gate/48875118218.json"

NEW_REFS = [HYP_REL, FRZ_REL, AMD_REL, INSTR_REL, TEST_REL, RESULT_REL,
            FIRST_EXEC_REL, BEFORE_DEEPEN_REL, REUSE_RUNNER_REL, REUSE_REL, ML_SHIM_REL,
            FM_SHIM_REL, PYTEST_SHIM_REL, REEXEC_REL, REPORT_REL,
            STATE_UPDATE_REL, GATE_REL]

GATE_BLOCK = {
    "schema": "lex-evaluation-v68-item2-precondition-gate-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50",
    "product_accepted_cycle": "CYCLE_40284658455",
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "The ONLY step v68 ordered item (2) permits while its precondition is "
        "unmet: a set-relation precondition gate over the two named populations "
        "plus the landed-leg marker check. It does NOT re-run the 51-bundle "
        "content bench, the D2 profile, the bypass diagnosis, d2_path_scope_probe "
        "or the standing falsification, and runs no 174k benchmark."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "freeze_amendment": {"path": AMD_REL, "sha256": sha256(AMD_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "first_execution_integrity_failure": {
        "path": FIRST_EXEC_REL, "sha256": sha256(FIRST_EXEC_REL),
        "why_preserved": ("C8 pin-layout bug: INTEGRITY_FAILURE is not a "
                          "verdict; preserved, disclosed in the V1_1 amendment, "
                          "never overwritten"),
    },
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "verdict": "NOT_YET_DISCRIMINATING",
    "exit_code": 0,
    "preconditions": {
        "P1_rejection_incumbent_leg_landed": True,
        "P2_full_flagship_family_regenerated": False,
        "P3_packet_of_record_non_vacuous": False,
    },
    "set_relation": {
        "frozen_roles": {"offline/rent-default": 11, "server/served": 4},
        "post_repair_roles": {"offline/rent-default": 20,
                             "offline/business-judgment-rule": 10,
                             "offline/corporate-criminal-liability": 9,
                             "offline/petty-theft-dismissal": 9,
                             "server/served": 3},
        "deficit_roles": {"server/served": 1},
        "superset": False,
        "rule": "multiset superset per role; never a matched cardinality",
    },
    "packet_of_record": {
        "id": "39319405429",
        "n_bundles": 3,
        "n_scored_counter_candidates_total": 0,
        "n_counter_evidence_verified_scored_total": 0,
        "verdict": "VACUOUS_NO_COUNTER_CANDIDATES",
    },
    "language_ledger_REPORTED_ONLY": {
        "family_distinct_query_strings": 2,
        "family_query_languages_present": ["de", "fr"],
        "family_missing_required": ["it"],
        "packet_query_languages_present": ["de", "fr", "it"],
        "packet_counter_candidates": 0,
    },
    "requirement4_both_halves": {
        "gate": "results/audit/product/CYCLE_40284658455_GATE.json PASS/safe_to_integrate=true/required_fixes=[]",
        "accept_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83 'accept product cycle 40284658455' (ancestor of origin/lab/product; shallow fetch deepened this cycle)",
        "mount_head_later_producer_commit": "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50",
    },
    "controls_all_hold": True,
    "failed_controls": [],
    "falsifier_reexecuted": False,
    "d2_path_scope_probe_reexecuted": False,
    "no_universal_174k_benchmarks": True,
    "no_frozen_edits": True,
    "no_bar_movement": True,
    "serve_verdict_issued": False,
    "network_calls": 0,
    "claim_ceiling": (
        "ONE narrowly scoped decision only: whether the v68 item-(2) protocol "
        "is executable now, decided from committed accepted artifacts under a "
        "pre-registered rule. No quality measurement, no serve verdict, no "
        "packet admission, no jurist-utility or human-gate claim."),
    "posture": {
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    },
}

REUSE_BLOCK = {
    "schema": "lex-evaluation-reused-tests-multiling-prov-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "instrument": REUSE_RUNNER_REL,
    "artifact": REUSE_REL,
    "runner": ("evaluation.no_pytest_runner: pytest is ABSENT in this image, so "
               "counts are an UPPER BOUND and unsupported constructs are "
               "NOT-RUN, never passed"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five committed multilingual/provenance/boilerplate suites "
             "plus FAST-MVP contract suites (incl. the new precondition-gate "
             "suite) executed UNCHANGED; replaces nothing"),
    "totals": {"passed": 96, "failed": 3, "skipped": 0, "unsupported": 6},
    "failures": [
        {
            "nodeid": ("tests/evaluation/test_mount_provenance_gate.py::"
                       "test_check_provenance_on_the_committed_tree_does_not_"
                       "re_derive"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("known pre-existing: state/evaluation.json does not carry a "
                    "mapping_free_recall_falsifier.product_mount_head pointer; "
                    "this run touched no PROVENANCE_SOURCES file"),
        },
        {
            "nodeid": ("tests/evaluation/test_minimal_retrieval_ca_benchmark.py "
                       "(2 assertions)"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("historical commit-provenance drift ('historical record was "
                    "added by 0821c428, expected b1015e7b' / 'hypothesis first "
                    "added by 0821c428, not a prefix of c9d97b50'); this run "
                    "touched no file those tests inspect"),
        },
        {
            "nodeid": ("tests/evaluation/test_multilingual_counter_probe_"
                       "validity.py (1 assertion)"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("input pin drift before/after execution because the mount "
                    "advanced from the de704d48 the pending probe froze on to "
                    "b8190ef9; control failure follows from that drift"),
        },
    ],
    "disclosure_clobber_restore": {
        "historical_file": ("results/evaluation/disclosure_provenance_"
                            "crosscheck/test_local_reexec.json"),
        "restored_to_committed_bytes": True,
        "restored_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14b"
                            "af5c9024fbd3ca0"),
        "re_homed_artifact": REEXEC_REL,
        "rule": ("F-3B append-only: the disclosure suite's side-effect "
                 "re-execution is re-homed under this run id, never written in "
                 "place over the committed record"),
    },
    "no_frozen_edit": True,
    "no_benchmark_rerun_by_reuse_runner": True,
    "no_174k_benchmark_rerun": True,
    "network_calls": 0,
}

NEXT_RECOMMENDATION = (
    "Cycle 48875118218 executes the ONLY step v68 ordered item (2) permits "
    "while its precondition is unmet, on the CURRENT accepted mount head "
    "b8190ef9 (accepted pointer CYCLE_40284658455 / 7be4480e): the set-relation "
    "precondition gate. Verdict NOT_YET_DISCRIMINATING (exit 0; every control "
    "holds). P1 rejection/incumbent leg LANDED (marker file:line recorded, "
    "state v68_delivery.status=LANDED). P2 full-flagship-family regeneration "
    "NOT met: multiset superset per role fails with server/served 3 post-repair "
    "content-filter bundles vs 4 frozen members (deficit 1); offline/rent-default "
    "20 vs 11. P3 packet-of-record 39319405429 VACUOUS: 0 scored counter "
    "candidates, 0 verified rows across de/fr/it. REPORTED-ONLY language ledger: "
    "the frozen family carries 2 distinct query strings, FR+DE only (no IT); the "
    "packet is the only 3-language population and carries no counter candidates. "
    "RECOMMENDATION PIVOT_WITHIN_MISSION: the director should now choose (a) "
    "explicitly accept Product's 4+1 family definition and drop the multilingual "
    "claim from the family, moving FR/DE/IT counter coverage to the frozen "
    "24-cell retrieval cache (which does carry IT queries and frozen counter "
    "ids), or (b) commission one population that BOTH spans de/fr/it and carries "
    "scored counter-authority candidates. No further same-question evaluation "
    "cycle is discriminating until one of those decisions is made or Product "
    "regenerates the missing server-served bundle AND a 3-language counter "
    "population exists. STATE-HYGIENE DISCLOSURE: origin/lab/evaluation carries "
    "accept commit ea98384e ('accept evaluation cycle 40265377500') while "
    "state accepted_run_id is 40258497460; the pointer is NOT advanced here "
    "because that cycle's claim-bearing benchmark artifact does not resolve in "
    "the committed tree (requirement 38: a pointer may only advance to a run "
    "whose committed artifacts exist and resolve). accepted_run_id remains "
    "40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false; continue_recommended=false; "
    "packet_admitted=false; human_gate_ready=false; machine_gate_ready=false; "
    "owner_decision_required=false. No universal-174k benchmark, no network "
    "calls, no frozen edit."
)


def update(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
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

    if not (REPO / RESULT_REL).is_file():
        raise SystemExit(f"refusing: benchmark artifact missing for {path}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "v68_item2_precondition_gate_48875118218" not in state:
        state["v68_item2_precondition_gate_48875118218"] = GATE_BLOCK
        blocks_added.append("v68_item2_precondition_gate_48875118218")
    if "reused_tests_multiling_prov_48875118218" not in state:
        state["reused_tests_multiling_prov_48875118218"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48875118218")
    if "state_update_48875118218" not in state:
        state["state_update_48875118218"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "claim_bearing_run": RUN,
            "direction_version": 68,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "pending_independent_audit": True,
            "accepted_as_evidence": False,
            "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
            "github_run": RUN,
            "proposed_run_id": RUN,
            "cycle_status": "COMPLETE",
            "continue_recommended": False,
            "next_recommendation_summary": (
                "NOT_YET_DISCRIMINATING: P1 landed; P2 family server/served "
                "3<4; P3 packet counter-vacuous; family is FR+DE only. "
                "PIVOT_WITHIN_MISSION requested: accept the 4+1 definition or "
                "commission a 3-language counter population."),
        }
        blocks_added.append("state_update_48875118218")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48875118218"] = archived
        state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["continue_recommended"] = False
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"path": str(path.relative_to(REPO)), "refs_added": added,
            "refs_deferred": deferred, "blocks_added": blocks_added,
            "evidence_refs_n": len(refs), "keys": len(state)}


def main() -> int:
    results = [update(ROOT_STATE), update(LANE_STATE)]
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
