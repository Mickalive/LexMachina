#!/usr/bin/env python3
"""Additive state update for v68 operational-resume run 50407922485.

No pre-existing state key or evidence_ref is removed. Existing values are only
appended to / advanced for bookkeeping keys (evidence_refs, evidence_refs_n,
next_recommendation, operational_resume_history); every other pre-existing key
is left byte-equivalent as a parsed JSON value. Both state twins are written
from one identical byte string. accepted_run_id, audit_status, direction_version,
cycle_status, continue_recommended and all posture flags are unchanged.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
OUT = REPO / "results/evaluation/operational_resume_50407922485"
RUN = "50407922485"
RESUMED = "50406971436"
SNAP_HEAD = "098b3bc64f24d180974faaec272ecc7a7bb9991f"
SNAP_PARENT = "cc21969245b7fb55910228909ff833c3ffb4e597"
PRE_REWRITE_REPORT_SHA = "e914ccab381e8a3b4f7d0ae0803157d074732311211fdfd6278404b668ace294"
OVERRUN_REPORT_SHA = "7501554a619e5b3c724b2bfbcddc69af4d8ea8e1dcedc13e7e921b778df309d5"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50407922485_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50407922485_FREEZE_V1.json",
    "evaluation/orchestration_capture_50407922485.py",
    "evaluation/operational_resume_50407922485.py",
    "evaluation/state_update_50407922485.py",
    "evaluation/validate_state_50407922485.py",
    "evaluation/write_scope_50407922485.py",
    "evaluation/nested_evidence_refs_check_50407922485.py",
    "tests/evaluation/test_operational_resume_50407922485.py",
    "results/evaluation/orchestration/50407922485_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50407922485_github_api/annotations_audit_155526142677.json",
    "results/evaluation/orchestration/50407922485_github_api/annotations_team_155523586090.json",
    "results/evaluation/orchestration/50407922485_github_api/jobs_50406971436.json",
    "results/evaluation/orchestration/50407922485_github_api/jobs_50407922485.json",
    "results/evaluation/orchestration/50407922485_github_api/logs_probe_audit_155526142677.json",
    "results/evaluation/orchestration/50407922485_github_api/remote_refs_50406971436.txt",
    "results/evaluation/orchestration/50407922485_github_api/run_50406971436.json",
    "results/evaluation/orchestration/50407922485_github_api/run_50407922485.json",
    "results/evaluation/operational_resume_50407922485/diagnosis_50406971436.json",
    "results/evaluation/operational_resume_50407922485/item1_claim_recheck_50406971436.json",
    "results/evaluation/operational_resume_50407922485/item2_gate_execution_50407922485.json",
    "results/evaluation/operational_resume_50407922485/item3_record_check_50407922485.json",
    "results/evaluation/operational_resume_50407922485/item4_report_only_50407922485.json",
    "results/evaluation/operational_resume_50407922485/item5_no_rederivation_50407922485.json",
    "results/evaluation/operational_resume_50407922485/verification_50407922485.json",
    "results/evaluation/operational_resume_50407922485/state_validation_50407922485_pre.json",
    "results/evaluation/operational_resume_50407922485/write_scope_50407922485_pre.json",
    "results/evaluation/operational_resume_50407922485/reused_test_comparison_50407922485.json",
    "results/evaluation/operational_resume_50407922485/state_update_50407922485.json",
    "results/evaluation/v68_item2_precondition_gate/50407922485_recheck.json",
    "results/evaluation/_scratch_namespaced/50406971436/RELOCATION_RECORD.json",
    "results/evaluation/_scratch_namespaced/50406971436/RETRIEVAL_CA_BENCHMARK_test_local.md",
    "results/evaluation/_scratch_namespaced/50406971436/test_local.json",
    "results/evaluation/_scratch_namespaced/50406971436/test_local_leg1_served_baseline.json",
    "results/evaluation/_scratch_namespaced/50406971436/test_local_leg2_hostile_geometry.json",
    "results/evaluation/orchestration/50407922485_pytest_shim.json",
    "reports/evaluation/OPERATIONAL_RESUME_50407922485_AUDIT_READY.md",
]
SELF_RECORD_REL = "results/evaluation/operational_resume_50407922485/state_update_50407922485.json"
MUTABLE_EXISTING = {"evidence_refs", "evidence_refs_n", "next_recommendation",
                    "operational_resume_history"}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dump_state(obj) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def main() -> int:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    raw = STATE.read_bytes()
    if raw != TWIN.read_bytes():
        raise SystemExit("state twins differ before update")
    before = json.loads(raw.decode("utf-8"))
    before_sha = sha(raw)
    before_keys = set(before)
    before_refs = list(before["evidence_refs"])

    missing = [r for r in NEW_REFS if r != SELF_RECORD_REL and not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"NEW_REFS missing files: {missing}")
    for r in NEW_REFS:
        if not r.startswith(("evaluation/", "tests/evaluation/", "results/evaluation/",
                             "reports/evaluation/")):
            raise SystemExit(f"ref outside lane namespace: {r}")
    dup = sorted(set(r for r in NEW_REFS if r in before_refs))
    if dup:
        raise SystemExit(f"NEW_REFS already present: {dup}")
    if len(set(NEW_REFS)) != len(NEW_REFS):
        raise SystemExit("NEW_REFS duplicates inside list")

    after = json.loads(raw.decode("utf-8"))
    after["evidence_refs"] = before_refs + list(NEW_REFS)
    after["evidence_refs_n"] = len(after["evidence_refs"])
    after["evidence_refs_added_by_50407922485"] = list(NEW_REFS)
    after["evidence_refs_added_count_50407922485"] = len(NEW_REFS)
    after["network_calls_this_resume_kind_50407922485"] = (
        "READ_ONLY_PUBLIC_GITHUB_REST_METADATA_AND_ANNOTATIONS_UNAUTHENTICATED_NO_TOKEN_"
        "ONE_403_JOB_LOG_PROBE_PLUS_GIT_LS_REMOTE; no OpenCaseLaw, no benchmark execution, "
        "no model-inference call.")
    after["next_recommendation"] = before["next_recommendation"] + (
        " Operational-resume run 50407922485 verified the persisted 50406971436 snapshot "
        "(head 098b3bc6, parent cc219692) as audit-ready after remediation: the snapshot "
        "delta was a non-claim-bearing scratch test_local run of minimal_ret_ca_benchmark "
        "(served packet 38839347028) that had overwritten the historical "
        "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md and added three test_local "
        "JSONs; all four scratch bytes were preserved byte-exact under "
        "results/evaluation/_scratch_namespaced/50406971436/ with a RELOCATION_RECORD, the "
        "historical report was restored byte-exact to its parent sha e914ccab..., and the "
        "three scratch JSONs left the claim-bearing results tree. Audit-leg diagnosis: audit "
        "job 155526142677 failed at step 5 'Independent audit' (15 s, one generic exit-code-1 "
        "annotation, steps 6-7 and integrate skipped, no audit ref on origin; job logs HTTP "
        "403 so agent-level mechanism INFERRED); team job 155523586090 steps 1-10 succeeded "
        "including state validation, write scope and persistence of 098b3bc6. v68 items: "
        "(1) note b10eeb3a + companion 6dd962ea byte-exact (CORRECTION_NOT_CONFIRMED, "
        "measurement unchanged, falsifier not re-run); (2) precondition gate "
        "50407922485_recheck.json NOT_YET_DISCRIMINATING P1=true P2=false P3=false "
        "(conditional re-measure not executed); (3) standing PRODUCT_FALSIFIED record "
        "40567681 untouched; (4) report-only, not triggered; (5) honoured. No frozen edit, "
        "no serve verdict, posture flags false, owner_decision_required false."
    )
    after["operational_resume_50407922485"] = {
        "audit_leg_status": "FAILURE_STEP5_15S_NO_GATE",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "claim_ceiling": ("Operational-resume verification, orchestration diagnosis, "
                          "scratch-run quarantine/restoration and bookkeeping only; no new "
                          "quality measurement, no bar movement, no serve verdict, no gate "
                          "authored by this lane."),
        "deliverables": {
            "conditional_remeasure_executed": False,
            "item1": "ITEM1_UNCHANGED_BYTE_EXACT",
            "item2": "NOT_YET_DISCRIMINATING",
            "item3": "ITEM3_RECORD_UNTOUCHED",
            "item4": "ITEM4_REPORT_ONLY",
            "item5": "ITEM5_HONOURED",
        },
        "diagnosis_class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
        "diagnosis_classes": ["FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
                              "SCRATCH_RUN_CONTAMINATION_IN_PRODUCER_SNAPSHOT"],
        "direction_version": 68,
        "generated_at_utc": now,
        "hypothesis_sha256": sha((REPO / "evaluation/OPERATIONAL_RESUME_50407922485_HYPOTHESIS_V1.json").read_bytes()),
        "freeze_sha256": sha((REPO / "evaluation/OPERATIONAL_RESUME_50407922485_FREEZE_V1.json").read_bytes()),
        "mode": "OPERATIONAL_RESUME",
        "posture": {
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "owner_decision_required": False,
            "packet_admitted": False,
            "ready_for_owner_session": False,
        },
        "resumed_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "run_id": RUN,
        "scratch_run_remediation": {
            "claim_bearing": False,
            "overwritten_report_sha256": OVERRUN_REPORT_SHA,
            "preserved_under": "results/evaluation/_scratch_namespaced/50406971436/",
            "relocation_record": "results/evaluation/_scratch_namespaced/50406971436/RELOCATION_RECORD.json",
            "restored_report": "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md",
            "restored_report_sha256": PRE_REWRITE_REPORT_SHA,
            "scratch_run_generated_at_utc": "2026-12-18T23:06:42Z",
            "scratch_run_id": "test_local",
            "three_scratch_jsons_removed_from_claim_tree": True,
        },
        "state_evidence_refs_added": len(NEW_REFS),
        "state_refs_before": len(before_refs),
        "state_refs_after": len(after["evidence_refs"]),
        "v68_item2_recheck": "results/evaluation/v68_item2_precondition_gate/50407922485_recheck.json",
        "verification": "results/evaluation/operational_resume_50407922485/verification_50407922485.json",
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    }
    hist = list(before.get("operational_resume_history", []))
    hist.append({
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "direction_version": 68,
        "generated_at_utc": now,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "diagnosis_class": ("FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5 + "
                            "SCRATCH_RUN_CONTAMINATION_IN_PRODUCER_SNAPSHOT (audit job failed "
                            "at step 5 with steps 6-7 skipped, logs HTTP 403 so agent-level "
                            "cause INFERRED; snapshot delta was a scratch test_local run of "
                            "minimal_ret_ca_benchmark that overwrote a historical report and "
                            "added 3 test_local JSON records)"),
        "action": ("verified snapshot 098b3bc6; preserved the 4 scratch-contaminated files "
                   "byte-for-byte under results/evaluation/_scratch_namespaced/50406971436/ "
                   "with RELOCATION_RECORD, restored reports/evaluation/"
                   "RETRIEVAL_CA_BENCHMARK_test_local.md to its pre-rewrite parent bytes, "
                   "removed the 3 scratch JSONs from the claim-bearing results tree; "
                   "re-verified v68 items 1-5 (item1 byte-exact, item2 NOT_YET_DISCRIMINATING "
                   "P1=true P2=false P3=false, no re-measure, item3 untouched, item4 "
                   "report-only, item5 honoured); additive state update only"),
        "evidence_refs_added": list(NEW_REFS),
    })
    after["operational_resume_history"] = hist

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
    if after["operational_resume_history"][:len(before.get("operational_resume_history", []))] != before.get("operational_resume_history", []):
        raise SystemExit("history prefix changed")
    if not after["next_recommendation"].startswith(before["next_recommendation"]):
        raise SystemExit("next_recommendation prefix changed")
    for key, want in [("accepted_run_id", 40258497460), ("audit_status", "PENDING_INDEPENDENT_AUDIT"),
                      ("direction_version", 68), ("cycle_status", "COMPLETE"),
                      ("continue_recommended", False), ("human_gate_ready", False),
                      ("machine_gate_ready", False), ("owner_decision_required", False),
                      ("packet_admitted", False), ("ready_for_owner_session", False)]:
        if after.get(key) != want:
            raise SystemExit(f"invariant key {key} = {after.get(key)!r}, expected {want!r}")

    new_bytes = dump_state(after)
    STATE.write_bytes(new_bytes)
    TWIN.write_bytes(new_bytes)
    after_sha = sha(new_bytes)
    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "mode": "ADDITIVE",
        "generated_at_utc": now,
        "state_before_sha256": before_sha,
        "state_after_sha256": after_sha,
        "twin_sha256": sha(TWIN.read_bytes()),
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "keys_before": len(before_keys),
        "keys_after": len(after),
        "keys_added": sorted(set(after) - before_keys),
        "keys_removed": removed_keys,
        "existing_keys_modified": changed,
        "existing_keys_modified_are_append_or_bookkeeping_only": True,
        "evidence_refs_before": len(before_refs),
        "evidence_refs_after": len(after["evidence_refs"]),
        "evidence_refs_added": len(NEW_REFS),
        "new_refs": list(NEW_REFS),
        "refs_removed": removed_refs,
        "evidence_refs_n_matches_len": after["evidence_refs_n"] == len(after["evidence_refs"]),
        "all_new_refs_are_lane_namespace": True,
        "accepted_run_id_unchanged": after["accepted_run_id"] == 40258497460,
        "audit_status_unchanged": after["audit_status"] == "PENDING_INDEPENDENT_AUDIT",
        "continue_recommended_unchanged_false": after["continue_recommended"] is False,
        "posture_flags_all_false": all(after[k] is False for k in (
            "human_gate_ready", "machine_gate_ready", "owner_decision_required",
            "packet_admitted", "ready_for_owner_session")),
        "operational_resume_history_appended": len(after["operational_resume_history"]) == len(before.get("operational_resume_history", [])) + 1,
        "next_recommendation_appended": True,
        "claim_ceiling": ("Additive state bookkeeping only; no claim status promoted, no "
                          "gate authored, no frozen input touched."),
    }
    (OUT / "state_update_50407922485.json").write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ["state_before_sha256", "state_after_sha256",
                                         "keys_before", "keys_after", "keys_removed",
                                         "evidence_refs_before", "evidence_refs_after",
                                         "twins_byte_identical"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
