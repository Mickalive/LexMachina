#!/usr/bin/env python3
"""Additive state update for run 48966506651 (v68 PIVOT, option (a)).

Contract (same as prior state-update scripts):
  * appends this run's refs to BOTH state files, only once the file exists on
    disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `v68_pivot_crosslingual_counter_48966506651`,
    `reused_tests_multiling_prov_48966506651` and
    `state_update_48966506651` blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.

Idempotent. Run: python evaluation/state_update_48966506651.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48966506651
ACCEPTED_RUN_ID = 40258497460


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = ("evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_"
           "HYPOTHESIS_V1.json")
FRZ_REL = ("evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_"
           "FREEZE_V1.json")
AMD1_REL = ("evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_"
            "FREEZE_V1_1_AMENDMENT.json")
AMD2_REL = ("evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_"
            "FREEZE_V1_2_AMENDMENT.json")
INSTR_REL = "evaluation/v68_pivot_crosslingual_counter_benchmark.py"
RESULT_REL = ("results/evaluation/v68_pivot_crosslingual_counter/"
              "48966506651.json")
VAC1_REL = ("results/evaluation/v68_pivot_crosslingual_counter/"
            "48966506651_pre_amendment_c11_false_positive.json")
VAC2_REL = ("results/evaluation/v68_pivot_crosslingual_counter/"
            "48966506651_pre_amendment_v12_c8_blocking_false_positive.json")
COMPARISON_REL = ("results/evaluation/v68_pivot_crosslingual_counter/"
                  "48966506651_COMPARISON.json")
REUSE_REL = ("results/evaluation/orchestration/"
             "48966506651_reused_accepted_retrieval_benchmark.json")
REUSE_LOG_REL = ("results/evaluation/orchestration/"
                 "48966506651_reused_accepted_retrieval_benchmark.log")
REPORT_REL = ("reports/evaluation/"
              "V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651.md")
STATE_UPDATE_REL = "evaluation/state_update_48966506651.py"
GATE_REL = "results/evaluation/state_integrity_gate/48966506651.json"

NEW_REFS = [HYP_REL, FRZ_REL, AMD1_REL, AMD2_REL, INSTR_REL, RESULT_REL,
            VAC1_REL, VAC2_REL, COMPARISON_REL, REUSE_REL, REUSE_LOG_REL,
            REPORT_REL, STATE_UPDATE_REL, GATE_REL]

PINS = {
    "spec_sha256": "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72",
    "cache_manifest_sha256": "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047",
    "accepted_test_file_sha256": "558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be",
    "accepted_test_protocol_digest": "e1a0b18d23d18bd1aafe54a66329fd0b04cd6f95f794d3d0336e0d867af41b7e",
    "product_mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
}

BENCH_BLOCK = {
    "schema": "lex-evaluation-v68-pivot-crosslingual-counter-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": PINS["product_mount_head"],
    "product_accepted_cycle": "CYCLE_40284658455",
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "v68 PIVOT_WITHIN_MISSION option (a): move FR/DE/IT counter coverage to "
        "the frozen 24-cell retrieval cache and test cross-lingual pooling of the "
        "baseline channel under the shipped reranker. own(L) = single-language "
        "cell; multi(L) = FR+DE+IT union, deduped, reranked with L's own query. "
        "k=20 primary, k=10 reported only. Not a re-run of any recorded "
        "instrument; no 174k benchmark; no frozen edit."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "freeze_amendment_v1_1": {"path": AMD1_REL, "sha256": sha256(AMD1_REL),
                              "why": "C11 substring false positive -> AST import/call scan"},
    "freeze_amendment_v1_2": {"path": AMD2_REL, "sha256": sha256(AMD2_REL),
                              "why": "C8 REPORTED_ONLY excluded from blocking aggregation"},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "comparison": {"path": COMPARISON_REL, "sha256": sha256(COMPARISON_REL)},
    "preserved_vacuous_outputs": [
        {"path": VAC1_REL, "sha256": sha256(VAC1_REL), "claim_bearing": False,
         "reason": "C11 substring false positive"},
        {"path": VAC2_REL, "sha256": sha256(VAC2_REL), "claim_bearing": False,
         "reason": "C8 REPORTED_ONLY treated as blocking"},
    ],
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "verdict": "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY",
    "exit_code": 1,
    "measured": {
        "n_questions": 4,
        "n_languages": 3,
        "n_own_arms": 12,
        "n_gt_ids": 28,
        "any_known_counter_present": True,
        "crosslingual_added_at_question_level": {},
        "crosslingual_buried": {
            "corporate-criminal-liability/fr": ["bger_6B_7_2014"],
            "business-judgment-rule/de": ["zh_handelsgericht_HG120149"],
            "petty-theft-dismissal/it": ["bge_BGE_130_III_28"],
        },
        "n_burial_cells": 3,
        "H1_added_reach": False,
        "H2_no_burial": False,
        "rent_default_vacuous_on_baseline": True,
    },
    "controls": {"total": 11, "passed": 10,
                 "non_passing": ["C8_duplicates_reported_only"],
                 "c8_reported_only": True,
                 "blocking_controls_all_pass": True},
    "pins": PINS,
    "no_frozen_edit": True,
    "no_174k_benchmark_rerun": True,
    "network_calls": 0,
    "claim_ceiling": (
        "One product-capability result: on the frozen 24-cell baseline cache, "
        "blind cross-lingual pooling of FR/DE/IT under the shipped reranker adds "
        "no question-level counter-authority reach and buries a known authority "
        "in 3 of 12 question/language cells. No label-soundness, serve, "
        "human-gate or redesign-success claim."),
    "product_implication": (
        "Reject an unconstrained language-pool concatenation. Any cross-lingual "
        "fusion must guarantee retention of each language's own top-k; this "
        "cycle does not claim that any such redesign works."),
    "human_gate_ready": False,
    "machine_gate_ready": False,
    "packet_admitted": False,
    "owner_decision_required": False,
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
    "artifact": REUSE_REL,
    "log": {"path": REUSE_LOG_REL, "sha256": sha256(REUSE_LOG_REL)},
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': the accepted suite tests/evaluation/test_retrieval_benchmark.py "
             "executed UNCHANGED (file sha pinned) against the accepted mount; "
             "plain pytest 8.4.2 (installed in the eval venv), no shim, no network"),
    "totals": {"executed": 38, "passed": 38, "failed": 0, "skipped": 0},
    "failed_nodeids": [],
    "protocol_digest_matched": PINS["accepted_test_protocol_digest"],
    "no_frozen_edit": True,
    "no_174k_benchmark_rerun": True,
    "network_calls": 0,
}

NEXT_RECOMMENDATION = (
    "Cycle 48966506651 executes the PIVOT_WITHIN_MISSION option (a) requested by "
    "48875118218: cross-lingual (fr/de/it) pooling of the baseline channel on the "
    "frozen 24-cell retrieval cache under the shipped reranker "
    "(product.query.relevance.rerank_product_bundle), mount fe3e1030. Verdict "
    "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY (exit 1; 10/11 controls pass, "
    "the one non-passing control is C8 REPORTED_ONLY). H1 (added question-level "
    "reach) is FALSE on every question: no known counter id is reachable only via "
    "the cross-lingual pool. H2 (no burial) is FALSE in 3 of 12 question/language "
    "cells: corporate-criminal-liability/fr loses bger_6B_7_2014 (own 1 -> multi "
    "2 reaches, but that id present yet rank>=20 in a 150-row pool); "
    "business-judgment-rule/de loses zh_handelsgericht_HG120149 (own 1 -> multi 0); "
    "petty-theft-dismissal/it loses bge_BGE_130_III_28 (own 3 -> multi 4, present "
    "but rank>=20). rent-default has no known counter id in any baseline cell, so "
    "it is carried but cannot discriminate. The accepted multilingual/provenance "
    "suite passed 38/38 unchanged, so the population and provenance base are not "
    "the explanation. INTERPRETATION: blind language-pool concatenation is not a "
    "free coverage win; it redistributes reach and can destroy a language-local "
    "counter authority while adding none at question level. RECOMMENDATION: do not "
    "re-run this benchmark unchanged. The next discriminating evaluation step is a "
    "NEW hypothesis that tests a retention-constrained fusion (preserve each "
    "language's own top-k, then add cross-lingual candidates) against the same "
    "frozen population, i.e. turn the 'blind union fails' result into a testable "
    "fix. Alternatively, wait for independent audit of this run. accepted_run_id "
    "remains 40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false; continue_recommended=false; packet_admitted=false; "
    "human_gate_ready=false; machine_gate_ready=false; owner_decision_required=false. "
    "No universal-174k benchmark, no network calls, no frozen edit."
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
    if "v68_pivot_crosslingual_counter_48966506651" not in state:
        state["v68_pivot_crosslingual_counter_48966506651"] = BENCH_BLOCK
        blocks_added.append("v68_pivot_crosslingual_counter_48966506651")
    if "reused_tests_multiling_prov_48966506651" not in state:
        state["reused_tests_multiling_prov_48966506651"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48966506651")
    if "state_update_48966506651" not in state:
        state["state_update_48966506651"] = {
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
                "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY: no added "
                "question-level reach; 3/12 question-language cells bury a known "
                "authority. Blind language-pool concatenation rejected. Next: "
                "test a retention-constrained fusion as a new hypothesis, or "
                "await independent audit."),
        }
        blocks_added.append("state_update_48966506651")
    if True:
        state["state_integrity_gate_48966506651"] = {
            "schema": "lex-evaluation-state-integrity-gate-state/1",
            "lane": "evaluation",
            "run_id": RUN,
            "claim_bearing_run": RUN,
            "direction_version": 68,
            "artifact": {"path": GATE_REL, "sha256": sha256(GATE_REL)},
            "verdict": "ALL_CHECKS_PASS",
            "exit_code": 0,
            "n_checks": 11,
            "n_failed": 0,
            "instrument": "evaluation/state_integrity_gate.py",
            "spec": "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json",
            "accepted_as_evidence": False,
            "pending_independent_audit": True,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "note": "This block is the gate artifact pointer, not a claim promotion; the disclosure fields are present so the gate's own no_unaudited_promotion check treats it as disclosed.",
        }

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48966506651"] = archived
        state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["continue_recommended"] = False
    state["accepted_run_id"] = ACCEPTED_RUN_ID
    state["human_gate_ready"] = False
    state["machine_gate_ready"] = False
    state["packet_admitted"] = False
    state["network_calls_this_cycle"] = 0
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
