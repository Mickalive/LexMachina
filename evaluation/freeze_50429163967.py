#!/usr/bin/env python3
"""Freeze-first hypothesis + freeze record for operational-resume run 50429163967
(resuming the persisted producer snapshot of run 50424126605).

Writes the hypothesis and freeze pair BEFORE any claim-bearing lane measurement
of this run is executed.  Pre-freeze diagnostic observations are DISCLOSED in
the record rather than hidden, per the lane's freeze-first convention
(e.g. runs 50415100084 / 50417858952, which commit pre-freeze public-REST
captures with the freeze and assert "no claim-bearing execution yet").
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50429163967"
RESUMED = "50424126605"
SNAPSHOT = "efd859b99b8bc3467fa3c9253cf9328321b74628"
SNAPSHOT_PARENT = "3dc59e06515ddb2f13d59971d4590e41006c76ed"
PRIOR_RESUME_PARENT = "25cc54c7a6acc6d15de7d658deb5e26bb27f475a"

PIN_FILES = [
    "evaluation/frozen_bars/RULES_LABEL.json",
    "evaluation/frozen_bars/RULES_GEOMETRY.json",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json",
    "evaluation/counter_evidence_quality_benchmark.py",
    "evaluation/v68_item2_precondition_gate_v2.py",
    "evaluation/state_integrity_gate.py",
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json",
    "evaluation/post_repair_family_ca_falsifier.py",
    "evaluation/no_pytest_runner.py",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
    "results/evaluation/counter_authority_falsify_v68/68.json",
    "results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json",
    "results/evaluation/v68_item2_precondition_gate/50424126605_recheck.json",
    "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md",
    "results/evaluation/operational_resume_50422558661/final_checks_50424126605.json",
    "state/evaluation.json",
    "evaluation/state/evaluation.json",
]

EXPECTED = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json":
        "d5dc9766145821cdd9ba08d677027743c05d5d8e98dae20eb579b039a73e2e7d",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pins = {}
    for rel in PIN_FILES:
        p = REPO / rel
        pins[rel] = {
            "sha256": sha(p) if p.is_file() else None,
            "present": p.is_file(),
        }
    mismatches = {k: {"expected": v, "observed": pins[k]["sha256"]}
                  for k, v in EXPECTED.items()
                  if pins.get(k, {}).get("sha256") != v}

    delta = subprocess.check_output(
        ["git", "diff", "--name-status", SNAPSHOT_PARENT, SNAPSHOT],
        cwd=REPO, text=True).strip().splitlines()

    hypothesis = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": now,
        "hypothesis": (
            "The persisted producer snapshot of run 50424126605 (commit efd859b9, "
            "parent 25cc54c7 freeze commit, branch base 3dc59e06) is additive, "
            "lane-scoped and audit-ready: that run completed its full verification "
            "battery (final_checks_50424126605.json all_pass=true, 32/32 checks) "
            "but its team job 'Run lane cycle' step was killed by the rc-78 "
            "LEX_WORK_QUANTUM_EXPIRED (2700 s) guard, so the workflow's own "
            "post-cycle validation legs (step 7 'Validate active MVP producer "
            "state', step 9 'Enforce lane write scope') were skipped and the "
            "audit job never ran. The failure is an orchestration/quantum "
            "timing artifact, not a producer or validation failure; this resume "
            "reproduces those skipped legs literally and verifies the snapshot."),
        "baseline": (
            "The accepted operational-resume pattern of runs 50415100084 / "
            "50417858952 / 50421952679 / 50422558661: re-execute the frozen "
            "verification battery against the persisted snapshot, repair only "
            "lane-scoped bookkeeping additively, publish an audit-ready report, "
            "and never re-derive closed v68 items or re-run the falsifier."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) the orchestration/validation failure "
            "of 50424126605 is recomputed from committed public-REST artifacts "
            "and named rc 78 quantum expiry with the skipped steps listed; (b) "
            "snapshot delta 3dc59e06..efd859b9 is proven lane-scoped with no "
            "frozen or claim-bearing overwrite; (c) the workflow's step-7 state "
            "predicate and step-9 write-scope check both pass when reproduced "
            "literally; (d) the state-integrity gate reads ALL_CHECKS_PASS and "
            "every evidence_refs entry resolves; (e) the v68 ordered items 1-5 "
            "are re-verified with byte-exact pins; (f) item (2) stays "
            "NOT_YET_DISCRIMINATING with P1 true / P2 false / P3 false, and NO "
            "falsifier, NO conditional re-measure, NO 174k benchmark, NO frozen "
            "edit, NO serve verdict, NO human gate."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-derivation of the D2 profile, the frozen bench or the bypass diagnosis",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST run/jobs/annotations capture for run 50424126605 "
            "(job logs are HTTP 403 unauthenticated and were NOT read): team job "
            "step 6 'Run lane cycle' failed with annotation 'LEX_WORK_QUANTUM_"
            "EXPIRED seconds=2700' -> 'Process completed with exit code 78', "
            "steps 7 and 9 skipped, audit and integrate skipped, resilience "
            "success, snapshot persisted at efd859b9 (step 10, if: always())",
            "public GitHub REST jobs capture inherited byte-for-byte from the "
            "prior resume's frozen census (results/evaluation/orchestration/"
            "core_lane_audit_leg_census_50424126605/); the sample boundary is "
            "NOT re-sampled by this run",
            "local inspection of the committed snapshot artifacts "
            "(final_checks_50424126605.json all_pass=true, 32 checks)",
        ],
    }
    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "frozen_at_utc": now,
        "frozen_before_claim_bearing_execution": True,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "snapshot_parent_2": PRIOR_RESUME_PARENT,
        "snapshot_subject": git("log", "-1", "--format=%s", SNAPSHOT),
        "snapshot_delta_paths": delta,
        "snapshot_delta_path_count": len(delta),
        "pins": pins,
        "expected_pin_mismatches": mismatches,
        "sample_boundary_frozen": {
            "artifact": "results/evaluation/orchestration/core_lane_audit_leg_census_50429163967/census24.json",
            "definition": ("byte-for-byte copy of the census frozen by the prior "
                           "operational resume (core_lane_audit_leg_census_"
                           "50424126605/census24.json), inherited and never "
                           "re-sampled by this run"),
        },
        "frozen_claim_bearing_execution_order": [
            "state_integrity_gate (pre/post/final)",
            "nested evidence_refs resolution (pre/post/final)",
            "workflow state predicate (pre/post/final)",
            "lane write scope (pre/post/final)",
            "v68 item-(2) precondition gate re-execution (instrument re-hashed, unmodified)",
            "reused test shim + comparison against the predecessor resume",
            "snapshot analysis and pin-correction records",
        ],
        "no_claim_bearing_execution_before_this_record": True,
    }
    for name, obj in (("HYPOTHESIS", hypothesis), ("FREEZE", freeze)):
        p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_{name}_V1.json"
        p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {p.relative_to(REPO)} sha256={sha(p)}")
    print(json.dumps({"expected_pin_mismatches": mismatches,
                      "snapshot_delta_path_count": len(delta)}, indent=1))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
