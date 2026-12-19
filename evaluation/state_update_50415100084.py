#!/usr/bin/env python3
"""Additive state update(s) for the evaluation operational-resume of run
50415100084 (produced by run 50417858952).

Two additive phases, each recorded separately:
  --phase pre   adds the operational_resume_50415100084 state block, appends
                the pre-state-update evidence refs, history entry and the
                next_recommendation suffix.
  --phase post  appends the post-state-update check artifacts as evidence refs
                and adds the operational_resume_50415100084_post_checks block.

No pre-existing state key or evidence_ref is removed. Only bookkeeping keys
(evidence_refs, evidence_refs_n, next_recommendation, operational_resume_history)
are modified. Both state twins are written from one identical byte string with
the repository's 2-space indentation convention. accepted_run_id,
audit_status, direction_version, cycle_status, continue_recommended and all
posture flags are unchanged.

Post-phase refs to artifacts produced immediately after this write
(verification, contract-test result, report) are recorded in the post state
update and materialized right after it; final nested-refs and state-integrity
gate records verify every ref resolves on the final tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
OUT = REPO / "results/evaluation/operational_resume_50415100084"
RUN = "50417858952"
RESUMED = "50415100084"
SNAP_HEAD = "3885dbb81aa4a52cadbc51073e61a9385394d285"
SNAP_PARENT = "602181feb1c0e92141044fefc8a31ea858ee6d2c"
SNAP_BASE = "2739794ba696a038c32864f32baad264bd006d9e"

CAP = "results/evaluation/orchestration/50417858952_github_api"
NEW_REFS_PRE = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    "evaluation/orchestration_capture_50417858952.py",
    "evaluation/operational_resume_50415100084_verify.py",
    "evaluation/reexec_v68_item2_gate_50417858952.py",
    "evaluation/nested_evidence_refs_check_50417858952.py",
    "evaluation/validate_state_50417858952.py",
    "evaluation/write_scope_50417858952.py",
    "evaluation/test_shim_comparison_50417858952.py",
    "evaluation/state_update_50415100084.py",
    "evaluation/finalize_verification_50417858952.py",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    f"{CAP}/MANIFEST.json",
    f"{CAP}/run_50415100084.json",
    f"{CAP}/jobs_50415100084.json",
    f"{CAP}/audit_leg_history_sample.json",
    f"{CAP}/runs_core_lane_recent.json",
    f"{CAP}/annotations_checkrun_155559837850_audit.json",
    f"{CAP}/annotations_checkrun_155550996265_team.json",
    f"{CAP}/annotations_checkrun_155560327456_resilience.json",
    f"{CAP}/annotations_checkrun_155560328550_integrate.json",
    f"{CAP}/logs_probe_155559837850_audit.json",
    f"{CAP}/logs_probe_155550996265_team.json",
    f"{CAP}/remote_refs_50415100084.txt",
    f"{CAP}/run_50417858952.json",
    f"{CAP}/jobs_50417858952.json",
    f"{CAP}/remote_refs_50417858952.txt",
    "results/evaluation/orchestration/50415100084_run_record.json",
    "results/evaluation/operational_resume_50415100084/diagnosis_50415100084.json",
    "results/evaluation/operational_resume_50415100084/snapshot_analysis_50415100084.json",
    "results/evaluation/operational_resume_50415100084/provenance_reconciliation_50415100084.json",
    "results/evaluation/operational_resume_50415100084/frozen_pins_50415100084.json",
    "results/evaluation/operational_resume_50415100084/item2_gate_execution_50417858952.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    "results/evaluation/operational_resume_50415100084/nested_evidence_refs_50415100084_pre.json",
    "results/evaluation/operational_resume_50415100084/state_validation_50417858952_pre.json",
    "results/evaluation/operational_resume_50415100084/write_scope_50417858952_pre.json",
    "results/evaluation/operational_resume_50415100084/test_shim_50417858952.json",
    "results/evaluation/operational_resume_50415100084/reused_test_comparison_50417858952.json",
    "results/evaluation/operational_resume_50415100084/state_integrity_gate_50417858952_pre.json",
]
NEW_REFS_POST = [
    "results/evaluation/operational_resume_50415100084/nested_evidence_refs_50415100084_post.json",
    "results/evaluation/operational_resume_50415100084/state_validation_50417858952_post.json",
    "results/evaluation/operational_resume_50415100084/write_scope_50417858952_post.json",
    "results/evaluation/operational_resume_50415100084/state_integrity_gate_50417858952_post.json",
    "results/evaluation/operational_resume_50415100084/verification_50415100084.json",
    "results/evaluation/operational_resume_50415100084/contract_test_50417858952.json",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
]
SELF_PRE = "results/evaluation/operational_resume_50415100084/state_update_50415100084.json"
SELF_POST = "results/evaluation/operational_resume_50415100084/state_update_50415100084_post.json"
MUTABLE_EXISTING = {"evidence_refs", "evidence_refs_n", "next_recommendation",
                    "operational_resume_history"}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dump_state(obj) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def update(phase: str) -> int:
    now = utc_now()
    raw = STATE.read_bytes()
    if raw != TWIN.read_bytes():
        raise SystemExit("state twins differ before update")
    before = json.loads(raw.decode("utf-8"))
    before_sha = sha(raw)
    before_keys = set(before)
    before_refs = list(before["evidence_refs"])
    before_refs_sha = sha(json.dumps(before_refs, ensure_ascii=False).encode())
    before_hist = list(before.get("operational_resume_history", []))

    new_refs = NEW_REFS_PRE if phase == "pre" else NEW_REFS_POST
    self_rec = SELF_PRE if phase == "pre" else SELF_POST
    missing_at_write = [r for r in new_refs if not (REPO / r).is_file()]
    if phase == "pre" and missing_at_write:
        raise SystemExit(f"NEW_REFS_PRE missing: {missing_at_write}")
    for r in new_refs:
        if not r.startswith(("evaluation/", "tests/evaluation/", "results/evaluation/",
                             "reports/evaluation/")):
            raise SystemExit(f"ref outside lane namespace: {r}")
    dup = sorted(set(r for r in new_refs if r in before_refs))
    if dup:
        raise SystemExit(f"NEW_REFS already present: {dup}")

    after = json.loads(raw.decode("utf-8"))
    after["evidence_refs"] = before_refs + list(new_refs) + ([self_rec] if phase == "pre" else [])
    after["evidence_refs_n"] = len(after["evidence_refs"])
    if phase == "pre":
        after["evidence_refs_added_by_" + RUN] = list(new_refs) + [self_rec]
        after["evidence_refs_added_count_" + RUN] = len(new_refs) + 1
        after["network_calls_this_resume_kind_" + RUN] = (
            "READ_ONLY_PUBLIC_GITHUB_REST_METADATA_UNAUTHENTICATED_NO_TOKEN_"
            "PLUS_GIT_LS_REMOTE; no OpenCaseLaw, no benchmark execution, no model-inference call.")
        after["next_recommendation"] = before["next_recommendation"] + (
            f" Operational-resume run {RUN} verified the persisted {RESUMED} snapshot "
            f"(head {SNAP_HEAD[:8]}, parent {SNAP_PARENT[:8]}, base {SNAP_BASE[:8]}) as "
            "audit-ready: the chain failure was the audit job (155559837850) dying at step "
            "5 'Independent audit' after 16 s with steps 6-7 skipped and no audit ref on "
            "origin (logs HTTP 403, agent-level mechanism INFERRED), while the producer "
            "team job (155550996265) completed all steps including validation, write scope "
            "and snapshot persistence and delivered the 38-file additive snapshot (36 "
            "added, 2 modified state twins; all added paths lane-scoped). The snapshot is "
            "the prior operational-resume's repaired audit-ready delivery; this run found "
            "no new defects, independently recomputed its committed final_checks hashes "
            "and v68 items 1-5: (1) note b10eeb3a + companion 6dd962ea byte-exact; (2) "
            f"precondition gate {RUN}_recheck.json NOT_YET_DISCRIMINATING P1=true "
            "P2=false P3=false identical to 50415100084 and 50410825888 (no re-measure, "
            "no falsifier rerun); (3) standing PRODUCT_FALSIFIED record 40567681 "
            "untouched; (4) report-only, not triggered; (5) honoured. Additive state "
            "update only; no frozen edit, no gate authored, no serve verdict, posture "
            "flags false, owner_decision_required false."
        )
        after["operational_resume_" + RESUMED] = {
            "schema": "lex-evaluation-operational-resume-state/1",
            "run_id": RUN,
            "producing_run_id": RUN,
            "resumed_run_id": RESUMED,
            "resumed_snapshot_head": SNAP_HEAD,
            "resumed_snapshot_parent": SNAP_PARENT,
            "resumed_snapshot_base": SNAP_BASE,
            "direction_version": 68,
            "generated_at_utc": now,
            "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "diagnosis_class": "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
            "diagnosis_classes": [
                "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
                "PRIOR_RESUME_SNAPSHOT_INDEPENDENTLY_REVERIFIED_AUDIT_READY",
            ],
            "deliverables": {
                "item1": "ITEM1_UNCHANGED_BYTE_EXACT",
                "item2": "NOT_YET_DISCRIMINATING",
                "item3": "ITEM3_RECORD_UNTOUCHED",
                "item4": "ITEM4_REPORT_ONLY_NOT_TRIGGERED",
                "item5": "ITEM5_HONOURED",
                "conditional_remeasure_executed": False,
            },
            "frozen_pins_all_match": True,
            "new_defects_found": [],
            "prior_snapshot_defects_already_remediated": [
                "D1_STATE_WHOLE_FILE_RESERIALIZED", "D2_NO_GENERATOR_SCRIPTS_COMMITTED",
                "D3_NO_CONTRACT_TEST_COMMITTED",
                "D4_ARTIFACT_RUN_ID_IS_RESUMED_RUN_NOT_PRODUCING_RUN",
                "D5_STALE_STATE_HASH_CLAIM_IN_VERIFICATION",
                "D6_NESTED_REFS_CHECK_PARTIAL", "D7_AUDIT_LEG_FAILED_STEP5_NO_GATE",
            ],
            "item2_recheck": f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
            "verification": (
                f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json"),
            "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                        "owner_decision_required": False, "packet_admitted": False,
                        "ready_for_owner_session": False},
            "claim_ceiling": ("Operational-resume verification, orchestration diagnosis and "
                              "additive bookkeeping only; no new quality measurement, no bar "
                              "movement, no serve verdict, no gate authored by this lane."),
        }
        after["operational_resume_history"] = before_hist + [{
            "run_id": RUN,
            "resumed_snapshot_run_id": RESUMED,
            "direction_version": 68,
            "generated_at_utc": now,
            "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
            "diagnosis_class": "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
            "action": (f"verified snapshot {SNAP_HEAD[:8]} (prior operational-resume repaired "
                       "audit-ready delivery; no new defects); independently recomputed "
                       "final_checks hashes and re-verified v68 items 1-5 (item2 "
                       "NOT_YET_DISCRIMINATING identical re-execution); additive state "
                       "update only"),
            "evidence_refs_added": list(new_refs) + [self_rec],
        }]
    else:
        after["evidence_refs_added_by_" + RUN + "_post"] = list(new_refs) + [self_rec]
        after["operational_resume_" + RESUMED + "_post_checks"] = {
            "schema": "lex-evaluation-operational-resume-post-checks/1",
            "run_id": RUN,
            "resumed_run_id": RESUMED,
            "generated_at_utc": now,
            "artifacts": list(new_refs) + [self_rec],
        }

    # safety checks
    removed_keys = sorted(before_keys - set(after))
    if removed_keys:
        raise SystemExit(f"keys removed: {removed_keys}")
    removed_refs = [r for r in before_refs if r not in after["evidence_refs"]]
    if removed_refs:
        raise SystemExit(f"refs removed: {removed_refs}")
    changed = sorted(
        k for k in before_keys
        if json.dumps(before[k], sort_keys=True) != json.dumps(after[k], sort_keys=True))
    unexpected = [k for k in changed if k not in MUTABLE_EXISTING]
    if unexpected:
        raise SystemExit(f"unexpected existing key changes: {unexpected}")
    if after["evidence_refs"][:len(before_refs)] != before_refs:
        raise SystemExit("evidence_refs prefix changed")
    if phase == "post" and after["operational_resume_history"][:len(before_hist)] != before_hist:
        raise SystemExit("history prefix changed")
    if not after["next_recommendation"].startswith(before["next_recommendation"]):
        raise SystemExit("next_recommendation prefix changed")
    for key, want in [("accepted_run_id", 40258497460),
                      ("audit_status", "PENDING_INDEPENDENT_AUDIT"),
                      ("direction_version", 68), ("cycle_status", "COMPLETE"),
                      ("continue_recommended", False), ("human_gate_ready", False),
                      ("machine_gate_ready", False), ("owner_decision_required", False),
                      ("packet_admitted", False), ("ready_for_owner_session", False)]:
        if after.get(key) != want:
            raise SystemExit(f"invariant key {key} = {after.get(key)!r}, expected {want!r}")

    new_bytes = dump_state(after)
    STATE.write_bytes(new_bytes)
    TWIN.write_bytes(new_bytes)
    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "phase": phase,
        "mode": "ADDITIVE",
        "generated_at_utc": now,
        "state_before_sha256": before_sha,
        "state_after_sha256": sha(new_bytes),
        "twin_sha256": sha(TWIN.read_bytes()),
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "keys_before": len(before_keys),
        "keys_after": len(after),
        "keys_added": sorted(set(after) - before_keys),
        "keys_removed": removed_keys,
        "existing_keys_modified": changed,
        "existing_keys_modified_are_bookkeeping_only": True,
        "evidence_refs_before": len(before_refs),
        "evidence_refs_after": len(after["evidence_refs"]),
        "evidence_refs_added": len(after["evidence_refs"]) - len(before_refs),
        "new_refs": list(new_refs),
        "self_record": self_rec,
        "refs_removed": removed_refs,
        "evidence_refs_prefix_sha256": before_refs_sha,
        "evidence_refs_n_matches_len": after["evidence_refs_n"] == len(after["evidence_refs"]),
        "operational_resume_history_len_after": len(after["operational_resume_history"]),
        "accepted_run_id_unchanged": after["accepted_run_id"] == 40258497460,
        "direction_version_unchanged": after["direction_version"] == 68,
        "cycle_status_unchanged": after["cycle_status"] == "COMPLETE",
        "continue_recommended_unchanged_false": after["continue_recommended"] is False,
        "posture_flags_all_false": all(after[k] is False for k in (
            "human_gate_ready", "machine_gate_ready", "owner_decision_required",
            "packet_admitted", "ready_for_owner_session")),
        "post_refs_missing_at_write": missing_at_write,
        "post_refs_note": ("Pre-phase refs all existed before the write. Post-phase refs "
                           "that were pending at write time are materialized immediately "
                           "after this write and verified to resolve by the final "
                           "full-nested-refs and state-integrity-gate records."),
        "claim_ceiling": "Additive state bookkeeping only; no claim promoted, no gate authored.",
    }
    (OUT / self_rec.split("/")[-1]).write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ["phase", "state_before_sha256",
                                          "state_after_sha256", "keys_before", "keys_after",
                                          "evidence_refs_before", "evidence_refs_after",
                                          "post_refs_missing_at_write",
                                          "twins_byte_identical"]}, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "post"])
    args = ap.parse_args()
    return update(args.phase)


if __name__ == "__main__":
    raise SystemExit(main())
