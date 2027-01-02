#!/usr/bin/env python3
"""Additive state update for operational-resume run 53231795446.

Appends this run's artifacts to BOTH lane state files (state/evaluation.json and
evaluation/state/evaluation.json), refreshes this run's own digest fields and
validation summary, archives the prior next_recommendation, and writes
state_delta_53231795446.json proving the advance is additive (no prior key,
ref or block removed; accepted_run_id/direction_version/posture unchanged).

Idempotent. No historical block is edited or deleted.
Run: python3 evaluation/state_update_53231795446.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"
RUN = 53231795446
RESUMED_RUN = 53229679985
SNAPSHOT_COMMIT = "d1cb3dc5a37f14e5a500f0ed64af734fce8d2f3e"
ACCEPTED_RUN_ID = 40258497460
DIRECTION_VERSION = 68

OUT_REL = "results/evaluation/operational_resume_53231795446"
HYP_REL = "evaluation/OPERATIONAL_RESUME_53231795446_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/OPERATIONAL_RESUME_53231795446_FREEZE_V1.json"
INSTR_REL = "evaluation/operational_resume_53231795446.py"
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_53231795446.py"
STATE_UPDATE_REL = "evaluation/state_update_53231795446.py"
TEST_REL = "tests/evaluation/test_operational_resume_53231795446.py"
REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_53231795446_AUDIT_READY.md"

DIAG_REL = f"{OUT_REL}/diagnosis_53229679985.json"
SNAP_REL = f"{OUT_REL}/snapshot_integrity_53231795446.json"
DELIV_REL = f"{OUT_REL}/deliverable_verification_53231795446.json"
REPLAY_REL = f"{OUT_REL}/precondition_gate_replay_53229679985.json"
CMDS_REL = f"{OUT_REL}/command_runtimes_53231795446.json"
REUSE_REL = f"{OUT_REL}/reused_tests_53231795446.json"
PYTEST_NEW_REL = f"{OUT_REL}/pytest_operational_resume_53231795446.json"
LANE_SUITE_REL = f"{OUT_REL}/lane_suite_53231795446.json"
GATE_REL = f"{OUT_REL}/state_integrity_gate_53231795446.json"
GATE_FINAL_REL = f"{OUT_REL}/state_integrity_gate_53231795446_final.json"
WS_REL = f"{OUT_REL}/write_scope_53231795446.json"
WS_FINAL_REL = f"{OUT_REL}/write_scope_53231795446_final.json"
NESTED_REL = f"{OUT_REL}/nested_refs/53231795446_nested_evidence_refs.json"
NESTED_FINAL_REL = f"{OUT_REL}/nested_refs_final/53231795446_nested_evidence_refs.json"
SUMMARY_REL = f"{OUT_REL}/summary_53231795446.json"
INDEX_REL = f"{OUT_REL}/AUDIT_INDEX_53231795446.json"
DELTA_REL = f"{OUT_REL}/state_delta_53231795446.json"
PROBE_REL = f"{OUT_REL}/audit_ref_probe_53229679985.json"
GUARD_PRE_COPY_REL = f"{OUT_REL}/guard_hygiene/nested_evidence_refs_guard_pre_53231795446.py"
GUARD_CHANGE_REL = f"{OUT_REL}/guard_hygiene/nested_evidence_refs_guard_change.json"
NESTED_PRE_HYGIENE_REL = (
    f"{OUT_REL}/nested_refs/53231795446_nested_evidence_refs_pre_guard_hygiene.json")
API_RELS = [
    f"{OUT_REL}/api/run_53229679985_api.json",
    f"{OUT_REL}/api/jobs_53229679985_api.json",
    f"{OUT_REL}/api/annotations_164846007177_api.json",
    f"{OUT_REL}/api/logs_endpoint_probe_164846007177.json",
    f"{OUT_REL}/api/run_53231795446_api.json",
    f"{OUT_REL}/api/jobs_53231795446_api.json",
    f"{OUT_REL}/api/accepted_commit_7be4480e_api.json",
]
REHOMED_REL = f"{OUT_REL}/rehomed/53231795446_test_local_reexec.json"
REUSED_ML_SHIM_REL = f"{OUT_REL}/reused_multiling_prov_shim_53231795446.json"
REUSED_FAST_SHIM_REL = f"{OUT_REL}/reused_fast_mvp_shim_53231795446.json"

NEW_REFS = [
    HYP_REL, FRZ_REL, INSTR_REL, REUSE_RUNNER_REL, STATE_UPDATE_REL, TEST_REL,
    REPORT_REL, DIAG_REL, SNAP_REL, DELIV_REL, REPLAY_REL, CMDS_REL, REUSE_REL,
    PYTEST_NEW_REL, LANE_SUITE_REL, GATE_REL, GATE_FINAL_REL, WS_REL,
    WS_FINAL_REL, NESTED_REL, NESTED_FINAL_REL, SUMMARY_REL, INDEX_REL,
    DELTA_REL, PROBE_REL, *API_RELS, REHOMED_REL, REUSED_ML_SHIM_REL,
    REUSED_FAST_SHIM_REL, GUARD_PRE_COPY_REL, GUARD_CHANGE_REL,
    NESTED_PRE_HYGIENE_REL,
    f"{OUT_REL}/gate_entry_point_repeat_invariance.json",
]


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load_rel(rel: str):
    p = REPO / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def sha256_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _git_show_json(rel: str):
    p = subprocess.run(["git", "show", f"{SNAPSHOT_COMMIT}:{rel}"],
                       cwd=str(REPO), capture_output=True, text=True)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except Exception:
        return None


def build_operational_block() -> dict:
    diag = load_rel(DIAG_REL)
    snap = load_rel(SNAP_REL)
    deliv = load_rel(DELIV_REL)
    cmds = load_rel(CMDS_REL)
    prior = deliv.get("prior_deliverable") or {}
    replay = deliv.get("verification_replay") or {}
    pre = prior.get("preconditions") or {}
    sr = prior.get("set_relation") or {}
    si_rec = GATE_FINAL_REL if (REPO / GATE_FINAL_REL).is_file() else GATE_REL
    ns_rec = NESTED_FINAL_REL if (REPO / NESTED_FINAL_REL).is_file() else NESTED_REL
    ws_rec = WS_FINAL_REL if (REPO / WS_FINAL_REL).is_file() else WS_REL
    ws_final = load_rel(ws_rec)
    ws_inner = ws_final.get("verdict") if isinstance(ws_final.get("verdict"), dict) else ws_final
    return {
        "schema": "lex-evaluation-operational-resume/1",
        "lane": "evaluation",
        "run": RUN,
        "run_under_resume": RESUMED_RUN,
        "direction_version": DIRECTION_VERSION,
        "base_snapshot_commit": SNAPSHOT_COMMIT,
        "prior_snapshot_commit": "ad2568e62a43b13ba5f1f9f095377daaac462c4b",
        "failure_class": diag.get("classification", "ORCHESTRATION_AUDIT_STEP_FAST_FAILURE"),
        "failure_summary": diag.get("failure_summary"),
        "audit_status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "claim_bearing_run": RUN,
        "claim_bearing_new_measurement": False,
        "operational_only": True,
        "evidence_tier": "EXPLORATORY",
        "producer_work_preserved": True,
        "diagnosis_record": DIAG_REL,
        "diagnosis_sha256": sha256(DIAG_REL),
        "snapshot_integrity_record": SNAP_REL,
        "snapshot_integrity_sha256": sha256(SNAP_REL),
        "deliverable_verification_record": DELIV_REL,
        "deliverable_verification_sha256": sha256(DELIV_REL),
        "precondition_replay_record": REPLAY_REL,
        "precondition_replay_sha256": sha256(REPLAY_REL),
        "hypothesis_record": HYP_REL,
        "hypothesis_sha256": sha256(HYP_REL),
        "freeze_record": FRZ_REL,
        "freeze_sha256": sha256(FRZ_REL),
        "instrument_record": INSTR_REL,
        "instrument_sha256": sha256(INSTR_REL),
        "reuse_runner_record": REUSE_RUNNER_REL,
        "test_record": TEST_REL,
        "report_record": REPORT_REL,
        "report_sha256": sha256(REPORT_REL),
        "summary_record": SUMMARY_REL,
        "summary_sha256": sha256(SUMMARY_REL),
        "audit_index_record": INDEX_REL,
        "audit_index_sha256": sha256(INDEX_REL),
        "deliverable": {
            "run_id": RESUMED_RUN,
            "result_path": "results/evaluation/v68_item2_precondition_gate/53229679985.json",
            "verdict": prior.get("verdict"),
            "exit_code": prior.get("exit_code"),
            "P1_rejection_incumbent_leg_landed": pre.get("P1_rejection_incumbent_leg_landed"),
            "P2_full_flagship_family_regenerated": pre.get("P2_full_flagship_family_regenerated"),
            "P3_packet_of_record_non_vacuous": pre.get("P3_packet_of_record_non_vacuous"),
            "set_relation_superset": sr.get("superset"),
            "deficit_roles": sr.get("deficit_roles"),
            "post_repair_inventory_n": prior.get("post_repair_inventory_n"),
            "packet_counter_candidates": prior.get("packet_counter_candidates"),
            "replay_verdict": replay.get("verdict"),
            "replay_decision_fields": replay.get("decision_fields"),
            "replay_differing_fields": replay.get("differing_fields"),
            "replay_requirement4_decision_halves_equal": replay.get(
                "requirement4_decision_halves_equal"),
            "verified_without_new_claim": True,
        },
        "verification": {
            "diagnosis": f"{diag.get('verdict')} {diag.get('n_checks', 0) - diag.get('n_failed', 0)}/{diag.get('n_checks', 0)}",
            "snapshot_integrity": f"{snap.get('verdict')} {snap.get('n_checks', 0) - snap.get('n_failed', 0)}/{snap.get('n_checks', 0)}",
            "deliverable": f"{deliv.get('verdict')} {deliv.get('n_checks', 0) - deliv.get('n_failed', 0)}/{deliv.get('n_checks', 0)}",
            "commands": f"{cmds.get('verdict')} {cmds.get('n_passed')}/{cmds.get('n_commands')}",
            "total_measured_seconds": cmds.get("total_measured_seconds"),
            "state_integrity_final": load_rel(si_rec).get("verdict"),
            "state_integrity_final_record": si_rec,
            "nested_refs_final": load_rel(ns_rec).get("verdict"),
            "nested_refs_final_record": ns_rec,
            "write_scope_final": {
                "verdict": ws_inner.get("verdict"),
                "scope_clean": ws_inner.get("scope_clean"),
                "n_entries": ws_inner.get("n_entries"),
                "n_bad": ws_inner.get("n_bad"),
                "bad_paths": ws_inner.get("bad_paths"),
            },
            "write_scope_final_record": ws_rec,
            "lane_suite": {
                "path": LANE_SUITE_REL,
                "overall_pass": load_rel(LANE_SUITE_REL).get("overall_pass"),
                "n_checks": load_rel(LANE_SUITE_REL).get("n_checks"),
                "n_passed": load_rel(LANE_SUITE_REL).get("n_passed"),
                "n_failed": load_rel(LANE_SUITE_REL).get("n_failed"),
            },
            "reused_tests_record": REUSE_REL,
        },
        "provenance_guard_hygiene": {
            "guard": "evaluation/nested_evidence_refs_guard.py",
            "guard_sha256": sha256("evaluation/nested_evidence_refs_guard.py"),
            "change_record": GUARD_CHANGE_REL,
            "change_record_sha256": sha256(GUARD_CHANGE_REL),
            "pre_hygiene_guard_copy": GUARD_PRE_COPY_REL,
            "pre_hygiene_guard_copy_sha256": sha256(GUARD_PRE_COPY_REL),
            "pre_hygiene_output": NESTED_PRE_HYGIENE_REL,
            "pre_hygiene_output_sha256": sha256(NESTED_PRE_HYGIENE_REL),
            "summary": (
                "Guard hygiene only, documented and precedent-backed (run "
                "47052569794 added 'required_fixes_source'): the guard's "
                "DISCLOSURE_PARENT_KEYS gained the key 'claim_ceiling' because "
                "prose values under claim_ceiling (e.g. 'state/report "
                "consistency validation only') are not evidence pointers yet "
                "their FIRST TOKEN matched the ref regex as the phantom path "
                "'state/report'. The pre-hygiene guard output (2 such "
                "false-positive UNRESOLVED hits from prior validation blocks) "
                "is preserved. No top-level or nested evidence_ref, frozen "
                "bar, rubric, threshold or verdict contract was changed."),
        },
        "network_call_disclosure": diag.get("network_call_disclosure", {
            "no_network_calls": False,
            "scope": "public GitHub REST metadata and one audit-ref probe; no retrieval/model call",
        }),
        "posture": {
            "direction_version": DIRECTION_VERSION,
            "accepted_run_id": ACCEPTED_RUN_ID,
            "continue_recommended": False,
            "new_same_question_cycle": False,
            "universal_174k_rerun": False,
            "standing_falsifier_rerun": False,
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
            "packet_admitted": False,
            "accepted_as_evidence": False,
            "item_2": prior.get("verdict"),
            "do_not_serve_orders": "both stand",
        },
        "status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "claim_ceiling": (
            "Operational-resume diagnosis and verification only: confirms why run 53229679985's "
            "audit job failed, preserves the snapshot, and verifies the committed v68 item-(2) "
            "precondition verdict reproduces as NOT_YET_DISCRIMINATING. No quality measurement, "
            "no frozen bar movement, no serve verdict, no admission, no new same-question cycle."),
    }


def build_reuse_block() -> dict:
    rec = load_rel(REUSE_REL)
    failed_files = []
    for grp_name, grp in (("multilingual_provenance", rec.get("multilingual_provenance") or {}),
                          ("fast_mvp_contract", rec.get("fast_mvp_contract") or {})):
        for row in grp.get("per_file") or []:
            if int(row.get("n_failed") or 0) > 0:
                failed_files.append({
                    "group": grp_name,
                    "test_file": row.get("test_file"),
                    "n_failed": row.get("n_failed"),
                    "n_passed": row.get("n_passed"),
                    "n_unsupported": row.get("n_unsupported"),
                })
    return {
        "schema": "lex-evaluation-reused-tests-multiling-prov-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "claim_bearing_run": RUN,
        "operational_only": True,
        "direction_version": DIRECTION_VERSION,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "instrument": REUSE_RUNNER_REL,
        "artifact": REUSE_REL,
        "artifact_sha256": sha256(REUSE_REL),
        "runner": ("evaluation.no_pytest_runner: pytest is ABSENT in this image; "
                   "counts are an UPPER BOUND and unsupported constructs are NOT-RUN, "
                   "never passed"),
        "what": ("reused committed multilingual/provenance/boilerplate suites and "
                 "FAST-MVP contract suites unchanged; no benchmark rerun"),
        "multilingual_provenance_totals": rec.get("multilingual_provenance_totals"),
        "fast_mvp_contract_totals": rec.get("fast_mvp_contract_totals"),
        "totals": rec.get("totals"),
        "files_with_failures": failed_files,
        "failures_disclosure": (
            "Known pre-existing/mount-pin-drift failures are recorded in the artifact, "
            "not suppressed: the superseded v1 and v3 precondition-gate tests pin prior "
            "mount state/material bytes; the multilingual probe input-pin drift reflects "
            "the advanced mount; the state-pointer test expects a product_mount_head "
            "pointer not present in this state. None is a regression of this run and the "
            "current v4 (53229679985) contract test passes."),
        "side_effects_rehomed_and_restored": rec.get("side_effects_rehomed_and_restored", []),
        "protected_historical_files": rec.get("protected_historical_files", []),
        "runner_limitation_disclosure": rec.get("runner_limitation_disclosure"),
        "no_frozen_edit": True,
        "no_benchmark_rerun_by_reuse_runner": True,
        "no_174k_benchmark_rerun": True,
        "network_calls": 0,
    }


def validation_block() -> dict | None:
    if not (REPO / GATE_REL).is_file() or not (REPO / LANE_SUITE_REL).is_file():
        return None
    gate = load_rel(GATE_FINAL_REL if (REPO / GATE_FINAL_REL).is_file() else GATE_REL)
    suite = load_rel(LANE_SUITE_REL)
    ws_path = WS_FINAL_REL if (REPO / WS_FINAL_REL).is_file() else WS_REL
    ws_env = load_rel(ws_path)
    ws = ws_env.get("verdict") if isinstance(ws_env.get("verdict"), dict) else ws_env
    return {
        "schema": "lex-evaluation-validation-state/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": DIRECTION_VERSION,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "state_integrity_gate": {
            "path": GATE_FINAL_REL if (REPO / GATE_FINAL_REL).is_file() else GATE_REL,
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
            "note": "executed with --skip-pytest; pytest-absent suites are covered by the reused-tests shim artifact",
        },
        "nested_evidence_refs": {
            "path": NESTED_FINAL_REL if (REPO / NESTED_FINAL_REL).is_file() else NESTED_REL,
            "verdict": (load_rel(NESTED_FINAL_REL) or load_rel(NESTED_REL)).get("verdict"),
        },
        "write_scope": {
            "path": ws_path,
            "verdict": ws.get("verdict"),
            "scope_clean": ws.get("scope_clean"),
            "n_entries": ws.get("n_entries"),
            "n_bad": ws.get("n_bad"),
            "bad_paths": ws.get("bad_paths"),
        },
        "write_scope_note": (
            "summary fields extracted from the write_scope record's inner "
            "'verdict' object; the full record (including generation time and "
            "porcelain entries) is preserved at the path above and is not "
            "copied into state so state remains stable across re-validation"),
        "claim_ceiling": "state and report consistency validation only; not a product measurement",
    }


NEXT_RECOMMENDATION = (
    "CURRENT RUN 53231795446 (operational resume of 53229679985): the persisted producer "
    "snapshot d1cb3dc5 is preserved. Run 53229679985's producer team job succeeded end to end, "
    "while its independent-audit job failed at step 'Independent audit' after 16s (step "
    "annotation exit code 1; gate/persist skipped; no /audit ref or gate; integrate skipped; "
    "resilience dispatched this resume). The 16s failure is far below the 2700s quantum and is "
    "classified ORCHESTRATION_AUDIT_STEP_FAST_FAILURE, not producer/gate failure; job logs are "
    "HTTP 403 unauthenticated so no log line is quoted. The committed lane deliverable - v68 "
    "ordered-item-(2) operational precondition gate verdict NOT_YET_DISCRIMINATING on product "
    "mount dfd1d947 (P1 rejection/incumbent leg landed; P2 full flagship family NOT regenerated "
    "with server/served 3 vs frozen 4, deficit 1; inventory 52 unchanged; P3 packet-of-record "
    "39319405429 vacuous with 0 counter candidates across de/fr/it; language ledger FR+DE only, "
    "no IT) - is verified: frozen pins re-hash, prior artifacts unchanged, and a fresh "
    "verification replay into this run's namespace reproduces every decision-bearing field "
    "exactly (only timestamp/elapsed and an environment-dependent accept-commit object-presence "
    "field differ; accepted pointer CYCLE_40284658455/7be4480e matches and the commit exists "
    "upstream). No new claim is added, no same-question re-measure is executed, no standing "
    "falsifier or universal-174k benchmark is rerun. RECOMMENDATION PIVOT_WITHIN_MISSION stands: "
    "ordered item (2) remains NOT_YET_DISCRIMINATING until Product regenerates the missing "
    "server-served family member member-for-member AND a three-language counter population exists, "
    "or the director explicitly decides the family definition. accepted_run_id=40258497460 "
    "unchanged; direction_version=68; continue_recommended=false; accepted_as_evidence=false; "
    "packet_admitted=false; machine_gate_ready=false; human_gate_ready=false; "
    "ready_for_owner_session=false; owner_decision_required=false; audit status "
    "AUDIT_READY_PENDING_INDEPENDENT_AUDIT (no audit gate written by producer)."
)


def update(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    before_raw_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    state = json.loads(raw)
    state.setdefault("evidence_refs", [])

    baseline = _git_show_json(str(path.relative_to(REPO))) or {}
    baseline_keys = set(baseline.keys())
    removed_keys = sorted(k for k in baseline_keys if k not in state)
    baseline_refs = set(baseline.get("evidence_refs") or [])
    removed_refs = sorted(baseline_refs - set(state["evidence_refs"]))
    if removed_keys or removed_refs:
        raise SystemExit(f"refusing non-additive state {path}: removed keys={removed_keys} "
                         f"removed refs={removed_refs[:5]}")

    refs = state["evidence_refs"]
    refs_added, refs_deferred = [], []
    for ref in NEW_REFS:
        if ref in refs:
            continue
        if not (REPO / ref).is_file():
            refs_deferred.append(ref)
            continue
        refs.append(ref)
        refs_added.append(ref)
    state["evidence_refs_n"] = len(refs)

    blocks_added = []
    op_block = build_operational_block()
    if "operational_resume_53231795446" not in state:
        blocks_added.append("operational_resume_53231795446")
    state["operational_resume_53231795446"] = op_block

    reuse_block = build_reuse_block()
    if "reused_tests_multiling_prov_53231795446" not in state:
        blocks_added.append("reused_tests_multiling_prov_53231795446")
    state["reused_tests_multiling_prov_53231795446"] = reuse_block

    if "state_update_53231795446" not in state:
        state["state_update_53231795446"] = {
            "schema": "lex-evaluation-state-update/1",
            "lane": "evaluation",
            "run_id": RUN,
            "run_under_resume": RESUMED_RUN,
            "claim_bearing_run": RUN,
            "operational_only": True,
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
                "Operational resume of 53229679985: audit job fast-failed at 16s (exit code 1, "
                "no gate/branch); snapshot and deliverable NOT_YET_DISCRIMINATING verified and "
                "decision reproduced; state/scope/tests validated; no new claim; item (2) "
                "NOT_YET_DISCRIMINATING; PIVOT_WITHIN_MISSION stands."),
        }
        blocks_added.append("state_update_53231795446")

    vb = validation_block()
    if vb is not None:
        if "validation_53231795446" not in state:
            blocks_added.append("validation_53231795446")
        state["validation_53231795446"] = vb

    if state.get("next_recommendation") != NEXT_RECOMMENDATION:
        state.setdefault("prior_next_recommendation_before_53231795446",
                         state.get("next_recommendation"))
        state["next_recommendation"] = NEXT_RECOMMENDATION

    state["cycle_status"] = "COMPLETE"
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["resumed_run_id"] = RESUMED_RUN
    state["operational_resume_of"] = RESUMED_RUN
    state["continue_recommended"] = False
    state["accepted_as_evidence"] = False
    for flag in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                 "ready_for_owner_session", "owner_decision_required"):
        state[flag] = False
    if state.get("accepted_run_id") != ACCEPTED_RUN_ID:
        raise SystemExit(f"refusing accepted_run_id change in {path}: {state.get('accepted_run_id')}")
    if state.get("direction_version") != DIRECTION_VERSION:
        raise SystemExit(f"refusing direction_version change in {path}: {state.get('direction_version')}")

    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    after_raw_sha = sha256_file(path)
    return {
        "path": str(path.relative_to(REPO)),
        "sha256_before": before_raw_sha,
        "sha256_after": after_raw_sha,
        "refs_added": refs_added,
        "refs_deferred": refs_deferred,
        "blocks_added": blocks_added,
        "evidence_refs_n": len(refs),
        "keys_before": len(baseline_keys) if baseline else None,
        "keys_after": len(state),
        "baseline_keys_missing_after": removed_keys,
        "baseline_refs_missing_after": removed_refs,
        "change_is_additive": not removed_keys and not removed_refs,
    }


def main() -> int:
    results = [update(ROOT_STATE), update(LANE_STATE)]
    delta = {
        "schema": "lex-evaluation-state-delta/1",
        "lane": "evaluation",
        "run_id": RUN,
        "baseline_snapshot_commit": SNAPSHOT_COMMIT,
        "generated_at_utc": "2026-01-01T00:00:00Z",  # deterministic placeholder replaced below
        "files": results,
        "all_changes_additive": all(r["change_is_additive"] for r in results),
        "no_prior_key_or_ref_removed": all(r["change_is_additive"] for r in results),
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "direction_version_unchanged": DIRECTION_VERSION,
        "posture_flags_false": True,
        "note": ("Per-invocation delta plus preservation versus the snapshot baseline; "
                 "each state file is written additively and idempotently. state_delta "
                 "itself is re-written on every invocation and referenced from state "
                 "on the next pass."),
    }
    from datetime import datetime, timezone
    delta["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    delta_path = REPO / DELTA_REL
    delta_path.parent.mkdir(parents=True, exist_ok=True)
    delta_path.write_text(json.dumps(delta, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    # Add the delta file to state refs on the next pass; do a quick second pass if missing.
    if any(DELTA_REL not in (json.loads(p.read_text(encoding="utf-8")).get("evidence_refs") or [])
           for p in (ROOT_STATE, LANE_STATE)):
        results2 = [update(ROOT_STATE), update(LANE_STATE)]
        delta["post_delta_path_pass"] = {
            "refs_added": [r["refs_added"] for r in results2],
            "note": "second pass adds state_delta_53231795446.json now that it exists",
        }
        delta["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        delta_path.write_text(json.dumps(delta, indent=2, ensure_ascii=False) + "\n",
                              encoding="utf-8")
        results = results2 + results
    print(json.dumps({"files": results, "delta": DELTA_REL}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
