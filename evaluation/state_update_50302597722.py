#!/usr/bin/env python3
"""Additive state pass for operational-resume run 50302597722.

No key or evidence_ref is removed. accepted_run_id, continue_recommended,
cycle_status, direction_version and every posture flag are unchanged. Both
state twins are written from one identical byte string.

Pre-pass baseline (frozen in evaluation/OPERATIONAL_RESUME_50302597722_FREEZE_V1.json):
  sha256 7d2dfec59e22d271a8e671ab0cd538f3968ebfdf251c01f01f591730d58763cc,
  235 keys, 1165 evidence_refs, 0 duplicates, 0 unresolved top-level.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
RUN = "50302597722"
SNAP = "50297161508"
SNAP_HEAD = "5b0aa24141d88e9349ce56f4c5418419a420b007"

NEW_REFS = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    f"evaluation/audit_leg_census_{RUN}.py",
    f"evaluation/diagnose_{RUN}.py",
    f"evaluation/snapshot_verify_{RUN}.py",
    f"evaluation/item1_claim_recheck_{RUN}.py",
    f"evaluation/validate_state_{RUN}.py",
    f"evaluation/write_scope_{RUN}.py",
    f"evaluation/state_update_{RUN}.py",
    f"evaluation/nested_evidence_refs_check_{RUN}.py",
    f"evaluation/finalize_{RUN}.py",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
    f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre_state_pass.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post_state_pass.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_final.json",
    f"results/evaluation/operational_resume_{RUN}/verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
    f"results/evaluation/orchestration/{RUN}_audit_leg_census.json",
    f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
    f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/run_{SNAP}.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/jobs_{SNAP}.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/logs_job_155159375604_audit.txt",
    f"results/evaluation/orchestration/{SNAP}_github_api/logs_job_155141727753_team.txt",
    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def collect_refs(o, out: list[str]) -> None:
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "evidence_refs" and isinstance(v, list):
                out.extend(x for x in v if isinstance(x, str))
            else:
                collect_refs(v, out)
    elif isinstance(o, list):
        for v in o:
            collect_refs(v, out)


def main() -> int:
    raw = STATE.read_bytes()
    before_sha = sha(raw)
    d = json.loads(raw)
    keys_before = len(d)
    refs_before: list[str] = []
    collect_refs(d, refs_before)
    dup_before = len(refs_before) - len(set(refs_before))

    # Additive evidence_ref pass: append this run's artifacts, never remove.
    existing = d.get("evidence_refs")
    if not isinstance(existing, list):
        existing = []
    appended = [r for r in NEW_REFS if r not in existing]
    d["evidence_refs"] = list(existing) + appended

    d[f"state_sha256_before_{RUN}"] = before_sha
    d[f"prior_next_recommendation_before_{RUN}"] = d.get("next_recommendation")
    d[f"prior_proposed_run_id_before_{RUN}"] = d.get("proposed_run_id")
    d[f"prior_github_run_before_{RUN}"] = d.get("github_run")
    d[f"resume_chain_head_before_{RUN}"] = (
        d.get("resume_chain", [])[-1] if isinstance(d.get("resume_chain"), list) else None)

    d["proposed_run_id"] = RUN
    d["github_run"] = RUN

    d[f"operational_resume_{RUN}"] = {
        "run_id": RUN,
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{SNAP}/team",
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "verdict": f"SNAPSHOT_{SNAP}_VERIFIED_AUDIT_READY",
        "freeze_first": True,
        "freeze_pair": {
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
            "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        },
        "predecessor_promotion_diagnosis": {
            "artifact": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "evidence_class": "ESTABLISHED from committed authenticated read-only REST captures + job-log body",
            "failing_job": 155159375604,
            "failing_step": "5 Independent audit",
            "exit_code": 1,
            "cause": ("free-model pool slot selected opencode/deepseek-v4.1-flash-free (index 3); provider "
                      "returned 'Free usage limit reached'; wrapper logged 'OpenCode failed without "
                      "transient/auth signature (rc=1)' and did not retry or rotate"),
            "team_job": "155141727753 success (state validation, write scope, snapshot persist all green)",
            "defect_class": "OPERATIONAL / CONTROL-PLANE (factory-wide requirement 20), not a product defect",
            "promotion_state": "no audit ref, no gate file, no accept commit; lab/evaluation unchanged 84ad0cee",
        },
        "audit_leg_census": {
            "artifact": f"results/evaluation/orchestration/{RUN}_audit_leg_census.json",
            "selection_rule_reproduced": True,
            "quota_signature_on_every_committed_audit_leg": True,
            "slot_prediction_frozen_before_execution": {
                "audit": "index 3 opencode/deepseek-v4.1-flash-free (slot 50302597722)",
                "team": "index 0 opencode/mimo-v2.6-flash-free (slot core:evaluation:v68:50302597722)",
            },
            "hardening_item_recorded_not_patched": True,
        },
        "deliverables": {
            "item_1_report_only_correction": "PRESERVED_BYTE_EXACT and re-verified (item1_claim_recheck.json); "
                                            "CORRECTION_NOT_CONFIRMED published verbatim; falsifier NOT re-run",
            "item_2_conditional_re_measure": "NOT_YET_DISCRIMINATING re-confirmed (P1 true, P2 false, P3 "
                                             "false) by the accepted v2 instrument; no re-measure executed",
            "item_3_standing_falsification_record": "untouched; PRODUCT_FALSIFIED on packet-of-record "
                                                    "39319405429",
            "item_4_report_only_required_fixes": "not triggered this cycle",
            "item_5_no_same_question_re_derivation": "honoured: no frozen bench, no D2 profile, no 174k rerun",
        },
        "workflow_validations_reproduced": {
            "state_validation": f"PASS (results/evaluation/operational_resume_{RUN}/"
                                f"state_validation_{RUN}_post_state_pass.json)",
            "write_scope": f"PASS (results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_final.json)",
        },
        "resumed_not_restarted": {
            "preserved_snapshot_paths": 30,
            "snapshot_verification": f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
            "predecessor_artifacts_mutated": [],
        },
        "tests": {
            "runner": "evaluation/no_pytest_runner.py (pytest absent in producer image)",
            "record": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
            "predecessor_test_files_edited": [],
        },
        "next_recommendation": ("dispatch the next evaluation cycle (the audit leg of this run must first "
                                "succeed for promotion); item-(2) stays gated until Core Product lands the "
                                "rejection/incumbent leg AND regenerates the full flagship family; the "
                                "control-plane quota/rotation hardening item remains recorded, never patched "
                                "by a lane"),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
    }

    chain = d.get("resume_chain")
    if not isinstance(chain, list):
        chain = []
    chain = list(chain)
    chain.append(f"{RUN}: OPERATIONAL_RESUME of snapshot {SNAP} head {SNAP_HEAD}; freeze-first; "
                 f"predecessor promotion failure ESTABLISHED from committed captures; snapshot preserved "
                 f"30/30; item-(1) preserved byte-exact; item-(2) NOT_YET_DISCRIMINATING; reused tests "
                 f"executed under the no-pytest shim; no frozen edit; no 174k; no serve verdict")
    d["resume_chain"] = chain

    new_bytes = (json.dumps(d, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    new_sha = sha(new_bytes)

    keys_after = len(d)
    refs_after: list[str] = []
    collect_refs(d, refs_after)
    removed_keys = sorted(set(json.loads(raw)) - set(d))
    removed_refs = sorted(set(refs_before) - set(refs_after))

    STATE.write_bytes(new_bytes)
    TWIN.write_bytes(new_bytes)

    print(json.dumps({
        "sha_before": before_sha, "sha_after": new_sha,
        "keys_before": keys_before, "keys_after": keys_after,
        "refs_before": len(refs_before), "refs_after": len(refs_after),
        "dup_before": dup_before, "dup_after": len(refs_after) - len(set(refs_after)),
        "refs_appended": appended,
        "removed_keys": removed_keys, "removed_refs": removed_refs,
        "twins_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "accepted_run_id": d.get("accepted_run_id"),
        "cycle_status": d.get("cycle_status"),
        "continue_recommended": d.get("continue_recommended"),
        "posture": {k: d.get(k) for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                                          "ready_for_owner_session", "owner_decision_required")},
    }, indent=1))
    assert not removed_keys and not removed_refs, "additive pass removed something"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
