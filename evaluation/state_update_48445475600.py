#!/usr/bin/env python3
"""Additive state update for run 48445475600 (v68 multilingual counter-probe
validity check of the two ordered item-(2) evaluation populations).

Guarantees (same contract as the prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `multilingual_counter_probe_validity_48445475600`,
    `reused_tests_multiling_prov_48445475600` and `state_update_48445475600`
    to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48445475600.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48445475600


def sha256(rel: str) -> str:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600_FREEZE_V1.json"
INSTR_REL = "evaluation/multilingual_counter_probe_validity.py"
TEST_REL = "tests/evaluation/test_multilingual_counter_probe_validity.py"
RESULT_REL = "results/evaluation/multilingual_counter_probe_validity/48445475600.json"
REPORT_REL = "reports/evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600.md"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48445475600.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48445475600_reused_tests_multiling_prov.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48445475600_local_reexec.json")
GATE_REL = "results/evaluation/state_integrity_gate/48445475600.json"

NEW_REFS = [
    HYP_REL, FRZ_REL, INSTR_REL, TEST_REL,
    RESULT_REL, REPORT_REL, REUSE_RUNNER_REL, REUSE_REL, REEXEC_REL,
    "evaluation/state_update_48445475600.py", GATE_REL,
]

BENCH_BLOCK = {
    "schema": "lex-evaluation-multilingual-counter-probe-validity-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "de704d48d7235736b17e4d50f6e6617c3c0459c8",
    "product_accepted_cycle": 40284658455,
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "A NARROW benchmark-validity check on the two populations v68 ordered "
        "item (2) names: the frozen 15-member post-repair probe family and "
        "packet-of-record 39319405429. It asks whether these populations jointly "
        "constitute a valid FR/DE/IT counter-authority robustness test. It does "
        "NOT re-run the 51-bundle content bench, the D2 profile, the bypass "
        "diagnosis, the standing falsification or any universal-174k benchmark; "
        "the 47970439386 content result is cited by sha256."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "verdict": "MEASURED",
    "exit_code": 0,
    "result_verdict": "MULTILINGUAL_COUNTER_PROBE_INVALID",
    "falsification_proven": True,
    "controls_all_hold": True,
    "controls": {
        "C1_family_member_sha_pins": True,
        "C2_query_language_classifier_agrees_with_declared_map": True,
        "C3_roles_are_distinguishable": True,
        "C4_collapse_counter_sanity": True,
        "pins_before_and_after_match": True,
    },
    "family_diversity": {
        "n_members": 15,
        "distinct_ranked_sequences": 2,
        "distinct_query_strings": 2,
        "query_languages_present": ["de", "fr"],
        "missing_required_query_languages": ["it"],
        "per_role": {
            "offline/rent-default": 11,
            "server/served": 4,
        },
    },
    "packet_multilingual": {
        "root": "results/product/gate_packet/39319405429/questions",
        "n_bundles": 3,
        "query_languages_present": ["de", "fr", "it"],
        "n_scored_counter_candidates_total": 0,
        "n_counter_evidence_verified_scored_total": 0,
        "verdict": "VACUOUS_NO_COUNTER_CANDIDATES",
    },
    "hypotheses": {
        "H1_family_collapses_to_two_result_sets": True,
        "H2_family_lacks_italian_query": True,
        "H3_packet_multilingual_but_counter_vacuous": True,
        "H4_combined_benchmark_validity_invalid": True,
    },
    "meaning": (
        "The frozen 15-member family is 2 distinct ranked result sets repeated "
        "(11 rent-default French + 4 served German), with NO Italian query; the "
        "only three-language population (packet-of-record 39319405429) carries 0 "
        "scored counter-authority candidates and 0 counter_evidence_verified "
        "rows. No current evaluation population jointly spans three query "
        "languages AND carries counter-authority evidence, so the FR/DE/IT "
        "counter-robustness requirement is not validly testable on these "
        "populations. This is a benchmark-validity NEGATIVE, not a product verdict."),
    "negative_results": [
        "the frozen 15-member post-repair probe family collapses to exactly 2 "
        "distinct ranked result sets (11 rent-default FR + 4 served DE); it has "
        "no Italian query, so it cannot test FR/DE/IT robustness",
        "packet-of-record 39319405429 is multilingual (de/fr/it) but carries 0 "
        "scored counter-authority candidates and 0 counter_evidence_verified "
        "rows across its 3 bundles: it cannot test counter-authority discovery",
        "therefore the two ordered item-(2) populations jointly fail the "
        "benchmark-validity requirement; the prior 48223360405 packet leg and "
        "the 14/15 family result are consistent with this and are cited, not "
        "re-derived",
    ],
    "ordered_work_status": {
        "item_1_correction_of_record": "DISCHARGED (accepted cycle 40133253347)",
        "item_2_conditional_remeasure": (
            "NOT_YET_DISCRIMINATING on bytes; and now also shown NOT to be a "
            "valid multilingual counter test on the present populations"),
        "item_2_packet_leg": "VACUOUS_NO_COUNTER_CANDIDATES (confirmed)",
        "item_3_standing_falsification_record": "UNCHANGED, not re-run",
        "item_4_non_blocking_required_fixes": "reported per prior cycles, no edit",
        "item_5_no_zero_delta_rederivation": "honoured",
    },
    "required_from_product": (
        "To make the FR/DE/IT counter-robustness requirement validly testable, "
        "Product must supply at least one evaluation population that BOTH spans "
        ">=1 query per language (de/fr/it) AND contains scored counter-authority "
        "candidates; the present family (FR+DE content) and the present packet "
        "(de/fr/it, counter-vacuous) each supply only one half."),
    "claim_ceiling": (
        "offline read-only benchmark-validity measurement at the pinned mount "
        "head; distinct-result-set counting, query-language presence and packet "
        "counter-candidate counting only; no absolute recall, answer/label "
        "soundness, jurist utility, serving readiness, frozen-bar edit or serve "
        "verdict; network_calls=0"),
    "posture": {
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "both_do_not_serve_orders": "stand",
    },
    "no_frozen_edits": True,
    "no_universal_174k_benchmarks": True,
    "network_calls": 0,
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
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five already-committed multilingual/provenance/boilerplate "
             "suites PLUS the FAST-MVP contract suites (incl. the new "
             "multilingual-counter-probe validity suite) executed unchanged; "
             "replaces nothing"),
    "totals": {"executed": 209, "passed": 208, "failed": 1, "skipped": 0},
    "failures": [
        {
            "nodeid": ("tests/evaluation/test_mount_provenance_gate.py::"
                       "test_check_provenance_on_the_committed_tree_does_not_"
                       "re_derive"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("state/evaluation.json lacks the "
                    "mapping_free_recall_falsifier.product_mount_head pointer; "
                    "this run touched none of the PROVENANCE_SOURCES files"),
        }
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
    "Cycle 48445475600 is a benchmark-validity check, not a new product "
    "measurement, on the SAME mount head de704d48. Its finding: the two "
    "populations v68 ordered item (2) names cannot jointly validate the "
    "FR/DE/IT counter-authority robustness requirement. The frozen 15-member "
    "family collapses to exactly 2 distinct ranked result sets (11 rent-default "
    "FR + 4 served DE) with NO Italian query; packet-of-record 39319405429 is "
    "de/fr/it multilingual but carries 0 scored counter-authority candidates and "
    "0 counter_evidence_verified rows. Verdict MULTILINGUAL_COUNTER_PROBE_INVALID "
    "(MEASURED; falsification_proven=true; all 5 controls hold). This is a "
    "benchmark-validity NEGATIVE, never a product verdict and not an instrument "
    "failure; the 47970439386 content result is cited by sha256, not re-derived. "
    "To unblock a valid ordered item-(2) re-measure Product must ship a single "
    "population that both spans de/fr/it (>=1 query each) and carries scored "
    "counter-authority candidates; the present family and packet each supply "
    "only one half. No further same-question evaluation cycle is discriminating "
    "until Product ships such bytes or explicitly revises the requirement. Reuse "
    "suites 209/208 passed with 1 PRE-EXISTING disclosed mount-provenance "
    "failure (not a regression); F-3B disclosure clobber restored and re-homed. "
    "accepted_run_id remains 40258497460; this run is PENDING_INDEPENDENT_AUDIT "
    "and accepted_as_evidence=false; continue_recommended=false; "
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
    if "multilingual_counter_probe_validity_48445475600" not in state:
        state["multilingual_counter_probe_validity_48445475600"] = BENCH_BLOCK
        blocks_added.append("multilingual_counter_probe_validity_48445475600")
    if "reused_tests_multiling_prov_48445475600" not in state:
        state["reused_tests_multiling_prov_48445475600"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48445475600")
    if "state_update_48445475600" not in state:
        state["state_update_48445475600"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "claim_bearing_run": RUN,
            "direction_version": 68,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "pending_independent_audit": True,
            "accepted_as_evidence": False,
            "accepted_run_id_unchanged": 40258497460,
            "github_run": RUN,
            "proposed_run_id": RUN,
            "cycle_status": "COMPLETE",
            "continue_recommended": False,
            "next_recommendation_summary": (
                "MULTILINGUAL_COUNTER_PROBE_INVALID: 15-member family = 2 "
                "distinct result sets (FR+DE, no IT); 3-language packet "
                "39319405429 = 0 counter candidates; populations cannot jointly "
                "validate FR/DE/IT counter robustness"),
        }
        blocks_added.append("state_update_48445475600")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48445475600"] = archived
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
