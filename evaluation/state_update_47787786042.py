#!/usr/bin/env python3
"""Additive state update for run 47787786042 (FAST-MVP label-free signal).

Guarantees (same contract as the prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file
    exists on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `fast_mvp_label_free_signal_benchmark_47787786042`,
    `reused_tests_multiling_prov_47787786042` and `state_update_47787786042`
    to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_47787786042.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 47787786042

NEW_REFS = [
    "evaluation/fast_mvp_label_free_signal_benchmark.py",
    "evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_FREEZE_V1.json",
    "tests/evaluation/test_fast_mvp_label_free_signal_benchmark.py",
    "results/evaluation/fast_mvp_label_free_signal_benchmark/47787786042.json",
    "results/evaluation/fast_mvp_label_free_signal_benchmark/"
    "47787786042_replication.json",
    "results/evaluation/fast_mvp_label_free_signal_benchmark/"
    "47787786042_REPRODUCIBILITY.json",
    "evaluation/run_reused_multiling_prov_tests_47787786042.py",
    "results/evaluation/orchestration/"
    "47787786042_reused_tests_multiling_prov.json",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "47787786042_local_reexec.json",
    "evaluation/state_update_47787786042.py",
    "reports/evaluation/FAST_MVP_LABEL_FREE_SIGNAL_BENCHMARK_47787786042.md",
    "results/evaluation/state_integrity_gate/47787786042.json",
    "results/evaluation/orchestration/47787786042_nested_evidence_refs.json",
]

BENCH_BLOCK = {
    "schema": "lex-evaluation-fast-mvp-label-free-signal-benchmark-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "verdict": "LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET",
    "exit_code": 1,
    "failed_controls": [],
    "controls_passed": 12,
    "controls_total": 13,
    "controls_nonblocking_reported_only": ["C8_duplicates_reported_only"],
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "7d92530c1495822c3c7adc068409ac8f3f619480",
    "product_mount_head_note": (
        "same accepted head as the committed 47728627507 RRF cycle; control "
        "C11 reproduces its B/C reach unions"),
    "frozen_spec_sha256": (
        "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"),
    "frozen_hypothesis_sha256": (
        "439be9836e69fea1f5489db2ed0150058d2e84efe424bab4887da84f485ba5cb"),
    "freeze_record_sha256": (
        "daef91957c9e28e2e80eced875307d8d9acd11a07c359394ff49a36614d2dccd"),
    "instrument_sha256": (
        "c0ce3659fb4f2b1c46aeaa4e32bfc90db707d89be28c503ac038e02872b59ede"),
    "result_sha256": (
        "0f237af122979f76b35878d2fe5e268fe21199965f59272a81a9df5ef6f64f6e"),
    "replication_sha256": (
        "8957af9292dbd8561a88a2fd400712ffe17f27e3551ce54a7bbffcd76234cc68"),
    "reproducibility_sha256": (
        "a3fad812ecce4dbe68525f8b0e24c164e6e043cc39c965178dfe55fb52e64a4f"),
    "frozen_arms": [
        "AGREE_ALT", "FLOOR_B12_C8", "FLOOR_B8_C12", "FLOOR_B10_C10",
        "AGREE_FLOOR_B10_C10"],
    "winning_arms": [],
    "family_success": False,
    "per_arm_at_k20": {
        "AGREE_ALT": "success=false; recovers+covers corporate and business; "
                     "rent-default misses C-only zh_mietgericht_MB170006-L; "
                     "petty-theft-dismissal misses B-only "
                     "ar_gerichte_KG_ARGVP_2005_3462",
        "FLOOR_B12_C8": "success=false; starves multi-channel ids (146_IV_68, "
                        "ZZ.1990.7, HG120149, 4A_603_2014)",
        "FLOOR_B8_C12": "success=false; same multi-channel starvation plus ar",
        "FLOOR_B10_C10": "success=false; starves 146_IV_68/STBER and ZZ.1990.7",
        "AGREE_FLOOR_B10_C10": "success=false; recovers business+petty, misses "
                               "C-only BKBES.2026.74 (corporate) and "
                               "zh_mietgericht_MB170006-L (rent-default)",
    },
    "reported_only_budget_sensitivity": {
        "arm": "AGREE_ALT",
        "k20_success": False,
        "k30_success": True,
        "k40_success": True,
        "note": "REPORTED ONLY; the headline verdict is fixed at k=20. The "
                "frozen union of required ids fits at k=30, so the k=20 loss is "
                "a list-budget boundary, not a missing signal.",
    },
    "label_free_purity": "every protection rule takes only the two reranked id "
                         "orders and an integer budget (control C13 + unit test)",
    "claim_ceiling": (
        "offline proxy on 4 frozen questions / 24 cached cells at k=20; not the "
        "live union, the live composition, absolute recall, answer/label "
        "soundness, jurist utility or serving readiness; budget sensitivity is "
        "reported only; no frozen edit; network_calls=0"),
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
    "instrument": "evaluation/run_reused_multiling_prov_tests_47787786042.py",
    "artifact": ("results/evaluation/orchestration/"
                 "47787786042_reused_tests_multiling_prov.json"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five already-committed multilingual/provenance suites "
             "PLUS the seven FAST-MVP contract suites (incl. the new "
             "label-free-signal suite) executed unchanged; replaces nothing"),
    "totals": {"executed": 147, "passed": 146, "failed": 1, "skipped": 0},
    "multilingual_provenance_totals": {"executed": 72, "passed": 71,
                                       "failed": 1, "skipped": 0},
    "fast_mvp_contract_totals": {"executed": 75, "passed": 75,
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
                              "crosscheck/47787786042_local_reexec.json"),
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
    "Cycle 47787786042 measured the open label-free-signal question left by "
    "47728627507 on the SAME frozen 4-question x baseline|counter x fr|de|it = "
    "24 cached population at k=20, and returned "
    "LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET: NO pre-registered label-free "
    "rank-only protection signal (AGREE_ALT, FLOOR_B12_C8, FLOOR_B8_C12, "
    "FLOOR_B10_C10, AGREE_FLOOR_B10_C10) recovers every frozen counter "
    "authority C reached while preserving every frozen counter and relevant "
    "authority B reached on all four questions. The parameter-free AGREE_ALT "
    "signal is two single-channel German ids short on two different questions: "
    "it misses C-only zh_mietgericht_MB170006-L on rent-default and B-only "
    "ar_gerichte_KG_ARGVP_2005_3462 on petty-theft-dismissal, while recovering "
    "and covering corporate-criminal-liability and business-judgment-rule. A "
    "fixed single-channel quota is worse because it displaces multi-channel ids "
    "that carry most of the reach. REPORTED-ONLY and never the headline: the "
    "SAME parameter-free AGREE_ALT signal succeeds on all four questions at "
    "k=30 and k=40, so the k=20 loss is a LIST-BUDGET boundary, not a missing "
    "importance signal. The composition family is measured to its boundary; the "
    "next move is a Product decision - widen the served list/evidence budget to "
    "approximately 30 (already measured to succeed on this frozen population) "
    "or keep k=20 and accept one lost single-channel authority per impacted "
    "query - and a further same-cache RRF/splice cycle at k=20 would be zero "
    "delta. This run is PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
    "accepted_run_id remains 40258497460. No universal-174k benchmark, no "
    "network calls, no frozen edit. Claim ceiling: offline proxy only; not live "
    "product behaviour, absolute recall, label soundness, jurist utility or "
    "serving readiness."
)


def update(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    keys_before = len(state)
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

    if not (REPO / f"results/evaluation/fast_mvp_label_free_signal_benchmark/"
                   f"{RUN}.json").is_file():
        raise SystemExit(f"refusing: benchmark artifact missing for {path}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "fast_mvp_label_free_signal_benchmark_47787786042" not in state:
        state["fast_mvp_label_free_signal_benchmark_47787786042"] = BENCH_BLOCK
        blocks_added.append("fast_mvp_label_free_signal_benchmark_47787786042")
    if "reused_tests_multiling_prov_47787786042" not in state:
        state["reused_tests_multiling_prov_47787786042"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_47787786042")
    if "state_update_47787786042" not in state:
        state["state_update_47787786042"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "direction_version": 68,
            "refs_added": [r for r in NEW_REFS if r in refs],
            "accepted_run_id_unchanged": 40258497460,
            "evidence_refs_n": len(refs),
            "prior_next_recommendation_archived": True,
            "no_prior_key_removed": True,
        }
        blocks_added.append("state_update_47787786042")

    # Archive then replace the prior recommendation; advance cycle metadata.
    archive_key = "prior_next_recommendation_before_47787786042"
    if archive_key not in state:
        state[archive_key] = state.get("next_recommendation")
    state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["direction_version"] = 68

    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return {"file": str(path.relative_to(REPO)), "keys_before": keys_before,
            "keys_after": len(state), "refs_added": added,
            "refs_deferred_missing_file": deferred,
            "blocks_added": blocks_added, "evidence_refs_n": len(refs),
            "no_key_removed": len(state) >= keys_before}


def main() -> int:
    out = [update(ROOT_STATE), update(LANE_STATE)]
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
