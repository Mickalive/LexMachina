#!/usr/bin/env python3
"""Additive state update for run 48837319092 (v68 FAST-MVP per-language
FR/DE/IT counter-authority recall benchmark).

Guarantees (same contract as the prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `multilingual_counter_recall_48837319092`,
    `reused_tests_multiling_prov_48837319092` and
    `state_update_48837319092` to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48837319092.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48837319092


def sha256(rel: str):
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP1_REL = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_HYPOTHESIS_V1.json"
FRZ1_REL = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_FREEZE_V1.json"
INSTR1_REL = "evaluation/multilingual_counter_recall_benchmark.py"
TEST1_REL = "tests/evaluation/test_multilingual_counter_recall_benchmark.py"
RESULT1_REL = "results/evaluation/multilingual_counter_recall/48837319092.json"
REPORT1_REL = "reports/evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092.md"
HYP2_REL = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_HYPOTHESIS_V2.json"
FRZ2_REL = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_FREEZE_V2.json"
INSTR2_REL = "evaluation/multilingual_counter_recall_benchmark_v2.py"
TEST2_REL = "tests/evaluation/test_multilingual_counter_recall_benchmark_v2.py"
RESULT2_REL = "results/evaluation/multilingual_counter_recall/48837319092.v2.json"
REPORT2_REL = "reports/evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_V2.md"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48837319092.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48837319092_reused_tests_multiling_prov.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48837319092_local_reexec.json")
GATE_REL = "results/evaluation/state_integrity_gate/48837319092.json"
CORRECTIONS_REL = ("evaluation/"
                   "MULTILINGUAL_COUNTER_RECALL_48837319092_POSTEXEC_CORRECTIONS_V1.json")

NEW_REFS = [
    HYP1_REL, FRZ1_REL, INSTR1_REL, TEST1_REL, RESULT1_REL, REPORT1_REL,
    HYP2_REL, FRZ2_REL, INSTR2_REL, TEST2_REL, RESULT2_REL, REPORT2_REL,
    REUSE_RUNNER_REL, REUSE_REL, REEXEC_REL, CORRECTIONS_REL,
    "evaluation/state_update_48837319092.py", GATE_REL,
]

BENCH_BLOCK = {
    "schema": "lex-evaluation-multilingual-counter-recall-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "accepted_run_id_unchanged": 40258497460,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50",
    "product_mount_state_sha256": "5638e579fda4dabbb9fc97ab81c8097341ae088d8fc33b8b9f2c0c79f3fc600b",
    "product_accepted_cycle": 40284658455,
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "A new offline per-language (fr/de/it) known-counter reach measurement "
        "on the FROZEN retrieval spec + its 24 already-committed OpenCaseLaw "
        "cache envelopes (spec sha 187b0e54..., manifest sha cd33aa15...). It "
        "fills the per-language dimension the accepted 40111496300 per-question "
        "aggregate never reported. It does NOT re-run the 51-bundle content "
        "bench, the D2 profile, the bypass diagnosis, the standing "
        "falsification, any packet admission or any universal-174k benchmark."),
    "freeze_versions": {
        "v1": {
            "hypothesis": {"path": HYP1_REL, "sha256": sha256(HYP1_REL)},
            "freeze_record": {"path": FRZ1_REL, "sha256": sha256(FRZ1_REL)},
            "instrument": {"path": INSTR1_REL, "sha256": sha256(INSTR1_REL)},
            "contract_test": {"path": TEST1_REL, "sha256": sha256(TEST1_REL)},
            "result": {"path": RESULT1_REL, "sha256": sha256(RESULT1_REL)},
            "report": {"path": REPORT1_REL, "sha256": sha256(REPORT1_REL)},
            "result_verdict": "NOT_MEASURED_CONTROL_FAILURE",
            "exit_code": 2,
            "preserved_as": (
                "negative result of record: V1's frozen C4 control required "
                "the accepted prose classifier to agree on all 24 queries, but "
                "it abstains ('und') on keyword COUNTER queries. V1 was NOT "
                "edited and is NOT overwritten."),
        },
        "v2": {
            "hypothesis": {"path": HYP2_REL, "sha256": sha256(HYP2_REL)},
            "freeze_record": {"path": FRZ2_REL, "sha256": sha256(FRZ2_REL)},
            "instrument": {"path": INSTR2_REL, "sha256": sha256(INSTR2_REL)},
            "contract_test": {"path": TEST2_REL, "sha256": sha256(TEST2_REL)},
            "result": {"path": RESULT2_REL, "sha256": sha256(RESULT2_REL)},
            "report": {"path": REPORT2_REL, "sha256": sha256(REPORT2_REL)},
            "result_verdict": "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER",
            "exit_code": 1,
        },
    },
    "verdict": "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER",
    "exit_code": 1,
    "falsification_proven": True,
    "controls_all_hold": True,
    "controls": {
        "C1_frozen_spec_sha_unchanged": True,
        "C2_cache_manifest_unchanged": True,
        "C3_offline_cache_pins_match": True,
        "C4a_baseline_prose_classifier_agrees": True,
        "C4b_plan_fidelity_24_of_24": True,
        "C5_non_vacuity": True,
        "hypothesis_pin_matches_freeze": True,
        "pins_before_and_after_match": True,
    },
    "population": {
        "n_questions": 4,
        "languages": ["fr", "de", "it"],
        "channels": ["baseline", "counter"],
        "n_queries": 24,
        "n_cache_envelopes": 24,
        "per_question_known_counter_denominators": {
            "rent-default": 9,
            "corporate-criminal-liability": 6,
            "business-judgment-rule": 4,
            "petty-theft-dismissal": 9,
        },
    },
    "per_language_counter_reach": {
        "rent-default": {"fr": 1, "de": 1, "it": 0, "denominator": 9},
        "corporate-criminal-liability": {"fr": 0, "de": 3, "it": 0,
                                         "denominator": 6},
        "business-judgment-rule": {"fr": 0, "de": 1, "it": 0,
                                   "denominator": 4},
        "petty-theft-dismissal": {"fr": 3, "de": 3, "it": 1,
                                  "denominator": 9},
    },
    "counter_language_coverage": {
        "rent-default": ["de", "fr"],
        "corporate-criminal-liability": ["de"],
        "business-judgment-rule": ["de"],
        "petty-theft-dismissal": ["de", "fr", "it"],
    },
    "questions_partial": ["rent-default", "corporate-criminal-liability",
                          "business-judgment-rule"],
    "questions_robust": ["petty-theft-dismissal"],
    "frozen_verdict_rule": (
        "question_partial := counter_language_coverage non-empty AND < 3 "
        "languages; PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER if any "
        "question_partial; COUNTER_LANGUAGE_ROBUST if none; "
        "NOT_MEASURABLE_VACUOUS if every coverage empty."),
    "meaning": (
        "On the frozen spec's plain OpenCaseLaw result set plus the explicit "
        "counter query, known counter-authority reach is language-dependent for "
        "3 of 4 questions: corporate-criminal-liability and "
        "business-judgment-rule reach a known counter ONLY in German (0 in "
        "French and 0 in Italian); rent-default reaches in German and French "
        "but 0 in Italian; only petty-theft-dismissal reaches all three. The "
        "lane's FR/DE/IT counter-robustness requirement therefore FAILS on this "
        "frozen population. This is a retrieval-substrate falsification of the "
        "requirement as operationalized, not a direct score of Product's "
        "reranker and not a label-soundness/serve verdict."),
    "v1_control_failure_disclosed": (
        "V1's C4 prose-classifier-on-all-24 control failed because the accepted "
        "classifier abstains on keyword COUNTER queries (7/12 und). V2 changes "
        "ONLY that control (C4a 12/12 baseline prose agreement + C4b 24/24 plan "
        "fidelity; keyword abstention reported-only). Population, denominators, "
        "known_counter_ids, reach metric, coverage rule and verdict rule are "
        "identical to V1; the per-language coverage was already visible in V1. "
        "V1 is committed and preserved byte-unchanged."),
    "raw_union_crosscheck_vs_40111496300": {
        "rent-default": {"raw_union": 3, "accepted": 3, "match": True},
        "corporate-criminal-liability": {"raw_union": 4, "accepted": 4,
                                         "match": True},
        "business-judgment-rule": {"raw_union": 1, "accepted": 1,
                                   "match": True},
        "petty-theft-dismissal": {"raw_union": 7, "accepted": 6,
                                  "match": False},
        "disclosure": (
            "petty-theft-dismissal raw per-language union is 7 vs the accepted "
            "40111496300 merged-bundle aggregate 6; this is a "
            "population-construction effect (the accepted figure is on the "
            "producer's deduplicated/merged decision set) and is disclosed, "
            "never used as a pass/fail control."),
    },
    "ordered_work_status": {
        "item_1_correction_of_record": "DISCHARGED (accepted cycle 40133253347)",
        "item_2_conditional_remeasure": (
            "A NEW per-language dimension on the frozen spec is measured and "
            "FALSIFIED; the 15-member Product-family re-measure remains "
            "NOT_YET_DISCRIMINATING because Product has not landed an accepted "
            "rejection/incumbent leg or regenerated the family"),
        "item_3_standing_falsification_record": "UNCHANGED, cited not re-run",
        "item_4_non_blocking_required_fixes": "reported per prior cycles, no edit",
        "item_5_no_zero_delta_rederivation": "honoured (new per-language "
                                             "dimension, not a re-derivation)",
    },
    "required_from_product": (
        "The frozen substrate already reaches known counters for petty-theft in "
        "all three languages but not for the other questions. To unblock the "
        "Product counter-authority capability, Product must show a per-language "
        "retrieval/rejection leg that recovers known counter authorities for "
        "corporate-criminal-liability and business-judgment-rule in French and "
        "Italian (and rent-default in Italian), not merely a multilingual query "
        "with 0 counter candidates. Until then the FR/DE/IT counter-robustness "
        "requirement is falsified on the observed substrate."),
    "claim_ceiling": (
        "Offline read-only measurement of the frozen retrieval spec + 24 "
        "committed cache envelopes at the pinned mount; per-language known-"
        "counter reach as produced by the plain OpenCaseLaw result set and the "
        "explicit counter query, matched with the accepted match_authorities "
        "helper. NOT claimed: Product reranker behaviour, absolute recall bars, "
        "label soundness, jurist utility, serve readiness, packet admission, a "
        "calibrated counter classifier, or anything about the universal 174k "
        "geometry. network_calls=0; no frozen edit."),
    "negative_results": [
        "V1 control-failure result preserved (NOT_MEASURED_CONTROL_FAILURE); "
        "the accepted prose classifier abstains on keyword COUNTER queries",
        "corporate-criminal-liability: 0/6 known counters reached in French and "
        "0/6 in Italian; only German reaches 3/6",
        "business-judgment-rule: 0/4 known counters reached in French and 0/4 in "
        "Italian; only German reaches 1/4",
        "rent-default: 0/9 known counters reached in Italian (fr 1/9, de 1/9)",
        "petty-theft-dismissal raw union 7 vs accepted 40111496300 aggregate 6 "
        "(disclosed population-construction effect, not contested)",
    ],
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
             "suites PLUS the FAST-MVP contract suites (incl. the new V1 and V2 "
             "per-language counter-recall suites) executed unchanged; replaces "
             "nothing"),
    "totals": {"executed": 223, "passed": 219, "failed": 4, "skipped": 0},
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
        },
        {
            "nodeid": ("tests/evaluation/test_post_repair_family_ca_falsifier_"
                       "47970439386.py::test_population_and_baseline_pins_match_"
                       "mount"),
            "expected_pre_existing": True,
            "expected_mount_pin_drift": True,
            "is_regression_of_this_run": False,
            "why": ("older suite pins mount head de704d48 / state sha 3db9940a; "
                    "the environment mount is b8190ef9 / state sha 5638e5; this "
                    "run did not touch the mount or that suite"),
        },
        {
            "nodeid": ("tests/evaluation/test_post_repair_ordered_gate_"
                       "48223360405.py::test_real_measurement_is_measured_gate_"
                       "not_yet_and_packet_vacuous"),
            "expected_pre_existing": True,
            "expected_mount_pin_drift": True,
            "is_regression_of_this_run": False,
            "why": ("same accepted-mount pin drift de704d48 -> b8190ef9; a "
                    "mount-pinned measurement test, not a regression of this run"),
        },
        {
            "nodeid": ("tests/evaluation/test_multilingual_counter_probe_"
                       "validity.py::test_full_evaluation_proves_benchmark_"
                       "invalidity"),
            "expected_pre_existing": True,
            "expected_mount_pin_drift": True,
            "is_regression_of_this_run": False,
            "why": ("same accepted-mount pin drift de704d48 -> b8190ef9; the "
                    "older probe re-derivation reports input pin drift, not a "
                    "defect introduced by this run"),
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
    "Cycle 48837319092 introduces and executes the smallest new discriminating "
    "FAST-MVP measurement allowed by direction v68: per-language (fr/de/it) "
    "known-counter reach on the FROZEN retrieval spec + 24 committed "
    "OpenCaseLaw cache envelopes. Verdict "
    "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER (MEASURED; "
    "falsification_proven=true; all controls hold). Counter reach is "
    "language-dependent for 3 of 4 questions: corporate-criminal-liability "
    "reaches 0/6 in fr and 0/6 in it (de 3/6); business-judgment-rule 0/4 in fr "
    "and 0/4 in it (de 1/4); rent-default 0/9 in it (fr 1/9, de 1/9); only "
    "petty-theft-dismissal reaches all three (fr 3/9, de 3/9, it 1/9). V1 is "
    "preserved as a negative (its C4 prose-classifier control failed on keyword "
    "counter queries, clear NOT_MEASURED_CONTROL_FAILURE); V2 repairs ONLY that "
    "control (C4a baseline prose 12/12 + C4b plan fidelity 24/24; keyword "
    "abstention reported-only) with population/denominators/metric/verdict rule "
    "identical to V1. This same-question measurement is now CLOSED: no further "
    "evaluation-only cycle on it is discriminating. The next move is Product-"
    "side: show a per-language retrieval/rejection leg that recovers known "
    "counter authorities for corporate-criminal-liability and business-"
    "judgment-rule in fr/it (and rent-default in it). accepted_run_id remains "
    "40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false; continue_recommended=false; packet_admitted="
    "false; human_gate_ready=false; machine_gate_ready=false; "
    "owner_decision_required=false. Reuse suites 223/219 passed; 4 failures are "
    "pre-existing environment facts (1 state-pointer defect, 3 accepted-mount "
    "pin drift de704d48 -> b8190ef9), not regressions of this run; F-3B "
    "disclosure clobber restored and re-homed. No universal-174k benchmark, no "
    "network calls, no frozen edit."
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

    if not (REPO / RESULT2_REL).is_file():
        raise SystemExit(f"refusing: benchmark artifact missing for {path}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "multilingual_counter_recall_48837319092" not in state:
        state["multilingual_counter_recall_48837319092"] = BENCH_BLOCK
        blocks_added.append("multilingual_counter_recall_48837319092")
    if "reused_tests_multiling_prov_48837319092" not in state:
        state["reused_tests_multiling_prov_48837319092"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48837319092")
    if "state_update_48837319092" not in state:
        state["state_update_48837319092"] = {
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
                "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER: frozen-spec "
                "per-language counter reach is de-only for corporate-criminal-"
                "liability and business-judgment-rule, de+fr for rent-default, "
                "all-three only for petty-theft; V1 control-failure preserved, "
                "V2 repairs only the language-sanity control"),
        }
        blocks_added.append("state_update_48837319092")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48837319092"] = archived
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
