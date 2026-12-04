#!/usr/bin/env python3
"""Additive state update for evaluation run 47292473016 (FAST-MVP cycle).

Scope: evaluation/*, tests/evaluation/*, results/evaluation/*, reports/evaluation/*
and state/evaluation.json / evaluation/state/evaluation.json. Nothing else is
touched.

What it changes, and only this:
  * github_run / proposed_run_id   47280734286 -> 47292473016 (both state files)
  * audit_status / current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT
  * next_recommendation            prepend this run's paragraph; the whole prior
                                   text is preserved verbatim after
                                   "PRESERVED PRIOR TEXT:"
  * fast_mvp_merged_bundle_composition_benchmark_47292473016 block (both files)
  * state_update_47292473016 block (root)
  * evidence_refs                  append this run's artifacts (both), and
                                   evidence_refs_n is re-derived from the list

It does NOT change accepted_run_id, direction_version, evidence_tier,
cycle_status, continue_recommended, human_gate_ready, machine_gate_ready,
packet_admitted, the frozen protocol digest, any prior block or any prior
evidence ref. No key and no ref is removed.

Idempotent: the gate artifact is added only once it exists, so the script can be
run once before the state-integrity gate and once after it without duplicating
the next_recommendation paragraph.

Run: PYTHONPATH=/tmp/lex_accepted/product python evaluation/state_update_47292473016.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

RUN_ID = 47292473016
PREVIOUS_RUN = 47280734286
RESULT_DIR = "results/evaluation/fast_mvp_merged_bundle_composition_benchmark"
GATE_REF = f"results/evaluation/state_integrity_gate/{RUN_ID}.json"
CORE_REFS = [
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1.json",
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1_1.json",
    "evaluation/fast_mvp_merged_bundle_composition_benchmark.py",
    "evaluation/state_update_47292473016.py",
    "tests/evaluation/test_fast_mvp_merged_bundle_composition_benchmark.py",
    f"{RESULT_DIR}/{RUN_ID}.json",
    f"{RESULT_DIR}/{RUN_ID}_replication.json",
    f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
    f"{RESULT_DIR}/{RUN_ID}_calibration_v1.json",
    f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
    f"reports/evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_BENCHMARK_{RUN_ID}.md",
]

NEXT_PARAGRAPH = (
    f"CYCLE {RUN_ID} (direction v68, evaluation, FAST MVP MODE): freeze-first "
    "MERGED-BUNDLE COMPOSITION benchmark on the SAME frozen 4-question x "
    "baseline|counter x fr|de|it = 24 cached OpenCaseLaw population, k=20, offline "
    "(network_calls=0). It reranks the merged baseline UNION counter pool - the "
    "composition the product serves - with the SHIPPED reranker against the USER "
    "question. VERDICT MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY (exit 1): non-vacuous; "
    "H1 falsified on 2/4 questions; the merged user-query composition loses "
    "bge_BGE_117_II_415 (rent-default/fr) and so_gerichte_BKBES.2026.74 "
    "(corporate-criminal-liability/de) that the dedicated counter channel reached "
    "alone under the shipped reranker; H2 holds (rent-default +1, petty-theft +1). "
    "Mechanism: diagnostic_pool_merge_loss (C minus Mx) is EMPTY on all four "
    "questions and diagnostic_user_query_loss (Mx minus M) carries both departures - "
    "the loss is the single USER-QUERY rerank after early fusion, not the union. "
    "Anchor ge_gerichte_CAPH_107_2004: counter-product rank 22, merged-user rank 67, "
    "merged-counter rank 73 (present; ranks reported, never gated). 10/11 controls "
    "pass; the non-passing control is C8 duplicates REPORTED_ONLY and cannot favour "
    "an arm. Replication structurally identical after timestamp/environment/rehash "
    "stripping. A V1 calibration execution exposed only a reported-only anchor "
    "product_rank helper bug; every reach set and the verdict are identical, the "
    "calibration artifact is preserved, and freeze V1_1 pins the corrected instrument. "
    "It does NOT re-run the shipped-reranker retention bench, the counter reach bench "
    "or the counter-channel-value bench, and does NOT clear the PENDING product "
    "counter-cell loss. Claim ceiling: merged-pool composition proxy at k=20 on the "
    "frozen cache only; no absolute recall, live, serve, label-soundness, "
    "jurist-utility or gate claim. Ordered work unchanged: item (1) discharged; item "
    "(2) still NOT_YET_DISCRIMINATING (frozen family 14/15); item (3) standing "
    "falsification KEPT and not re-run; item (4) not re-derived; item (5) honoured. "
    "accepted_run_id remains 40258497460; this run is PENDING_INDEPENDENT_AUDIT, "
    "accepted_as_evidence=false; continue_recommended=false; packet_admitted=false; "
    "human_gate_ready=false; machine_gate_ready=false; owner_decision_required=false. "
    "Next step: no product-independent same-cache cycle is discriminating - the "
    "product-facing question now requires a Product change (late fusion or a "
    "counter-preserving merge); a further unchanged-path cycle is zero delta. "
    "PRESERVED PRIOR TEXT: "
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    state = json.loads(raw)
    out = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    if out != raw:
        sys.exit(f"REFUSING: {path} does not round-trip byte-identically")
    return state


def main() -> int:
    missing = [r for r in CORE_REFS if not (REPO / r).is_file()]
    if missing:
        sys.exit("REFUSING: these referenced artifacts do not exist yet:\n  " +
                 "\n  ".join(missing))

    root = load(ROOT_STATE)
    lane = load(LANE_STATE)

    if root.get("github_run") != PREVIOUS_RUN or lane.get("github_run") != PREVIOUS_RUN:
        # idempotent second pass already advanced the pointer
        if not (root.get("github_run") == RUN_ID
                and lane.get("github_run") == RUN_ID):
            sys.exit(f"REFUSING: expected github_run={PREVIOUS_RUN} before the "
                     f"advance, got root={root.get('github_run')} "
                     f"lane={lane.get('github_run')}")

    keys_before_root = set(root.keys())
    keys_before_lane = set(lane.keys())
    refs_before_root = len(root.get("evidence_refs") or [])
    refs_before_lane = len(lane.get("evidence_refs") or [])

    refs = list(CORE_REFS)
    if (REPO / GATE_REF).is_file():
        refs.append(GATE_REF)

    result_path = REPO / f"{RESULT_DIR}/{RUN_ID}.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    repro = json.loads(
        (REPO / f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json").read_text(encoding="utf-8"))
    reused = json.loads(
        (REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json")
        .read_text(encoding="utf-8"))

    block = {
        "schema": "lex-evaluation-fast-mvp-merged-bundle-composition-state/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "claim_bearing_run": RUN_ID,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "direction_version": 68,
        "fast_mvp_directive": (
            "smallest executable retrieval/counter-authority benchmark that can "
            "falsify the product; reuse existing multilingual/provenance tests; no "
            "universal-174k reruns"),
        "why_this_cycle": (
            "Rerank the MERGED baseline UNION counter pool with the SHIPPED reranker "
            "against the USER question - the product-facing composition the prior "
            "FAST-MVP halves never measured. Not a re-run of any prior bench."),
        "hypothesis": {
            "path": "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json"),
        },
        "freeze_record": {
            "path": "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1_1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1_1.json"),
            "v1_path": "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1.json",
            "freeze_commit": "6c55a10e",
            "frozen_before_execution": True,
            "amendment": "V1_1 is a REPORTING-ONLY instrument fix (anchor product_rank helper); hypothesis, metric, population, controls and verdict rule unchanged from V1.",
        },
        "instrument": {
            "path": "evaluation/fast_mvp_merged_bundle_composition_benchmark.py",
            "sha256": sha256(REPO / "evaluation/fast_mvp_merged_bundle_composition_benchmark.py"),
        },
        "contract_tests": {
            "path": "tests/evaluation/test_fast_mvp_merged_bundle_composition_benchmark.py",
            "sha256": sha256(REPO / "tests/evaluation/test_fast_mvp_merged_bundle_composition_benchmark.py"),
        },
        "frozen_spec_sha256": result["frozen_spec_sha256"],
        "cache_manifest_sha256": result["cache_manifest"]["manifest_sha256"],
        "product_mount": "/tmp/lex_accepted/product",
        "product_mount_head": result["product_mount_head"],
        "result": {
            "path": f"{RESULT_DIR}/{RUN_ID}.json",
            "sha256": sha256(result_path),
            "verdict": result["verdict"],
            "exit_code": result["exit_code"],
            "network_calls": result["network_calls"],
            "n_controls": result["n_controls"],
            "n_controls_passed": result["n_controls_passed"],
            "failed_controls": result["failed_controls"],
            "reported_only_nonblocking_gate": "C8_duplicates_reported_only",
        },
        "population": {
            "questions": ["rent-default", "corporate-criminal-liability",
                          "business-judgment-rule", "petty-theft-dismissal"],
            "cells": 24,
            "known_counter_ids_total": result["claim"]["known_counter_ids_total"],
            "k_primary": result["primary_k"],
            "k_secondary_reported_only": result["secondary_k_reported_only"],
        },
        "claim": result["claim"],
        "per_question_counts": {q["slug"]: q["counts"] for q in result["questions"]},
        "anchor": result["anchor"],
        "prior_cited_not_rerun": {
            "counter_channel_value": {
                "path": "results/evaluation/fast_mvp_counter_channel_value_benchmark/47280734286.json",
                "verdict": "COUNTER_CHANNEL_ADDS_NET_REACH_AFTER_SHIPPED_RERANK",
                "note": "PENDING audit; its per-channel arms are cited, not re-run; this cycle is the merged-bundle composition it named",
            },
            "counter_reach_input_order": {
                "path": "results/evaluation/fast_mvp_counter_reach_benchmark/47238138383.json",
                "verdict": "COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS",
                "note": "PENDING audit; cited as context only",
            },
            "shipped_reranker_retention": {
                "path": "results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json",
                "verdict": "PRODUCT_FALSIFIED_RECALL_LOSS",
                "note": "PENDING audit; named CAPH loss reproduced only as the anchor rank, not re-derived",
            },
            "loss_attribution": {
                "path": "results/evaluation/fast_mvp_ca_loss_attribution_benchmark/47068475839.json",
                "verdict": "H1_FALSIFIED_LOCAL_ORDERING",
                "note": "PENDING audit; cited as context only",
            },
        },
        "reproducibility": {
            "replication": f"{RESULT_DIR}/{RUN_ID}_replication.json",
            "comparison": f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
            "identical_excluding_timing_and_environment": repro[
                "identical_excluding_timing_environment_rehash"],
        },
        "reused_tests": {
            "record": f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
            "executed": reused["totals"]["executed"],
            "passed": reused["totals"]["passed"],
            "failed": reused["totals"]["failed"],
        },
        "environment_disclosure": (
            "Dependencies numpy 2.5.5 / scikit-learn 1.9.1 / pytest 9.2.0 were "
            "provisioned before execution; the benchmark itself made network_calls=0 "
            "and no OpenCaseLaw/model call. Numeric environment is recorded in the "
            "result and reproducibility artifacts."),
        "item_2_status": "NOT_YET_DISCRIMINATING",
        "item_2_why": ("the frozen 15-member probe family remains 14/15; no synthetic "
                       "stand-in and no full protocol"),
        "claim_ceiling": result["claim_ceiling"],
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
        "handoff": (
            "Core Product: do not early-fuse then rerank once against the user query. "
            "The measured losses are the user-query stage, not the union: bge_BGE_117_II_415 "
            "(rent-default/fr) and so_gerichte_BKBES.2026.74 (corporate-criminal-liability/de) "
            "are reachable in the merged pool under the counter query but not under the user "
            "query. Consider late fusion (rerank each channel, then quota-merge) or a "
            "counter-preserving splice of the counter-channel top-k after the user-query "
            "rerank. Do NOT disable the federal remote-head-recall splice on this evidence. "
            "Audit: PENDING, accepted_as_evidence=false."),
    }

    state_update = {
        "schema": "lex-evaluation-state-update/1",
        "run_id": RUN_ID,
        "direction_version": 68,
        "additive_only": True,
        "no_key_removed": True,
        "no_ref_removed": True,
        "accepted_run_id_unchanged": 40258497460,
        "proposed_run_id_set_to": RUN_ID,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "why_no_accepted_advance": (
            "claim-bearing cycle is PENDING_INDEPENDENT_AUDIT; neither half of "
            "factory-wide requirement 4 (independent audit gate AND accept commit) "
            "exists for this run"),
    }

    for st in (root, lane):
        st["github_run"] = RUN_ID
        st["proposed_run_id"] = RUN_ID
        st["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        st["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        st[f"fast_mvp_merged_bundle_composition_benchmark_{RUN_ID}"] = block
        for ref in refs:
            if ref not in st.setdefault("evidence_refs", []):
                st["evidence_refs"].append(ref)
        st["evidence_refs_n"] = len(st["evidence_refs"])
        if st is root:
            st[f"state_update_{RUN_ID}"] = state_update

    for st in (root, lane):
        nr = st.get("next_recommendation") or ""
        prefix = f"CYCLE {RUN_ID} "
        if nr.startswith(prefix):
            continue
        st["next_recommendation"] = NEXT_PARAGRAPH + nr

    # additive guarantees
    if not keys_before_root.issubset(set(root.keys())):
        sys.exit("REFUSING: root keys removed")
    if not keys_before_lane.issubset(set(lane.keys())):
        sys.exit("REFUSING: lane keys removed")
    if len(root["evidence_refs"]) < refs_before_root:
        sys.exit("REFUSING: root refs removed")
    if len(lane["evidence_refs"]) < refs_before_lane:
        sys.exit("REFUSING: lane refs removed")

    ROOT_STATE.write_text(json.dumps(root, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    LANE_STATE.write_text(json.dumps(lane, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    print(json.dumps({
        "run_id": RUN_ID,
        "root_evidence_refs": root["evidence_refs_n"],
        "lane_evidence_refs": lane["evidence_refs_n"],
        "root_keys": len(root),
        "lane_keys": len(lane),
        "accepted_run_id": root["accepted_run_id"],
        "continue_recommended": root["continue_recommended"],
        "github_run": root["github_run"],
        "lane_github_run": lane["github_run"],
        "gate_ref_present": (REPO / GATE_REF).is_file(),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
