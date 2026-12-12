#!/usr/bin/env python3
"""Additive state update for run 48938731826 (v68 cross-lingual counter branch).

Same contract as the prior state-update scripts:
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `crosslingual_counter_branch_48938731826`,
    `reused_tests_multiling_prov_48938731826` and `state_update_48938731826`
    blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.

Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48938731826.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48938731826
ACCEPTED_RUN_ID = 40258497460


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = ("evaluation/CROSSLINGUAL_COUNTER_BRANCH_48938731826_"
           "HYPOTHESIS_V1.json")
FRZ_REL = "evaluation/CROSSLINGUAL_COUNTER_BRANCH_48938731826_FREEZE_V1.json"
INSTR_REL = "evaluation/crosslingual_counter_branch_benchmark.py"
TEST_REL = "tests/evaluation/test_crosslingual_counter_branch_benchmark.py"
RESULT_REL = ("results/evaluation/crosslingual_counter_branch_benchmark/"
              "48938731826.json")
REPORT_REL = ("reports/evaluation/"
              "CROSSLINGUAL_COUNTER_BRANCH_48938731826.md")
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48938731826.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48938731826_reused_tests_multiling_prov.json")
ML_SHIM_REL = ("results/evaluation/orchestration/"
               "48938731826_multiling_prov_pytest_shim.json")
FM_SHIM_REL = ("results/evaluation/orchestration/"
               "48938731826_fast_mvp_pytest_shim.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48938731826_local_reexec.json")
STATE_UPDATE_REL = "evaluation/state_update_48938731826.py"
GATE_REL = "results/evaluation/state_integrity_gate/48938731826.json"

NEW_REFS = [HYP_REL, FRZ_REL, INSTR_REL, TEST_REL, RESULT_REL, REPORT_REL,
            REUSE_RUNNER_REL, REUSE_REL, ML_SHIM_REL, FM_SHIM_REL, REEXEC_REL,
            STATE_UPDATE_REL, GATE_REL]

RESULT_VERDICT = "CROSSLINGUAL_COUNTER_BRANCH_PRESENT"
SLUG_LEDGER = {
    "rent-default": {
        "n_known": 9, "n_union_hits": 2, "n_record_language_hits": 1,
        "crosslingual_only_ids": ["zh_mietgericht_MB170006-L"],
        "cross_lingual_matches": ["bge_BGE_117_II_415"],
    },
    "corporate-criminal-liability": {
        "n_known": 6, "n_union_hits": 3, "n_record_language_hits": 0,
        "crosslingual_only_ids": ["bge_BGE_146_IV_68",
                                  "so_gerichte_BKBES.2026.74",
                                  "so_gerichte_STBER.2011.32"],
        "cross_lingual_matches": [],
    },
    "business-judgment-rule": {
        "n_known": 4, "n_union_hits": 1, "n_record_language_hits": 0,
        "crosslingual_only_ids": ["zh_handelsgericht_HG120149"],
        "cross_lingual_matches": [],
    },
    "petty-theft-dismissal": {
        "n_known": 9, "n_union_hits": 6, "n_record_language_hits": 3,
        "crosslingual_only_ids": ["bge_BGE_121_III_467", "bge_BGE_138_I_113",
                                  "so_gerichte_ZZ.1990.7"],
        "cross_lingual_matches": ["bge_BGE_121_III_467",
                                  "bge_BGE_130_III_28"],
    },
}

MAIN_BLOCK = {
    "schema": "lex-evaluation-crosslingual-counter-branch-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
    "product_accepted_cycle": "CYCLE_40284658455",
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "The FAST-MVP cross-lingual counter-branch benchmark on the frozen "
        "24-cell multilingual OpenCaseLaw retrieval cache (4 questions x "
        "{baseline,counter} x {fr,de,it}; 28 frozen known-counter ids). It asks "
        "whether the counter-intent pass issued in a question's own record "
        "language reaches every known contrary/limiting authority that the "
        "FR/DE/IT counter union reaches. It reuses the accepted retrieval-gate "
        "matcher, the fast-MVP replay helper and the post-repair/packet helpers "
        "by hash; it does NOT re-run the 51-bundle content bench, the D2 "
        "profile, the bypass diagnosis, d2_path_scope_probe, the standing "
        "falsification or any universal-174k benchmark, and makes no live "
        "network call."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "freeze_first_ordering": {
        "freeze_and_instrument_commit": "9d5893ffc",
        "claim_bearing_result_commit_comes_later": True,
        "pre_freeze_reconnaissance_disclosed": True,
        "tier": ("REPRODUCED_after_disclosed_reconnaissance_not_blind_"
                 "preregistration"),
        "why": ("A read-only scratch pass over the same frozen cache bytes was "
                "disclosed verbatim in the hypothesis before the claim-bearing "
                "execution; it was used only to confirm non-vacuity and choose "
                "the strict-set-difference rule."),
    },
    "verdict": RESULT_VERDICT,
    "exit_code": 1,
    "decision_rule": (
        "CROSSLINGUAL_COUNTER_BRANCH_PRESENT iff at least one question has "
        "union_reach strictly greater than record_language_reach on frozen ids"),
    "population": {
        "source": "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
        "source_sha256": ("187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a"
                          "84c304a7478ba72"),
        "cache_manifest_sha256": (
            "e494c82fd4a60dc40b34394faf02fb2aa2f0d04245dcc16e6945ef744ca5a85a"),
        "cache_n_files": 24,
        "counter_cells_measured": 12,
        "known_counter_ids_total": 28,
        "languages": ["fr", "de", "it"],
    },
    "per_question": SLUG_LEDGER,
    "totals": {
        "n_questions": 4,
        "n_questions_with_branch": 4,
        "n_known": 28,
        "n_union_hits": 12,
        "n_record_language_hits": 4,
        "n_crosslingual_only": 8,
        "n_cross_lingual_matches": 3,
    },
    "headline": (
        "All four frozen questions have a cross-lingual counter branch: the "
        "record-language (FR) counter pass reaches only 4 of the 12 known "
        "counter ids the FR/DE/IT union reaches, so 8 known counter authorities "
        "require a non-record-language pass. The widest gap is "
        "corporate-criminal-liability, where the FR pass reaches 0 of 3."),
    "precondition_gate_v68_item2": {
        "P1_rejection_incumbent_leg_landed": True,
        "P2_full_flagship_family_regenerated": False,
        "P3_packet_of_record_non_vacuous": False,
        "status": "NOT_YET_DISCRIMINATING",
        "post_repair_roles": {
            "offline/business-judgment-rule": 10,
            "offline/corporate-criminal-liability": 9,
            "offline/petty-theft-dismissal": 9,
            "offline/rent-default": 21,
            "server/served": 3,
        },
        "frozen_roles": {"offline/rent-default": 11, "server/served": 4},
        "deficit_roles": {"server/served": 1},
        "packet": {
            "id": "39319405429", "n_bundles": 3,
            "n_scored_counter_candidates_total": 0,
            "n_counter_evidence_verified_scored_total": 0,
            "verdict": "VACUOUS_NO_COUNTER_CANDIDATES",
        },
        "why": ("The ordered item-(2) re-measure still requires Product to "
                "regenerate the full flagship family (server/served 3 < 4) and "
                "a non-vacuous packet-of-record (0 counter candidates). No "
                "synthetic stand-in; standing falsification not re-run."),
    },
    "controls": {
        "C1_frozen_pins_match": True,
        "C2_non_vacuity": True,
        "C3_branch_set_algebra_and_planted_controls": True,
        "C4_decision_language_labels_valid": True,
        "C5_offline_cache_only": True,
        "C6_no_174k_benchmark": True,
        "pins_before_and_after_match": True,
        "deterministic_repeat_identical": True,
        "all_hold": True,
    },
    "claim_ceiling": (
        "A relative, non-calibrated retrieval-layer measurement on the frozen "
        "24-cell multilingual cache: whether a record-language counter pass "
        "reaches a strict subset of the known counter authorities reached by "
        "the FR/DE/IT union, and which ids need a non-record-language pass. It "
        "is NOT a measurement of Product's shipped counter channel/emission "
        "stage, not absolute retrieval quality, not a frozen-bar pass, not "
        "label soundness, not serving readiness, and not jurist or map utility."),
    "frozen_inputs_REPORTED_ONLY": {
        "evaluation/frozen_bars/RULES_LABEL.json": (
            "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"),
        "evaluation/retrieval_gate/gates.py": (
            "f9bbbc7d61c927e9b687cfbcf140371d08fa6069509b0a1b6466d514ea37a6d9"),
        "evaluation/retrieval_gate/frozen.py": (
            "46add5d0a537679db02d87a45ec945779c66349c75c8ed39ae59b57a482ba5c3"),
        "evaluation/fast_mvp_retrieval_recall_benchmark.py": (
            "fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283"),
    },
    "falsifier_reexecuted": False,
    "d2_path_scope_probe_reexecuted": False,
    "no_universal_174k_benchmarks": True,
    "no_frozen_edits": True,
    "no_bar_movement": True,
    "serve_verdict_issued": False,
    "network_calls": 0,
    "posture": {
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    },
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
    "runner": ("evaluation.no_pytest_runner: the producer image historically "
               "lacks pytest, so counts are an UPPER BOUND and unsupported "
               "constructs are NOT-RUN, never passed"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five committed multilingual/provenance/boilerplate suites "
             "plus FAST-MVP contract suites (incl. this cycle's cross-lingual "
             "counter-branch suite) executed UNCHANGED; replaces nothing"),
    "totals": {"passed": 104, "failed": 3, "skipped": 0, "unsupported": 6},
    "new_suite_result": {
        "test_file": TEST_REL,
        "passed": 7, "failed": 0, "unsupported": 0,
    },
    "failures": [
        {
            "nodeid": ("tests/evaluation/test_mount_provenance_gate.py::"
                       "test_check_provenance_on_the_committed_tree_does_not_"
                       "re_derive"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("known pre-existing: state/evaluation.json does not carry a "
                    "mapping_free_recall_falsifier.product_mount_head pointer; "
                    "this run touched no PROVENANCE_SOURCES file"),
        },
        {
            "nodeid": ("tests/evaluation/test_multilingual_counter_probe_"
                       "validity.py::test_full_evaluation_proves_benchmark_"
                       "invalidity"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("input pin drift before/after execution because the mount "
                    "advanced from the de704d48 the pending probe froze on to "
                    "fe3e1030; control failure follows from that drift"),
        },
        {
            "nodeid": ("tests/evaluation/test_v68_item2_precondition_gate.py::"
                       "test_hypothesis_family_pins_resolve_on_the_mount_if_"
                       "present"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("mount state/product.json sha drift (the gate hypothesis "
                    "pinned 5638e579; the fe3e1030 mount has 31100e10); this "
                    "run wrote no product state"),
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
    "Cycle 48938731826 measured the one population the previous PIVOT asked "
    "for: the lane-owned frozen 24-cell multilingual retrieval cache (4 "
    "questions x fr/de/it x baseline/counter; 28 frozen known-counter ids). "
    "Verdict CROSSLINGUAL_COUNTER_BRANCH_PRESENT (exit 1; all six controls "
    "hold; deterministic repeat identical). On every one of the four questions "
    "the trilingual counter union strictly exceeds the record-language (FR) "
    "counter reach: record-language reaches 4 of 12 union-hit known counter "
    "ids, so 8 known counter authorities are reachable only via a "
    "non-record-language pass. Widest gap: corporate-criminal-liability, FR "
    "reaches 0/3 (all three via DE). This is a real, narrow, retrieval-layer "
    "falsifier: a single-language adversarial counter pass would silently hide "
    "two-thirds of the counter authority this population can reach. The v68 "
    "ordered item-(2) precondition remains NOT_YET_DISCRIMINATING for the "
    "SEPARATE 15-member product family: P1 LANDED; P2 server/served 3<4 "
    "(offline/rent-default 21>=11); P3 packet 39319405429 still 0 scored "
    "counter candidates. RECOMMENDATION PIVOT_WITHIN_MISSION: adopt the frozen "
    "24-cell cache as the evaluation lane's FR/DE/IT counter-authority "
    "population now (it satisfies the population requirement the prior PIVOT "
    "asked for), decouple the multilingual counter claim from the 15-member "
    "product family, and stop re-running item (2) until Product ships the "
    "missing server-served bundle. Do NOT treat the 24-cell result as a "
    "measurement of Product's shipped counter channel, a frozen-bar pass, "
    "label soundness, serving readiness or map utility. Reuse suites 104/3 "
    "passed with 3 PRE-EXISTING mount-advance/pin-drift failures (not "
    "regressions); this cycle's new contract suite 7/7 passed under the shim; "
    "F-3B disclosure clobber restored and re-homed. accepted_run_id remains "
    "40258497460; this run is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false; continue_recommended=false; "
    "packet_admitted=false; human_gate_ready=false; machine_gate_ready=false; "
    "owner_decision_required=false. No universal-174k benchmark, no network "
    "calls, no frozen edit. PRE-FREEZE RECONNAISSANCE was disclosed in the "
    "hypothesis (tier REPRODUCED, not blind preregistration)."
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
    if "crosslingual_counter_branch_48938731826" not in state:
        state["crosslingual_counter_branch_48938731826"] = MAIN_BLOCK
        blocks_added.append("crosslingual_counter_branch_48938731826")
    if "reused_tests_multiling_prov_48938731826" not in state:
        state["reused_tests_multiling_prov_48938731826"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48938731826")
    if "state_update_48938731826" not in state:
        state["state_update_48938731826"] = {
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
                "CROSSLINGUAL_COUNTER_BRANCH_PRESENT on the frozen 24-cell "
                "cache: record-language FR counter pass reaches 4/12 union-hit "
                "known ids, 8 require a non-record-language pass "
                "(corporate-criminal FR 0/3). Item-(2) precondition still "
                "NOT_YET_DISCRIMINATING (server/served 3<4; packet vacuous). "
                "PIVOT_WITHIN_MISSION: adopt the 24-cell cache as the "
                "FR/DE/IT counter population and decouple it from the "
                "15-member family."),
        }
        blocks_added.append("state_update_48938731826")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48938731826"] = archived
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
