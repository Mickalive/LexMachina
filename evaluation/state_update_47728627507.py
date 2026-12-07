#!/usr/bin/env python3
"""Additive state update for run 47728627507 (FAST-MVP rank-fusion / RRF).

Guarantees (same contract as the prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file
    exists on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `fast_mvp_rank_fusion_benchmark_47728627507`,
    `reused_tests_multiling_prov_47728627507` and `state_update_47728627507`
    to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_47728627507.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 47728627507

NEW_REFS = [
    "evaluation/fast_mvp_rank_fusion_benchmark.py",
    "evaluation/FAST_MVP_RANK_FUSION_47728627507_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_RANK_FUSION_47728627507_FREEZE_V1.json",
    "tests/evaluation/test_fast_mvp_rank_fusion_benchmark.py",
    "results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507.json",
    "results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507_replication.json",
    "results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507_REPRODUCIBILITY.json",
    "evaluation/run_reused_multiling_prov_tests_47728627507.py",
    "results/evaluation/orchestration/47728627507_reused_tests_multiling_prov.json",
    "results/evaluation/disclosure_provenance_crosscheck/47728627507_local_reexec.json",
    "evaluation/state_update_47728627507.py",
    "reports/evaluation/FAST_MVP_RANK_FUSION_BENCHMARK_47728627507.md",
    "results/evaluation/state_integrity_gate/47728627507.json",
    "results/evaluation/state_integrity_gate/47728627507_post_addendum.json",
]

BENCH_BLOCK = {
    "schema": "lex-evaluation-fast-mvp-rank-fusion-benchmark-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "verdict": "RRF_INSUFFICIENT_AT_BUDGET",
    "exit_code": 1,
    "failed_controls": [],
    "controls_passed": 11,
    "controls_total": 12,
    "controls_nonblocking_reported_only": ["C8_duplicates_reported_only"],
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "7d92530c1495822c3c7adc068409ac8f3f619480",
    "product_mount_head_note": (
        "newer than the 7be4480e head of the prior FAST-MVP cycles; control "
        "C11 confirms the B/C/M reach unions are unchanged on the new head"),
    "frozen_spec_sha256": ("187b0e54b03b326c62d45d8ba48fc78dc8850108"
                           "6761cd91a84c304a7478ba72"),
    "frozen_hypothesis_sha256": ("663760a6fd8060fafb627fe91f3e85995972e885"
                                 "30792f0f46e6d069e9e0e08c"),
    "instrument_sha256": ("97a130061c689e3b0d457a41515933210108c6b639b6bdb2"
                          "74a7882ff2a10e04"),
    "result_sha256": ("24cf250e732e1315b6282ccb15a6c4d3f226950579bb6542a37"
                      "68329bce2aad9"),
    "replication_sha256": ("7b4202f49046d8ac7dff21a639235ff298fb64baea98a3b"
                           "820f7bc6fc8473935"),
    "primary": {"k": 20, "rrf_k": 60, "recover": False, "noharm": False,
                "success": False},
    "per_question_failure_modes": {
        "corporate-criminal-liability": "success",
        "rent-default": "recover fails: C-only zh_mietgericht_MB170006-L",
        "business-judgment-rule": "noharm_relevant fails: bger_4A_219_2015",
        "petty-theft-dismissal": "noharm_counter fails: ar_gerichte_KG_ARGVP_2005_3462",
    },
    "reported_only_diagnostics": {
        "rrf_k_sensitivity": "rrf_k in {0,10,60} all fail; not a tuning artifact",
        "oracle_reach_protected_splice_q15": (
            "upper bound: succeeds on all 4 questions, no missing ids"),
        "overlap_label_free_splice_q15": (
            "recovers all counter and relevant ids but drops "
            "ar_gerichte_KG_ARGVP_2005_3462 (cross-language counter)"),
        "exact_id_divergence": (
            "bstger_BG.2016.5 exact_only on corporate/de for B/C/M; identical "
            "across arms, reported-only"),
    },
    "claim_ceiling": (
        "offline proxy on 4 frozen questions / 24 cached cells at k=20; not "
        "the live union, live RRF, absolute recall, answer/label soundness, "
        "jurist utility or serving readiness; no frozen edit; network_calls=0"),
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
    "instrument": "evaluation/run_reused_multiling_prov_tests_47728627507.py",
    "artifact": ("results/evaluation/orchestration/"
                 "47728627507_reused_tests_multiling_prov.json"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five already-committed multilingual/provenance suites "
             "PLUS the six FAST-MVP contract suites (incl. the new rank-fusion "
             "suite) executed unchanged; replaces nothing"),
    "totals": {"executed": 135, "passed": 134, "failed": 1, "skipped": 0},
    "multilingual_provenance_totals": {"executed": 72, "passed": 71,
                                       "failed": 1, "skipped": 0},
    "fast_mvp_contract_totals": {"executed": 63, "passed": 63,
                                 "failed": 0, "skipped": 0},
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
        "re_homed_artifact": ("results/evaluation/disclosure_provenance_"
                              "crosscheck/47728627507_local_reexec.json"),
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
    "Cycle 47728627507 measured rank fusion (RRF) and returned "
    "RRF_INSUFFICIENT_AT_BUDGET: label-free RRF of the two reranked channel "
    "heads fails three different ways on three questions (rent-default fails to "
    "lift C-only zh_mietgericht_MB170006-L; business-judgment-rule drops B "
    "relevant bger_4A_219_2015; petty-theft-dismissal drops cross-language B "
    "counter ar_gerichte_KG_ARGVP_2005_3462), insensitive to rrf_k in "
    "{0,10,60}. The RRF composition family is now measured to its boundary and "
    "a further same-family re-run (different rrf_k, minor splice variant) would "
    "not be discriminating. REPORTED-ONLY diagnostics bound the remaining "
    "question: an oracle reach-protected splice at q=15/20 succeeds on all four "
    "questions (headroom exists at k=20), while a label-free overlap-protection "
    "splice at q=15/20 still drops the cross-language ar id. So the open "
    "question is a PRODUCT/HYPOTHESIS choice: does the product need a label-free "
    "importance signal that protects single-channel cross-language baseline ids "
    "before multi-channel fusion is worth funding? A next evaluation cycle is "
    "justified ONLY if it pre-registers a genuinely new label-free signal "
    "(e.g. a per-channel rank-margin or cross-lingual agreement score) as a "
    "frozen hypothesis on this same cache; it must not re-tune RRF and must not "
    "claim the oracle splice as a product. Until such a hypothesis is pre-"
    "registered, the accepted composition (accepted_run_id 40258497460) stands; "
    "this run (47728627507) is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false. No universal-174k benchmark, no network calls, "
    "no frozen edit."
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

    if not (REPO / f"results/evaluation/fast_mvp_rank_fusion_benchmark/"
                   f"{RUN}.json").is_file():
        raise SystemExit(f"refusing: benchmark artifact missing for {path}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "fast_mvp_rank_fusion_benchmark_47728627507" not in state:
        state["fast_mvp_rank_fusion_benchmark_47728627507"] = BENCH_BLOCK
        blocks_added.append("fast_mvp_rank_fusion_benchmark_47728627507")
    if "reused_tests_multiling_prov_47728627507" not in state:
        state["reused_tests_multiling_prov_47728627507"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_47728627507")
    if "state_update_47728627507" not in state:
        state["state_update_47728627507"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "direction_version": 68,
            "refs_added": list(NEW_REFS),
            "accepted_run_id_unchanged": 40258497460,
            "evidence_refs_n": len(refs),
            "prior_next_recommendation_archived": True,
            "no_prior_key_removed": True,
        }
        blocks_added.append("state_update_47728627507")

    # Archive then replace the prior recommendation; advance cycle metadata.
    state.setdefault("prior_next_recommendation_before_47728627507",
                     state.get("next_recommendation"))
    state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN

    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"file": str(path.relative_to(REPO)), "refs_added": added,
            "refs_deferred_missing_file": deferred,
            "blocks_added": blocks_added, "evidence_refs_n": len(refs)}


def main() -> int:
    out = [update(ROOT_STATE), update(LANE_STATE)]
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
