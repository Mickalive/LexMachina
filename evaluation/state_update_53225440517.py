#!/usr/bin/env python3
"""Additive state update for operational-resume run 53225440517.

Resumes the persisted producer snapshot of run 53224933813 (commit 026a51d6).

Contract (same as prior state-update scripts):
  * appends refs to BOTH state files, each only once its file exists on disk,
    so every evidence_ref resolves; re-derives evidence_refs_n;
  * syncs the lane mirror (which the snapshot left stale at 50370939399),
    repairing state_integrity_gate's sole failure root_lane_parity@both;
  * adds operational-resume blocks for this run additively; removes no key,
    no ref and no prior block;
  * keeps accepted_run_id=40258497460 and direction_version=68 unchanged;
  * keeps audit_status / current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT
    and accepted_as_evidence=false (snapshot remains pending independent audit);
  * archives the prior next_recommendation verbatim.

Idempotent. Run after the verification artifacts exist; run again after the
first state-integrity gate writes its output so the validation block is added.

Run: python evaluation/state_update_53225440517.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 53225440517
RESUMED_RUN = 53224933813
ACCEPTED_RUN_ID = 40258497460
DIRECTION_VERSION = 68
SNAPSHOT_COMMIT = "026a51d6b931bfecbcbf068f66059cb4b952d46d"
SNAPSHOT_PARENT_COMMIT = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"

OUT_REL = "results/evaluation/operational_resume_53225440517"


def sha256_rel(rel: str | None) -> str | None:
    if not rel:
        return None
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = "evaluation/OPERATIONAL_RESUME_53225440517_HYPOTHESIS_V1.json"
FRZ1_REL = "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1.json"
FRZ1_1_REL = "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1_1_AMENDMENT.json"
FRZ2_REL = "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V2.json"
FRZ1_2_REL = "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1_2_AMENDMENT.json"
FRZ3_REL = "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V3.json"
INSTR_REL = "evaluation/operational_resume_53225440517.py"
TEST_REL = "tests/evaluation/test_operational_resume_53225440517.py"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_53225440517.py"
STATE_UPDATE_REL = "evaluation/state_update_53225440517.py"
CORRECTION_MD_REL = "reports/evaluation/CORRECTION_OF_RECORD_53224933813.md"
REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_53225440517_AUDIT_READY.md"

SNAP_WRAPPER_REL = "results/evaluation/minimal_ca_falsify_benchmark/53224933813.json"
SNAP_ENGINE_REL = "results/evaluation/minimal_ca_falsify_benchmark/53224933813_engine_mapping_free_recall_falsifier.json"
SNAP_REPORT_REL = "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md"
COMPARISON_REL = f"{OUT_REL}/benchmark_replay_comparison_53225440517.json"
DIAGNOSIS_REL = f"{OUT_REL}/diagnosis_53224933813.json"
DELIV_REL = f"{OUT_REL}/deliverable_verification_53225440517.json"
CORRECTION_JSON_REL = f"{OUT_REL}/correction_of_record_53224933813.json"
ITEM2_REL = f"{OUT_REL}/item2_precondition_check_53225440517.json"
SUMMARY_REL = f"{OUT_REL}/summary_53225440517.json"
REPLAY_RECORD_REL = f"{OUT_REL}/replay/53225440517.json"
REPLAY_ENGINE_REL = f"{OUT_REL}/replay/53225440517_engine_mapping_free_recall_falsifier.json"
REPLAY_REPORT_REL = f"{OUT_REL}/replay/RETRIEVAL_CA_BENCHMARK_53225440517.md"
PRE_GATE_REL = f"{OUT_REL}/pre_state_integrity_gate.json"
SCOPE_REPRO_REL = f"{OUT_REL}/write_scope_repro_53224933813.json"
FIRST_FAIL_REL = f"{OUT_REL}/_first_execution_before_amendment/first_execution_failure_record.json"
SECOND_FAIL_REL = f"{OUT_REL}/_second_execution_before_amendment/first_execution_failure_record.json"
LANE_SUITE_REL = "results/evaluation/lane_suite/53225440517.json"
LANE_SUITE_AUX_REL = "results/evaluation/lane_suite/53225440517_gate_entry_point_repeat_invariance.json"
REUSED_FIRST_FAIL_REL = f"{OUT_REL}/_reused_tests_first_before_md_fix/first_run_record.json"
REUSE_REL = "results/evaluation/orchestration/53225440517_reused_tests_multiling_prov.json"
ML_SHIM_REL = "results/evaluation/orchestration/53225440517_multiling_prov_pytest_shim.json"
FM_SHIM_REL = "results/evaluation/orchestration/53225440517_fast_mvp_pytest_shim.json"
REEXEC_REL = "results/evaluation/disclosure_provenance_crosscheck/53225440517_local_reexec.json"
NESTED_REL = "results/evaluation/orchestration/53225440517_nested_evidence_refs.json"
GATE_REL = "results/evaluation/state_integrity_gate/53225440517.json"
SCOPE_FINAL_REL = f"{OUT_REL}/write_scope_53225440517.json"

NEW_REFS = [
    HYP_REL, FRZ1_REL, FRZ1_1_REL, FRZ2_REL, FRZ1_2_REL, FRZ3_REL,
    INSTR_REL, TEST_REL, REUSE_RUNNER_REL, STATE_UPDATE_REL,
    CORRECTION_MD_REL, REPORT_REL,
    SNAP_WRAPPER_REL, SNAP_ENGINE_REL, SNAP_REPORT_REL,
    COMPARISON_REL, DIAGNOSIS_REL, DELIV_REL, CORRECTION_JSON_REL,
    ITEM2_REL, SUMMARY_REL, PRE_GATE_REL, SCOPE_REPRO_REL,
    FIRST_FAIL_REL, SECOND_FAIL_REL,
    REPLAY_RECORD_REL, REPLAY_ENGINE_REL, REPLAY_REPORT_REL,
    LANE_SUITE_REL, LANE_SUITE_AUX_REL, REUSED_FIRST_FAIL_REL,
    REUSE_REL, ML_SHIM_REL, FM_SHIM_REL, REEXEC_REL,
    NESTED_REL, GATE_REL, SCOPE_FINAL_REL,
]

NEXT_RECOMMENDATION = (
    "OPERATIONAL RESUME 53225440517 from the persisted producer snapshot of "
    "run 53224933813 (commit 026a51d6, parent ad2568e6). ORIGINATING FAILURE: "
    "run 53224933813's producer team job succeeded end to end (lane cycle, "
    "state validation, junk clean, write-scope enforcement, snapshot "
    "persistence) and its audit job failed at step 5 'Independent audit' after "
    "16s (2027-01-02T00:50:01Z -> 00:50:17Z); steps 6-7 and integrate were "
    "skipped and no audit branch or gate exists, so the run issued no verdict. "
    "Job logs are HTTP 403 unauthenticated, so the exact mechanism is "
    "UNDETERMINED: classified ORCHESTRATION_AUDIT_JOB_FAILURE_MECHANISM_"
    "UNDETERMINED, not producer, product, write-scope or work-quantum failure. "
    "SNAPSHOT DISPOSITION: all snapshot artifacts are preserved byte-identical. "
    "The committed ENGINE record 53224933813_engine_mapping_free_recall_"
    "falsifier.json is valid (39 keys, PRODUCT_FALSIFIED, packet 39319405429, "
    "3 questions, 18 gates 11/4/3, input_drift empty, mount head dfd1d947) and "
    "is the measurement of record; a post-freeze verification replay in this "
    "run reproduced it on every field except run_id, generated_at_utc and the "
    "numeric_environment platform string. The committed WRAPPER record "
    "53224933813.json is NOT a conformant 48-key wrapper output: it is a "
    "34-key lossy projection (17 wrapper-contract fields absent, 3 non-schema "
    "keys added, failed_gates reduced to bare strings, per_question row shape "
    "changed). The snapshot report's claim 'full provenance layer restored, "
    "audit F5' is unsupported by that wrapper record; a correction-of-record "
    "(reports/evaluation/CORRECTION_OF_RECORD_53224933813.md + machine record) "
    "documents this append-only. The snapshot had updated root "
    "state/evaluation.json (github_run 53224933813, 442 refs) but left "
    "evaluation/state/evaluation.json stale (50370939399, 346 refs), so "
    "state_integrity_gate failed solely root_lane_parity@both; this resume "
    "syncs both files additively to 53225440517 (all refs resolve; gate "
    "ALL_CHECKS_PASS after the update). TWO POST-FREEZE CODE FIXES were "
    "disclosed before any outcome-dependent verdict and preserved append-only: "
    "a check() kwarg collision in the first execution and a per_question "
    "schema-comparison assumption in the second; freeze V1/V2 and both "
    "amendment records are preserved and V3 pins the corrected instrument. "
    "V68 ORDERED WORK: item (1) report-only bypass-clause correction was "
    "already done before this snapshot; item (2) conditional re-measure is NOT "
    "EXECUTED because preconditions remain unmet on the current mount "
    "dfd1d947: P1 rejection/incumbent leg LANDED=true, P2 full flagship family "
    "regenerated=false (server/served post-repair 3 < frozen 4, deficit 1; "
    "inventory 52), P3 packet-of-record 39319405429 non-vacuous=false (0 "
    "scored counter candidates across de/fr/it 182/185/179 decisions). The "
    "frozen decision rule therefore returns NOT_YET_DISCRIMINATING; no "
    "synthetic stand-in was substituted and the standing falsification was NOT "
    "re-run as new claim-bearing evidence. The standing falsification record "
    "PRODUCT_FALSIFIED on packet 39319405429 is unchanged; no new "
    "same-question cycle, no bar movement, no frozen edit, no universal-174k "
    "rerun, no packet admission and no serve verdict. POSTURE: "
    "accepted_run_id=40258497460 (unchanged); direction_version=68; "
    "audit_status=PENDING_INDEPENDENT_AUDIT; accepted_as_evidence=false; "
    "continue_recommended=false; packet_admitted=false; machine_gate_ready="
    "false; human_gate_ready=false; ready_for_owner_session=false; "
    "owner_decision_required=false. The snapshot is audit-ready pending "
    "independent audit; next action belongs to the independent auditor."
)


def _load(rel: str):
    p = REPO / rel
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def validation_block() -> dict | None:
    if not (REPO / GATE_REL).is_file() or not (REPO / LANE_SUITE_REL).is_file():
        return None
    gate = _load(GATE_REL) or {}
    suite = _load(LANE_SUITE_REL) or {}
    reuse = _load(REUSE_REL) or {}
    nested = _load(NESTED_REL) or {}
    comp = _load(COMPARISON_REL) or {}
    diag = _load(DIAGNOSIS_REL) or {}
    deliv = _load(DELIV_REL) or {}
    item2 = _load(ITEM2_REL) or {}
    return {
        "schema": "lex-evaluation-validation-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": DIRECTION_VERSION,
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
            "note": ("executed with --skip-pytest; pytest-absent suites are "
                     "covered separately by the reused-tests shim artifact"),
        },
        "reused_tests": {
            "path": REUSE_REL,
            "totals": reuse.get("totals"),
            "shim_records": [ML_SHIM_REL, FM_SHIM_REL],
            "disclosure_clobber_restore": reuse.get("disclosure_clobber_restore"),
            "note": ("no_pytest_runner shim: counts are an UPPER BOUND and "
                     "unsupported constructs are NOT-RUN, never passed"),
        },
        "nested_evidence_refs_guard": {
            "path": NESTED_REL,
            "verdict": nested.get("verdict"),
            "n_unresolved": nested.get("n_unresolved"),
            "unresolved_json_paths": [
                u.get("json_path") for u in (nested.get("unresolved") or [])
                if isinstance(u, dict)],
            "note": ("the only unresolved item is a pre-existing prose phrase "
                     "containing a slash inside the historical block "
                     "validation_50370939399.claim_ceiling; it is a false "
                     "positive of the ref-shaped-string walker, not a missing "
                     "artifact, and the historical block was not edited. "
                     "Raw token/value text is intentionally not copied here "
                     "to avoid recursively creating a ref-shaped string."),
        },
        "operational_resume_verdicts": {
            "diagnosis": diag.get("verdict"),
            "diagnosis_failure_class": diag.get("failure_class"),
            "replay_comparison": comp.get("verdict"),
            "deliverable_verification": deliv.get("verdict"),
            "item2_status": item2.get("status"),
        },
        "write_scope": {
            "path": SCOPE_FINAL_REL,
            "verdict": {
                k: v for k, v in
                (((_load(SCOPE_FINAL_REL) or {}).get("verdict")) or {}).items()
                if k in ("verdict", "scope_clean", "n_entries", "n_bad",
                         "bad_paths", "junk_dropped")
            },
        },
        "claim_ceiling": (
            "state and report consistency validation only; not a product "
            "measurement"),
    }


def main_block() -> dict:
    diag = _load(DIAGNOSIS_REL) or {}
    comp = _load(COMPARISON_REL) or {}
    deliv = _load(DELIV_REL) or {}
    item2 = _load(ITEM2_REL) or {}
    corr = _load(CORRECTION_JSON_REL) or {}
    return {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED_RUN,
        "claim_bearing_run": RUN,
        "operational_only": True,
        "zero_delta": True,
        "claim_bearing_measurement": False,
        "direction_version": DIRECTION_VERSION,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "resume_status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "snapshot_parent_commit": SNAPSHOT_PARENT_COMMIT,
        "snapshot_preserved": [
            {"path": SNAP_WRAPPER_REL, "sha256": sha256_rel(SNAP_WRAPPER_REL)},
            {"path": SNAP_ENGINE_REL, "sha256": sha256_rel(SNAP_ENGINE_REL)},
            {"path": SNAP_REPORT_REL, "sha256": sha256_rel(SNAP_REPORT_REL)},
        ],
        "hypothesis": {"path": HYP_REL, "sha256": sha256_rel(HYP_REL)},
        "freeze_records": [
            {"path": rel, "sha256": sha256_rel(rel)}
            for rel in (FRZ1_REL, FRZ1_1_REL, FRZ2_REL, FRZ1_2_REL, FRZ3_REL)
        ],
        "instrument": {"path": INSTR_REL, "sha256": sha256_rel(INSTR_REL)},
        "contract_test": {"path": TEST_REL, "sha256": sha256_rel(TEST_REL)},
        "diagnosis": {
            "path": DIAGNOSIS_REL,
            "sha256": sha256_rel(DIAGNOSIS_REL),
            "verdict": diag.get("verdict"),
            "failure_class": diag.get("failure_class"),
            "n_checks": diag.get("n_checks"),
            "n_failed": diag.get("n_failed"),
            "audit_step_seconds": (diag.get("step_durations_seconds") or {})
            .get("audit_independent_audit"),
        },
        "replay_verification": {
            "path": COMPARISON_REL,
            "sha256": sha256_rel(COMPARISON_REL),
            "verdict": comp.get("verdict"),
            "n_checks": comp.get("n_checks"),
            "n_failed": comp.get("n_failed"),
            "engine_record_reproduced_modulo_env": (
                "engine_records_identical_modulo_run_clock_environment"
                in {c.get("check") for c in (comp.get("checks") or [])
                    if c.get("passed")}),
            "missing_wrapper_fields": comp.get("missing_wrapper_fields"),
            "extra_snapshot_wrapper_fields": comp.get("extra_snapshot_wrapper_fields"),
            "claim_ceiling": comp.get("claim_ceiling"),
        },
        "deliverable_verification": {
            "path": DELIV_REL,
            "sha256": sha256_rel(DELIV_REL),
            "verdict": deliv.get("verdict"),
            "n_checks": deliv.get("n_checks"),
            "n_failed": deliv.get("n_failed"),
        },
        "correction_of_record": {
            "machine_record": {"path": CORRECTION_JSON_REL,
                               "sha256": sha256_rel(CORRECTION_JSON_REL)},
            "report": {"path": CORRECTION_MD_REL,
                       "sha256": sha256_rel(CORRECTION_MD_REL)},
            "finding_ids": [f.get("id") for f in (corr.get("findings") or [])],
            "measurement_unchanged": corr.get("measurement_unchanged"),
        },
        "v68_item2_precondition_check": {
            "path": ITEM2_REL,
            "sha256": sha256_rel(ITEM2_REL),
            "status": item2.get("status"),
            "mount_head": item2.get("mount_head"),
            "P1_rejection_incumbent_leg_landed": item2.get("P1_rejection_incumbent_leg_landed"),
            "P2_full_flagship_family_regenerated": item2.get("P2_full_flagship_family_regenerated"),
            "P3_packet_of_record_non_vacuous": item2.get("P3_packet_of_record_non_vacuous"),
            "execute_item2": item2.get("execute_item2"),
            "deficit_roles": item2.get("deficit_roles"),
            "packet_of_record": item2.get("packet_of_record"),
            "no_standing_falsification_rerun_by_this_check": True,
            "no_scoring_or_classification": True,
        },
        "standing_falsification": {
            "verdict": "PRODUCT_FALSIFIED",
            "packet": "39319405429",
            "n_questions_measured": 3,
            "n_gates": 18,
            "n_passed": 11,
            "n_failed": 4,
            "n_reported": 3,
            "product_mount_head": "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f",
            "engine_record": SNAP_ENGINE_REL,
            "unchanged": True,
            "not_rerun_as_new_claim_by_this_resume": True,
        },
        "no_new_same_question_cycle": True,
        "no_bar_movement": True,
        "no_frozen_edit": True,
        "no_174k_benchmark_rerun": True,
        "no_packet_admission": True,
        "no_serve_verdict": True,
        "prior_next_recommendation_archived_key": f"prior_next_recommendation_{RUN}",
        "post_freeze_disclosures": [
            {"kind": "code_fix",
             "record": FRZ1_1_REL,
             "first_execution_record": FIRST_FAIL_REL},
            {"kind": "code_fix",
             "record": FRZ1_2_REL,
             "second_execution_record": SECOND_FAIL_REL},
            {"kind": "narrative_count_correction",
             "detail": ("hypothesis H2 said 'missing 14'; measured exact diff is "
                        "17 missing wrapper fields + 3 extra non-schema keys")},
        ],
        "claim_ceiling": (
            "Operational-resume diagnosis, append-only correction-of-record, "
            "verification replay of already-committed bytes, and additive "
            "state-hygiene repair ONLY. No new product measurement, no "
            "same-question cycle, no bar movement, no frozen edit, no packet "
            "admission, no serve verdict and no universal-174k benchmark."),
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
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
    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    mb = main_block()
    if state.get("operational_resume_53225440517") != mb:
        state["operational_resume_53225440517"] = mb
        blocks_added.append("operational_resume_53225440517")

    vb = validation_block()
    if vb is not None and state.get("validation_53225440517") != vb:
        state["validation_53225440517"] = vb
        blocks_added.append("validation_53225440517")

    su = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED_RUN,
        "claim_bearing_run": RUN,
        "operational_only": True,
        "zero_delta": True,
        "direction_version": DIRECTION_VERSION,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "github_run": RUN,
        "proposed_run_id": RUN,
        "cycle_status": "COMPLETE",
        "continue_recommended": False,
        "next_recommendation_summary": (
            "Operational resume of snapshot 53224933813: failure class "
            "ORCHESTRATION_AUDIT_JOB_FAILURE_MECHANISM_UNDETERMINED; engine "
            "record valid and replayed; wrapper projection nonconformant; "
            "correction-of-record appended; lane state sync repairs "
            "root_lane_parity; v68 item (2) NOT_YET_DISCRIMINATING (P1 true, "
            "P2 false server/served 3<4, P3 false packet vacuous); standing "
            "PRODUCT_FALSIFIED unchanged; audit pending."),
    }
    if state.get("state_update_53225440517") != su:
        state["state_update_53225440517"] = su
        blocks_added.append("state_update_53225440517")

    archived_key = f"prior_next_recommendation_{RUN}"
    if archived_key not in state and isinstance(state.get("next_recommendation"), str):
        state[archived_key] = state["next_recommendation"]
    state["next_recommendation"] = NEXT_RECOMMENDATION
    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["continue_recommended"] = False
    state["operational_resume_of"] = RESUMED_RUN
    # preserve accepted_run_id and direction_version exactly
    state["accepted_run_id"] = ACCEPTED_RUN_ID
    state["direction_version"] = DIRECTION_VERSION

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
