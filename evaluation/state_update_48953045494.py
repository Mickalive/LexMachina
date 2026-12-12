#!/usr/bin/env python3
"""Additive, idempotent state update for run 48953045494.

Contract (same as prior lane state-update scripts):
  * appends this run's refs to BOTH state files, each only if the file exists;
    re-derives evidence_refs_n;
  * adds ``fast_mvp_map_counter_stability_48953045494``,
    ``fast_mvp_map_counter_stability_tests_48953045494`` and
    ``state_update_48953045494`` blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, ref or prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68).

Run: python evaluation/state_update_48953045494.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48953045494
ACCEPTED_RUN_ID = 40258497460

HYP_REL = "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_FREEZE_V1.json"
INSTR_REL = "evaluation/fast_mvp_map_counter_stability.py"
TEST_REL = "tests/evaluation/test_fast_mvp_map_counter_stability.py"
RESULT_REL = "results/evaluation/fast_mvp_map_counter_stability/48953045494.json"

HYP2_REL = "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_V2_HYPOTHESIS_V1.json"
FRZ2_REL = "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_V2_FREEZE_V1.json"
INSTR2_REL = "evaluation/fast_mvp_map_counter_stability_v2.py"
TEST2_REL = "tests/evaluation/test_fast_mvp_map_counter_stability_v2.py"
RESULT2_REL = "results/evaluation/fast_mvp_map_counter_stability/48953045494_v2.json"

CORR_REL = ("evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_"
            "TEST_CORRECTION_V1.json")
REPORT_REL = "reports/evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494.md"
SHIM_REL = ("results/evaluation/orchestration/"
            "48953045494_fast_mvp_map_counter_stability_tests.json")
GATE_REL = "results/evaluation/state_integrity_gate/48953045494.json"

NEW_REFS = [HYP_REL, FRZ_REL, INSTR_REL, TEST_REL, RESULT_REL,
            HYP2_REL, FRZ2_REL, INSTR2_REL, TEST2_REL, RESULT2_REL,
            CORR_REL, REPORT_REL, SHIM_REL, GATE_REL]


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


BLOCK = {
    "schema": "lex-evaluation-fast-mvp-map-counter-stability/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "factory_directive": ("FAST MVP: smallest executable retrieval/counter-authority "
                          "benchmark that can falsify the query-map product; reuse "
                          "existing tests; no 174k rerun"),
    "what": ("read-only benchmark over the 52 shipped v68 content_filter bundles on "
             "the pinned accepted mount: R1 known-counter retention per same-query "
             "reference, S1 cluster-partition reproducibility on identical served "
             "decision sets"),
    "artifacts": {
        "hypothesis_v1": HYP_REL, "freeze_v1": FRZ_REL,
        "instrument_v1": INSTR_REL, "result_v1": RESULT_REL,
        "hypothesis_v2": HYP2_REL, "freeze_v2": FRZ2_REL,
        "instrument_v2": INSTR2_REL, "result_v2": RESULT2_REL,
        "test_correction": CORR_REL, "report": REPORT_REL,
        "test_shim": SHIM_REL,
        "result_v1_sha256": sha256(RESULT_REL),
        "result_v2_sha256": sha256(RESULT2_REL),
    },
    "v1_preserved": {
        "verdict": "NOT_MEASURED_VACUOUS",
        "exit_code": 2,
        "failed_controls": ["C6_non_vacuity_population", "C7_source_validity"],
        "why": ("per-slug reference rule conflated two same-query rent-default "
                "references; frozen retrieval language clause applied as a map gate "
                "and 13/52 bundles carry language='und' rows"),
    },
    "v2_claim_bearing": {
        "verdict": "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT",
        "exit_code": 1,
        "controls_all_hold": True,
        "reproducibility_two_runs_identical": True,
        "retention_R1_holds": True,
        "retention_losses": 0,
        "stability_S1_holds": False,
        "n_eligible_same_decision_set_pairs": 242,
        "n_failing_same_decision_set_pairs": 31,
        "failing_by_slug": {
            "rent-default_fr": {"pairs": 138, "fail": 30, "agreement": 0.868687},
            "business-judgment-rule": {"pairs": 29, "fail": 1, "agreement": 0.781414},
            "corporate-criminal-liability": {"pairs": 36, "fail": 0},
            "petty-theft-dismissal": {"pairs": 36, "fail": 0},
            "rent-default_de_server": {"pairs": 3, "fail": 0},
        },
        "concrete_example": {
            "a": "offline_slice/20261024T185212Z/rent-default.bundle.json",
            "b": "offline_slice/20261025T204600Z/rent-default.bundle.json",
            "same_served_decisions": 100,
            "symmetric_difference": 0,
            "decisions_with_changed_cluster_id": 53,
            "cluster_sizes_a": [4, 7, 35, 14, 12, 10, 7, 11],
            "cluster_sizes_b": [4, 12, 27, 8, 10, 17, 15, 7],
        },
        "descriptive": {
            "D2_server_rent_reference_present": "1/9 (BGE_117_II_415 at rank 27)",
            "D2_offline_rent_reference_present": "7/9 (BGE_117_II_415 at rank 2)",
            "D3_provenance_gap": "0/52 bundles carry a commit id",
            "D4_language_und": "13 bundles / 195 decisions with language='und'",
            "S1b_cross_set_pairs": "88 pairs different decision set; 30 differ",
        },
        "interpretation": (
            "the shipped cluster partition is not a function of the served decision "
            "set; cause (code change vs nondeterminism vs clustering over a different "
            "pre-selection pool) is NOT attributable because provenance has no commit "
            "id and does not record the clustering input"),
        "claim_ceiling": ("read-only offline retention + same-input partition claim; "
                          "no serve verdict, no packet admission, no human gate, no "
                          "jurist utility, no answer correctness, no cause attribution, "
                          "no 174k, no frozen edit"),
    },
    "population": {
        "mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
        "n_bundles": 52,
        "by_slug": {"rent-default": 24,
                    "corporate-criminal-liability": 9,
                    "business-judgment-rule": 10,
                    "petty-theft-dismissal": 9},
    },
    "contract_tests": {
        "runner": "evaluation.no_pytest_runner",
        "pytest_available": False,
        "n_passed": 16, "n_failed": 0, "n_skipped": 0, "n_unsupported": 0,
        "verdict": "SHIM_PASS",
        "test_only_correction": CORR_REL,
    },
    "v68_item2_status_unchanged": (
        "NOT_YET_DISCRIMINATING: server/served post-repair content_filter 3 < 4; "
        "packet-of-record 39319405429 counter-vacuous"),
}

TESTS_BLOCK = {
    "schema": "lex-evaluation-test-shim/1",
    "lane": "evaluation",
    "run_id": RUN,
    "pytest_available": False,
    "artifact": SHIM_REL,
    "totals": {"passed": 16, "failed": 0, "skipped": 0, "unsupported": 0},
    "verdict": "SHIM_PASS",
    "disclosure": ("pytest is absent in this image; counts are an UPPER BOUND and "
                   "unsupported constructs are NOT-RUN, never passed"),
}

NEXT_RECOMMENDATION = (
    "FAST-MVP evaluation cycle 48953045494 built and executed a new read-only "
    "counter-authority + map-stability benchmark on the 52 shipped v68 "
    "content_filter bundles at accepted mount head fe3e1030. V2 verdict "
    "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT (exit 1): R1 retention "
    "HOLDS (0 known-counter losses; every bundle retains the same-query accepted "
    "40247189361 reference presence); S1 is FALSIFIED (31/242 same-decision-set "
    "pairs have a different cluster partition; all failures concentrate in the "
    "2026-10-25T20:46-20:50 batch; concrete pair 20261024T185212 vs 20261025T204600 "
    "serves the identical 100 decisions yet 53 get a different cluster_id; cluster "
    "sizes [4,7,35,14,12,10,7,11] vs [4,12,27,8,10,17,15,7]). The cause is NOT "
    "attributable: 0/52 bundles carry a commit id and provenance does not record the "
    "clustering input set (pre-selection pool differs 165 vs 160), so code change, "
    "nondeterminism and pre-selection-pool dependence cannot be separated. V1 was "
    "preserved as NOT_MEASURED_VACUOUS (per-slug reference rule conflated two "
    "same-query rent-default references; frozen language clause over-applied as a "
    "map gate with 13/52 'und'-language bundles). Descriptive: server DE rent map "
    "surfaces 1/9 frozen counter authorities vs 7/9 offline FR; 13 bundles/195 "
    "decisions carry language='und'. Controls all hold; two in-process runs "
    "identical; 16/16 contract tests via the no-pytest shim (two test-only assertion "
    "bugs corrected, instrument/metric unchanged). RECOMMENDATION PIVOT_WITHIN_MISSION: "
    "Product must record commit_id + the clustering input set / n_first_map + any "
    "seed in bundle provenance and make the partition deterministic for a fixed "
    "served set; Evaluation re-runs S1 on the provenance-carrying regeneration. "
    "Until then a same-question evaluation re-run is zero-delta; "
    "continue_recommended=false. v68 item (2) remains NOT_YET_DISCRIMINATING "
    "(server/served 3<4; packet 39319405429 vacuous). accepted_run_id remains "
    "40258497460; this run is PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
    "no serve verdict, no packet admission, no human gate, no 174k, no network calls, "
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

    if not (REPO / RESULT2_REL).is_file():
        raise SystemExit(f"refusing: v2 benchmark artifact missing for {path}")

    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    if "fast_mvp_map_counter_stability_48953045494" not in state:
        state["fast_mvp_map_counter_stability_48953045494"] = BLOCK
        blocks_added.append("fast_mvp_map_counter_stability_48953045494")
    if "fast_mvp_map_counter_stability_tests_48953045494" not in state:
        state["fast_mvp_map_counter_stability_tests_48953045494"] = TESTS_BLOCK
        blocks_added.append("fast_mvp_map_counter_stability_tests_48953045494")
    if "state_update_48953045494" not in state:
        state["state_update_48953045494"] = {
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
                "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT (R1 holds; "
                "31/242 same-set pairs differ). PIVOT: Product to record commit + "
                "clustering input/seed and make the partition deterministic; "
                "Evaluation re-runs S1 after regeneration."),
        }
        blocks_added.append("state_update_48953045494")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48953045494"] = archived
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
