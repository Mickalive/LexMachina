#!/usr/bin/env python3
"""Additive state update(s) for the evaluation operational-resume of run
50411380702 (produced by run 50413358031).

Two additive phases, each recorded separately:
  --phase pre   adds the operational_resume_50411380702 state block, appends
                the pre-state-update evidence refs, history entry and the
                next_recommendation suffix.
  --phase post  appends the post-state-update check artifacts as evidence refs
                and adds the operational_resume_50411380702_post_checks block.

No pre-existing state key or evidence_ref is removed. Only bookkeeping keys
(evidence_refs, evidence_refs_n, next_recommendation, operational_resume_history)
are modified. Both state twins are written from one identical byte string with
the repository's 2-space indentation convention. accepted_run_id,
audit_status, direction_version, cycle_status, continue_recommended and all
posture flags are unchanged.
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
OUT = REPO / "results/evaluation/operational_resume_50411380702"
RUN = "50413358031"
RESUMED = "50411380702"
SNAP_HEAD = "9e358ab7d113198f8fa9119bebe43d91eecbbf77"

NEW_REFS_PRE = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    "evaluation/orchestration_capture_50413358031.py",
    "evaluation/operational_resume_50411380702_verify.py",
    "evaluation/state_format_repair_50413358031.py",
    "evaluation/reexec_v68_item2_gate_50413358031.py",
    "evaluation/nested_evidence_refs_check_50413358031.py",
    "evaluation/validate_state_50413358031.py",
    "evaluation/write_scope_50413358031.py",
    "evaluation/state_update_50411380702.py",
    "tests/evaluation/test_operational_resume_50413358031.py",
    "results/evaluation/orchestration/50413358031_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50413358031_github_api/run_50411380702.json",
    "results/evaluation/orchestration/50413358031_github_api/jobs_50411380702.json",
    "results/evaluation/orchestration/50413358031_github_api/job_155544388927_audit.json",
    "results/evaluation/orchestration/50413358031_github_api/logs_probe_155544388927_audit.json",
    "results/evaluation/orchestration/50413358031_github_api/remote_refs_50411380702.txt",
    "results/evaluation/orchestration/50413358031_github_api/run_50413358031.json",
    "results/evaluation/orchestration/50413358031_github_api/jobs_50413358031.json",
    "results/evaluation/orchestration/50411380702_run_record.json",
    "results/evaluation/operational_resume_50411380702/diagnosis_50411380702.json",
    "results/evaluation/operational_resume_50411380702/snapshot_analysis_50411380702.json",
    "results/evaluation/operational_resume_50411380702/provenance_reconciliation_50411380702.json",
    "results/evaluation/operational_resume_50411380702/frozen_pins_50411380702.json",
    "results/evaluation/operational_resume_50411380702/state_format_repair_50413358031.json",
    "results/evaluation/operational_resume_50411380702/item2_gate_execution_50413358031.json",
    "results/evaluation/operational_resume_50411380702/nested_evidence_refs_50411380702_pre.json",
    "results/evaluation/operational_resume_50411380702/state_validation_50413358031_pre.json",
    "results/evaluation/operational_resume_50411380702/write_scope_50413358031_pre.json",
    "results/evaluation/operational_resume_50411380702/test_shim_50413358031.json",
    "results/evaluation/operational_resume_50411380702/reused_test_comparison_50413358031.json",
    "results/evaluation/v68_item2_precondition_gate/50413358031_recheck.json",
    "reports/evaluation/OPERATIONAL_RESUME_50411380702_AUDIT_READY.md",
]
NEW_REFS_POST = [
    "evaluation/finalize_verification_50413358031.py",
    "results/evaluation/operational_resume_50411380702/nested_evidence_refs_50411380702_post.json",
    "results/evaluation/operational_resume_50411380702/state_validation_50413358031_post.json",
    "results/evaluation/operational_resume_50411380702/write_scope_50413358031_post.json",
    "results/evaluation/operational_resume_50411380702/write_scope_50413358031_final.json",
    "results/evaluation/operational_resume_50411380702/state_integrity_gate_50413358031_post.json",
    "results/evaluation/operational_resume_50411380702/verification_50411380702.json",
    "results/evaluation/operational_resume_50411380702/contract_test_50413358031.json",
]
SELF_PRE = "results/evaluation/operational_resume_50411380702/state_update_50411380702.json"
SELF_POST = "results/evaluation/operational_resume_50411380702/state_update_50411380702_post.json"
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
    missing = [r for r in new_refs if not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"NEW_REFS missing: {missing}")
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
            f"(head {SNAP_HEAD[:8]}, parent e9b1432f) as audit-ready after remediation: the "
            "chain failure was the audit job (155544388927) dying at step 5 'Independent "
            "audit' after 16 s with steps 6-7 skipped and no audit ref on origin (logs HTTP "
            "403, agent-level mechanism INFERRED), while the producer team job (155538434473) "
            "completed all steps including validation and write scope and delivered the "
            "11-file additive snapshot. Snapshot defects D1-D7 are diagnosed and remediated: "
            "D1 whole-file 1-space state re-serialization restored to 2-space with canonical "
            "content preserved; D2/D3 committed verification scripts and contract test; "
            "D4 produced_by_run_id recorded on every new artifact; D5 stale state-hash claim "
            "reconciled (6d9e8f50 was the parent bytes pre-update, not false); D6 full "
            "1650-ref nested resolution; D7 diagnosed only (.github not edited). v68 items: "
            "(1) note b10eeb3a + companion 6dd962ea byte-exact; (2) precondition gate "
            f"{RUN}_recheck.json NOT_YET_DISCRIMINATING P1=true P2=false P3=false identical "
            "to 50410825888 (no re-measure, no falsifier rerun); (3) standing PRODUCT_FALSIFIED "
            "record 40567681 untouched; (4) report-only, not triggered; (5) honoured. No "
            "frozen edit, no serve verdict, posture flags false, owner_decision_required false."
        )
        after["operational_resume_" + RESUMED] = {
            "schema": "lex-evaluation-operational-resume-state/1",
            "run_id": RUN,
            "producing_run_id": RUN,
            "resumed_run_id": RESUMED,
            "resumed_snapshot_head": SNAP_HEAD,
            "resumed_snapshot_parent": "e9b1432f59e7a385be1a8314c0638243e57a1347",
            "direction_version": 68,
            "generated_at_utc": now,
            "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "diagnosis_class": "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
            "diagnosis_classes": [
                "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
                "SNAPSHOT_AUDIT_READINESS_DEFECTS_D1_TO_D6",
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
            "item2_recheck": f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
            "verification": f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
            "defect_remediations": {
                "D1": "state 2-space restored; canonical content preserved",
                "D2": "verification/state-format/gate-reexec/validate/write-scope/nested scripts committed",
                "D3": f"tests/evaluation/test_operational_resume_{RUN}.py committed",
                "D4": "produced_by_run_id on all new artifacts; reconciliation note for 50239776208 freeze id",
                "D5": "stale-hash reconciliation artifact",
                "D6": "full nested refs resolution",
                "D7": "diagnosed only",
            },
            "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                        "owner_decision_required": False, "packet_admitted": False,
                        "ready_for_owner_session": False},
            "claim_ceiling": ("Operational-resume verification, orchestration diagnosis, "
                              "snapshot-format/provenance remediation and bookkeeping only; "
                              "no new quality measurement, no bar movement, no serve verdict, "
                              "no gate authored by this lane."),
        }
        after["operational_resume_history"] = before_hist + [{
            "run_id": RUN,
            "resumed_snapshot_run_id": RESUMED,
            "direction_version": 68,
            "generated_at_utc": now,
            "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
            "diagnosis_class": "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
            "action": (f"verified snapshot {SNAP_HEAD[:8]}; remediated audit-readiness defects "
                       "D1-D6 (state 2-space restore content-preserving, scripts+contract test, "
                       "produced_by_run_id provenance, stale-hash reconciliation, full nested "
                       "refs); re-verified v68 items 1-5 (item2 NOT_YET_DISCRIMINATING); "
                       "additive state update only"),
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
        "claim_ceiling": "Additive state bookkeeping only; no claim promoted, no gate authored.",
    }
    (OUT / self_rec.split("/")[-1]).write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ["phase", "state_before_sha256",
                                          "state_after_sha256", "keys_before", "keys_after",
                                          "evidence_refs_before", "evidence_refs_after",
                                          "twins_byte_identical"]}, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "post"])
    args = ap.parse_args()
    return update(args.phase)


if __name__ == "__main__":
    raise SystemExit(main())
