#!/usr/bin/env python3
"""Freeze-first hypothesis + freeze record for operational-resume run 50424126605
(resuming the persisted producer snapshot of run 50422558661).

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
RUN = "50424126605"
RESUMED = "50422558661"
SNAPSHOT = "3dc59e06515ddb2f13d59971d4590e41006c76ed"
SNAPSHOT_PARENT = "73742b32d529f1108685e81a44975d45c64a3128"
PRIOR_RESUME_PARENT = "ea1c2c7fcb1a84143d617151234b4b2663da8857"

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
    "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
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
            "The persisted producer snapshot of run 50422558661 (commit 3dc59e06) is "
            "additive, lane-scoped and audit-ready once its two bookkeeping defects "
            "(evidence_refs_n left at 1787 while evidence_refs grew to 1793; and the "
            "frozen-pin block of reports/evaluation/OPERATIONAL_RESUME_50421952679_"
            "AUDIT_READY.md publishing 'None' for three frozen bars under a heading "
            "asserting they were verified present) are corrected additively, and the "
            "orchestration failure of 50422558661 is a control-plane audit-leg failure "
            "rather than a producer or validation failure."),
        "baseline": (
            "The accepted operational-resume pattern of runs 50415100084 / 50417858952: "
            "team job success with all producer validation steps green, audit job step 5 "
            "'Independent audit' failing fast with no gate and no audit branch, integrate "
            "skipped, resilience dispatching this resume."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) orchestration diagnosis of 50422558661 is "
            "recomputed from committed public-REST artifacts; (b) snapshot delta "
            "73742b32..3dc59e06 is proven lane-scoped with no frozen or claim-bearing "
            "overwrite; (c) the state-integrity gate reads ALL_CHECKS_PASS after an "
            "additive state repair; (d) every evidence_refs entry resolves; (e) the v68 "
            "ordered items 1-5 are re-verified with byte-exact pins; (f) item (2) stays "
            "NOT_YET_DISCRIMINATING with P1 true / P2 false / P3 false, and NO falsifier, "
            "NO conditional re-measure, NO 174k benchmark, NO frozen edit, NO serve "
            "verdict, NO human gate."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-derivation of the D2 profile, the frozen bench or the bypass diagnosis",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST run/jobs/annotations capture for run 50422558661 "
            "(job logs are HTTP 403 unauthenticated and were NOT read)",
            "public GitHub REST jobs capture for the preceding 24 concluded core-lane "
            "runs (sample boundary frozen below; no re-sampling after results)",
            "local OpenCode launch probes of .opencode/agents/independent_auditor.md "
            "(diagnostic only, run in /tmp/opencode/auditrepro, outside the repository; "
            "no artifact from them is cited as a measurement of the product)",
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
            "artifact": "results/evaluation/orchestration/core_lane_audit_leg_census_50424126605/census24.json",
            "definition": ("the 24 most recent core-lane runs with conclusion=failure "
                           "listed by GET /repos/Mickalive/LexMachina/actions/workflows/"
                           "core-lane.yml/runs?per_page=50&direction=desc at freeze time; "
                           "no run may be added or dropped after results are seen"),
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
