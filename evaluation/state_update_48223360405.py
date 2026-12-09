#!/usr/bin/env python3
"""Additive state update for run 48223360405 (v68 item-(2) gate + packet leg).

Guarantees (same contract as the prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file
    exists on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds the blocks `post_repair_ordered_gate_48223360405`,
    `reused_tests_multiling_prov_48223360405` and `state_update_48223360405`
    to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id to this cycle
    and archives the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.
Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48223360405.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48223360405


def sha256(rel: str) -> str:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


RESULT_REL = "results/evaluation/post_repair_ordered_gate/48223360405.json"
REPORT_REL = "reports/evaluation/POST_REPAIR_ORDERED_GATE_48223360405.md"
REUSE_REL = ("results/evaluation/orchestration/"
             "48223360405_reused_tests_multiling_prov.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48223360405_local_reexec.json")
GATE_REL = "results/evaluation/state_integrity_gate/48223360405.json"

NEW_REFS = [
    "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_HYPOTHESIS_V1.json",
    "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_FREEZE_V1.json",
    "evaluation/post_repair_ordered_gate_48223360405.py",
    "tests/evaluation/test_post_repair_ordered_gate_48223360405.py",
    RESULT_REL,
    REPORT_REL,
    "evaluation/run_reused_multiling_prov_tests_48223360405.py",
    REUSE_REL,
    REEXEC_REL,
    "evaluation/state_update_48223360405.py",
    GATE_REL,
]

BENCH_BLOCK = {
    "schema": "lex-evaluation-post-repair-ordered-gate-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": "de704d48d7235736b17e4d50f6e6617c3c0459c8",
    "product_accepted_cycle": 40284658455,
    "product_accepted_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    "what": (
        "Operational currency + NEW packet-of-record leg on the SAME mount head "
        "de704d48 as committed run 47970439386. It does NOT re-run the frozen "
        "51-bundle content bench, the D2 profile or the bypass diagnosis; the "
        "47970439386 content result is cited by sha256. Its only new measurement "
        "is whether packet-of-record 39319405429 carries any scored "
        "counter-authority candidate/verified row at all."),
    "hypothesis": {
        "path": "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_HYPOTHESIS_V1.json",
        "sha256": sha256(
            "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_HYPOTHESIS_V1.json"),
    },
    "freeze_record": {
        "path": "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_FREEZE_V1.json",
        "sha256": sha256(
            "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_FREEZE_V1.json"),
    },
    "instrument": {
        "path": "evaluation/post_repair_ordered_gate_48223360405.py",
        "sha256": sha256("evaluation/post_repair_ordered_gate_48223360405.py"),
    },
    "result": {
        "path": RESULT_REL,
        "sha256": sha256(RESULT_REL),
    },
    "report": {
        "path": REPORT_REL,
        "sha256": sha256(REPORT_REL),
    },
    "verdict": "MEASURED",
    "exit_code": 0,
    "controls_all_hold": True,
    "requirement_4_both_halves": {
        "gate_file": "results/audit/product/CYCLE_40284658455_GATE.json",
        "gate": "PASS",
        "safe_to_integrate": True,
        "required_fixes": [],
        "accept_commit": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
        "accept_commit_message": "accept product cycle 40284658455",
        "both_halves_met": True,
        "mount_head_is_later_producer_commit": True,
        "shallow_ancestry_disclosure": (
            "The checkout is a shallow worktree; the accept commit object and "
            "the PASS gate file are read directly, not inferred from ancestry."),
    },
    "item_2": {
        "status": "NOT_YET_DISCRIMINATING",
        "leg_landed": True,
        "family_regenerated_strict": False,
        "matched_members": 14,
        "of": 15,
        "matched_per_role": {
            "offline/business-judgment-rule": 0,
            "offline/corporate-criminal-liability": 0,
            "offline/petty-theft-dismissal": 0,
            "offline/rent-default": 11,
            "server/served": 3,
        },
        "post_repair_inventory_n": 51,
        "product_own_4plus1_claim_satisfied": True,
        "full_protocol_executed": False,
        "why": ("strict frozen 15-member family is 14/15 (server/served 3 vs 4); "
                "no synthetic stand-in; d2_path_scope_probe not re-run as the "
                "ordered re-measure; standing falsification not re-run"),
        "required_from_product": ("regenerate one more post-repair server-served "
                                  "bundle so the frozen 15-member family is 15/15, "
                                  "or explicitly accept the 4+1 family definition"),
    },
    "packet_of_record_leg": {
        "run_id": "39319405429",
        "root": "results/product/gate_packet/39319405429/questions",
        "n_bundles": 3,
        "n_scored_counter_candidates_total": 0,
        "n_counter_evidence_verified_scored_total": 0,
        "n_defective_verified_scored_total": 0,
        "defect_histogram": {},
        "verdict": "VACUOUS_NO_COUNTER_CANDIDATES",
        "meaning": ("the ordered item-(2) D1-D4 content re-measure on packet-of-"
                    "record 39319405429 cannot yield a content verdict: the packet "
                    "carries only counter_status none/cited, zero scored "
                    "counter-authority candidates. This is a measured negative "
                    "result and resolves the packet leg."),
    },
    "content_leg_citation": {
        "path": "results/evaluation/post_repair_family_ca_falsifier/47970439386.json",
        "sha256": "50a36d0c59627605d01629e55be65579794d4177ae20242826b9a08ee8354416",
        "status": "PENDING_INDEPENDENT_AUDIT; cited by hash, NOT re-derived",
    },
    "negative_results": [
        "packet-of-record 39319405429 carries 0 scored counter-authority "
        "candidates and 0 counter_evidence_verified rows across its 3 question "
        "bundles (de 182, fr 185, it 179 decisions; counter_status only "
        "none/cited), so the ordered item-(2) packet re-measure is vacuous",
        "the strict frozen 15-member probe family remains 14/15 (server/served "
        "multiplicity 3 vs 4) although Product's own 4+1 family claim is "
        "satisfied by the present bytes",
    ],
    "ordered_work_status": {
        "item_1_correction_of_record": "DISCHARGED (accepted cycle 40133253347)",
        "item_2_conditional_remeasure": "NOT_YET_DISCRIMINATING",
        "item_2_packet_leg": "VACUOUS_NO_COUNTER_CANDIDATES",
        "item_3_standing_falsification_record": "UNCHANGED, not re-run",
        "item_4_non_blocking_required_fixes": "reported per prior cycles, no edit",
        "item_5_no_zero_delta_rederivation": "honoured",
    },
    "claim_ceiling": (
        "offline read-only measurement at the pinned mount head; item-(2) gate "
        "set relation and packet-of-record counter-authority contents only; no "
        "absolute recall, answer/label soundness, jurist utility, serving "
        "readiness, frozen-bar edit or serve verdict; network_calls=0"),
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
    "instrument": "evaluation/run_reused_multiling_prov_tests_48223360405.py",
    "artifact": REUSE_REL,
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five already-committed multilingual/provenance/boilerplate "
             "suites PLUS the FAST-MVP contract suites (incl. the new ordered-"
             "gate suite) executed unchanged; replaces nothing"),
    "totals": {"executed": 201, "passed": 200, "failed": 1, "skipped": 0},
    "multilingual_provenance_totals": {"executed": 72, "passed": 71,
                                       "failed": 1, "skipped": 0},
    "fast_mvp_contract_totals": {"executed": 129, "passed": 129,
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
    "Cycle 48223360405 is an operational currency + NEW packet-leg cycle on the "
    "SAME product mount head de704d48 already measured by committed run "
    "47970439386 (no new product bytes). It re-adjudicates v68 ordered item (2) "
    "as a set relation: the rejection/incumbent leg is LANDED, but the strict "
    "frozen 15-member probe family is still 14/15 (server/served multiplicity 3 "
    "vs 4), so the ordered item-(2) full protocol remains NOT_YET_DISCRIMINATING "
    "and is not executed (no synthetic stand-in, no d2_path_scope_probe re-run as "
    "the ordered re-measure, standing falsification not re-run). Its one new "
    "claim-bearing measurement closes the packet leg the direction names: "
    "packet-of-record 39319405429 carries 0 scored counter-authority candidates "
    "and 0 counter_evidence_verified rows across its 3 question bundles "
    "(de/fr/it; counter_status only none/cited), so the ordered item-(2) D1-D4 "
    "re-measure on that packet is VACUOUS_NO_COUNTER_CANDIDATES - a measured "
    "negative, never a pass and never an instrument failure. The frozen 51-bundle "
    "post-repair content result is cited by hash (47970439386, still "
    "PENDING_INDEPENDENT_AUDIT), not re-derived; the D2 profile and bypass "
    "diagnosis are untouched. Requirement-4 both halves read directly: product "
    "gate CYCLE_40284658455 PASS/safe_to_integrate=true/required_fixes=[] and "
    "accept commit 7be4480e ('accept product cycle 40284658455'). The binding "
    "unblock stays a Product action: regenerate one more post-repair server-served "
    "bundle for 15/15 (strict) or explicitly accept the 4+1 family definition; no "
    "further same-question evaluation cycle is discriminating until Product ships "
    "new bytes. Reuse suites 201/200 passed with 1 PRE-EXISTING disclosed "
    "mount-provenance failure (not a regression); F-3B disclosure clobber "
    "restored and re-homed. accepted_run_id remains 40258497460; this run is "
    "PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
    "continue_recommended=false; packet_admitted=false; human_gate_ready=false; "
    "machine_gate_ready=false; owner_decision_required=false. No universal-174k "
    "benchmark, no network calls, no frozen edit."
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
    if "post_repair_ordered_gate_48223360405" not in state:
        state["post_repair_ordered_gate_48223360405"] = BENCH_BLOCK
        blocks_added.append("post_repair_ordered_gate_48223360405")
    if "reused_tests_multiling_prov_48223360405" not in state:
        state["reused_tests_multiling_prov_48223360405"] = REUSE_BLOCK
        blocks_added.append("reused_tests_multiling_prov_48223360405")
    if "state_update_48223360405" not in state:
        state["state_update_48223360405"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "claim_bearing_run": RUN,
            "direction_version": 68,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "pending_independent_audit": True,
            "accepted_as_evidence": False,
            "accepted_run_id_unchanged": 40258497460,
            "github_run": RUN,
            "proposed_run_id": RUN,
            "cycle_status": "COMPLETE",
            "continue_recommended": False,
            "next_recommendation_summary": (
                "item (2) NOT_YET_DISCRIMINATING at 14/15; packet-of-record "
                "39319405429 measured VACUOUS_NO_COUNTER_CANDIDATES; Product must "
                "ship one more server-served post-repair bundle or accept 4+1"),
        }
        blocks_added.append("state_update_48223360405")

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        state["prior_next_recommendation_before_48223360405"] = archived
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
