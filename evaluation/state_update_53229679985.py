#!/usr/bin/env python3
"""Additive state update for run 53229679985 (v68 item-(2) precondition gate,
operational recheck on the advanced accepted product mount dfd1d947).

Same contract as the prior state-update scripts:
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `v68_item2_precondition_gate_53229679985`,
    `reused_tests_multiling_prov_53229679985`,
    `state_update_53229679985` and (once present) `validation_53229679985`
    blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false and is
    an operational precondition recheck, not new claim-bearing evidence.

Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it and adds the validation summary block.

Run: python evaluation/state_update_53229679985.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 53229679985
ACCEPTED_RUN_ID = 40258497460


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_53229679985_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_53229679985_FREEZE_V1.json"
INSTR_REL = "evaluation/v68_item2_precondition_gate_v4.py"
TEST_REL = "tests/evaluation/test_v68_item2_precondition_gate_53229679985.py"
RESULT_REL = "results/evaluation/v68_item2_precondition_gate/53229679985.json"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_53229679985.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "53229679985_reused_tests_multiling_prov.json")
ML_SHIM_REL = ("results/evaluation/orchestration/"
               "53229679985_multiling_prov_pytest_shim.json")
FM_SHIM_REL = ("results/evaluation/orchestration/"
               "53229679985_fast_mvp_pytest_shim.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "53229679985_local_reexec.json")
REPORT_REL = "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_53229679985.md"
LANE_SUITE_REL = "results/evaluation/lane_suite/53229679985.json"
LANE_SUITE_AUX_REL = ("results/evaluation/lane_suite/"
                      "53229679985_gate_entry_point_repeat_invariance.json")
GATE_REL = "results/evaluation/state_integrity_gate/53229679985.json"
STATE_UPDATE_REL = "evaluation/state_update_53229679985.py"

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
    "product_mount_head": "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f",
    "product_accepted_cycle": "CYCLE_40284658455",
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "product_cycle_unaccepted_advance": (
        "mount HEAD dfd1d947 is unaccepted product cycle 53075608384 "
        "(sourced-answer evidence display/audit leg); the mount is a shallow "
        "single-snapshot mount, while state/product.json carries the accepted "
        "pointer CYCLE_40284658455 / 7be4480e unchanged"),
    "what": (
        "v68 ordered item (2) permits only a precondition gate while its "
        "precondition is unmet. The prior gate run 50370939399 was pinned to "
        "mount fe3e1030; the mount has since advanced to dfd1d947 (unaccepted "
        "product cycle 53075608384), so this operational cycle re-registers a "
        "freeze-first hypothesis on the current bytes and re-executes the SAME "
        "P1/P2/P3 set-relation gate with the frozen 15-member family and "
        "packet-of-record 39319405429 unchanged. It does NOT re-run the "
        "content bench, the D2 profile, the bypass diagnosis, "
        "d2_path_scope_probe or the standing falsification, and runs no 174k "
        "benchmark. No new claim-bearing measurement is added."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "prior_gate_result": {
        "path": "results/evaluation/v68_item2_precondition_gate/50370939399.json",
        "sha256": "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
        "verdict": "NOT_YET_DISCRIMINATING",
        "mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
        "preserved_unmodified": True,
        "role": "read only for reported-only inventory path delta and mount-advance context",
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
        "prior_inventory_n": 52,
        "current_inventory_n": 52,
        "added": [],
        "removed": [],
        "added_count": 0,
        "removed_count": 0,
        "note": ("reported-only path-set delta; inventory unchanged at 52 "
                 "bundles (49 offline + 3 server/served); no server/served "
                 "bundle added; deficit unchanged at 1"),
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
        "accept_commit_object_present_in_mount": True,
        "accept_commit_message": "accept product cycle 40284658455",
        "accept_commit_object_note": (
            "reported-only by the instrument: unlike the prior gate 50370939399 "
            "which recorded the accepted commit object absent, git_commit_present"
            " in the mount now resolves 7be4480e as a commit with message 'accept "
            "product cycle 40284658455'. State pointers match and the mount HEAD "
            "dfd1d947 is a later unaccepted producer commit; 0 network calls."),
        "mount_head_is_later_producer_commit": True,
    },
    "product_own_family_claim_REPORTED_ONLY": {
        "path": "results/product/counter_content_family/CYCLE_40257275384.json",
        "sha256": "eaab4d0637c537a74e08cee37aff781b4fddea0294fa817c74e23e64e9a81feb",
        "sha_matches_at_freeze": True,
        "ordered_work_2_full_success_rule_met": True,
        "rule": ("reported-only read of the mounted product own ordered_work_2 "
                 "claim; it never gates P1/P2/P3 and does not replace the "
                 "frozen 15-member family relation, which remains 14/15"),
    },
    "mount_advance_REPORTED_ONLY": {
        "prior_mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
        "current_mount_head": "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f",
        "mount_head_advanced": True,
        "prior_mount_state_sha256": "31100e105eb0d389ca358c5c3f9809fb164811c39b334885ed1416066f9a70ab",
        "current_mount_state_sha256": "38c1d704987a4e2e04b3b76cbb945dd02d9861d6f21bd1f41ac19e4692e351f7",
        "mount_state_changed": True,
        "leg_source_unchanged": True,
        "accepted_pointer_unchanged": True,
        "rule": "reported-only mount-advance context; it gates nothing and the verdict is decided solely by P1/P2/P3",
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
    "prior_next_recommendation_archived_key": "prior_next_recommendation_before_53229679985",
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
             "plus FAST-MVP contract suites (including the prior v1/v3 and the "
             "new v4 precondition gate contract tests) executed UNCHANGED; "
             "replaces nothing"),
    "totals": {"passed": 120, "failed": 4, "skipped": 0, "unsupported": 6},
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
                    "run 50370939399"),
        },
        {
            "nodeid": ("tests/evaluation/test_v68_item2_precondition_gate.py::"
                       "test_hypothesis_family_pins_resolve_on_the_mount_if_"
                       "present"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("the superseded v1 hypothesis 48875118218 pinned the earlier "
                    "mount state/product.json sha256 5638e579...; the current "
                    "mount state sha256 is 38c1d704..., an artifact of the "
                    "product mount advance. The v1 hypothesis/result/test are "
                    "preserved unmodified."),
        },
        {
            "nodeid": ("tests/evaluation/test_v68_item2_precondition_gate_"
                       "50370939399.py::test_hypothesis_pins_resolve_on_the_"
                       "mount_if_present"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("the superseded v3 hypothesis 50370939399 pinned mount "
                    "state/product.json sha256 31100e10...; the current mount "
                    "state sha256 is 38c1d704..., an artifact of the product "
                    "mount advance fe3e1030 -> dfd1d947. The v4 hypothesis "
                    "(this run) re-pins the current bytes and its own contract "
                    "test passes 13/13. The v3 hypothesis/result/test are "
                    "preserved unmodified."),
        },
    ],
    "observed_difference_from_prior_reuse_run": (
        "Same multilingual/provenance totals as run 50370939399 (43 passed / "
        "1 failed / 4 unsupported). FAST-MVP totals now 77 passed / 3 failed "
        "/ 2 unsupported because the new v4 contract test (13 passed) is "
        "added and the superseded v3 contract test (10 passed / 1 failed) now "
        "fails its own mount pin on the advanced state sha 38c1d704. The "
        "minimal_retrieval_ca_benchmark suite still passes 21/0, the frozen "
        "content-bench contract suite 6/0, the post-repair falsifier contract "
        "suite 14/0. No test or historical artifact was edited by this run."),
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
    "Cycle 53229679985 is an OPERATIONAL, zero-delta precondition recheck of "
    "v68 ordered item (2) on the advanced product mount head dfd1d947 "
    "(unaccepted product cycle 53075608384, sourced-answer evidence display/"
    "audit leg; accepted pointer unchanged at CYCLE_40284658455 / 7be4480e): "
    "the prior gate 50370939399 was pinned to mount fe3e1030 and the mount has "
    "since advanced with NO change to the content-filtered bundle inventory "
    "(still 52 = 49 offline + 3 server/served; delta 0 added / 0 removed). "
    "Verdict NOT_YET_DISCRIMINATING (exit 0; all 10 controls hold): P1 "
    "rejection/incumbent leg LANDED (same marker lines in product/query/"
    "counter_evidence_span.py, sha256 82cea131... unchanged; mount state "
    "v68_delivery.status=LANDED). P2 full-flagship-family regeneration NOT "
    "met: multiset superset per role fails on server/served 3 post-repair vs "
    "4 frozen (deficit 1); offline roles rent-default 21>=11, business-"
    "judgment-rule 10, corporate-criminal-liability 9, petty-theft-dismissal "
    "9. P3 packet-of-record 39319405429 VACUOUS: 0 scored counter candidates "
    "and 0 verified rows across de/fr/it (182/185/179 decisions). REPORTED-"
    "ONLY: the mounted product own ordered_work_2_full_success_rule claim "
    "CYCLE_40257275384.json (sha eaab4d06...) still reads met=true under "
    "Product's 4+1 family definition, which does not replace the frozen "
    "15-member relation (14/15) and is not gated; frozen family has 2 "
    "distinct query strings FR+DE only, no IT; the packet remains the only "
    "3-language population with zero counter candidates. Requirement-4 "
    "accept-commit object 7be4480e is now resolvable in the mount with message "
    "'accept product cycle 40284658455' (prior gate recorded it absent); "
    "state pointers match and the mount HEAD is a later unaccepted producer "
    "commit; 0 network calls. No content bench, D2 profile, bypass diagnosis, "
    "d2_path_scope_probe or standing falsification was re-run; no synthetic "
    "stand-in was used; the standing record PRODUCT_FALSIFIED on packet-of-"
    "record 39319405429 is unchanged. RECOMMENDATION PIVOT_WITHIN_MISSION "
    "stands: the director should (a) explicitly accept Product's 4+1 family "
    "definition and drop the multilingual claim from the family, moving "
    "FR/DE/IT counter coverage to the frozen 24-cell retrieval cache (which "
    "carries IT queries and frozen counter ids), or (b) commission one "
    "population that BOTH spans de/fr/it and carries scored counter-authority "
    "candidates. No further same-question evaluation cycle is discriminating "
    "until one of those decisions is made or Product regenerates the missing "
    "server-served bundle AND a 3-language counter population exists. REUSED "
    "SUITES (pytest absent; shim upper bound): 120 passed / 4 failed / 6 "
    "unsupported; the 4 failures are pre-existing or mount-advance pin-drift "
    "artifacts, not regressions of this run (state-pointer failure, "
    "multilingual probe input-pin drift, superseded v1 and v3 gate mount "
    "pins); the new v4 contract test passes 13/13; the disclosure crosscheck "
    "side-effect was restored to committed bytes 07dff416... and re-homed "
    "under this run id (F-3B). accepted_run_id=40258497460; "
    "continue_recommended=false; audit_status=PENDING_INDEPENDENT_AUDIT; "
    "accepted_as_evidence=false; packet_admitted=false; "
    "machine_gate_ready=false; human_gate_ready=false; "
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
    if "v68_item2_precondition_gate_53229679985" not in state:
        state["v68_item2_precondition_gate_53229679985"] = GATE_BLOCK
        blocks_added.append("v68_item2_precondition_gate_53229679985")
    else:
        # refresh this run's own pinned digests after any pre-commit report edit
        blk = state["v68_item2_precondition_gate_53229679985"]
        for key, rel in (("hypothesis", HYP_REL), ("freeze_record", FRZ_REL),
                         ("instrument", INSTR_REL), ("contract_test", TEST_REL),
                         ("result", RESULT_REL), ("report", REPORT_REL)):
            if isinstance(blk.get(key), dict):
                blk[key]["sha256"] = sha256(rel)
    if "reused_tests_multiling_prov_53229679985" not in state:
        state["reused_tests_multiling_prov_53229679985"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_53229679985")
    if "state_update_53229679985" not in state:
        state["state_update_53229679985"] = {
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
                "mount dfd1d947 (unaccepted cycle 53075608384): P1 landed; P2 "
                "server/served 3<4 deficit 1; P3 packet counter-vacuous; "
                "family FR+DE only; inventory 52->52 delta 0; reused suites "
                "120/4/6 (4 pre-existing/mount-pin failures); accept-commit "
                "object 7be4480e now present in mount. PIVOT_WITHIN_MISSION "
                "stands."),
        }
        blocks_added.append("state_update_53229679985")

    vb = validation_block()
    if vb is not None and "validation_53229679985" not in state:
        state["validation_53229679985"] = vb
        blocks_added.append("validation_53229679985")
    # keep validation block current if gate output became available on this pass
    elif vb is not None and state.get("validation_53229679985") != vb:
        state["validation_53229679985"] = vb

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_53229679985"] = archived
        state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["continue_recommended"] = False
    # Explicit fail-closed posture at top level too (None/missing would be
    # ambiguous); every new block already carries the same FALSE flags.
    state["accepted_as_evidence"] = False
    for flag in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                 "ready_for_owner_session", "owner_decision_required"):
        state[flag] = False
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
