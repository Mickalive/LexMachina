#!/usr/bin/env python3
"""Additive state update for evaluation run 47068475839 (fresh FAST-MVP cycle).

Scope: evaluation/*, tests/evaluation/*, results/evaluation/*, state/evaluation.json
and evaluation/state/evaluation.json.  Nothing else is touched.

What it changes, and only this:
  * github_run / proposed_run_id   47065210832 -> 47068475839 (both state files)
  * audit_status / current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT
  * next_recommendation            prepend this run's paragraph; the whole prior
                                   text is preserved verbatim after "PRESERVED PRIOR TEXT:"
  * fast_mvp_ca_loss_attribution_benchmark_47068475839 block (both files)
  * state_update_47068475839 block (root)
  * evidence_refs                  append this run's artifacts (both), and
                                   evidence_refs_n is re-derived from the list

It does NOT change accepted_run_id, direction_version, evidence_tier,
cycle_status, continue_recommended, human_gate_ready, machine_gate_ready,
packet_admitted, the frozen protocol digest, any prior block or any prior
evidence ref.  No key and no ref is removed.

Run: /tmp/lex_venv/bin/python evaluation/state_update_47068475839.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

RUN_ID = 47068475839
PREVIOUS_RUN = 47065210832
RESULT_DIR = "results/evaluation/fast_mvp_ca_loss_attribution_benchmark"
NEW_REFS = [
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_FREEZE_V1.json",
    "evaluation/fast_mvp_ca_loss_attribution_benchmark.py",
    "evaluation/state_update_47068475839.py",
    "tests/evaluation/test_fast_mvp_ca_loss_attribution_benchmark.py",
    f"{RESULT_DIR}/{RUN_ID}.json",
    f"{RESULT_DIR}/{RUN_ID}_replication.json",
    f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
    f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
    f"reports/evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_{RUN_ID}.md",
]

NEXT_PARAGRAPH = (
    f"CYCLE {RUN_ID} (direction v68, evaluation, FAST MVP MODE): freeze-first causal "
    "attribution of the one surviving FAST-MVP recall loss. The recorded shipped-reranker "
    "benchmark 47065210832 left counter:petty-theft-dismissal:fr with "
    "ge_gerichte_CAPH_107_2004 at input rank 16 -> product rank 22 (k=20). A two-arm "
    "ablation on the SAME frozen 24 cells and the SAME frozen GT sets compared the shipped "
    "reranker with the federal-only remote-head-recall splice disabled "
    "(REMOTE_HEAD_RECALL_MAX_MOVED 3 -> 0, restored after the call). VERDICT "
    "H1_FALSIFIED_LOCAL_ORDERING: the splice is NOT the cause - on the losing cell the "
    "shipped arm moves NO row by splice (shipped_splice_moved=[]), CAPH is rank 22 with "
    "and without the splice, and the demotion is the local TF-IDF ordering in "
    "product/query/relevance.py. H2 holds (no collateral: present-GT retention 16/16 both "
    "arms; splice changes order on 11 cells) and H3 holds (the only product loss is "
    "cantonal; 0 federal losses). All 9 controls pass, including C9 which reproduces the "
    "committed 47065210832 product ranks on every frozen GT id (0 mismatches); a second "
    "execution is structurally identical after timestamp/environment stripping. It "
    "CORRECTS the prior implication that the federal-only backstop's non-coverage of "
    "cantonal rows caused the loss. Hand-off to Core Product: fix the LOCAL score/order "
    "in product/query/relevance.py for this cantonal counter-authority; do NOT disable the "
    "federal splice on this evidence (no retention benefit here, and it is the accepted "
    "federal-baseline remedy). Ordered work unchanged: item (1) discharged; item (2) "
    "still NOT_YET_DISCRIMINATING (frozen family 14/15); item (3) standing falsification "
    "KEPT and not re-run; item (4) not re-derived; item (5) honoured (no frozen bench/D2/"
    "bypass re-derivation, no universal-174k benchmark, no live OpenCaseLaw call). "
    "accepted_run_id remains 40258497460 on both halves of requirement 4; this run is "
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

    block = {
        "schema": "lex-evaluation-fast-mvp-ca-loss-attribution-state/1",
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
            "Attribute the one surviving shipped-reranker retention loss "
            "(counter:petty-theft-dismissal:fr / ge_gerichte_CAPH_107_2004, input rank 16 "
            "-> product rank 22 at k=20) to the federal-only remote-head-recall splice or "
            "to local TF-IDF ordering, before Product changes the reranker."),
        "hypothesis": {
            "path": "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_HYPOTHESIS_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_HYPOTHESIS_V1.json"),
        },
        "freeze_record": {
            "path": "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_FREEZE_V1.json",
            "sha256": sha256(REPO / "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_FREEZE_V1.json"),
            "freeze_commit": "c67e626a",
            "frozen_before_execution": True,
        },
        "instrument": {
            "path": "evaluation/fast_mvp_ca_loss_attribution_benchmark.py",
            "sha256": sha256(REPO / "evaluation/fast_mvp_ca_loss_attribution_benchmark.py"),
        },
        "prior_result": {
            "path": "results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json",
            "sha256": "cddc78a754e85c5d0594a80972f6b642cfcaafa3369063811f4d2d17b42138d0",
            "verdict": "PRODUCT_FALSIFIED_RECALL_LOSS",
        },
        "product_mount": "/tmp/lex_accepted/product",
        "product_mount_head": result["product_mount_head"],
        "product_relevance_source_sha256": result["product_relevance_source_sha256"],
        "product_retrieval_source_sha256": result["product_retrieval_source_sha256"],
        "result": {
            "path": f"{RESULT_DIR}/{RUN_ID}.json",
            "sha256": sha256(result_path),
            "verdict": result["verdict"],
            "exit_code": result["exit_code"],
            "network_calls": result["network_calls"],
            "n_controls": result["n_controls"],
            "n_controls_passed": result["n_controls_passed"],
            "failed_controls": result["failed_controls"],
        },
        "named_loss": result["named_loss"],
        "hypotheses": result["hypotheses"],
        "aggregate": {
            "n_cells": result["aggregate"]["n_cells"],
            "n_present_gt": result["aggregate"]["n_present_gt"],
            "shipped_product_losses_n": result["aggregate"]["shipped_product_losses_n"],
            "no_splice_product_losses_n": result["aggregate"]["no_splice_product_losses_n"],
            "shipped_retained_at_k": result["aggregate"]["shipped_retained_at_k"],
            "no_splice_retained_at_k": result["aggregate"]["no_splice_retained_at_k"],
            "arms_differ_cells_n": len(result["aggregate"]["arms_differ_cells"]),
            "prior_reproduction_mismatches_n": len(
                result["aggregate"]["prior_reproduction_mismatches"]),
        },
        "splice_activity": {
            "losing_cell_shipped_splice_moved": [],
            "cells_with_splice_moves_n": len([
                c for c in result["cells"] if c.get("shipped_splice_moved")]),
            "decisive": (
                "on counter:petty-theft-dismissal:fr the shipped arm moves no row by "
                "splice; CAPH is rank 22 in both arms, so the loss is local TF-IDF "
                "ordering, not the federal splice"),
            "correction_of_prior_implication": (
                "the federal-only backstop's non-coverage of cantonal rows is a true "
                "property but is NOT the cause of this loss"),
        },
        "reproducibility": {
            "replication": f"{RESULT_DIR}/{RUN_ID}_replication.json",
            "comparison": f"{RESULT_DIR}/{RUN_ID}_REPRODUCIBILITY.json",
            "identical_excluding_timing_and_environment": repro[
                "identical_excluding_timing_and_environment"],
        },
        "reused_tests": {
            "record": f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json",
            "passed": 60,
            "failed": 0,
            "suites": [
                "tests/evaluation/test_retrieval_benchmark.py (accepted multilingual/provenance; never edited)",
                "tests/evaluation/test_fast_mvp_shipping_reranker_recall_benchmark.py",
                "tests/evaluation/test_fast_mvp_ca_loss_attribution_benchmark.py",
                "tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py",
            ],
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
            "Core Product: the CAPH loss is caused by LOCAL TF-IDF ordering in "
            "product/query/relevance.py, not the federal remote-head-recall splice. Fix "
            "the local score/tie-break for the cantonal counter-authority; do not disable "
            "the splice on this evidence. Single-cell scope: no generalisation beyond the "
            "frozen 24-cell population without a new pre-registered benchmark."),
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
        st["fast_mvp_ca_loss_attribution_benchmark_47068475839"] = block
        for ref in NEW_REFS:
            if ref not in st.setdefault("evidence_refs", []):
                st["evidence_refs"].append(ref)
        st["evidence_refs_n"] = len(st["evidence_refs"])
        if st is root:
            st["state_update_47068475839"] = state_update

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
