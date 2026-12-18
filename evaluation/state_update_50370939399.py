#!/usr/bin/env python3
"""Additive state update for run 50370939399 (v68 item-(2) precondition gate,
operational recheck on the advanced accepted product mount fe3e1030).

Same contract as the prior state-update scripts:
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `v68_item2_precondition_gate_50370939399`,
    `reused_tests_multiling_prov_50370939399`,
    `state_update_50370939399` and (once present) `validation_50370939399`
    blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false and is
    an operational precondition recheck, not new claim-bearing evidence.

Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it and adds the validation summary block.

Run: python evaluation/state_update_50370939399.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 50370939399
ACCEPTED_RUN_ID = 40258497460


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_50370939399_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_50370939399_FREEZE_V1.json"
INSTR_REL = "evaluation/v68_item2_precondition_gate_v3.py"
TEST_REL = "tests/evaluation/test_v68_item2_precondition_gate_50370939399.py"
RESULT_REL = "results/evaluation/v68_item2_precondition_gate/50370939399.json"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50370939399.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "50370939399_reused_tests_multiling_prov.json")
ML_SHIM_REL = ("results/evaluation/orchestration/"
               "50370939399_multiling_prov_pytest_shim.json")
FM_SHIM_REL = ("results/evaluation/orchestration/"
               "50370939399_fast_mvp_pytest_shim.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "50370939399_local_reexec.json")
REPORT_REL = "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_50370939399.md"
LANE_SUITE_REL = "results/evaluation/lane_suite/50370939399.json"
LANE_SUITE_AUX_REL = ("results/evaluation/lane_suite/"
                      "50370939399_gate_entry_point_repeat_invariance.json")
GATE_REL = "results/evaluation/state_integrity_gate/50370939399.json"
STATE_UPDATE_REL = "evaluation/state_update_50370939399.py"

NEW_REFS = [HYP_REL, FRZ_REL, INSTR_REL, TEST_REL, RESULT_REL, REUSE_RUNNER_REL,
            REUSE_REL, ML_SHIM_REL, FM_SHIM_REL, REEXEC_REL, REPORT_REL,
            LANE_SUITE_REL, LANE_SUITE_AUX_REL, STATE_UPDATE_REL, GATE_REL]

GATE_BLOCK = {
    "schema": "lex-evaluation-v68-item2-precondition-gate-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "operational_only": True,
    "zero_delta": True,
    "claim_bearing_measurement": False,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
    "product_accepted_cycle": "CYCLE_40284658455",
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "product_cycle_unaccepted_advance": "48906470695",
    "what": (
        "v68 ordered item (2) permits only a precondition gate while its "
        "precondition is unmet. The prior gate run 48875118218 was pinned to "
        "mount b8190ef9; the mount has since advanced to fe3e1030, so this "
        "operational cycle re-registers a freeze-first hypothesis on the "
        "current bytes and re-executes the SAME P1/P2/P3 set-relation gate. "
        "It does NOT re-run the content bench, the D2 profile, the bypass "
        "diagnosis, d2_path_scope_probe or the standing falsification, and "
        "runs no 174k benchmark. No new claim-bearing measurement is added."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "prior_gate_result": {
        "path": "results/evaluation/v68_item2_precondition_gate/48875118218.json",
        "sha256": "3aa902ae4651202b42f5225fb342c0c685a19d2024035039592126b2e956eeae",
        "verdict": "NOT_YET_DISCRIMINATING",
        "mount_head": "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50",
        "preserved_unmodified": True,
        "role": "read only for reported-only inventory path delta",
    },
    "verdict": "NOT_YET_DISCRIMINATING",
    "exit_code": 0,
    "preconditions": {
        "P1_rejection_incumbent_leg_landed": True,
        "P2_full_flagship_family_regenerated": False,
        "P3_packet_of_record_non_vacuous": False,
    },
    "set_relation": {
        "frozen_roles": {"offline/rent-default": 11, "server/served": 4},
        "post_repair_roles": {
            "offline/rent-default": 21,
            "offline/business-judgment-rule": 10,
            "offline/corporate-criminal-liability": 9,
            "offline/petty-theft-dismissal": 9,
            "server/served": 3,
        },
        "deficit_roles": {"server/served": 1},
        "superset": False,
        "rule": "multiset superset per role; never a matched cardinality",
    },
    "delta_since_prior_gate": {
        "prior_inventory_n": 51,
        "current_inventory_n": 52,
        "added": ["results/product/offline_slice/20261212T010321Z/rent-default.bundle.json"],
        "removed": [],
        "added_count": 1,
        "removed_count": 0,
        "new_bundle_sha256": "a96dc437558b2ff2d651f3c8e31894a10ee100db745a83267aa4c4f22bd1ea09",
        "note": ("reported-only path-set delta; one added offline/rent-default "
                 "bundle, no server/served bundle; deficit unchanged"),
    },
    "packet_of_record": {
        "id": "39319405429",
        "n_bundles": 3,
        "n_scored_counter_candidates_total": 0,
        "n_counter_evidence_verified_scored_total": 0,
        "verdict": "VACUOUS_NO_COUNTER_CANDIDATES",
    },
    "language_ledger_REPORTED_ONLY": {
        "family_distinct_query_strings": 2,
        "family_query_languages_present": ["de", "fr"],
        "family_missing_required": ["it"],
        "packet_query_languages_present": ["de", "fr", "it"],
        "packet_counter_candidates": 0,
    },
    "requirement4_both_halves": {
        "state_pointer_cycle": "CYCLE_40284658455",
        "state_pointer_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
        "expected_pointer_matches": True,
        "accept_commit_object_present_in_mount": False,
        "accept_commit_object_note": (
            "the /tmp/lex_accepted/product mount is shallow depth 1 (offline, "
            "network_calls=0), so the accepted commit object is absent while "
            "the state pointers match and the mount HEAD fe3e1030 is a later "
            "unaccepted producer commit; disclosed, no network used"),
        "mount_head_is_later_producer_commit": True,
    },
    "controls_all_hold": True,
    "failed_controls": [],
    "falsifier_reexecuted": False,
    "d2_path_scope_probe_reexecuted": False,
    "no_universal_174k_benchmarks": True,
    "no_frozen_edits": True,
    "no_bar_movement": True,
    "serve_verdict_issued": False,
    "network_calls": 0,
    "prior_next_recommendation_archived_key": "prior_next_recommendation_before_50370939399",
    "claim_ceiling": (
        "ONE narrowly scoped decision only: whether the v68 item-(2) protocol "
        "is executable NOW on the current mounted bytes, decided from the "
        "frozen 15-member family, landed-leg markers and packet-of-record "
        "counts under the pre-registered rule. It adds no quality measurement, "
        "moves no bar, issues no serve verdict, admits no packet, and makes no "
        "jurist-utility or human-gate claim. It is an operational zero-delta "
        "precondition recheck, not new evidence."),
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
    "operational_only": True,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "instrument": REUSE_RUNNER_REL,
    "artifact": REUSE_REL,
    "runner": ("evaluation.no_pytest_runner: pytest is ABSENT in this image, so "
               "counts are an UPPER BOUND and unsupported constructs are "
               "NOT-RUN, never passed"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five committed multilingual/provenance/boilerplate suites "
             "plus FAST-MVP contract suites (including the new v3 precondition "
             "gate contract test) executed UNCHANGED; replaces nothing"),
    "totals": {"passed": 108, "failed": 3, "skipped": 0, "unsupported": 6},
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
                    "advanced from the pending probe's pinned bytes; control "
                    "failure follows from that drift and was already present in "
                    "run 48875118218"),
        },
        {
            "nodeid": ("tests/evaluation/test_v68_item2_precondition_gate.py::"
                       "test_hypothesis_family_pins_resolve_on_the_mount_if_"
                       "present"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("the superseded v1 hypothesis 48875118218 pinned the earlier "
                    "mount state/product.json sha256 5638e579...; the current "
                    "mount state sha256 is 31100e10..., an artifact of the "
                    "product mount advance b8190ef9 -> fe3e1030. The v3 "
                    "hypothesis/freeze re-pins the current bytes and its own "
                    "contract test passed 11/11. The v1 hypothesis/result/test "
                    "are preserved unmodified."),
        },
    ],
    "observed_difference_from_prior_reuse_run": (
        "The two historical commit-provenance assertions in "
        "tests/evaluation/test_minimal_retrieval_ca_benchmark.py that failed in "
        "run 48875118218 now PASS (21 passed, 0 failed): the current checkout "
        "resolves commits c9d97b50 and b1015e7b for the historical files. No "
        "test or historical artifact was edited by this run."),
    "disclosure_clobber_restore": {
        "historical_file": ("results/evaluation/disclosure_provenance_"
                            "crosscheck/test_local_reexec.json"),
        "restored_to_committed_bytes": True,
        "committed_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14b"
                             "af5c9024fbd3ca0"),
        "restored_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14b"
                            "af5c9024fbd3ca0"),
        "re_homed_artifact": REEXEC_REL,
        "re_homed_artifact_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e265"
                                     "6ec438a14baf5c9024fbd3ca0"),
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
    "Cycle 50370939399 is an OPERATIONAL, zero-delta precondition recheck of "
    "v68 ordered item (2) on the advanced product mount head fe3e1030 "
    "(unaccepted product cycle 48906470695; accepted pointer unchanged at "
    "CYCLE_40284658455 / 7be4480e): the prior gate 48875118218 was pinned to "
    "mount b8190ef9 and the mount has advanced with one added content-filtered "
    "offline/rent-default bundle (20261212T010321Z, sha256 a96dc437...). "
    "Verdict NOT_YET_DISCRIMINATING (exit 0; all controls hold): P1 "
    "rejection/incumbent leg LANDED (markers at product/query/"
    "counter_evidence_span.py:809,903,1033,915,1035,1068,899,965,385,450,1077; "
    "mount state v68_delivery.status=LANDED). P2 full-flagship-family "
    "regeneration NOT met: multiset superset per role fails on server/served "
    "3 post-repair vs 4 frozen (deficit 1); inventory 51->52 (offline/"
    "rent-default 21>=11, business-judgment-rule 10, corporate-criminal-"
    "liability 9, petty-theft-dismissal 9; no new server-served bundle). P3 "
    "packet-of-record 39319405429 VACUOUS: 0 scored counter candidates and 0 "
    "verified rows across de/fr/it (182/185/179 decisions). REPORTED-ONLY "
    "language ledger: frozen family has 2 distinct query strings FR+DE only, "
    "no IT; the packet is the only 3-language population and carries zero "
    "counter candidates. No content bench, D2 profile, bypass diagnosis, "
    "d2_path_scope_probe or standing falsification was re-run; no synthetic "
    "stand-in was used; the standing record PRODUCT_FALSIFIED on packet-of-"
    "record 39319405429 with the identical 4-gate set is unchanged. RECOMMENDATION "
    "PIVOT_WITHIN_MISSION stands: the director should (a) explicitly accept "
    "Product's 4+1 family definition and drop the multilingual claim from the "
    "family, moving FR/DE/IT counter coverage to the frozen 24-cell retrieval "
    "cache (which carries IT queries and frozen counter ids), or (b) commission "
    "one population that BOTH spans de/fr/it and carries scored counter-"
    "authority candidates. No further same-question evaluation cycle is "
    "discriminating until one of those decisions is made or Product regenerates "
    "the missing server-served bundle AND a 3-language counter population "
    "exists. REUSED SUITES (pytest absent; shim upper bound): 108 passed / 3 "
    "failed / 6 unsupported; the 3 failures are pre-existing or mount-advance "
    "pin-drift artifacts, not regressions of this run (state-pointer failure, "
    "multilingual probe input-pin drift, superseded v1 gate mount pin); the "
    "disclosure crosscheck side-effect was restored to committed bytes and "
    "re-homed under this run id (F-3B). STATE-HYGIENE DISCLOSURE: "
    "origin/lab/evaluation carries accept commit ea98384e ('accept evaluation "
    "cycle 40265377500') while state accepted_run_id remains 40258497460; the "
    "pointer is NOT advanced because that cycle's claim-bearing artifact does "
    "not resolve in the committed tree (requirement 38). The /tmp/lex_accepted/"
    "product mount is shallow depth 1, so the accepted commit object 7be4480e "
    "is not present offline; state pointers match and no network call was made. "
    "accepted_run_id=40258497460; continue_recommended=false; audit_status="
    "PENDING_INDEPENDENT_AUDIT; accepted_as_evidence=false; packet_admitted="
    "false; machine_gate_ready=false; human_gate_ready=false; "
    "ready_for_owner_session=false; owner_decision_required=false. No "
    "universal-174k benchmark, no network calls, no frozen edit."
)


def validation_block() -> dict | None:
    if not (REPO / GATE_REL).is_file() or not (REPO / LANE_SUITE_REL).is_file():
        return None
    gate = json.loads((REPO / GATE_REL).read_text(encoding="utf-8"))
    suite = json.loads((REPO / LANE_SUITE_REL).read_text(encoding="utf-8"))
    return {
        "schema": "lex-evaluation-validation-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "state_integrity_gate": {
            "path": GATE_REL,
            "verdict": gate.get("verdict"),
            "exit_code": gate.get("exit_code"),
            "n_checks": gate.get("n_checks"),
            "n_passed": gate.get("n_passed"),
            "n_failed": gate.get("n_failed"),
            "failed_checks": gate.get("failed_checks"),
        },
        "lane_suite": {
            "path": LANE_SUITE_REL,
            "overall_pass": suite.get("overall_pass"),
            "n_checks": suite.get("n_checks"),
            "n_passed": suite.get("n_passed"),
            "n_failed": suite.get("n_failed"),
            "n_skipped": suite.get("n_skipped"),
            "failed_checks": suite.get("failed_checks"),
            "note": "executed with --skip-pytest; pytest-absent suites are covered separately by the reused-tests shim artifact",
        },
        "claim_ceiling": "state/report consistency validation only; not a product measurement",
    }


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
    if "v68_item2_precondition_gate_50370939399" not in state:
        state["v68_item2_precondition_gate_50370939399"] = GATE_BLOCK
        blocks_added.append("v68_item2_precondition_gate_50370939399")
    else:
        # refresh this run's own pinned digests after any pre-commit report edit
        blk = state["v68_item2_precondition_gate_50370939399"]
        for key, rel in (("hypothesis", HYP_REL), ("freeze_record", FRZ_REL),
                         ("instrument", INSTR_REL), ("contract_test", TEST_REL),
                         ("result", RESULT_REL), ("report", REPORT_REL)):
            if isinstance(blk.get(key), dict):
                blk[key]["sha256"] = sha256(rel)
    if "reused_tests_multiling_prov_50370939399" not in state:
        state["reused_tests_multiling_prov_50370939399"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_50370939399")
    if "state_update_50370939399" not in state:
        state["state_update_50370939399"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "claim_bearing_run": RUN,
            "operational_only": True,
            "zero_delta": True,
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
                "NOT_YET_DISCRIMINATING operational precondition recheck on "
                "mount fe3e1030: P1 landed; P2 server/served 3<4 deficit 1; P3 "
                "packet counter-vacuous; family FR+DE only; inventory 51->52 "
                "with one added rent-default bundle; reused suites 108/3/6 "
                "(3 pre-existing/mount-pin failures). PIVOT_WITHIN_MISSION "
                "stands."),
        }
        blocks_added.append("state_update_50370939399")

    vb = validation_block()
    if vb is not None and "validation_50370939399" not in state:
        state["validation_50370939399"] = vb
        blocks_added.append("validation_50370939399")
    # keep validation block current if gate output became available on this pass
    elif vb is not None and state.get("validation_50370939399") != vb:
        state["validation_50370939399"] = vb

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_50370939399"] = archived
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
