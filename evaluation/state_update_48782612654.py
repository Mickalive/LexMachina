#!/usr/bin/env python3
"""Additive state update for run 48782612654 (v68 multilingual counter-population
validity audit of the frozen 24-cell retrieval benchmark).

Guarantees (same contract as prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `multilingual_counter_population_audit_48782612654`,
    `reused_tests_multiling_prov_48782612654` and
    `state_update_48782612654` to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python3 evaluation/state_update_48782612654.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48782612654

HYP_REL = "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_HYPOTHESIS_V1.json"
FRZ1_REL = "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V1.json"
FRZ2_REL = "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V2.json"
FRZ3_REL = "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V3.json"
INSTR_REL = "evaluation/multilingual_counter_population_audit.py"
TEST_REL = "tests/evaluation/test_multilingual_counter_population_audit.py"
RESULT_REL = "results/evaluation/multilingual_counter_population_audit/48782612654.json"
REPORT_REL = "reports/evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654.md"
V1_RESULT_REL = ("results/evaluation/multilingual_counter_population_audit/"
                 "48782612654_v1_input_drift.json")
V2_RESULT_REL = ("results/evaluation/multilingual_counter_population_audit/"
                 "48782612654_v2_duplicate_control_overstrict.json")
V1_REPORT_REL = ("reports/evaluation/"
                 "MULTILINGUAL_COUNTER_POPULATION_48782612654_V1_INPUT_DRIFT.md")
V2_REPORT_REL = ("reports/evaluation/"
                 "MULTILINGUAL_COUNTER_POPULATION_48782612654_V2_DUPLICATE_"
                 "CONTROL_OVERSTRICT.md")
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48782612654.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48782612654_reused_tests_multiling_prov.json")
UPDATE_REL = "evaluation/state_update_48782612654.py"
GATE_REL = "results/evaluation/state_integrity_gate/48782612654.json"

NEW_REFS = [
    HYP_REL, FRZ1_REL, FRZ2_REL, FRZ3_REL, INSTR_REL, TEST_REL,
    RESULT_REL, REPORT_REL, V1_RESULT_REL, V2_RESULT_REL,
    V1_REPORT_REL, V2_REPORT_REL, REUSE_RUNNER_REL, REUSE_REL,
    UPDATE_REL, GATE_REL,
]


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def _load(rel: str) -> dict:
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


RESULT = _load(RESULT_REL)
REUSE = _load(REUSE_REL)

PER_QUESTION = {
    q["slug"]: {
        "required_counter_ids": q["n_required_counter_ids"],
        "counter_channel_present_by_language": {
            lang: q["counter_channel_by_language"][lang]["n_present"]
            for lang in ("fr", "de", "it")},
        "language_valid_counter_channel": q["language_valid_counter_channel"],
        "frozen_union_gate_pass": q["frozen_union_counter_gate_pass"],
    }
    for q in RESULT["per_question"]
}

BENCH_BLOCK = {
    "schema": "lex-evaluation-multilingual-counter-population-audit-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "de704d48d7235736b17e4d50f6e6617c3c0459c8",
    "what": (
        "A NARROW benchmark-validity audit of the frozen 24-cell retrieval "
        "benchmark (4 questions x FR/DE/IT x baseline/counter) accepted by run "
        "39098571937. It asks whether the frozen known-counter gate tests "
        "FR/DE/IT counter-authority robustness or is a language-blind union "
        "gate. It does NOT re-run the 51-bundle content bench, the D2 profile, "
        "the 15-member post-repair family, the standing falsification or any "
        "universal-174k benchmark; those are cited by sha256."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_records": {
        "v1": {"path": FRZ1_REL, "sha256": sha256(FRZ1_REL),
               "status": "superseded by V2 (input drift)"},
        "v2": {"path": FRZ2_REL, "sha256": sha256(FRZ2_REL),
               "status": "superseded by V3 (C8 control semantics)"},
        "v3": {"path": FRZ3_REL, "sha256": sha256(FRZ3_REL),
               "status": "executed"},
    },
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "verdict": "MEASURED",
    "exit_code": 0,
    "result_verdict": RESULT["result_verdict"],
    "falsification_proven": RESULT["falsification_proven"],
    "controls_all_hold": RESULT["controls_all_hold"],
    "controls": RESULT["controls"],
    "hypotheses": RESULT["hypotheses"],
    "aggregate": {
        "n_questions": RESULT["aggregate"]["n_questions"],
        "n_known_counter_ids_total": RESULT["aggregate"]["n_unknown_counter_ids_total"],
        "n_questions_frozen_union_gate_pass":
            RESULT["aggregate"]["n_questions_frozen_union_gate_pass"],
        "n_questions_language_valid_counter_channel":
            RESULT["aggregate"]["n_questions_language_valid_counter_channel"],
        "n_questions_language_valid_union":
            RESULT["aggregate"]["n_questions_language_valid_union"],
        "per_language_counter_testable_questions":
            RESULT["aggregate"]["per_language_counter_testable_questions"],
        "n_known_counter_ids_present_in_zero_languages":
            RESULT["aggregate"]["n_known_counter_ids_present_in_zero_languages"],
        "n_known_counter_ids_present_in_all_three_languages":
            RESULT["aggregate"]["n_known_counter_ids_present_in_all_three_languages"],
    },
    "per_question": PER_QUESTION,
    "gate_shape": {
        "counter_gate_scored_on": "union of channels and languages",
        "counter_gate_has_per_language_dimension": False,
        "authority_lang_gates_emitted": RESULT["structural"]["authority_lang_gates_emitted"],
        "asymmetry_is_real": RESULT["structural"]["asymmetry_is_real"],
    },
    "provenance": {
        "frozen_spec_sha256": RESULT["population"]["frozen_spec_sha256"],
        "replayed_record": RESULT["population"]["provenance_record_relpath"],
        "replayed_record_sha256": RESULT["population"]["provenance_record_sha256"],
        "n_matching_cells": RESULT["cache_replay"]["n_matching_accepted"],
        "n_cells": RESULT["population"]["n_cells"],
        "v1_pointer_39098571937_no_longer_matches": True,
        "stale_manifest_39173770080_verdict": "INPUTS_DRIFTED (24/24)",
    },
    "duplicate_gate": {
        "rule_reused": True,
        "control_mode": RESULT["duplicate_gate"]["control_mode"],
        "n_clean": RESULT["duplicate_gate"]["n_clean"],
        "n_questions": RESULT["duplicate_gate"]["n_questions"],
        "accepted_run_39098571937_duplicate_failures": 3,
    },
    "control_repair_disclosure": {
        "supersedes": "FREEZE_V2 C8 must-pass semantics",
        "why": ("the accepted run of record 39098571937 already failed the "
                "frozen duplicate rule for 3/4 questions, so 'unique_ids passes "
                "on all four' was never satisfiable; the rule is still reused "
                "and its outcome reported, which cannot change per-id boolean "
                "counter presence"),
        "v2_overstrict_negative_preserved": V2_RESULT_REL,
    },
    "preserved_negative_results": {
        "v1_input_drift": V1_RESULT_REL,
        "v2_duplicate_control_overstrict": V2_RESULT_REL,
    },
    "meaning": (
        "The accepted frozen known-counter gate is scored on the union of all "
        "channels and languages and has no per-language dimension. On the "
        "committed 24-cell population it passes 4/4, while a mirrored "
        "per-language counter leg (same matcher, same top-k, one leg per "
        "FR/DE/IT) is satisfied for only 1/4 questions: rent-default is "
        "1/1/0, corporate-criminal-liability 0/3/0, business-judgment-rule "
        "0/1/0, petty-theft-dismissal 3/3/1. Known counter ground truth is "
        "DE-dominated; 16/28 known counter ids are present in no language and "
        "0/28 in all three. The gate therefore certifies counter-authority "
        "robustness at a language granularity it never measures. This is a "
        "benchmark-validity NEGATIVE, not a product verdict, and it corrects "
        "48445475600's overbroad 'no current population' statement: the "
        "24-cell cache DOES span three query languages, but its counter "
        "ground truth is not language-balanced."),
    "required_for_a_valid_test": (
        "Either (a) add known counter authorities that are retrievable in FR, "
        "DE and IT for each question, or (b) deliberately re-freeze the "
        "benchmark with a per-language counter gate AND an explicit "
        "language-scope declaration for questions whose counter ground truth "
        "is DE-only. The frozen spec and its digest are untouched here."),
    "ordered_work_status": {
        "item_1_correction_of_record": "DISCHARGED (accepted cycle 40133253347)",
        "item_2_conditional_remeasure": (
            "NOT_YET_DISCRIMINATING on bytes (product head de704d48 "
            "unchanged); this audit adds the benchmark-validity reason the "
            "frozen counter gate cannot certify FR/DE/IT robustness"),
        "item_3_standing_falsification_record": "UNCHANGED, not re-run",
        "item_4_non_blocking_required_fixes": "reported per prior cycles, no edit",
        "item_5_no_zero_delta_rederivation": "honoured",
    },
    "claim_ceiling": RESULT["claim_ceiling"],
    "posture": RESULT["posture"],
    "no_frozen_edits": True,
    "no_universal_174k_benchmarks": True,
    "network_calls": 0,
    "deterministic_offline_only": True,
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
    "what": ("reuse-first execution of already-committed multilingual/"
             "counter-reach/retrieval-gate/state-gate suites plus the new "
             "multilingual counter-population audit contract; replaces nothing"),
    "totals": REUSE["totals"],
    "failures": REUSE["failures"],
    "no_frozen_edit": True,
    "no_benchmark_rerun_by_reuse_runner": True,
    "network_calls": 0,
}

NEXT_RECOMMENDATION = (
    "Cycle 48782612654 is a benchmark-validity audit, not a new product "
    "measurement, on the SAME mount head de704d48. Its finding: the frozen "
    "24-cell retrieval benchmark's known-counter gate is language-blind. It "
    "passes 4/4 on the union, but a mirrored per-language FR/DE/IT counter leg "
    "is satisfied for only 1/4 questions (rent-default 1/1/0, corporate 0/3/0, "
    "business-judgment 0/1/0, petty-theft 3/3/1); 16/28 known counter ids are "
    "present in no language, 0/28 in all three. Verdict "
    "LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN (MEASURED; falsification_proven="
    "true; all 12 controls hold). This is a benchmark-validity NEGATIVE, never "
    "a product verdict; it corrects 48445475600's overbroad 'no current "
    "population' statement (the cache spans FR/DE/IT, but its counter ground "
    "truth is DE-dominated). Provenance was repaired before the claim: the "
    "stale 39098571937 pointer (0/24 match; manifest 39173770080 INPUTS_DRIFTED "
    "24/24) is superseded by offline_verify.json 09c17b8f; the V1 input-drift "
    "and V2 duplicate-control-overstrict NOT_MEASURED negatives are preserved. "
    "C8's must-pass semantics were corrected because the accepted run already "
    "failed duplicate::unique_ids 3/4; the rule is reused and reported, and all "
    "H1-H4 inputs are unchanged. Reuse suites 110/109 passed with 1 "
    "PRE-EXISTING disclosed state-preservation failure (not a regression). To "
    "make FR/DE/IT counter robustness validly testable, Product must supply "
    "per-language known counter authorities or evaluation must re-freeze with a "
    "per-language counter gate and explicit language scope. accepted_run_id "
    "remains 40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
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

    for required in (RESULT_REL, REUSE_REL):
        if not (REPO / required).is_file():
            raise SystemExit(f"refusing: artifact missing for {path}: {required}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "multilingual_counter_population_audit_48782612654" not in state:
        state["multilingual_counter_population_audit_48782612654"] = BENCH_BLOCK
        blocks_added.append("multilingual_counter_population_audit_48782612654")
    if "reused_tests_multiling_prov_48782612654" not in state:
        state["reused_tests_multiling_prov_48782612654"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48782612654")
    if "state_update_48782612654" not in state:
        state["state_update_48782612654"] = {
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
                "LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN: frozen union counter "
                "gate passes 4/4 but per-language FR/DE/IT counter leg passes "
                "1/4; 16/28 known counter ids in no language, 0/28 in all three"),
        }
        blocks_added.append("state_update_48782612654")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48782612654"] = archived
        state["next_recommendation"] = NEXT_RECOMMENDATION
    state["contract_test_correction_48782612654"] = {
        "frozen_at_sha256": "ad19b424a35c0e4d188738fab4e53a1ea2a87ae19c5965fe502cd3cee72e6f0d",
        "corrected_sha256": sha256(TEST_REL),
        "why": ("post-freeze fix of a boolean-posture assertion in the contract "
                "test (posture carries the status string "
                "'both_do_not_serve_orders'='stand' alongside fail-closed "
                "booleans); the instrument, result, H1-H4 and success rule are "
                "unchanged"),
        "measurement_unchanged": True,
    }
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
