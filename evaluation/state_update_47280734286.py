#!/usr/bin/env python3
"""Additive state update for evaluation run 47280734286 (FAST-MVP cycle).

Scope: evaluation/*, tests/evaluation/*, results/evaluation/*, state/evaluation.json
and evaluation/state/evaluation.json.  Nothing else is touched.

What it changes, and only this:
  * github_run / proposed_run_id   47238138383 -> 47280734286 (both state files,
    plus root_lane_parity on github_run)
  * audit_status / current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT
  * next_recommendation            prepend this run's paragraph; the whole prior
                                   text is preserved verbatim after "PRESERVED PRIOR TEXT:"
  * fast_mvp_counter_channel_value_benchmark_47280734286 block (both files)
  * state_update_47280734286 block (root)
  * evidence_refs                  append this run's artifacts (both), and
                                   evidence_refs_n is re-derived from the list

It does NOT change accepted_run_id, direction_version, evidence_tier,
cycle_status, continue_recommended, human_gate_ready, machine_gate_ready,
packet_admitted, the frozen protocol digest, any prior block or any prior
evidence ref.  No key and no ref is removed.

Run: PYTHONPATH=/tmp/lex_accepted/product python evaluation/state_update_47280734286.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

RUN_ID = 47280734286
PREVIOUS_RUN = 47238138383
RESULT_DIR = "results/evaluation/fast_mvp_counter_channel_value_benchmark"
NEW_REFS = [
    "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_FREEZE_V1.json",
    "evaluation/fast_mvp_counter_channel_value_benchmark.py",
    "evaluation/state_update_47280734286.py",
    "tests/evaluation/test_fast_mvp_counter_channel_value_benchmark.py",
    f"{RESULT_DIR}/{RUN_ID}.json",
    f"{RESULT_DIR}/{RUN_ID}_replication.json",
    f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
    f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
    "results/evaluation/state_integrity_gate/47280734286.json",
    f"reports/evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_BENCHMARK_{RUN_ID}.md",
]

NEXT_PARAGRAPH = (
    f"CYCLE {RUN_ID} (direction v68, evaluation, FAST MVP MODE): freeze-first "
    "counter-CHANNEL-VALUE benchmark on the SAME frozen 4-question x baseline|counter x "
    "fr|de|it = 24 cached OpenCaseLaw population, k=20, offline (network_calls=0). It "
    "measures the missing product-facing composition of the two prior halves: after the "
    "SHIPPED reranker runs on BOTH channels, does the explicit counter-intent plan still "
    "reach more frozen known counter authority than the plain baseline, and how much "
    "input-order increment is eroded? VERDICT COUNTER_CHANNEL_ADDS_NET_REACH_AFTER_"
    "SHIPPED_RERANK (exit 0): non-vacuous; counter product reach never below baseline on "
    "any question; net counter-only reach on 3/4 questions (rent-default +2, "
    "corporate-criminal-liability net swap +1, petty-theft-dismissal +1; "
    "business-judgment-rule 0). REPORTED-ONLY erosion: on petty-theft-dismissal the "
    "counter plan's input increment falls from +3 to +1 because bge_BGE_130_III_28 "
    "becomes baseline-reachable and ge_gerichte_CAPH_107_2004 stays buried (anchor input "
    "rank 16 -> product rank 22), reproducing the PENDING 47065210832 loss without "
    "re-deriving it. 9/10 controls pass; the 10th (C8 duplicate cores) is REPORTED_ONLY "
    "and cannot favour either channel. Replication structurally identical after "
    "timestamp/environment stripping. It does NOT re-run the shipped-reranker retention "
    "bench, does NOT clear the PENDING product counter-cell loss, and does NOT upgrade "
    "40111496300 or 47238138383. Claim ceiling: channel value at k=20 on the frozen cache "
    "only; no absolute recall, live, serve, label-soundness, merged-bundle, "
    "jurist-utility or gate claim. Ordered work unchanged: item (1) discharged; item (2) "
    "still NOT_YET_DISCRIMINATING (frozen family 14/15); item (3) standing falsification "
    "KEPT and not re-run; item (4) not re-derived; item (5) honoured. accepted_run_id "
    "remains 40258497460; this run is PENDING_INDEPENDENT_AUDIT, accepted_as_evidence="
    "false; continue_recommended=false; packet_admitted=false; human_gate_ready=false; "
    "machine_gate_ready=false; owner_decision_required=false. Next unmeasured FAST-MVP "
    "step (only if Product changes the merge/rerank path): merged-bundle (baseline union "
    "counter then rerank) composition. PRESERVED PRIOR TEXT: "
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    state = json.loads(raw)
    out = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    if out != raw:
        sys.exit(f"REFUSING: {path} does not round-trip byte-identically")
    return state, raw


def main() -> int:
    missing = [r for r in NEW_REFS if not (REPO / r).is_file()]
    if missing:
        sys.exit("REFUSING: these referenced artifacts do not exist yet:\n  " +
                 "\n  ".join(missing))

    root, root_raw = load(ROOT_STATE)
    lane, lane_raw = load(LANE_STATE)

    if root.get("github_run") != PREVIOUS_RUN or lane.get("github_run") != PREVIOUS_RUN:
        sys.exit(f"REFUSING: expected github_run={PREVIOUS_RUN} in both files before "
                 f"the advance, got root={root.get('github_run')} "
                 f"lane={lane.get('github_run')}")

    keys_before_root = set(root.keys())
    keys_before_lane = set(lane.keys())
    refs_before_root = len(root.get("evidence_refs") or [])
    refs_before_lane = len(lane.get("evidence_refs") or [])

    result_path = REPO / f"{RESULT_DIR}/{RUN_ID}.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    repro = json.loads(
        (REPO / f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json").read_text(encoding="utf-8"))
    reused = json.loads(
        (REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json")
        .read_text(encoding="utf-8"))

    per_q = {q["slug"]: q["counts"] for q in result["questions"]}

    block = {
        "schema": "lex-evaluation-fast-mvp-counter-channel-value-state/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "claim_bearing_run": RUN_ID,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "direction_version": 68,
        "fast_mvp_directive": (
            "smallest executable retrieval/counter-authority benchmark that can falsify "
            "the product; reuse existing multilingual/provenance tests; no universal-174k "
            "reruns"),
        "why_this_cycle": (
            "Measure the missing product-facing composition of the two prior FAST-MVP "
            "halves: after the SHIPPED reranker is applied to BOTH channels, does the "
            "frozen explicit counter-intent plan still reach more frozen known counter "
            "authority than the plain baseline, and how much input-order increment does "
            "the reranker erode? Not a re-run of either prior bench."),
        "hypothesis": {
            "path": "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_HYPOTHESIS_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_HYPOTHESIS_V1.json"),
        },
        "freeze_record": {
            "path": "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_FREEZE_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_FREEZE_V1.json"),
            "freeze_commit": "bc4aec75",
            "frozen_before_execution": True,
        },
        "instrument": {
            "path": "evaluation/fast_mvp_counter_channel_value_benchmark.py",
            "sha256": sha256(REPO / "evaluation/fast_mvp_counter_channel_value_benchmark.py"),
        },
        "contract_tests": {
            "path": "tests/evaluation/test_fast_mvp_counter_channel_value_benchmark.py",
            "sha256": sha256(REPO / "tests/evaluation/test_fast_mvp_counter_channel_value_benchmark.py"),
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
        "per_question_counts": per_q,
        "anchor": result["anchor"],
        "prior_cited_not_rerun": {
            "counter_reach_input_order": {
                "path": "results/evaluation/fast_mvp_counter_reach_benchmark/47238138383.json",
                "verdict": "COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS",
                "note": "PENDING audit; input increment echoed reported-only, never the verdict basis",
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
            "producer image lacked numpy/scikit-learn/pytest; an ephemeral "
            "/tmp/opencode/lexvenv was created with numpy 2.5.5 / scikit-learn 1.9.1 / "
            "pytest 9.2.0 (matching the prior cycle numeric environment). The benchmark "
            "itself made network_calls=0; only dependency installation used the network. "
            "Plain pytest was used, not the no-pytest shim."),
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
            "Core Product: the counter plan still adds net reach after reranking, but the "
            "named cantonal counter authority ge_gerichte_CAPH_107_2004 remains at product "
            "rank 22 on counter:petty-theft-dismissal:fr (input 16). The ranking defect is "
            "the open product item; do not disable the federal remote-head-recall splice on "
            "this evidence. Evaluation keeps the standing falsification and does not re-run "
            "the unchanged-head retention bench. Audit: PENDING, accepted_as_evidence=false."),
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
        st["fast_mvp_counter_channel_value_benchmark_47280734286"] = block
        for ref in NEW_REFS:
            if ref not in st.setdefault("evidence_refs", []):
                st["evidence_refs"].append(ref)
        st["evidence_refs_n"] = len(st["evidence_refs"])
        if st is root:
            st["state_update_47280734286"] = state_update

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
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
