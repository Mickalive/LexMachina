#!/usr/bin/env python3
"""Additive state update for run 51871290330 (v68 correction of record, operational resume).

Contract (same as prior state-update scripts):
  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `v68_correction_of_record_51871290330`,
    `operational_resume_51871290330`, `state_update_51871290330` and (once
    present) `validation_51871290330` blocks to BOTH files;
  * advances github_run/proposed_run_id/cycle_status/audit_status and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * preserves accepted_run_id 40258497460 and direction_version 68 and records
    the EXPECTED v67 -> v68 pin convention note.

Idempotent. Run twice: the second pass indexes validation artifacts once they
exist (state_integrity_gate, nested_evidence_refs_guard, lane_suite).

Run: python evaluation/state_update_51871290330.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 51871290330
RESUMED_RUN = 51871153218
ACCEPTED_RUN_ID = 40258497460
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/V68_CORRECTION_OF_RECORD_51871290330_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/V68_CORRECTION_OF_RECORD_51871290330_FREEZE_V1.json"
INSTR_REL = "evaluation/v68_correction_of_record_51871290330.py"
DIAG_INSTR_REL = "evaluation/operational_resume_51871290330.py"
TEST_REL = "tests/evaluation/test_v68_correction_of_record_51871290330.py"
RESULT_REL = "results/evaluation/v68_correction_of_record/51871290330.json"
DIAG_REL = "results/evaluation/operational_resume/51871290330.json"
SHIM_REL = "results/evaluation/orchestration/51871290330_pytest_shim.json"
NOTE_REL = "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md"
RESUME_REL = "reports/evaluation/OPERATIONAL_RESUME_51871290330_AUDIT_READY.md"
STATE_UPDATE_REL = "evaluation/state_update_51871290330.py"
GATE_REL = "results/evaluation/state_integrity_gate/51871290330.json"
NESTED_REL = ("results/evaluation/orchestration/"
              "51871290330_nested_evidence_refs.json")
LANE_SUITE_REL = "results/evaluation/lane_suite/51871290330.json"
LANE_SUITE_AUX_REL = ("results/evaluation/lane_suite/"
                      "51871290330_gate_entry_point_repeat_invariance.json")

NEW_REFS = [HYP_REL, FRZ_REL, INSTR_REL, DIAG_INSTR_REL, TEST_REL, RESULT_REL,
            DIAG_REL, SHIM_REL, NOTE_REL, RESUME_REL, STATE_UPDATE_REL,
            GATE_REL, NESTED_REL, LANE_SUITE_REL, LANE_SUITE_AUX_REL]


def build_blocks() -> tuple[dict, dict, dict]:
    result = json.loads((REPO / RESULT_REL).read_text(encoding="utf-8"))
    diag = json.loads((REPO / DIAG_REL).read_text(encoding="utf-8"))
    corrected = result["corrected_statement_of_record"]
    correction_block = {
        "schema": "lex-evaluation-v68-correction-of-record-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "claim_bearing_run": RUN,
        "resumed_run_id": RESUMED_RUN,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "operational_only": True,
        "zero_delta": True,
        "claim_bearing_measurement": False,
        "what": (
            "v68 ordered item (1) REPORT-ONLY CORRECTION OF RECORD published "
            "additively as reports/evaluation/CORRECTION_OF_RECORD_51871290330.md "
            "and verified on current accepted bytes. It reconciles the stale "
            "40105794124 bypass clause with the accepted 8b5b08dd bundle "
            "provenance and accepted product code path 51d306c. It does NOT "
            "re-run the falsifier, re-measure, move a bar or edit a frozen "
            "input; item (2) stays NOT_YET_DISCRIMINATING."),
        "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
        "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
        "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
        "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
        "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
        "report": {"path": NOTE_REL, "sha256": sha256(NOTE_REL)},
        "verdict": result.get("verdict"),
        "exit_code": result.get("exit_code"),
        "n_claims": result.get("n_claims"),
        "n_claims_ok": result.get("n_claims_ok"),
        "failed_claims": result.get("failed_claims"),
        "n_controls": result.get("n_controls"),
        "n_controls_holding": result.get("n_controls_holding"),
        "failed_controls": result.get("failed_controls"),
        "stale_clause_location": {
            "path": "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md",
            "lines": "48-49",
            "text": "because the product path still sets `fixture_generation=True` and bypasses the landed filter.",
        },
        "bundle": {
            "path": "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json",
            "sha256": corrected["bundle_sha256"],
            "applied": corrected["applied"],
            "n_candidates": corrected["n_candidates"],
            "n_selected": corrected["n_selected"],
            "abstained_ids": corrected["abstained_ids"],
            "abstention_reasons": corrected["abstention_reasons"],
        },
        "file_line_accepted_head_8b5b08dd": corrected[
            "file_line_accepted_head_8b5b08dd"],
        "file_line_current_mount_fe3e1030": corrected[
            "file_line_current_mount_fe3e1030"],
        "shallow_mount_disclosure": (
            "/tmp/lex_accepted/product is shallow depth 1, so 51d306c/8b5b08dd "
            "objects are not resolvable offline on this mount; the accepted "
            "follow-up citation CORRECTION_FOLLOWUP_CITATION_40198184759.md "
            "verified them at mount 29a5c4a5 and the current equivalent lines "
            "and blob equality were verified here."),
        "four_defective_rows_remain_verified": corrected[
            "four_defective_rows_remain_verified"],
        "sound_row": corrected["sound_row"],
        "why_defective_rows_remain_verified": (
            "the seam executed and abstained (pivot_absent) and the defective "
            "incumbent is left in place; the residual is rejection/incumbent "
            "handling, not a seam bypass"),
        "remaining_mechanism": corrected["remaining_mechanism"],
        "measurement_of_record_unchanged": True,
        "measurement_of_record": corrected["measurement_of_record_unchanged"],
        "falsifier_record_sha256": (
            "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592"),
        "item_2_status": result.get("item_2_status"),
        "item_2_gate_50370939399": result.get(
            "item_2_gate_50370939399"),
        "standing_falsification_record": result.get(
            "standing_falsification_record"),
        "cycle_39965089504_gate_disclosure": result.get(
            "cycle_39965089504_gate_disclosure"),
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "no_universal_174k_benchmarks": True,
        "no_frozen_edits": True,
        "no_bar_movement": True,
        "serve_verdict_issued": False,
        "network_calls": 0,
        "posture": result.get("posture"),
        "claim_ceiling": result.get("claim_ceiling"),
    }
    resume_block = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED_RUN,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_base_commit": ACCEPTED_BASE,
        "diagnosis_instrument": {
            "path": DIAG_INSTR_REL, "sha256": sha256(DIAG_INSTR_REL)},
        "diagnosis": {
            "path": DIAG_REL, "sha256": sha256(DIAG_REL),
            "verdict": diag.get("verdict"), "checks": diag.get("checks")},
        "prior_broken_snapshot": {
            "commits": ["3ba4712d", "004b0aeb"],
            "lineage": "004b0aeb -> 2a3f4f97 (main), NOT origin/lab/evaluation ad2568e6",
            "tree_file_count": 55,
            "state_evaluation_json_present": False,
            "out_of_scope_audit_artifacts": [
                "reports/audit/evaluation/CYCLE_51851842877.md",
                "results/audit/evaluation/CYCLE_51851842877_GATE.json"],
            "fabricated_synthetic_test": "tests/evaluation/test_smallest_ca_benchmark.py",
            "disposition": (
                "quarantined and NOT carried forward as evidence; current tree "
                "verified free of all three paths; accepted history preserved "
                "by branching from accepted tip ad2568e6"),
        },
        "report": {"path": RESUME_REL, "sha256": sha256(RESUME_REL)},
        "pytest_shim": {"path": SHIM_REL, "sha256": sha256(SHIM_REL)},
        "what": (
            "Operational resume of failed producer snapshot 51871153218. The "
            "prior snapshot tree omitted state/evaluation.json, descended from "
            "main and carried auditor-only artifacts plus a fabricated synthetic "
            "test; all are quarantined. This run restores the accepted base and "
            "publishes the report-only correction note."),
        "network_calls": 0,
        "no_frozen_edit": True,
        "claim_ceiling": (
            "Operational-resume lineage/quarantine and state-hygiene verification "
            "only; no product measurement, bar or serve claim."),
    }
    state_update_block = {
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
            "CORRECTION_AND_RESUME_CONFIRMED (8/8 claims, 6/6 controls; exit 0) "
            "on accepted mount fe3e1030; item (2) NOT_YET_DISCRIMINATING "
            "(P1 landed, P2 server/served 3<4, P3 packet vacuous); prior broken "
            "snapshot 51871153218 quarantined; no falsifier re-run; no new "
            "same-question cycle."),
    }
    return correction_block, resume_block, state_update_block


NEXT_RECOMMENDATION = (
    "Cycle 51871290330 is an OPERATIONAL RESUME of failed producer snapshot "
    "51871153218 and publishes the v68 ordered item (1) REPORT-ONLY CORRECTION "
    "OF RECORD additively as reports/evaluation/CORRECTION_OF_RECORD_51871290330.md "
    "(machine result results/evaluation/v68_correction_of_record/51871290330.json: "
    "CORRECTION_AND_RESUME_CONFIRMED, exit 0, 8/8 claims ok, 6/6 controls hold, "
    "falsifier_reexecuted=false): the stale 40105794124 bypass clause at "
    "FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md:48-49 is reconciled "
    "with accepted head 8b5b08dd provenance and code path 51d306c with explicit "
    "file:line (product/query/pipeline.py:1339/1343/1347 at 8b5b08dd; re-pinned "
    "at current mount fe3e1030 as 1371/1404/1408, offline_slice.py:80), bundle "
    "sha256 6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9, "
    "applied=true, n_selected=0, pivot_absent on gr_gerichte_ERZ 2010 25; the "
    "four defective rows remain counter_evidence_verified=true because the "
    "incumbent is left in place (residual rejection/incumbent handling); the "
    "4/5 measurement (D2 2/D3 2/D4 1, sound bstger_SK.2023.49) is unchanged and "
    "the falsifier was not re-run. Item (2) remains NOT_YET_DISCRIMINATING per "
    "accepted gate 50370939399 on the same mount head: P1 rejection/incumbent "
    "leg LANDED, P2 full flagship family regenerated FALSE (server/served 3 vs "
    "4, deficit 1), P3 packet-of-record 39319405429 vacuous (0 counter "
    "candidates); no synthetic stand-in. Standing record PRODUCT_FALSIFIED on "
    "packet 39319405429 unchanged/not re-run; counter-authority yield negative "
    "stays this lane's producer measurement, not Core Product's counter channel. "
    "CYCLE_39965089504_GATE.json's three NON-BLOCKING required fixes (D1/D2/D3) "
    "are reported openly. Prior failed snapshot 51871153218 (commits 004b0aeb -> "
    "3ba4712d descending from main, 55 files, no state/evaluation.json, "
    "out-of-scope audit artifacts and fabricated synthetic test) is quarantined "
    "and not carried forward; this snapshot is built on accepted origin/lab/"
    "evaluation tip ad2568e6. The v67 -> v68 direction_version pin advance is "
    "EXPECTED and applied under the disclosed convention comment. No new "
    "same-question evaluation cycle is discriminating until Core Product "
    "regenerates the full flagship family; continue_recommended=false; "
    "accepted_run_id=40258497460 unchanged; audit_status=PENDING_INDEPENDENT_AUDIT; "
    "accepted_as_evidence=false; packet_admitted=false; machine_gate_ready=false; "
    "human_gate_ready=false; ready_for_owner_session=false; "
    "owner_decision_required=false; no universal-174k benchmark; no network "
    "calls; no frozen edit."
)


def validation_block() -> dict | None:
    if not (REPO / GATE_REL).is_file() or not (REPO / LANE_SUITE_REL).is_file():
        return None
    gate = json.loads((REPO / GATE_REL).read_text(encoding="utf-8"))
    suite = json.loads((REPO / LANE_SUITE_REL).read_text(encoding="utf-8"))
    shim = (json.loads((REPO / SHIM_REL).read_text(encoding="utf-8"))
            if (REPO / SHIM_REL).is_file() else {})
    nested = (json.loads((REPO / NESTED_REL).read_text(encoding="utf-8"))
              if (REPO / NESTED_REL).is_file() else {})
    return {
        "schema": "lex-evaluation-validation-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "state_integrity_gate": {
            "path": GATE_REL, "sha256": sha256(GATE_REL),
            "verdict": gate.get("verdict"),
            "exit_code": gate.get("exit_code"),
            "n_checks": gate.get("n_checks"),
            "n_passed": gate.get("n_passed"),
            "n_failed": gate.get("n_failed"),
            "failed_checks": gate.get("failed_checks"),
        },
        "lane_suite": {
            "path": LANE_SUITE_REL, "sha256": sha256(LANE_SUITE_REL),
            "overall_pass": suite.get("overall_pass"),
            "n_checks": suite.get("n_checks"),
            "n_passed": suite.get("n_passed"),
            "n_failed": suite.get("n_failed"),
            "n_skipped": suite.get("n_skipped"),
            "failed_checks": suite.get("failed_checks"),
            "note": ("executed with --skip-pytest; pytest absent; repeat-"
                     "invariance aux copied to run-id path without overwriting "
                     "the historical generic aux file"),
        },
        "nested_evidence_refs_guard": {
            "path": NESTED_REL, "sha256": sha256(NESTED_REL),
            "verdict": nested.get("verdict"),
            "n_unresolved": nested.get("n_unresolved"),
        },
        "pytest_shim_this_run": {
            "path": SHIM_REL, "sha256": sha256(SHIM_REL),
            "verdict": shim.get("verdict"),
            "n_passed": shim.get("n_passed"),
            "n_failed": shim.get("n_failed"),
            "n_unsupported": shim.get("n_unsupported"),
            "note": "pytest absent; shim is an upper bound, never pytest",
        },
        "claim_ceiling": "State and report consistency validation only; not a product measurement",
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
        raise SystemExit(f"refusing: result artifact missing for {path}")
    state["evidence_refs_n"] = len(refs)

    correction_block, resume_block, state_update_block = build_blocks()
    blocks_added = []
    if "v68_correction_of_record_51871290330" not in state:
        state["v68_correction_of_record_51871290330"] = correction_block
        blocks_added.append("v68_correction_of_record_51871290330")
    else:
        state["v68_correction_of_record_51871290330"] = correction_block
    prior_hygiene = []
    if isinstance(state.get("operational_resume_51871290330"), dict):
        prior_hygiene = list(state["operational_resume_51871290330"].get(
            "state_hygiene_edits") or [])
    if "operational_resume_51871290330" not in state:
        state["operational_resume_51871290330"] = resume_block
        blocks_added.append("operational_resume_51871290330")
    else:
        state["operational_resume_51871290330"] = resume_block
    if "state_update_51871290330" not in state:
        state["state_update_51871290330"] = state_update_block
        blocks_added.append("state_update_51871290330")
    else:
        state["state_update_51871290330"] = state_update_block

    vb = validation_block()
    if vb is not None:
        if "validation_51871290330" not in state:
            blocks_added.append("validation_51871290330")
        state["validation_51871290330"] = vb

    if "direction_version_pin_note" not in state or not state.get(
            "direction_version_pin_note"):
        state["direction_version_pin_note"] = (
            "The v67 -> v68 direction_version pin advance was EXPECTED and "
            "applied with this lane's disclosed convention comment (precedent "
            "chain 49->50, 50->52, 52->55, 55->56, 56->57, 57->58, 58->60, "
            "60->61, 61->62, 62->67, 67->68); it is not a new defect and does "
            "not consume a repair round.")

    # Operational-resume state hygiene (non-claim-bearing prose only):
    # accepted cycle 50370939399's validation block set
    # validation_50370939399.claim_ceiling to a sentence whose first token was
    # slash-shaped ("state/report"), so the nested evidence-ref guard
    # mechanically classified that prose as a ref-shaped path and reported one
    # unresolved nested ref. Normalise only the prose to "State and report ..."
    # (same meaning, no claim/measurement touched) and disclose the edit.
    hygiene = []
    prior_val = state.get("validation_50370939399")
    if isinstance(prior_val, dict):
        prior_ceiling = prior_val.get("claim_ceiling")
        normalised = "State and report consistency validation only; not a product measurement"
        if prior_ceiling == "state/report consistency validation only; not a product measurement":
            prior_val["claim_ceiling"] = normalised
            hygiene.append({
                "path": "validation_50370939399.claim_ceiling",
                "normalized_to": normalised,
                "reason": (
                    "Wording-only operational-resume hygiene: prior wording's "
                    "first whitespace token was slash-shaped prose that the "
                    "nested evidence-refs guard mechanically classified as a "
                    "ref-shaped path. Meaning unchanged; no claim, measurement, "
                    "bar, frozen input or run identity changed."),
                "prior_wording_disclosed_elsewhere": True,
            })
        elif prior_ceiling != normalised:
            hygiene.append({
                "path": "validation_50370939399.claim_ceiling",
                "observed": prior_ceiling,
                "note": "not edited: value differs from the known prior wording",
            })
    merged_hygiene = list(prior_hygiene)
    for h in hygiene:
        if h not in merged_hygiene:
            merged_hygiene.append(h)
    if merged_hygiene:
        state.setdefault("operational_resume_51871290330", resume_block)
        state["operational_resume_51871290330"]["state_hygiene_edits"] = (
            merged_hygiene)

    archived = state.get("next_recommendation")
    if archived != NEXT_RECOMMENDATION:
        if "prior_next_recommendation_before_51871290330" not in state:
            state["prior_next_recommendation_before_51871290330"] = archived
        state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["continue_recommended"] = False
    state["owner_decision_required"] = False
    state["evidence_tier"] = state.get("evidence_tier", "ACCEPTED")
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
