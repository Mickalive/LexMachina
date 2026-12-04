#!/usr/bin/env python3
"""Additive state update for evaluation run 47238138383 (fresh FAST-MVP cycle).

Scope: evaluation/*, tests/evaluation/*, results/evaluation/*, state/evaluation.json
and evaluation/state/evaluation.json.  Nothing else is touched.

What it changes, and only this:
  * github_run / proposed_run_id   47068475839 -> 47238138383 (both state files)
  * audit_status / current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT
  * next_recommendation            prepend this run's paragraph; the whole prior
                                   text is preserved verbatim after "PRESERVED PRIOR TEXT:"
  * fast_mvp_counter_reach_benchmark_47238138383 block (both files)
  * state_update_47238138383 block (root)
  * evidence_refs                  append this run's artifacts (both), and
                                   evidence_refs_n is re-derived from the list

It does NOT change accepted_run_id, direction_version, evidence_tier,
cycle_status, continue_recommended, human_gate_ready, machine_gate_ready,
packet_admitted, the frozen protocol digest, any prior block or any prior
evidence ref.  No key and no ref is removed.

Run: PYTHONPATH=/tmp/lex_accepted/product python evaluation/state_update_47238138383.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

RUN_ID = 47238138383
PREVIOUS_RUN = 47068475839
RESULT_DIR = "results/evaluation/fast_mvp_counter_reach_benchmark"
NEW_REFS = [
    "evaluation/FAST_MVP_COUNTER_REACH_47238138383_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_COUNTER_REACH_47238138383_FREEZE_V1.json",
    "evaluation/fast_mvp_counter_reach_benchmark.py",
    "evaluation/state_update_47238138383.py",
    "tests/evaluation/test_fast_mvp_counter_reach_benchmark.py",
    f"{RESULT_DIR}/{RUN_ID}.json",
    f"{RESULT_DIR}/{RUN_ID}_replication.json",
    f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
    f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
    f"reports/evaluation/FAST_MVP_COUNTER_REACH_BENCHMARK_{RUN_ID}.md",
]

NEXT_PARAGRAPH = (
    f"CYCLE {RUN_ID} (direction v68, evaluation, FAST MVP MODE): freeze-first "
    "counter-authority REACH benchmark on the SAME frozen 4-question x baseline|counter x "
    "fr|de|it = 24 cached OpenCaseLaw population, k=20, offline (network_calls=0). It asks "
    "the next unmeasured FAST-MVP question instead of re-deriving closed work: does the "
    "frozen counter-intent plan ADD frozen known contrary/limiting authority over the plain "
    "natural-language baseline, and does the shipped reranker bury returned known counter "
    "authority on baseline cells? VERDICT COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS "
    "(exit 0): non-vacuous; incremental reach on 3/4 questions (rent-default +2, "
    "corporate-criminal-liability +1 net swap, petty-theft-dismissal +3; business-judgment-rule "
    "0); counter reach never fewer than baseline; shipped-reranker baseline counter-authority "
    "buried = 0 on every baseline cell. 8/9 gates pass; the 9th (C8 duplicate cores) is "
    "REPORTED_ONLY and cannot favour either channel. Replication structurally identical after "
    "timestamp/environment stripping. It CORROBORATES the PENDING 47068475839 attribution: the "
    "counter plan's INPUT top-20 on counter:petty-theft-dismissal:fr contains "
    "ge_gerichte_CAPH_107_2004 (rank 16), so the recorded product counter-cell demotion to rank "
    "22 is local ordering, not an aperture failure. It does NOT re-run the shipped-reranker "
    "bench, does NOT clear the PENDING product counter-cell loss, and does NOT upgrade "
    "40111496300. Claim ceiling: aperture-and-visibility at k=20 on the frozen cache only; no "
    "absolute recall, live, serve, label-soundness, jurist-utility or gate claim. Ordered work "
    "unchanged: item (1) discharged; item (2) still NOT_YET_DISCRIMINATING (frozen family "
    "14/15); item (3) standing falsification KEPT and not re-run; item (4) not re-derived; item "
    "(5) honoured (no frozen bench/D2/bypass re-derivation, no universal-174k benchmark, no live "
    "OpenCaseLaw call). accepted_run_id remains 40258497460; this run is "
    "PENDING_INDEPENDENT_AUDIT, accepted_as_evidence=false; continue_recommended=false; "
    "packet_admitted=false; human_gate_ready=false; machine_gate_ready=false; "
    "owner_decision_required=false. PRESERVED PRIOR TEXT: "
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

    result_path = REPO / f"{RESULT_DIR}/{RUN_ID}.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    repro = json.loads(
        (REPO / f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json").read_text(encoding="utf-8"))
    reused = json.loads(
        (REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json")
        .read_text(encoding="utf-8"))

    per_q = {q["slug"]: q["counts"] for q in result["questions"]}

    block = {
        "schema": "lex-evaluation-fast-mvp-counter-reach-state/1",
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
            "Measure the next unmeasured FAST-MVP question on the SAME frozen 24 cached "
            "cells without re-running the unchanged-head retention bench: does the frozen "
            "counter-intent plan add frozen known counter-authority reach beyond the plain "
            "baseline, and does the shipped reranker bury returned counter authority on "
            "natural-language baseline cells?"),
        "hypothesis": {
            "path": "evaluation/FAST_MVP_COUNTER_REACH_47238138383_HYPOTHESIS_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_COUNTER_REACH_47238138383_HYPOTHESIS_V1.json"),
        },
        "freeze_record": {
            "path": "evaluation/FAST_MVP_COUNTER_REACH_47238138383_FREEZE_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_COUNTER_REACH_47238138383_FREEZE_V1.json"),
            "freeze_commit": "e1051d13",
            "frozen_before_execution": True,
        },
        "instrument": {
            "path": "evaluation/fast_mvp_counter_reach_benchmark.py",
            "sha256": sha256(REPO / "evaluation/fast_mvp_counter_reach_benchmark.py"),
        },
        "prior_results_cited_not_rerun": {
            "shipped_reranker_recall": {
                "path": "results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json",
                "sha256": "cddc78a754e85c5d0594a80972f6b642cfcaafa3369063811f4d2d17b42138d0",
                "verdict": "PRODUCT_FALSIFIED_RECALL_LOSS",
                "note": "NOT re-run: product head unchanged, so a re-run would be zero-delta",
            },
            "loss_attribution_pending_audit": {
                "path": "results/evaluation/fast_mvp_ca_loss_attribution_benchmark/47068475839.json",
                "verdict": "H1_FALSIFIED_LOCAL_ORDERING",
                "note": "PENDING independent audit at this run's commit; cited and corroborated, not re-derived",
            },
        },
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
        "corroboration": {
            "prior_pending_loss": "counter:petty-theft-dismissal:fr / ge_gerichte_CAPH_107_2004",
            "new_observation": (
                "the counter plan's INPUT top-20 on that cell contains CAPH (rank 16); the "
                "recorded product counter-cell rank is 22, so the demotion is local ordering, "
                "not a plan-aperture failure"),
            "does_not_clear_pending_loss": True,
        },
        "reproducibility": {
            "replication": f"{RESULT_DIR}/{RUN_ID}_replication.json",
            "comparison": f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
            "identical_excluding_timing_and_environment": repro[
                "identical_excluding_timing_and_environment"],
        },
        "reused_tests": {
            "record": f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
            "passed": reused["totals"]["passed"],
            "failed": reused["totals"]["failed"],
            "suites": list(reused["files"].keys()),
        },
        "item_2_status": "NOT_YET_DISCRIMINATING",
        "item_2_why": "the frozen 15-member probe family remains 14/15; no synthetic stand-in and no full protocol",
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
            "Core Product: the counter plan is not the bottleneck on these cells - it surfaces "
            "the known counter-authority (CAPH at input rank 16 on counter:petty-theft-dismissal:fr). "
            "The open loss remains the LOCAL score/order in product/query/relevance.py; do not "
            "disable the federal remote-head-recall splice on this evidence. This benchmark does "
            "not measure counter-cell reranking and does not clear the PENDING loss."),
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
        st["fast_mvp_counter_reach_benchmark_47238138383"] = block
        for ref in NEW_REFS:
            if ref not in st.setdefault("evidence_refs", []):
                st["evidence_refs"].append(ref)
        st["evidence_refs_n"] = len(st["evidence_refs"])
        if st is root:
            st["state_update_47238138383"] = state_update

    for st in (root, lane):
        nr = st.get("next_recommendation") or ""
        prefix = f"CYCLE {RUN_ID} "
        if nr.startswith(prefix):
            continue
        st["next_recommendation"] = NEXT_PARAGRAPH + nr

    ROOT_STATE.write_text(json.dumps(root, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    LANE_STATE.write_text(json.dumps(lane, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    print(json.dumps({
        "run_id": RUN_ID,
        "root_evidence_refs": root["evidence_refs_n"],
        "lane_evidence_refs": lane["evidence_refs_n"],
        "accepted_run_id": root["accepted_run_id"],
        "continue_recommended": root["continue_recommended"],
        "github_run": root["github_run"],
        "lane_github_run": lane["github_run"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
