#!/usr/bin/env python3
"""Bounded audit-readiness dossier for a resumed product snapshot.

Why this exists
---------------
Run 40196023042's producer finished cleanly and persisted a real delta, but its
independent audit died at ``LEX_WORK_QUANTUM_EXPIRED seconds=2700`` (exit 78)
before writing a gate.  The next auditor should not have to spend its own
quantum rediscovering the slice, the accepted pointer or which artifacts are
claim-bearing.  This module gives it one command that re-derives the snapshot's
claims on bounded inputs and records the exact evidence.

What it does
------------
* runs the product-owned state contract;
* checks the fail-closed posture and the accepted pointer;
* re-classifies the resumed run from its committed run/jobs snapshot;
* verifies the resumed run's committed diagnosis (quantum expiry, durable
  delta, unadjudicated status);
* hashes and structurally checks the claim-bearing artifacts (including the
  before/after bytes for the v68 rejection/incumbent leg);
* re-runs the shipped progressive query smoke over a real socket in fixture
  mode (no network, no paid inference);
* runs the bounded MVP core pytest set;
* confirms the producer wrote no auditor-namespace path and minted no gate.

It deliberately does NOT write ``results/audit/**``, mint a gate, score a
frozen bar, re-run a serve verdict, or label any run accepted/rejected.  Its
output is a dossier for the independent auditor, never a verdict.

Usage
-----
    python3 product/audit_readiness.py --run-id 40200882831 \\
        --out results/product/audit_readiness/CYCLE_40200882831_audit_readiness.json

    # fast mode while iterating (skip the two slow re-runs):
    python3 product/audit_readiness.py --run-id X --skip-tests --skip-smoke --out /tmp/x.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-audit-readiness/1"
DIRECTION_VERSION = 68
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from product import query_env  # noqa: E402
from product.state_contract import accepted_pointer_evidence  # noqa: E402

ORCH = ROOT / "results" / "product" / "orchestration"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_40188639817.json")
# The default profile's pinned family measurement.  A newer profile may pin its
# own artifact/numbers; the report is always REPORTED-ONLY and the frozen
# predicates are never re-derived here.
CONTENT_FAMILY_EXPECTED = {
    "n_bundles": 29,
    "n_decisions": 2900,
    "n_verified": 20,
    "n_verified_defective": 0,
    "false_reject_count": 0,
}
BEFORE_BUNDLE = (ROOT / "results" / "product" / "offline_slice"
                 / "20261024T142517Z" / "rent-default.bundle.json")
AFTER_BUNDLE = (ROOT / "results" / "product" / "offline_slice"
                / "20261025T070356Z" / "rent-default.bundle.json")
STATE = ROOT / "state" / "product.json"

# --- run profiles -------------------------------------------------------
# The dossier was originally pinned to one snapshot (40196023042, resumed by
# 40200882831).  Every later operational resume needs the same bounded
# dossier, so the run-specific facts live in profiles instead of being
# re-derived per cycle.  A profile is selected by the --run-id argument
# (either the resuming run or the resumed snapshot) and falls back to
# ``DEFAULT_PROFILE_KEY`` so the original pinned behaviour is unchanged.
# Everything a profile does NOT override (posture, accepted pointer, frozen
# claim artifacts, MVP test set) is shared by design: those are accepted
# evidence, not per-run facts.
RESUMED_RUN_ID = "40196023042"          # default profile (kept for imports)
PREDECESSOR_RUN_ID = "40193974025"      # default profile (kept for imports)
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
# Default lane-cycle log-evidence artifact; the default profile's mechanism is
# an annotation-observed quantum expiry and does not consume it.  Profiles with
# mechanism_kind="observed_log" point at their own artifact.
LANE_CYCLE_LOG_EVIDENCE = (ORCH / "CYCLE_40263666190_lane_cycle_log_evidence.json")
INHERITED_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR_RUN_ID}.md"
CURRENT_REPORT = ROOT / "reports" / "product" / "CYCLE_40200882831.md"
DEFAULT_PROFILE_KEY = "40196023042"

PROFILES: dict[str, dict[str, Any]] = {
    "40196023042": {
        "resumed_run_id": "40196023042",
        "predecessor_run_id": "40193974025",
        "raw": ORCH / "CYCLE_40196023042_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_40196023042_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_40193974025.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_40200882831.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 9,
        "changed_paths_include": ("product/audit_step_diagnosis.py",),
        "cycle_test": "product/tests/test_cycle_40200882831.py",
        "state_block": "cycle_40200882831_operational_resume",
    },
    "40200882831": {"alias_of": "40196023042"},
    "40217792931": {
        "resumed_run_id": "40217792931",
        "predecessor_run_id": "40211497166",
        "raw": ORCH / "CYCLE_40217792931_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_40217792931_resume_diagnosis.json",
        "inherited_report": None,
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40217792931.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 15,
        "changed_paths_include": ("results/product/offline_slice",),
        "cycle_test": "product/tests/test_cycle_40217792931.py",
        "state_block": "cycle_40217792931_operational_resume",
    },
    "40221519475": {"alias_of": "40217792931"},
    "40257275384": {
        "resumed_run_id": "40257275384",
        "predecessor_run_id": "40254231396",
        "raw": None,
        "resume_diag": ORCH / "CYCLE_40257275384_resume_diagnosis.json",
        "inherited_report": None,
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40257275384.md",
        "classification": "RAW_SNAPSHOT_UNAVAILABLE",
        "mechanism_kind": "unobserved",
        "delta_kind": "zero",
        "failed_job": None,
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_40257275384.py",
        "state_block": "cycle_40257275384_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40257275384.json",
        "content_family_expected": {
            "n_bundles": 49,
            "n_decisions": 4900,
            "n_verified": 55,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_40257275384" / "summary.json",
        "query_map_diagnosis": ROOT / "results" / "product"
                               / "query_map_diagnosis"
                               / "CYCLE_40257275384.json",
    },
    "40257469937": {
        "resumed_run_id": "40257469937",
        "predecessor_run_id": "40257275384",
        "raw": None,
        "resume_diag": ORCH / "CYCLE_40257469937_resume_diagnosis.json",
        "inherited_report": None,
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40257275384.md",
        "classification": "RAW_SNAPSHOT_UNAVAILABLE",
        "mechanism_kind": "unobserved",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 12,
        "changed_paths_include": ("product/live_cache_replay.py",),
        "cycle_test": "product/tests/test_cycle_40257275384.py",
        "state_block": "cycle_40257469937_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40257275384.json",
        "content_family_expected": {
            "n_bundles": 49,
            "n_decisions": 4900,
            "n_verified": 55,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_40257275384" / "summary.json",
        "query_map_diagnosis": ROOT / "results" / "product"
                               / "query_map_diagnosis"
                               / "CYCLE_40257275384.json",
    },
    "40259640985": {
        "resumed_run_id": "40257469937",
        "predecessor_run_id": "40257275384",
        "raw": None,
        "resume_diag": ORCH / "CYCLE_40257469937_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_40257275384.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40259640985.md",
        "classification": "RAW_SNAPSHOT_UNAVAILABLE",
        "mechanism_kind": "unobserved",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 12,
        "changed_paths_include": ("product/live_cache_replay.py",),
        "cycle_test": "product/tests/test_cycle_40259640985_resume.py",
        "state_block": "cycle_40259640985_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40257275384.json",
        "content_family_expected": {
            "n_bundles": 49,
            "n_decisions": 4900,
            "n_verified": 55,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_40257275384" / "summary.json",
        "query_map_diagnosis": ROOT / "results" / "product"
                               / "query_map_diagnosis"
                               / "CYCLE_40257275384.json",
    },
    "40263666190": {
        "resumed_run_id": "40263483436",
        "predecessor_run_id": "40263308953",
        "raw": ORCH / "CYCLE_40263483436_team_step_raw.json",
        "resume_diag": ORCH / "CYCLE_40263483436_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_40259640985.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40263666190.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        # Third mechanism kind: the logs endpoint answered HTTP 200, no work
        # quantum was reached, and the log-level cause is a model-gateway
        # request rejection classified by the lane-cycle log-evidence
        # artifact below.  The default kinds (quantum expiry / unobserved)
        # would both misreport this run.
        "mechanism_kind": "observed_log",
        "lane_cycle_log_evidence": ORCH
                                   / "CYCLE_40263666190_lane_cycle_log_evidence.json",
        "lane_cycle_classification": "MODEL_UPSTREAM_REJECTED_REQUEST_PARAMETER",
        "upstream_signature": "unsupported_parameter",
        "upstream_detail": "Unrecognized request argument supplied: permissions.",
        "failed_step_seconds": 16.0,
        "mechanism_chain_note": (
            "The same log-evidence artifact records the two other attempts on "
            "this tree: 40263308953 hit the identical gateway rejection, and "
            "40262401687's agent hit the missing query runtime, exited 0 with "
            "an unchanged tree after ~526 s, and was rejected by the wrapper's "
            "zero-delta guard (LEX_ZERO_DELTA_REPAIR, exit 67; "
            "quantum_expired=false) - the runtime that this resume repairs."
        ),
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_40263666190_resume.py",
        "state_block": "cycle_40263666190_operational_resume",
        # No new counter-content family was measured this cycle; the accepted
        # pins from the last verified family run are consumed unchanged.
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40257275384.json",
        "content_family_expected": {
            "n_bundles": 49,
            "n_decisions": 4900,
            "n_verified": 55,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_40257275384" / "summary.json",
        "query_map_diagnosis": ROOT / "results" / "product"
                               / "query_map_diagnosis"
                               / "CYCLE_40257275384.json",
    },
    "40234815780": {
        "resumed_run_id": "40234815780",
        "predecessor_run_id": "40230559317",
        "raw": ORCH / "CYCLE_40234815780_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_40234815780_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_40230559317.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40234815780.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 8,
        "changed_paths_include": (
            "product/tests/test_counter_content_rejection_v68.py",
            "results/product/repair_40234815780/",
        ),
        "cycle_test": "product/tests/test_cycle_40234815780_resume.py",
        "state_block": "cycle_40234815780_operational_resume",
        # This resume's family artifact is newer than the default profile's.
        # Both are valid REPORTED-ONLY measurements; the profile pins the one
        # the current run's audit should consume, not a re-derived number.
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40230559317.json",
        "content_family_expected": {
            "n_bundles": 43,
            "n_decisions": 4300,
            "n_verified": 44,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "40284658455": {
        "resumed_run_id": "40283048553",
        "predecessor_run_id": "40278460732",
        "raw": ORCH / "CYCLE_40283048553_team_step_raw.json",
        "resume_diag": ORCH / "CYCLE_40283048553_resume_diagnosis.json",
        # No report was committed by the failed run; the report of record for
        # this resume is its own CYCLE_40284658455.md, and the last committed
        # producer report on the lineage is 40272586794's.
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_40272586794.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_40284658455.md",
        "classification": "TEAM_JOB_SCOPE_ENFORCEMENT_FAILED_NO_GATE",
        # Fourth real failure mode: the lane-cycle step SUCCEEDED and the
        # team job died at write-scope enforcement because the producer
        # minted results/audit/product/CYCLE_40278460732_GATE.json (a path
        # outside the producer allowlist).  Neither the quantum-expiry kind
        # nor the model-gateway kind describes it; both would misreport.
        "mechanism_kind": "observed_scope",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 3,
        "lane_cycle_step_seconds": 827.0,
        "changed_files": 2,
        "changed_paths_include": (
            "results/audit/product/CYCLE_40278460732_GATE.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_40284658455.py",
        "state_block": "cycle_40284658455_operational_resume",
        # No new counter-content family this cycle: consume the accepted
        # fixed-path family pins unchanged (REPORTED-ONLY).
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_40257275384.json",
        "content_family_expected": {
            "n_bundles": 49,
            "n_decisions": 4900,
            "n_verified": 55,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "self_minted_gate": ROOT / "results" / "product" / "incidents"
                             / "self_minted_gate_40278460732_producer_"
                               "40283048553.QUARANTINED.json",
    },
    "50054264544": {
        "resumed_run_id": "50041980429",
        "predecessor_run_id": "48906470695",
        "raw": ORCH / "CYCLE_50041980429_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50041980429_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_48906470695.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50054264544.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 16,
        "changed_paths_include": (
            "results/product/v68_rejection_incumbent/CYCLE_50041980429.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50054264544_resume.py",
        "state_block": "cycle_50054264544_operational_resume",
        # Fresh probe under the executing run id; the snapshot's own artifact
        # (52 bundles / 64 verified) predated its 5 fresh bundles and is kept
        # verbatim as history, not overwritten.  The zero-defect conclusion is
        # unchanged.
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50054264544.json",
        "content_family_expected": {
            "n_bundles": 57,
            "n_decisions": 5700,
            "n_verified": 73,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50041980429": {"alias_of": "50054264544"},
    "50068001072": {
        # Operational resume of persisted producer snapshot 50054264544, which
        # itself resumed 50041980429.  The resumed run's team job succeeded and
        # persisted a 10-file delta; its independent-audit agent hit the 2700 s
        # work quantum (exit 78, pid 2515) before writing a gate.  This profile
        # targets that snapshot and the fresh full-family probe taken under the
        # executing run id; older artifacts stay verbatim as history.
        "resumed_run_id": "50054264544",
        "predecessor_run_id": "50041980429",
        "raw": ORCH / "CYCLE_50054264544_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50054264544_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50041980429.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50068001072.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 10,
        "changed_paths_include": (
            "results/product/audit_readiness/CYCLE_50054264544_audit_readiness.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50068001072_resume.py",
        "state_block": "cycle_50068001072_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50068001072.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50082822654": {
        # Operational resume of persisted producer snapshot 50068001072, which
        # itself resumed 50054264544.  The resumed run's team job succeeded and
        # persisted an 11-file delta; its independent-audit agent hit the 2700 s
        # work quantum (exit 78, pid 2657) before writing a gate.  This profile
        # targets that snapshot and the fresh full-family probe taken under the
        # executing run id; historical artifacts stay verbatim.
        "resumed_run_id": "50068001072",
        "predecessor_run_id": "50054264544",
        "raw": ORCH / "CYCLE_50068001072_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50068001072_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50068001072.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50082822654.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 11,
        "changed_paths_include": (
            "results/product/audit_readiness/CYCLE_50068001072_audit_readiness.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50082822654_resume.py",
        "state_block": "cycle_50082822654_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50082822654.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50096781094": {
        # Operational resume of persisted producer snapshot 50082822654, which
        # itself resumed 50068001072.  The resumed run's team job succeeded and
        # persisted a 9-file delta over 50068001072; its independent-audit
        # agent hit the 2700 s work quantum (exit 78, pid 2487) before writing
        # a gate.  This profile targets that snapshot and the fresh
        # full-family probe taken under the executing run id; historical
        # artifacts stay verbatim.
        "resumed_run_id": "50082822654",
        "predecessor_run_id": "50068001072",
        "raw": ORCH / "CYCLE_50082822654_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50082822654_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50082822654.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50096781094.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 9,
        "changed_paths_include": (
            "product/tests/test_cycle_50082822654_resume.py",
            "results/product/audit_readiness/CYCLE_50082822654_audit_readiness.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50096781094_resume.py",
        "state_block": "cycle_50096781094_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50096781094.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50112742427": {
        # Operational resume of persisted producer snapshot 50096781094, the
        # FIFTH consecutive independent-audit work-quantum expiry in this lane
        # (audit step 2705 s, LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2513,
        # exit 78, no gate, no audit ref).  This profile targets that snapshot
        # and the fresh diagnosis the resume took under its own run id; the
        # snapshot's own claim-bearing artifacts stay verbatim.
        "resumed_run_id": "50096781094",
        "predecessor_run_id": "50082822654",
        "raw": ORCH / "CYCLE_50096781094_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50096781094_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50096781094.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50112742427.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "failed_job": "audit",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 9,
        "changed_paths_include": (
            "product/tests/test_cycle_50096781094_resume.py",
            "results/product/audit_readiness/CYCLE_50096781094_audit_readiness"
            ".json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50112742427.py",
        "state_block": "cycle_50112742427_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50096781094.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50155327092": {
        # Operational resume of persisted producer snapshot 50155327092, whose
        # team ref is byte-identical to 50112742427's (ZERO durable delta).
        # The run never started agent work: the workflow's model-health
        # precondition failed (public annotation LEX_NO_HEALTHY_FREE_TOOL_MODEL,
        # exit 76), so the lane-cycle step failed in ~2 s, the state-validation
        # and write-scope steps were skipped, audit/integrate were skipped, and
        # the always-run persist step published the unchanged tree.  This is a
        # provider-pool availability fact, not a product defect and not a
        # verdict.  The content family is re-measured under this run id; the
        # snapshot's own artifacts stay verbatim.
        "resumed_run_id": "50155327092",
        "predecessor_run_id": "50112742427",
        "raw": ORCH / "CYCLE_50155327092_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50155327092_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50112742427.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50155327092.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_health",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 76,
        "delta_kind": "zero",
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50155327092.py",
        "state_block": "cycle_50155327092_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155327092.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50155721607": {
        # Operational resume of persisted producer snapshot 50155721607 - the
        # repair of cycle 50155327092 (whose own run died at the model-health
        # dispatch gate, see the profile above).  This time the PRODUCER job
        # succeeded and committed a real 10-file delta (commit 40503623,
        # "product cycle 50155327092 repair 0"), and the INDEPENDENT AUDIT
        # agent step failed after 16 s with exit code 1 and no annotation that
        # names a quantum, a model-health gate or a provider cause.  The gate
        # reader and the audit persist steps were skipped, no audit ref exists,
        # integrate was skipped, and the resilience job woke the supervisor.
        # The mechanism is unobserved at the log level (the logs endpoint is
        # 403 unauthenticated), so this profile asserts ONLY the facts the
        # public run/jobs snapshot shows and invents no cause.  The content
        # family is re-measured under this run id; the snapshot's own
        # artifacts stay verbatim.
        "resumed_run_id": "50155721607",
        "predecessor_run_id": "50155327092",
        "raw": ORCH / "CYCLE_50155721607_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50155721607_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50155327092.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50155721607.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "delta_kind": "committed",
        "changed_files": 10,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_cycle_50155327092.py",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50155721607.py",
        "state_block": "cycle_50155721607_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50159545593": {
        # Operational resume of persisted producer snapshot 50159545593, which
        # itself resumed 50155721607.  The resumed run's team job succeeded and
        # persisted a 9-file committed delta (team head 3e342da9 over 40503623);
        # the independent-audit agent step then failed after 16 s with exit code
        # 1 and no annotation naming a cause (no quantum, no model-health
        # marker).  The gate reader and audit persist steps were skipped, no
        # audit ref exists, integrate was skipped, resilience woke the
        # supervisor.  Mechanism is UNOBSERVED at the log level (logs endpoint
        # 403 unauthenticated); this profile asserts no cause.
        "resumed_run_id": "50159545593",
        "predecessor_run_id": "50155721607",
        "raw": ORCH / "CYCLE_50159545593_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50159545593_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50155721607.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50159545593.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 9,
        "changed_paths_include": ("product/audit_readiness.py",),
        "cycle_test": "product/tests/test_cycle_50159545593.py",
        "state_block": "cycle_50159545593_operational_resume",
        # No new counter-content family measured this cycle; the v68
        # rejection/incumbent deliverable was unchanged by the 50159545593
        # snapshot (it only added orchestration/dossier artifacts).  Consume
        # the last verified fixed-path family pins unchanged (REPORTED-ONLY).
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },

    "50168044333": {
        # Operational resume of persisted producer snapshot 50168044333 (team
        # job failed at "Run lane cycle" after 16 s, exit code 1, only generic
        # annotation; no quantum/model-health marker observable).  The
        # workflow's if:always() persist step published the team ref, but the
        # ref is byte-identical to the 50164366553/50159545593 snapshot
        # (f9f553e4) — ZERO durable delta.  No audit ref, no gate, no
        # integrate.  This profile targets that snapshot and makes it
        # audit-ready without inventing a cause or a verdict.
        "resumed_run_id": "50168044333",
        "predecessor_run_id": "50159545593",
        "raw": ORCH / "CYCLE_50168044333_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50168044333_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50159545593.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50168530808.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_team_step",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 0,
        "changed_paths_include": [],
        "cycle_test": "product/tests/test_cycle_50168530808.py",
        "state_block": "cycle_50168530808_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50168530808": {"alias_of": "50168044333"},
    "50173304527": {
        # Operational resume of persisted producer snapshot 50168530808 (audit
        # job failed at "Independent audit" after 17 s, exit code 1, only the
        # generic annotation; gate/persist skipped, logs 403).  Unlike every
        # earlier exit-1 resume, this cycle also committed a LOCAL
        # reproduction of the identical audit command (same wrapper via the
        # bootstrap re-exec, same slot key GITHUB_RUN_ID, same prompt, same
        # lab/product base, same mounted team worktree): rc=1 in 16 s with
        # "Free usage limit reached" and the wrapper's non-retryable
        # fall-through, i.e. a signature match on every computed field.
        # The CI job logs are STILL unread (403), so the CI-side error line
        # remains an inference; mechanism_kind="reproduced_audit_step"
        # records exactly that bounded split and fails closed if the
        # reproduction artifact or its signature match disappears.
        "resumed_run_id": "50168530808",
        "predecessor_run_id": "50168044333",
        "run_id": "50173304527",
        "raw": ORCH / "CYCLE_50168530808_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50168530808_resume_diagnosis.json",
        # The resumed snapshot 50168530808 committed its own report; the
        # earlier 50168044333 snapshot was zero-delta and has no report file.
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50168530808.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50173304527.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "reproduced_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 8,
        "changed_paths_include": ("product/tests/test_cycle_50168530808.py",),
        "cycle_test": "product/tests/test_cycle_50173304527.py",
        "state_block": "cycle_50173304527_operational_resume",
        "audit_step_reproduction": ORCH
            / "CYCLE_50173304527_audit_step_reproduction.json",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50181613221": {
        # Operational resume of persisted producer snapshot 50173304527 (team
        # job failed at "Run lane cycle" after 2704 s: the workflow's 2700 s
        # work quantum expired, exit 78, pid 2342; state validation and
        # write-scope steps skipped; always-run persist published the partial
        # 11-file delta 0efd1253 over 50168530808's d6a1c605).  The snapshot
        # committed the orchestration diagnosis/reproduction code but was cut
        # off before its own report, state block and audit-readiness dossier.
        # This resume completes those artifacts and re-verifies the v68
        # rejection/incumbent deliverable.  Observed from public check-run
        # annotations, not inferred.
        "resumed_run_id": "50173304527",
        "predecessor_run_id": "50168530808",
        "raw": ORCH / "CYCLE_50173304527_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50173304527_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50173304527.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50181613221.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 11,
        "changed_paths_include": (
            "product/free_usage_limit_repro.py",
            "product/run_jobs_snapshot.py",
            "product/tests/test_cycle_50173304527.py",
        ),
        "cycle_test": "product/tests/test_cycle_50181613221.py",
        "state_block": "cycle_50181613221_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50184554708": {
        # Operational resume of persisted producer snapshot 50181613221.  That
        # snapshot's TEAM job succeeded end to end - lane cycle 828 s, producer
        # state validation green, write scope green, always-run persist
        # published a 10-file committed delta 7f9f2d7e over 0efd1253 - and the
        # snapshot had already completed its own report, state block and
        # dossier.  The AUDIT job's "Independent audit" agent step then failed
        # after 16.0 s with exit code 1 and exactly one generic annotation; the
        # gate-reader and audit-persist steps were skipped, no audit ref
        # exists, integrate was skipped, and the run is UNADJUDICATED.  CI job
        # logs remain unread (endpoint 403), so the mechanism status stays
        # UNOBSERVED; mechanism_kind="signature_audit_step" adds only a
        # fail-closed cross-check of the committed signature artifact, which
        # COMPUTES (never observes) the wrapper's exit-1 path, the model each
        # job's slot hashed (audit: GITHUB_RUN_ID -> opencode/mimo-v2.6-flash-
        # free; team: core:product:v68:<run> -> opencode/deepseek-v4.1-flash-
        # free) and the 16.0 s duration match against the committed local
        # reproduction of the identical command.
        "resumed_run_id": "50181613221",
        "predecessor_run_id": "50173304527",
        "raw": ORCH / "CYCLE_50181613221_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50181613221_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50181613221.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50184554708.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "signature_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 10,
        "changed_paths_include": (
            "product/tests/test_cycle_50181613221.py",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50184554708.py",
        "state_block": "cycle_50184554708_operational_resume",
        "audit_step_signature": ORCH
            / "CYCLE_50181613221_audit_step_signature.json",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50191816347": {
        # Operational resume of persisted producer snapshot 50184554708.  That
        # snapshot's TEAM job was cut off by the workflow's own 2700 s work
        # quantum (public annotations: LEX_WORK_QUANTUM_EXPIRED seconds=2700
        # pid=2618, exit code 78) at "Run lane cycle" after 2706.0 s, so the
        # producer state-validation and lane write-scope steps were SKIPPED and
        # the always-run persist step published its 10-file committed delta
        # 74421c6a over 7f9f2d7e - which already contains the snapshot's own
        # report, state block and dossier.  audit and integrate were skipped by
        # the workflow condition, no audit ref exists, and the run is
        # UNADJUDICATED.  The mechanism is OBSERVED from check-run annotations
        # (logs endpoint 403, unread), never inferred.  This resume adds the
        # population-level abstention/content invariant scan of every shipped
        # bundle (v68 P0's rejection/incumbent leg measured at population
        # scale, not only on the falsifier sample).
        "resumed_run_id": "50184554708",
        "predecessor_run_id": "50181613221",
        "raw": ORCH / "CYCLE_50184554708_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50184554708_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50184554708.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50191816347.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 10,
        "changed_paths_include": (
            "product/tests/test_cycle_50184554708.py",
            "product/audit_step_signature.py",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50191816347.py",
        "state_block": "cycle_50191816347_operational_resume",
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50191816347.json",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50198913839": {
        # Operational resume of persisted producer snapshot 50191816347
        # (itself an accepted-by-resume audit-ready snapshot of 50184554708).
        # Run 50198913839's TEAM job failed at "Run lane cycle" after 407.0 s
        # with exit code 67 and the explicit control-plane annotation
        # LEX_ZERO_DELTA_REPAIR.  Per factory-wide requirement 4 / the
        # run-ox-with-retry.sh contract, rc 67 fires only on repair rounds
        # when HEAD is unchanged and `git status --porcelain` is empty: it
        # means the producer found nothing to do, NOT a product, evidence or
        # human-gate problem.  The always-run persist step force-pushed the
        # unchanged tree (same commit as 50191816347: 126ffa39); there is no
        # new product delta.  Audit and integrate were skipped, no audit ref
        # exists, and the run is UNADJUDICATED.  This resume records the
        # public run/jobs snapshot and the observed zero-delta diagnosis so
        # the next auditor can adjudicate the already-audit-ready 50191816347
        # snapshot without re-deriving the failure.
        "resumed_run_id": "50198913839",
        "predecessor_run_id": "50191816347",
        "raw": ORCH / "CYCLE_50198913839_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50198913839_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50191816347.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50198913839.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_zero_delta",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 67,
        "changed_files": 0,
        "changed_paths_include": [],
        "cycle_test": "product/tests/test_cycle_50198913839.py",
        "state_block": "cycle_50198913839_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50200162149": {
        # Operational resume of the 50200162149 producer snapshot (team
        # job SUCCESS, persisted snapshot 6ee1f0f8 = commit
        # "product cycle 50200162149 repair 0" carrying the 50198913839
        # operational-resume package over predecessor 126ffa39).  The
        # independent-audit agent step then failed after 17 s with exit
        # code 1 and only the generic annotation "Process completed with
        # exit code 1." (no quantum/model-health/provider marker).  Gate
        # reader and audit-persist steps were skipped, no audit ref
        # exists, integrate skipped, resilience woke the supervisor.
        # Mechanism is UNOBSERVED at the log level (logs endpoint 403
        # unauthenticated); this profile asserts no cause.  The durable
        # delta is the committed 7-file 50198913839 resume package; no
        # product code or frozen artifact changed.
        "resumed_run_id": "50200162149",
        "predecessor_run_id": "50198913839",
        "raw": ORCH / "CYCLE_50200162149_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50200162149_audit_step_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50198913839.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50200162149.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 7,
        "changed_paths_include": ("product/audit_readiness.py", "state/product.json"),
        "cycle_test": "product/tests/test_cycle_50200162149.py",
        "state_block": "cycle_50200162149_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },

    "50203914755": {
        "resumed_run_id": "50203914755",
        "predecessor_run_id": "50200162149",
        "raw": ORCH / "CYCLE_50203914755_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50203914755_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50200162149.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50203914755.md",
        "classification": "NO_GATE_NO_AUDIT_REF_UNOBSERVED",
        # Observable facts (git refs + committed tree only): team snapshot ref
        # origin/cycle/core/product/50203914755/team exists at 68344cbb
        # ("product cycle 50203914755 repair 0"), carrying the 50200162149
        # operational-resume package (6 files over 6ee1f0f8). No
        # origin/cycle/core/product/50203914755/audit ref exists, no
        # results/audit/product/CYCLE_50203914755_GATE.json exists in any ref,
        # and no accept commit exists on origin/lab/product. GitHub jobs API /
        # annotations / logs are unavailable from this environment (403/rate
        # limit), so failing step/mechanism are UNOBSERVED - not a product or
        # evidence defect. Preserved delta is the 50200162149 resume package
        # pointing at the audit-ready 50191816347 deliverable.
        "mechanism_kind": "unobserved_no_gate",
        "delta_kind": "committed",
        "failed_job": None,
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 6,
        "changed_paths_include": ("product/audit_readiness.py",
                                  "reports/product/CYCLE_50200162149.md"),
        "cycle_test": "product/tests/test_cycle_50203914755.py",
        "state_block": "cycle_50203914755_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50155721607.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50207346275": {
        # Operational resume of persisted producer snapshot 50207346275
        # (team job SUCCESS, snapshot ff33524d = commit "product cycle
        # 50207346275 repair 0" carrying the 50203914755 operational-resume
        # package over predecessor 68344cbb, 6 files).  The independent-audit
        # agent step failed after 16.0 s with exit code 1 and only the generic
        # annotation "Process completed with exit code 1."; gate reader and
        # audit-persist steps were skipped, no audit ref exists, integrate was
        # skipped, and the run is UNADJUDICATED.  CI job logs remain unread
        # (endpoint 403): the mechanism is UNOBSERVED, while the wrapper exit
        # path, the slot model each job hashed and the 16.0 s duration match
        # were COMPUTED from committed bytes against the committed local
        # reproduction (INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION).  The
        # durable delta is the committed 6-file 50203914755 resume package;
        # no frozen artifact or bundle byte was changed.  The re-verification
        # this resume adds is the fresh content-family probe and population
        # abstention/content invariant scan captured by executing run
        # 50209752502 (zero regenerated-path violations; disclosed pre-filter
        # residue kept), and the executing run resolves here via the alias
        # below.
        "resumed_run_id": "50207346275",
        "predecessor_run_id": "50203914755",
        "raw": ORCH / "CYCLE_50207346275_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50207346275_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50203914755.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50207346275.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "signature_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 6,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_cycle_50203914755.py",
            "reports/product/CYCLE_50203914755.md",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50207346275.py",
        "state_block": "cycle_50207346275_operational_resume",
        "audit_step_signature": ORCH
            / "CYCLE_50207346275_audit_step_signature.json",
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    "50209752502": {"alias_of": "50207346275"},
    "50213336481": {
        # Operational resume of persisted producer snapshot 50213336481
        # (team ref and team-attempt-1 both at 7b6b97ef, commit "product cycle
        # 50213336481 repair 0" carrying an 80-file delta over 50209752502's
        # dcb1404d: 79 query-cache envelopes plus state/product.json).  No
        # /audit ref, no CYCLE_50213336481_GATE.json in any ref and no accept
        # commit on origin/lab/product (head fe3e1030): UNADJUDICATED.  Jobs,
        # annotations and logs are unavailable here (403), so the mechanism is
        # UNOBSERVED and no provider/model/auth/timeout cause is asserted.
        # The reproducible validation failure ON the snapshot was a reintroduced
        # claim defect set: top-level human_gate_ready was flipped to true while
        # both frozen bars are unmet (guard test 1 failed / 12 passed) and the
        # live_clickable_slice_this_cycle block published values that do not
        # reproduce from the artifact it cites.  Executing run 50215773229
        # preserved the original block byte-exactly, published a corrected
        # block from the artifact's own fields, restored the fail-closed flag,
        # and re-derived this bounded dossier.  No frozen artifact or bar was
        # edited and no gate was minted.
        "resumed_run_id": "50213336481",
        "predecessor_run_id": "50209752502",
        "raw": ORCH / "CYCLE_50213336481_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50213336481_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50207346275.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50213336481.md",
        "classification": "TEAM_JOB_CLAIM_DEFECT_NO_GATE",
        "mechanism_kind": "unobserved_no_gate",
        "delta_kind": "committed",
        "failed_job": None,
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 80,
        "changed_paths_include": (
            "state/product.json",
            "results/product/query_cache/",
        ),
        "cycle_test": "product/tests/test_cycle_50213336481.py",
        "state_block": "cycle_50213336481_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50215773229": {"alias_of": "50213336481"},
    "50217791825": {
        # Operational resume of persisted producer snapshot 50215773229 (team
        # ref and team-attempt-1 both at a753d536, commit "product cycle
        # 50215773229 repair 0", a 9-file delta over 50213336481's 7b6b97ef:
        # product/audit_readiness.py, product/tests/test_cycle_50213336481.py,
        # reports/product/CYCLE_50213336481.md, the 50213336481 dossier, the
        # incidents manifest + preserved unreproducible state block + resume
        # diagnosis + run_jobs_raw, and state/product.json).  The TEAM job of
        # run 50215773229 SUCCEEDED end to end (lane cycle, producer state
        # validation and write scope all green, always-run persist published
        # the delta); the AUDIT job's "Independent audit" agent step then
        # failed after 17.0 s with exit code 1, the gate reader and audit
        # persist steps were skipped, no /audit ref exists, no
        # CYCLE_50215773229_GATE.json exists in any ref and no accept commit
        # exists on origin/lab/product (head fe3e1030): UNADJUDICATED.
        # NEW EVIDENCE CLASS: the job-logs endpoint answered HTTP 200 to this
        # resuming run's persisted token, so the CI log BODY is committed and
        # read - the OpenCode CLI printed "Free usage limit reached" on the
        # pool-selected slot model (opencode/big-pickle, requested
        # opencode/x-preview-f-free, attempt 1/8) and the wrapper's own
        # non-retryable fall-through produced the single generic annotation.
        # mechanism_kind="observed_audit_log" therefore asserts an OBSERVED
        # log-level cause (status OBSERVED_LOGS_AVAILABLE_NO_QUANTUM) instead
        # of the UNOBSERVED/INFERENCE ceilings earlier audit-step failures
        # had to publish, and cross-checks the committed log's sha256/bytes
        # against the evidence artifact.  No frozen artifact or bar was
        # edited and no gate was minted.
        "resumed_run_id": "50215773229",
        "predecessor_run_id": "50213336481",
        "raw": ORCH / "CYCLE_50215773229_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50215773229_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50213336481.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50217791825.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_audit_log",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 9,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_cycle_50213336481.py",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50217791825.py",
        "state_block": "cycle_50217791825_operational_resume",
        "audit_job_log_evidence": ORCH
            / "CYCLE_50215773229_audit_job_log_evidence.json",
        "audit_job_log_classification": "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED",
        "audit_job_log_model": "opencode/big-pickle",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50223668766": {
        # Operational resume of persisted producer snapshot 50217791825 (team
        # ref and team-attempt-1 both at 059e57b7, commit "product cycle
        # 50217791825 repair 0", a 9-file delta over 50215773229's a753d536).
        # That run's TEAM job failed at "Run lane cycle" after 2705.0 s: the
        # public check-run annotations and the committed team job log both
        # show LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323 and exit code 78.
        # Producer state validation and write scope were skipped; the
        # always-run persist step published the 9-file delta; audit and
        # integrate were skipped, no audit ref exists, no gate file exists in
        # any ref and no accept commit exists on origin/lab/product: the run
        # is UNADJUDICATED.  The quantum-killed snapshot was TRUNCATED: its
        # own cycle test expected the report, state block and dossier it never
        # wrote and pinned two family artifacts to CYCLE_50213336481.json (a
        # resume-only cycle).  Executing run 50223668766 completed those
        # audit-readiness surfaces, corrected the two dangling test constants
        # to the pinned family artifact CYCLE_50209752502.json, regenerated
        # the 50217791825 dossier (PASS, all 10 checks) and re-verified the
        # slice and the v68 rejection/incumbent leg from committed bytes.  No
        # frozen artifact or bar was edited and no gate was minted.
        "resumed_run_id": "50217791825",
        "predecessor_run_id": "50215773229",
        "raw": ORCH / "CYCLE_50217791825_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50217791825_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50217791825.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50223668766.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 9,
        "changed_paths_include": (
            "product/audit_job_log_evidence.py",
            "product/audit_readiness.py",
            "product/tests/test_cycle_50217791825.py",
        ),
        "cycle_test": "product/tests/test_cycle_50223668766.py",
        "state_block": "cycle_50223668766_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50226453430": {
        # Operational resume of persisted producer snapshot 50226453430 (team
        # ref and team-attempt-1 at 7fe4f1f7, commit "product cycle 50226453430
        # repair 0"), a 54-file delta over predecessor 50223668766's 3a4d0d1d:
        # 23 added + 31 modified OpenCaseLaw query-cache envelopes, all under
        # results/product/query_cache/ (27 body changes, 4 fetched_at-only,
        # params unchanged, all status 200).  The TEAM job of run 50226453430
        # SUCCEEDED end to end (Run lane cycle, producer state validation,
        # write scope and always-run persist all green); the AUDIT job's
        # "Independent audit" agent step then failed after 16.0 s with exit
        # code 1, the gate reader and audit persist steps were skipped, no
        # /audit ref exists, no CYCLE_50226453430_GATE.json exists in any ref
        # and no accept commit exists on origin/lab/product (head fe3e1030):
        # the run is UNADJUDICATED.  The job-logs endpoint answered HTTP 200 to
        # the resuming run's persisted token, so the audit job log is
        # committed and read: the OpenCode CLI printed "Free usage limit
        # reached" on the pool-selected slot model
        # (opencode/deepseek-v4.1-flash-free, requested opencode/x-preview-f-free,
        # attempt 1/8) and the wrapper's own non-retryable fall-through emitted
        # the single generic exit-1 annotation.  mechanism_kind=
        # "observed_audit_log" therefore records an OBSERVED log-level cause
        # (status OBSERVED_LOGS_AVAILABLE_NO_QUANTUM), not an inference; no
        # work quantum, model-health gate or other provider/auth cause is
        # asserted.  Executing run 50228393036 (alias below) preserved the
        # 54-file delta byte-for-byte, added the bounded audit-readiness
        # surfaces and re-verified the slice and the v68 rejection/incumbent
        # leg from committed bytes.  No frozen artifact or bar was edited and
        # no gate was minted.
        "resumed_run_id": "50226453430",
        "predecessor_run_id": "50223668766",
        "raw": ORCH / "CYCLE_50226453430_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50226453430_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50223668766.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50226453430.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_audit_log",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 54,
        "changed_paths_include": (
            "results/product/query_cache/",
        ),
        "cycle_test": "product/tests/test_cycle_50226453430.py",
        "state_block": "cycle_50226453430_operational_resume",
        "audit_job_log_evidence": ORCH
            / "CYCLE_50226453430_audit_job_log_evidence.json",
        "audit_job_log_classification": "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED",
        "audit_job_log_model": "opencode/deepseek-v4.1-flash-free",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50228393036": {
        # Operational resume of persisted producer snapshot 50228393036 (team
        # ref and team-attempt-1 at 53035249, commit "product cycle 50228393036
        # repair 0"), an 11-file delta over predecessor 50226453430's 7fe4f1f7:
        # the bounded audit-readiness surfaces of that cycle (profile, report,
        # state block, cycle test, dossier, raw/diagnosis/log-evidence and the
        # committed team+audit job logs) plus state/product.json.  The TEAM job
        # of run 50228393036 SUCCEEDED end to end (Run lane cycle 1197 s,
        # Validate active MVP producer state, Enforce lane write scope and
        # Persist team snapshot all green); the AUDIT job's "Independent audit"
        # agent step then failed after 16.0 s with exit code 1, the gate reader
        # and audit persist steps were skipped, no /audit ref exists, no
        # CYCLE_50228393036_GATE.json exists in any ref and no accept commit
        # exists on origin/lab/product (head fe3e1030): the run is
        # UNADJUDICATED.  The job-logs endpoint answered HTTP 200 to the
        # resuming run's persisted token, so the audit job log is committed and
        # read: the OpenCode CLI printed "Free usage limit reached" on the
        # pool-selected slot model (opencode/nemotron-3.5-lightning-free,
        # requested opencode/x-preview-f-free, attempt 1/8) and the wrapper's
        # own non-retryable fall-through emitted the single generic exit-1
        # annotation.  mechanism_kind="observed_audit_log" therefore records an
        # OBSERVED log-level cause (status OBSERVED_LOGS_AVAILABLE_NO_QUANTUM),
        # not an inference; no work quantum, model-health gate or other
        # provider/auth cause is asserted.  Executing run 50231558548 (alias
        # below) preserved the 11-file delta byte-for-byte, added the
        # audit-readiness surfaces for THIS run and re-verified the slice, the
        # v68 rejection/incumbent leg and the abstention invariant from
        # committed bytes.  No frozen artifact or bar was edited and no gate
        # was minted.
        "resumed_run_id": "50228393036",
        "predecessor_run_id": "50226453430",
        "raw": ORCH / "CYCLE_50228393036_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50228393036_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50226453430.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50228393036.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_audit_log",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 11,
        "changed_paths_include": (
            "results/product/audit_readiness/",
            "results/product/orchestration/",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50228393036.py",
        "state_block": "cycle_50228393036_operational_resume",
        "audit_job_log_evidence": ORCH
            / "CYCLE_50228393036_audit_job_log_evidence.json",
        "audit_job_log_classification": "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED",
        "audit_job_log_model": "opencode/nemotron-3.5-lightning-free",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50231558548": {
        # Operational resume of persisted producer snapshot 50231558548 (team
        # ref at ef74e5f6, commit "product cycle 50231558548 repair 0"), a
        # 12-file delta over predecessor 50228393036's 53035249: the bounded
        # audit-readiness package that cycle built for run 50228393036
        # (profile, report, state block, cycle test, dossier, raw/diagnosis/
        # log-evidence and the committed team+audit job logs) plus
        # state/product.json.  The TEAM job of run 50231558548 SUCCEEDED end
        # to end (Run lane cycle 2417.0 s, Validate active MVP producer state,
        # Enforce lane write scope and Persist team snapshot all green); the
        # AUDIT job's "Independent audit" agent step then failed after 16.0 s
        # with exit code 1, the gate reader and audit persist steps were
        # skipped, no /audit ref exists, no CYCLE_50231558548_GATE.json exists
        # in any ref and no accept commit exists on origin/lab/product (head
        # fe3e1030): the run is UNADJUDICATED.  In executing run 50237163143
        # the job-logs endpoint answered HTTP 403 ("Must have admin rights to
        # Repository"), so the CI log body was NOT readable and the mechanism
        # is UNOBSERVED: only the public check-run annotation (one generic
        # "Process completed with exit code 1.") and the 16.0 s step duration
        # are asserted, and no provider, model, auth, timeout or quota cause
        # is claimed.  mechanism_kind="unobserved_audit_step" records exactly
        # that ceiling.  The durable delta is the preserved 50228393036
        # package; executing run 50237163143 kept its bytes unchanged and
        # added the audit-readiness surfaces for THIS run (a real, non-alias
        # profile 50231558548 with alias 50237163143 -> 50231558548, report,
        # state block, cycle test and PASS dossier).  No frozen artifact, bar
        # or bundle byte was edited and no gate was minted.
        "resumed_run_id": "50231558548",
        "predecessor_run_id": "50228393036",
        "raw": ORCH / "CYCLE_50231558548_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50231558548_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50228393036.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50231558548.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 12,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "state/product.json",
            "results/product/audit_readiness/",
        ),
        "cycle_test": "product/tests/test_cycle_50231558548.py",
        "state_block": "cycle_50231558548_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50237163143": {
        # Operational resume of persisted producer snapshot 50237163143 (team
        # ref at 0e6942f8, commit "product cycle 50237163143 repair 0"), a
        # 10-file delta over predecessor 50231558548's ef74e5f6: the bounded
        # audit-readiness package that cycle built for run 50231558548
        # (profile, report, state block, cycle test, dossier, raw/diagnosis/
        # step-diagnosis artifacts) plus state/product.json and two stale
        # historical alias assertions.  The TEAM job of run 50237163143
        # SUCCEEDED end to end (Run lane cycle 752.0 s, Validate active MVP
        # producer state, Enforce lane write scope and Persist team snapshot
        # all green); the AUDIT job's "Independent audit" agent step then
        # failed after 16.0 s with exit code 1, the gate reader and audit
        # persist steps were skipped, no /audit ref exists, no
        # CYCLE_50237163143_GATE.json exists in any ref and no accept commit
        # exists on origin/lab/product (head fe3e1030): the run is
        # UNADJUDICATED.  In executing run 50239410386 the job-logs endpoint
        # answered HTTP 403, so the CI log body was NOT readable and the
        # mechanism is UNOBSERVED: only the public check-run annotation (one
        # generic "Process completed with exit code 1.") and the 16.0 s step
        # duration are asserted, and no provider, model, auth, timeout or
        # quota cause is claimed.  mechanism_kind="unobserved_audit_step"
        # records exactly that ceiling.  No frozen artifact, bar or bundle
        # byte was edited and no gate was minted.
        "resumed_run_id": "50237163143",
        "predecessor_run_id": "50231558548",
        "raw": ORCH / "CYCLE_50237163143_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50237163143_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50231558548.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50237163143.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 10,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "reports/product/CYCLE_50231558548.md",
            "state/product.json",
            "results/product/audit_readiness/",
        ),
        "cycle_test": "product/tests/test_cycle_50237163143.py",
        "state_block": "cycle_50237163143_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50239410386": {
        # Operational resume of persisted producer snapshot 50239410386 (team
        # ref at cbb0b633, commit "product cycle 50237163143: operational resume
        # audit-readiness package (run 50239410386, dirV68)"), a 10-file delta
        # over predecessor 50237163143's 0e6942f8: the audit-readiness package
        # that cycle built for run 50237163143 (profile, report, state block,
        # cycle test, dossier, raw/diagnosis/step-diagnosis artifacts) plus
        # state/product.json and two advanced historical alias assertions.  The
        # TEAM job of run 50239410386 SUCCEEDED end to end (Run lane cycle
        # 602.0 s, Validate active MVP producer state, Enforce lane write scope
        # and Persist team snapshot all green); the AUDIT job's "Independent
        # audit" agent step then failed after 16.0 s with exit code 1, the
        # gate reader and audit persist steps were skipped, no /audit ref
        # exists, no CYCLE_50239410386_GATE.json exists in any ref and no
        # accept commit exists on origin/lab/product (head fe3e1030): the run
        # is UNADJUDICATED.  In executing run 50241333874 the job-logs
        # endpoint answered HTTP 403, so the CI log body was NOT readable and
        # the mechanism is UNOBSERVED: only the public check-run annotation
        # (one generic "Process completed with exit code 1.") and the 16.0 s
        # step duration are asserted, and no provider, model, auth, timeout or
        # quota cause is claimed.  mechanism_kind="unobserved_audit_step"
        # records exactly that ceiling.  No frozen artifact, bar or bundle
        # byte was edited and no gate was minted.
        "resumed_run_id": "50239410386",
        "predecessor_run_id": "50237163143",
        "raw": ORCH / "CYCLE_50239410386_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50239410386_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50237163143.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50239410386.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 10,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "reports/product/CYCLE_50237163143.md",
            "state/product.json",
            "results/product/audit_readiness/",
        ),
        "cycle_test": "product/tests/test_cycle_50239410386.py",
        "state_block": "cycle_50239410386_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50241333874": {"alias_of": "50239410386"},
    "50243146932": {
        # Run 50243146932 is the FIRST resumed snapshot in this chain whose
        # producer was killed by the work quantum BEFORE committing anything:
        # its team ref is byte-identical to predecessor 50241333874's team ref
        # (ac96cf3e3), so the always-run persist step published an unchanged
        # tree.  Mechanism and delta therefore point in DIFFERENT directions
        # (mechanism_kind="observed": the quantum expiry IS annotated;
        # delta_kind="zero": there is no committed delta to re-verify), which
        # is exactly the combination the summary text must not paper over with
        # "durable delta present".  The predecessor's package is the
        # audit-ready deliverable; this run's own surfaces are the raw
        # snapshot, the resume diagnosis, this dossier, the report and the
        # cycle test.
        "resumed_run_id": "50243146932",
        "predecessor_run_id": "50241333874",
        "raw": ORCH / "CYCLE_50243146932_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50243146932_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50239410386.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50243146932.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50243146932.py",
        "state_block": "cycle_50243146932_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50249614615": {
        # Operational resume of persisted producer snapshot 50249614615 (team
        # ref f166f4cf, commit "product cycle 50249614615 repair 0"), an 8-file
        # committed delta over predecessor 50243146932's ac96cf3e: that
        # cycle's audit-readiness package (profile, report, state block, cycle
        # test, dossier, raw/diagnosis/step-diagnosis artifacts) plus the
        # audit_readiness summary claim-discipline repair.  The TEAM job of
        # run 50249614615 SUCCEEDED end to end (Run lane cycle 2298.0 s,
        # Validate active MVP producer state, Enforce lane write scope and
        # Persist team snapshot all green); the AUDIT job's "Independent
        # audit" agent step then failed after 16.0 s with exit code 1, the
        # gate reader and audit persist steps were skipped, integrate was
        # skipped, resilience succeeded, and no /audit ref, gate file or
        # accept commit exists: the run is UNADJUDICATED.  In executing run
        # 50255701565 the job-logs endpoint answered HTTP 403, so the CI log
        # body was NOT readable and the mechanism is UNOBSERVED; only the
        # public run/jobs snapshot, the 16.0 s step duration and the generic
        # "Process completed with exit code 1." check-run annotation are
        # asserted.  No frozen artifact, bar or bundle byte was edited and no
        # gate was minted.  This resume also ships a query-map product delta
        # (stale detail panel fixed across progressive bundle refreshes) with
        # probe + tests, disclosed in the report.
        "resumed_run_id": "50249614615",
        "predecessor_run_id": "50243146932",
        "raw": ORCH / "CYCLE_50249614615_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50249614615_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50243146932.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50249614615.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 8,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "reports/product/CYCLE_50243146932.md",
            "state/product.json",
            "results/product/audit_readiness/",
        ),
        "cycle_test": "product/tests/test_cycle_50249614615.py",
        "state_block": "cycle_50249614615_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50255701565": {"alias_of": "50249614615"},
    "50260874387": {
        # Operational resume of persisted producer snapshot 50260874387 (team
        # job failed at "Run lane cycle" after the 2700 s work quantum expired:
        # LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2338, exit code 78, read
        # from the COMMITTED team job log fetched HTTP 200 with the
        # runner-persisted checkout token).  State validation and write scope
        # were skipped, the always-run persist published the 7-file snapshot
        # 58b15f29 over predecessor 50255701565's 59d3451f (the complete
        # CYCLE_50255701565 diagnosis package), audit and integrate were
        # skipped, resilience succeeded: UNADJUDICATED, not rejected.  The
        # producer was cut off before its own report, state block and dossier;
        # this resume writes them, plus the audit job log evidence for
        # 50249614615 (Free usage limit reached -> rc=1, the same class as
        # 50255701565) and a runnable FAST-MVP delta: the one-command
        # entry-point end-to-end check (product/vertical_slice_e2e.py).
        "resumed_run_id": "50260874387",
        "predecessor_run_id": "50255701565",
        "raw": ORCH / "CYCLE_50260874387_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50260874387_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50249614615.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50260874387.md",
        # Classification string is owned by the committed team step
        # diagnosis (orchestration.classification) and must match it.
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "failed_step_seconds": 2705.0,
        "changed_files": 7,
        "changed_paths_include": (
            "results/product/orchestration/CYCLE_50255701565_",
            "results/product/audit_readiness/CYCLE_50255701565_audit_readiness.json",
        ),
        "cycle_test": "product/tests/test_cycle_50260874387.py",
        "state_block": "cycle_50260874387_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50268474329": {"alias_of": "50260874387"},
    "50296614392": {
        # Operational resume of run 50296614392 (executing run 50296963192).
        # Ref evidence only (no authenticated GH job logs/annotations): both
        # cycle/core/product/50296614392/team and /team-attempt-1 point at
        # 5e2e289f ("product cycle 50294048746 repair 0"), a 6-file committed
        # delta over 1799bf27 that contains the 50292431522 operational-resume
        # package (diagnosis + 2 passing vertical-slice artifacts + cycle test
        # + report + state block). No audit ref, no gate file in any ref, no
        # accept commit on origin/lab/product: UNADJUDICATED. The team
        # snapshot was persisted, so the producer's committed work is the
        # deliverable; CI-side failure mechanism is UNOBSERVED (no logs).
        # This resume preserves that package, records ref-evidence diagnosis,
        # and re-verifies the canonical vertical slice.
        "resumed_run_id": "50296614392",
        "predecessor_run_id": "50292431522",
        "raw": ORCH / "CYCLE_50296614392_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50296614392_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50292431522.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50296614392.md",
        "classification": "TEAM_SNAPSHOT_PERSISTED_NO_AUDIT_NO_GATE",
        "mechanism_kind": "unobserved_no_gate",
        "delta_kind": "committed",
        "failed_job": "unknown",
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 6,
        "changed_paths_include": (
            "results/product/orchestration/CYCLE_50292431522_resume_diagnosis.json",
            "results/product/vertical_slice/CYCLE_50294048746_vertical_slice_e2e.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50296614392.py",
        "state_block": "cycle_50296614392_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50296963192": {
        # Operational resume of run 50296963192 (executing run 50299704004).
        # Ref evidence only (no authenticated GH job logs/annotations): both
        # cycle/core/product/50296963192/team and /team-attempt-1 point at
        # 6c42bf58f5ec ("product cycle 50296963192 repair 0"), a 9-file
        # committed delta over 5e2e289f that carries the 50296614392
        # operational-resume package (ref-evidence diagnosis + PASS dossier +
        # two passing vertical-slice artifacts + cycle test + report + state
        # block). No audit ref, no gate file in any ref, no accept commit on
        # origin/lab/product: UNADJUDICATED. The CI-side mechanism is
        # UNOBSERVED; no cause is invented. This resume preserves that package,
        # records the ref-evidence diagnosis, re-verifies the canonical slice,
        # and adds a reset-view control to the shipped query map.
        "resumed_run_id": "50296963192",
        "predecessor_run_id": "50296614392",
        "raw": ORCH / "CYCLE_50296963192_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50296963192_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50296614392.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50296963192.md",
        "classification": "TEAM_SNAPSHOT_PERSISTED_NO_AUDIT_NO_GATE",
        "mechanism_kind": "unobserved_no_gate",
        "delta_kind": "committed",
        "failed_job": "unknown",
        "quantum_seconds": None,
        "exit_code": None,
        "changed_files": 9,
        "changed_paths_include": (
            "results/product/orchestration/CYCLE_50296614392_resume_diagnosis.json",
            "results/product/audit_readiness/CYCLE_50296963192_audit_readiness.json",
            "results/product/vertical_slice/CYCLE_50296963192_vertical_slice_e2e.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50296963192.py",
        "state_block": "cycle_50296963192_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50299704004": {"alias_of": "50296963192"},
    "50304170537": {
        # Operational resume of persisted producer snapshot 50304170537 (team
        # ref d7088193, "product cycle 50299704004 repair 0"), whose public
        # run/jobs snapshot (unauthenticated REST API HTTP 200) shows the team
        # job's "Run lane cycle" step failing in 16 s with only the generic
        # annotation "Process completed with exit code 1."; no quantum,
        # model-health, zero-delta or scope marker was published, job logs are
        # HTTP 403, so the CI mechanism stays UNOBSERVED. "Validate active MVP
        # producer state" and "Enforce lane write scope" were skipped and
        # audit/integrate were skipped; if:always() persist still published
        # d7088193, the 13-file committed delta over predecessor 6c42bf58 (run
        # 50296963192's team snapshot) carrying the 50296963192
        # operational-resume package (exec 50299704004): reset-view control +
        # probe + test, audit-readiness dossier, vertical-slice/adapter/reset
        # artifacts, cycle test, report and state block. No audit ref, no gate
        # file in any ref, no accept commit -> UNADJUDICATED. Run 50304170537
        # itself added zero bytes; this resume preserves the 13-file delta and
        # re-verifies the slice.
        "resumed_run_id": "50304170537",
        "predecessor_run_id": "50296963192",
        "raw": ORCH / "CYCLE_50304170537_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50304170537_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50296963192.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50304170537.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_team_step",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 13,
        "changed_paths_include": (
            "product/reset_view_probe.js",
            "product/static/query.html",
            "reports/product/CYCLE_50296963192.md",
            "results/product/orchestration/CYCLE_50296963192_resume_diagnosis.json",
            "results/product/vertical_slice/CYCLE_50299704004_vertical_slice_e2e.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50304170537.py",
        "state_block": "cycle_50304170537_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50304599037": {"alias_of": "50304170537"},
    "50307924466": {
        # Operational resume of persisted producer snapshot 50304599037 (team
        # ref f330ff6f, "product cycle 50304599037 repair 0"), whose public
        # run/jobs snapshot (unauthenticated REST API HTTP 200) shows the TEAM
        # job SUCCEEDING (all 10 steps green: lane cycle 947 s, state
        # validation, write scope, persist published f330ff6f) and the audit
        # job's "Independent audit" step failing after 17 s with only the
        # generic annotation "Process completed with exit code 1." (raw_details
        # empty); the gate reader and audit persist steps were skipped, so no
        # audit ref, no gate file in any ref and no accept commit exist ->
        # UNADJUDICATED. Job logs are HTTP 403, so the CI mechanism stays
        # UNOBSERVED. Measured this cycle from the public API: the last 8
        # completed main product runs all concluded failure; whenever the
        # audit step ran (5 of 8) it failed in 16-17 s with the identical
        # empty-raw_details annotation, a signature shared with run 50275528910
        # whose READABLE log recorded AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED
        # (supporting comparison only, not asserted as this run's cause; the
        # free-model pool was healthy at 13:46:18Z, ~2 min after the failure).
        # The 14-file snapshot over d7088193 carries the 50304170537
        # operational-resume package plus the result-count leg; this resume
        # adds the counter-evidence provenance disclosure (query.html reason +
        # seam line, probe, test wired into MVP_CORE_TESTS) and the 50304599037
        # audit package.
        "resumed_run_id": "50304599037",
        "predecessor_run_id": "50304170537",
        "raw": ORCH / "CYCLE_50304599037_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50304599037_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50304170537.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50304599037.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 14,
        "changed_paths_include": (
            "product/result_count_probe.js",
            "product/static/query.html",
            "reports/product/CYCLE_50304170537.md",
            "results/product/orchestration/CYCLE_50304170537_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50307924466.py",
        "state_block": "cycle_50304599037_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50316305611": {
        # Operational resume of persisted producer snapshot 50307924466 (team
        # ref f58bdbdd, "product cycle 50307924466 repair 0"), whose TEAM job
        # failed at "Run lane cycle" after 2705 s when the 2700 s work quantum
        # expired: public check-run annotations read LEX_WORK_QUANTUM_EXPIRED
        # seconds=2700 pid=2324, "Agent quantum ended cleanly; workflow must
        # snapshot and resume rather than hang.", "Process completed with
        # exit code 78."; state validation and write scope were skipped, the
        # always-run persist step published the 13-file snapshot f58bdbdd over
        # f330ff6f, audit and integrate were skipped and resilience succeeded
        # -> UNADJUDICATED (no audit ref, no gate in any ref, no accept
        # commit; job logs HTTP 403, no log body read).  The producer was cut
        # off after committing the counter-evidence provenance disclosure and
        # before writing the CYCLE_50307924466_audit_readiness.json dossier
        # its report/state/test claimed; this resume writes that dossier, the
        # 50307924466 run/jobs raw snapshot + diagnosis, report, state block,
        # cycle test and profile, and re-verifies the runnable slice under
        # run id 50316305611.
        "resumed_run_id": "50307924466",
        "predecessor_run_id": "50304599037",
        "raw": ORCH / "CYCLE_50307924466_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50307924466_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50304599037.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50307924466.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "failed_step_seconds": 2705.0,
        "changed_files": 13,
        "changed_paths_include": (
            "product/counter_evidence_reason_probe.js",
            "reports/product/CYCLE_50304599037.md",
            "results/product/orchestration/CYCLE_50304599037_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50316305611.py",
        "state_block": "cycle_50307924466_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50319869023": {
        # Operational resume of persisted producer snapshot 50316305611 (team
        # ref bb78f212, "product cycle 50316305611 repair 0").  Its public
        # run/jobs snapshot (unauthenticated REST API HTTP 200) shows the TEAM
        # job SUCCEEDING end to end (all 10 steps green: lane cycle 902 s,
        # producer state validation, write scope and always-run persist
        # published the 12-file snapshot bb78f212 over f58bdbdd) and the audit
        # job's "Independent audit" step failing after 16.0 s (14:51:01Z ->
        # 14:51:17Z) with only the generic annotation "Process completed with
        # exit code 1." (raw_details empty); the gate reader and audit persist
        # steps were skipped, so no audit ref, no gate file in any ref and no
        # accept commit exist -> UNADJUDICATED.  Job logs are HTTP 403, so the
        # CI mechanism stays UNOBSERVED: no provider, auth, quota, model or
        # control-plane cause is claimed.  The 12-file snapshot is the
        # completed operational resume of run 50307924466 (PASS dossier,
        # run/jobs raw + diagnosis, report, state block, cycle test and
        # re-verified vertical-slice artifacts); this resume preserves it
        # byte-for-byte and makes the snapshot audit-ready.
        "resumed_run_id": "50316305611",
        "predecessor_run_id": "50307924466",
        "raw": ORCH / "CYCLE_50316305611_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50316305611_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50307924466.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50316305611.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 12,
        "changed_paths_include": (
            "product/tests/test_cycle_50316305611.py",
            "reports/product/CYCLE_50307924466.md",
            "results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json",
            "results/product/orchestration/CYCLE_50307924466_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50319869023.py",
        "state_block": "cycle_50316305611_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50323971378": {
        # Operational resume of persisted producer snapshot 50319869023 (team
        # ref 2245897b, "product cycle 50319869023 repair 0").  Its public
        # run/jobs snapshot (unauthenticated REST API HTTP 200) shows the TEAM
        # job SUCCEEDING end to end (all 10 steps green: lane cycle 1053 s,
        # producer state validation, write scope and always-run persist
        # published the 11-file snapshot 2245897b over bb78f212) and the audit
        # job's "Independent audit" step failing after 16.0 s (15:12:56Z ->
        # 15:13:12Z) with only the generic annotation "Process completed with
        # exit code 1." (raw_details empty, .github line 95); the gate reader
        # and audit persist steps were skipped, so no audit ref, no gate file
        # in any ref and no accept commit exist -> UNADJUDICATED.  Job logs are
        # HTTP 403, so the CI mechanism stays UNOBSERVED: no provider, auth,
        # quota, model or control-plane cause is claimed.  The 11-file
        # snapshot is the completed operational resume of run 50316305611
        # (PASS dossier, run/jobs raw + diagnosis, report, state block, cycle
        # test and re-verified vertical-slice artifacts); this cycle preserves
        # it byte-for-byte, adds the record-metadata search/detail slice
        # (query.html + record_metadata_probe.js + test_record_metadata.py
        # wired into MVP_CORE_TESTS, which grows 14 -> 15) and makes the
        # snapshot audit-ready.
        "resumed_run_id": "50319869023",
        "predecessor_run_id": "50316305611",
        "raw": ORCH / "CYCLE_50319869023_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50319869023_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50316305611.md",
        "current_report": ROOT / "reports" / "product"
                          / "CYCLE_50319869023.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 11,
        "changed_paths_include": (
            "product/tests/test_cycle_50319869023.py",
            "reports/product/CYCLE_50316305611.md",
            "results/product/audit_readiness/CYCLE_50319869023_audit_readiness.json",
            "results/product/orchestration/CYCLE_50316305611_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50323971378.py",
        "state_block": "cycle_50319869023_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50328442359": {
        # Operational resume of run 50323971378 (team ref d7e5acc, 19-file
        # committed delta over 2245897b).  TEAM job succeeded end to end;
        # independent audit failed after 16.0 s with exit code 1 and one
        # generic annotation (.github line 73, empty raw_details); logs are
        # HTTP 403 -> mechanism UNOBSERVED.  No audit ref, no gate, no accept
        # commit -> UNADJUDICATED.  This profile makes the snapshot audit-ready
        # under exec run 50328442359; posture stays fail-closed.
        "resumed_run_id": "50323971378",
        "predecessor_run_id": "50319869023",
        "raw": ORCH / "CYCLE_50323971378_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50323971378_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50319869023.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50323971378.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 19,
        "changed_paths_include": (
            "product/record_metadata_probe.js",
            "product/tests/test_record_metadata.py",
            "reports/product/CYCLE_50319869023.md",
        ),
        "cycle_test": "product/tests/test_cycle_50328442359.py",
        "state_block": "cycle_50323971378_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50333217024": {
        # Operational resume of run 50328442359 (team ref c5a33eb1, 12-file
        # committed delta over d7e5acc).  TEAM job succeeded end to end (lane
        # cycle 1261 s, state validation, write scope and persist published
        # c5a33eb1); independent audit failed after 16.0 s with exit code 1 and
        # one generic annotation (.github line 43, empty raw_details); logs
        # are HTTP 403 -> mechanism UNOBSERVED.  No audit ref, no gate, no
        # accept commit -> UNADJUDICATED.  This cycle preserves the snapshot,
        # adds the counter-authority emphasis toggle slice (QUERY_MAP_MVP §9)
        # and makes the snapshot audit-ready under exec run 50333217024.
        "resumed_run_id": "50328442359",
        "predecessor_run_id": "50323971378",
        "raw": ORCH / "CYCLE_50328442359_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50328442359_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50323971378.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50328442359.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 12,
        "changed_paths_include": (
            "product/tests/test_cycle_50328442359.py",
            "reports/product/CYCLE_50323971378.md",
            "results/product/audit_readiness/CYCLE_50328442359_audit_readiness.json",
            "results/product/orchestration/CYCLE_50323971378_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50333217024.py",
        "state_block": "cycle_50328442359_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50341527624": {
        # Operational resume of run 50338982651 (team ref c8c6d5f2, 1-file
        # committed delta over 011ebb0d).  The persisted snapshot carried ONLY
        # the one-file counter_evidence_span.py incumbent-sweep fix and none of
        # its resume package (report/state block/diagnosis/dossier/cycle test).
        # TEAM job succeeded end to end; independent audit failed after 17.0 s
        # with exit code 1 and one generic annotation (.github line 43, empty
        # raw_details); logs are HTTP 403 -> mechanism UNOBSERVED.  No audit
        # ref, no gate, no accept commit -> UNADJUDICATED.  This cycle preserves
        # the fix, adds a discrimination test proving the sweep no longer skips
        # span-record rows, and makes the snapshot audit-ready under exec run
        # 50341527624.  Posture stays fail-closed; no gate minted.
        "resumed_run_id": "50338982651",
        "predecessor_run_id": "50333217024",
        "raw": ORCH / "CYCLE_50338982651_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50338982651_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50328442359.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50338982651.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 1,
        "changed_paths_include": (
            "product/query/counter_evidence_span.py",
        ),
        "cycle_test": "product/tests/test_cycle_50341527624.py",
        "state_block": "cycle_50338982651_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50346146787": {
        # Operational resume of run 50341527624 (team ref c6e1ec60, 14-file
        # committed delta over c8c6d5f2: the 50338982651 resume package).
        # TEAM job succeeded end to end (lane cycle ~1200 s, state validation,
        # write scope and persist published c6e1ec60); the audit job's
        # Independent audit step failed after 16.0 s with exit code 1 and one
        # generic annotation (.github line 72, empty raw_details); job logs
        # HTTP 403 -> mechanism UNOBSERVED.  No audit ref, no gate, no accept
        # commit -> UNADJUDICATED.  This cycle preserves the snapshot, adds the
        # fresh-network live vertical slice (11/11, full canonical chain) and
        # the fast-fail diagnosis instrument for the recurring audit-step
        # death, and makes the snapshot audit-ready under exec run 50346146787.
        # Posture stays fail-closed; no gate minted.
        "resumed_run_id": "50341527624",
        "predecessor_run_id": "50338982651",
        "raw": ORCH / "CYCLE_50341527624_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50341527624_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50338982651.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50341527624.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 14,
        "changed_paths_include": (
            # The resumed snapshot's OWN delta (over 50338982651's c8c6d5f2),
            # as measured by the committed resume diagnosis - not this cycle's
            # additive working-tree delta.
            "product/audit_readiness.py",
            "product/tests/test_cycle_50341527624.py",
            "reports/product/CYCLE_50338982651.md",
            "results/product/audit_readiness/CYCLE_50341527624_audit_readiness.json",
            "results/product/orchestration/CYCLE_50338982651_resume_diagnosis.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50346146787.py",
        "state_block": "cycle_50341527624_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50209752502.json",
        "content_family_expected": {
            "n_bundles": 58,
            "n_decisions": 5800,
            "n_verified": 76,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50209752502.json",
    },
    "50385426712": {
        # Operational resume of persisted producer snapshot 50383070599
        # (team ref 8dfd84cc, 13-file committed delta over predecessor
        # 50382172727's 17bb3463).  The TEAM job SUCCEEDED end to end (lane
        # cycle green, producer state validation / write scope / persist all
        # green) and the AUDIT job's "Independent audit" step then failed
        # after 17.0 s with exit code 1 and one generic annotation ("Process
        # completed with exit code 1.", .github line 66); the gate reader and
        # audit persist steps were skipped, integrate was skipped, and no
        # audit ref, no gate file in any ref and no accept commit exist ->
        # UNADJUDICATED.  Job logs HTTP 403, so the CI mechanism is UNOBSERVED
        # (no cause invented).  This resume preserves snapshot 8dfd84cc, adds
        # the missing audit-readiness profile for that snapshot, re-verifies
        # the v68 rejection/incumbent deliverable on committed bytes (fresh
        # served slice PASS + fresh 66-bundle fixed-path probe with 0
        # verified+defective / 0 false rejects), and makes the snapshot
        # audit-ready.  Fail-closed posture stays; no gate is minted.
        "resumed_run_id": "50383070599",
        "predecessor_run_id": "50382172727",
        "raw": ORCH / "CYCLE_50383070599_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50383070599_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50383070599.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50385426712.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 13,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_v68_item2_precondition.py",
            "product/v68_item2_precondition.py",
            "reports/product/CYCLE_50383070599.md",
            "results/product/server_slice/50383070599/served.bundle.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50385426712.py",
        "state_block": "cycle_50385426712_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50385426712.json",
        "content_family_expected": {
            "n_bundles": 66,
            "n_decisions": 6600,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50385426712.json",
    },
    "50383070599": {"alias_of": "50385426712"},
    "50390358850": {
        # Operational resume of persisted producer snapshot 50385426712
        # (team ref c3d678e3, 18-file committed delta over predecessor
        # 50383070599's 8dfd84cc).  The TEAM job SUCCEEDED end to end (lane
        # cycle green, producer state validation / write scope / persist all
        # green) and the AUDIT job's "Independent audit" step then failed
        # after 16.0 s with exit code 1 and one generic annotation ("Process
        # completed with exit code 1."); the gate reader and audit persist
        # steps were skipped, integrate was skipped, and no audit ref, no
        # gate file in any ref and no accept commit exist -> UNADJUDICATED.
        # Job logs HTTP 403, so the CI mechanism stays UNOBSERVED in the
        # diagnosis artifact.  What this resume ADDS beyond the routine
        # diagnosis: (a) the audit-step signature for this run (exit 1 is
        # reachable only through the wrapper's final fall-through, no LEX_*
        # branch annotated, slot model recomputed from the run's own
        # workflow/head bytes), (b) a public-API core-lane run sweep that
        # measures the denominator (94 recorded runs, 0 success) beside the
        # committed-snapshot streak, and (c) a fresh vertical-slice /
        # full-family re-verification on this run's bytes.
        "resumed_run_id": "50385426712",
        "predecessor_run_id": "50383070599",
        "raw": ORCH / "CYCLE_50385426712_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50385426712_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50385426712.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50390358850.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        # The resumed snapshot's OWN durable delta (18 files over 50383070599)
        # and a sample of its paths — check_resumed_diagnosis compares both
        # against CYCLE_50385426712_resume_diagnosis.json, not against the
        # files this executing cycle happens to add.
        "changed_files": 18,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_cycle_50385426712.py",
            "reports/product/CYCLE_50385426712.md",
            "results/product/server_slice/50385426712/served.bundle.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50390358850.py",
        "state_block": "cycle_50390358850_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50390358850.json",
        "content_family_expected": {
            "n_bundles": 68,
            "n_decisions": 6800,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50390358850.json",
    },
    "50398075984": {
        # Operational resume of persisted producer snapshot 50390358850
        # (team ref fb981355, 19-file committed delta over predecessor
        # 50385426712's c3d678e3).  This run's failure class is NOT the
        # audit-step death of its predecessor: the TEAM job's own "Run lane
        # cycle" step died at LEX_WORK_QUANTUM_EXPIRED seconds=2700 with exit
        # code 78 after 2705.0 s (public check-run annotations; job logs HTTP
        # 403), so state validation and write scope report "skipped", the
        # always-run persist step published the tree the producer had, and
        # audit/integrate never started -> no gate, no audit ref, no accept
        # commit -> UNADJUDICATED.  Classification
        # TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE, mechanism OBSERVED_QUANTUM.
        # What this resume ADDS: (a) the committed run/jobs snapshot and
        # resume diagnosis for 50390358850 (it had none of its own), (b) the
        # correction of record that the snapshot's own dossier FAILed
        # mvp_core_tests 251/1 while its report claimed the suite green, plus
        # a failing-test-name recording fix so the next dossier names the
        # failure instead of only counting it, (c) fresh served slice, fresh
        # 70-bundle content probe, fresh abstention scan and a fresh run
        # sweep (0 success again; the public run total itself moved 94 -> 37
        # between the two readings, disclosed side by side).
        "resumed_run_id": "50390358850",
        "predecessor_run_id": "50385426712",
        "raw": ORCH / "CYCLE_50390358850_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50390358850_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50390358850.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50398075984.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "changed_files": 19,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/core_lane_run_sweep.py",
            "product/tests/test_cycle_50390358850.py",
            "reports/product/CYCLE_50390358850.md",
            "results/product/counter_content_family/CYCLE_50390358850.json",
            "results/product/orchestration/CYCLE_50385426712_run_jobs_raw.json",
            "results/product/server_slice/50390358850/served.bundle.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50398075984.py",
        "state_block": "cycle_50398075984_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50398075984.json",
        "content_family_expected": {
            "n_bundles": 70,
            "n_decisions": 7000,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50398075984.json",
    },
    "50404982698": {
        # Operational resume of persisted producer snapshot 50398075984
        # (team ref b1ce3af8, 15-file committed delta over predecessor
        # 50390358850's fb981355).  The producer job SUCCEEDED end to end
        # (lane cycle, state validation, write scope and persist all green),
        # then the independent-audit agent step failed after 15.0 s with exit
        # code 1 and one generic annotation ("Process completed with exit code
        # 1."); the gate reader and audit persist steps were skipped, so no
        # audit ref, no gate file in any ref and no accept commit exist ->
        # UNADJUDICATED.  Job logs HTTP 403, so the CI mechanism stays
        # UNOBSERVED (mechanism_kind=unobserved_audit_step), exactly the
        # failure class of run 50390358850.  What this resume ADDS: (a) the
        # committed run/jobs snapshot and resume diagnosis for 50398075984
        # (it had none of its own), the audit fast-fail artifact and a fresh
        # public-API core-lane sweep, (b) fresh served slice, fresh content
        # probe (72 fixed-path bundles) and fresh abstention scan on this
        # run's bytes, (c) the audit-readiness profile and cycle test for
        # this run.
        "resumed_run_id": "50398075984",
        "predecessor_run_id": "50390358850",
        "raw": ORCH / "CYCLE_50398075984_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50398075984_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50398075984.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50404982698.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 15,
        "changed_paths_include": (
            "product/audit_readiness.py",
            "product/tests/test_cycle_50398075984.py",
            "reports/product/CYCLE_50398075984.md",
            "results/product/counter_content_family/CYCLE_50398075984.json",
            "results/product/server_slice/50398075984/served.bundle.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50404982698.py",
        "state_block": "cycle_50404982698_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50404982698.json",
        "content_family_expected": {
            "n_bundles": 72,
            "n_decisions": 7200,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50404982698.json",
    },
    "50408079989": {
        # Operational resume of 50408079989's own diagnosis-only snapshot
        # (team ref f936c693), which itself resumed the audit-ready 50404982698
        # snapshot.  Run 50408079989 (head 6cfacd81, team ref f936c693) was
        # dispatched as operational resume; the team job SUCCEEDED end to end
        # (lane cycle, state validation, write scope, persist all green) and
        # published the diagnosis-only team ref f936c693 (2 files).  The
        # independent-audit agent step then failed after 16.0 s with exit code
        # 1 (generic / no observable annotation in the public snapshot); gate
        # reader and audit persist were skipped, integrate skipped.  No audit
        # ref, no gate, no accept commit -> UNADJUDICATED.  Mechanism
        # UNOBSERVED (logs 403).  No product code changed; the deliverable
        # remains the 50404982698 snapshot whose audit-readiness dossier is
        # PASS (10/10).  This profile makes the 50408079989 snapshot audit-ready
        # by pointing at that preserved deliverable plus this run's diagnosis.
        "resumed_run_id": "50408079989",
        "predecessor_run_id": "50404982698",
        "raw": ORCH / "CYCLE_50408079989_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50408079989_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50404982698.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50408079989.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 2,
        "changed_paths_include": (
            "results/product/orchestration/CYCLE_50408079989_audit_fast_fail.json",
            "results/product/orchestration/CYCLE_50408079989_resume_diagnosis.json",
        ),
        "cycle_test": "product/tests/test_cycle_50408079989.py",
        "state_block": "cycle_50408079989_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50404982698.json",
        "content_family_expected": {
            "n_bundles": 72,
            "n_decisions": 7200,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50404982698.json",
    },
    "50417281221": {
        # Operational resume of persisted producer snapshot 50416648708, whose
        # team ref points at its predecessor 50413625675's commit 38a59913
        # (ZERO_DURABLE_DELTA).  Run 50416648708 ("Core product dirV68 repair0",
        # dispatch head 7bbe7588) was handed nothing to do: its lane-cycle step
        # failed after 182 s with exit 67 and the explicit public annotation
        # LEX_ZERO_DELTA_REPAIR (control-plane zero-delta guard, HEAD unchanged,
        # clean worktree) - NOT a product/evidence/human-gate defect.  The
        # always-run persist step published the unchanged tree; state
        # validation, write scope, audit and integrate were skipped, so no
        # audit ref, gate or accept commit exists -> UNADJUDICATED.  Job logs
        # 403, but the rc-67 zero-delta marker is a public annotation, so the
        # diagnosis mechanism is OBSERVED_ZERO_DELTA_REPAIR (flag-gated additive
        # promotion; the shared classifier's default stays UNOBSERVED).  No
        # product code changed; the deliverable remains the audit-ready
        # 50404982698 snapshot, re-verified here with a fresh full-family
        # probe, abstention scan, served slice and progressive smoke.
        "resumed_run_id": "50416648708",
        "predecessor_run_id": "50413625675",
        "raw": ORCH / "CYCLE_50416648708_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50416648708_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50408079989.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50417281221.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_zero_delta",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 67,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50417281221.py",
        "state_block": "cycle_50417281221_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50417281221.json",
        "content_family_expected": {
            "n_bundles": 72,
            "n_decisions": 7200,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "abstention_invariant_artifact": ROOT / "results" / "product"
                                         / "abstention_invariant"
                                         / "CYCLE_50417281221.json",
    },
    # Operational resume of the audit-fast-fail chain 50431830387 -> ... ->
    # 50439197838.  Run 50439197838's team job succeeded (10/10 steps,
    # state validation and write scope both green) and persisted snapshot
    # d42b30cf, whose ONLY delta over 67ee5697 is the producer's own resume
    # diagnosis; its independent-audit step then failed after 16.0 s with exit
    # code 1 and a single generic annotation (logs 403, mechanism UNOBSERVED),
    # so the gate reader and persist steps were skipped: no gate file, no audit
    # ref, no accept commit -> UNADJUDICATED.  This profile re-derives that
    # diagnosis from the committed public run/jobs snapshot and pairs it with
    # the CURRENT cycle's (50439894983) verification artifacts: the fresh
    # served vertical slice, the fresh full-family D2/D3/D4 re-probe and the
    # fresh recorded-cache replay.  CP-MODEL-QUOTA-CLASS streak is measured by
    # product.audit_fast_fail.recurrence, never asserted here.
    "50439197838": {
        "resumed_run_id": "50439197838",
        "predecessor_run_id": "50437659592",
        "raw": ORCH / "CYCLE_50439197838_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50439197838_resume_diagnosis_verified.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50436850552.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50439894983.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 1,
        "changed_paths_include": (
            "results/product/orchestration/CYCLE_50439197838_resume_diagnosis.json",
        ),
        "cycle_test": "product/tests/test_cycle_50439894983.py",
        "state_block": "cycle_50439894983_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50439894983.json",
        "content_family_expected": {
            "n_bundles": 76,
            "n_decisions": 7600,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    # Operational resume of run 50443972766 ("Core product dirV68 repair0").
    # Its team job failed at step 6 "Run lane cycle" after 196.0 s with exit
    # code 67 and the explicit public annotation LEX_ZERO_DELTA_REPAIR (repair
    # round, HEAD unchanged, clean worktree: the producer found nothing to do);
    # state validation and write scope were skipped, the always-run persist
    # step published the UNCHANGED predecessor tree (ZERO_DURABLE_DELTA over
    # 50439894983, both ab18126b), and audit/integrate were skipped -> no gate,
    # no audit ref, no accept commit -> UNADJUDICATED.  This cycle's own fresh
    # verification pairs that diagnosis with the served slice, full-family
    # probe, recorded-cache replay and the new sourced counter-authority
    # disclosure delta (answer prose + clickable map links).
    "50443972766": {
        "resumed_run_id": "50443972766",
        "predecessor_run_id": "50439894983",
        "raw": ORCH / "CYCLE_50443972766_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50443972766_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50439894983.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50444484969.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_zero_delta",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 67,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50444484969.py",
        "state_block": "cycle_50444484969_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50444484969.json",
        "content_family_expected": {
            "n_bundles": 78,
            "n_decisions": 7800,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    # Operational resume of run 50446642200 ("Core product dirV68 repair0").
    # Its TEAM job was fully green (state validation, write scope, persist all
    # success) and persisted snapshot ed6db674; its independent-audit step then
    # failed after 16.0 s with exit code 1 and one generic annotation (logs 403,
    # mechanism UNOBSERVED), so the gate reader and audit persist were skipped:
    # no gate file, no audit ref, no accept commit -> UNADJUDICATED.  The
    # snapshot's own delta is the second half of this cycle's finding: all seven
    # changed paths were named for its PREDECESSOR 50444484969 (report
    # 16348 -> 3307 bytes, content-family artifact 291310 -> 15838 bytes, the
    # predecessor's state block gutted by 139 lines) and nothing was written
    # under 50446642200's own id.  This cycle restores those claim-bearing
    # bytes to 8d3962d2 (verified byte-for-byte by the cycle test and by
    # product/cycle_scope_guard.py, which now fails any future foreign-run
    # write that is not a pinned restoration), re-verifies the vertical slice
    # under its OWN run id, and pairs the diagnosis with those fresh artifacts.
    "50446642200": {
        "resumed_run_id": "50446642200",
        "predecessor_run_id": "50444484969",
        "raw": ORCH / "CYCLE_50446642200_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50446642200_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50444484969.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50447682700.md",
        "classification": "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "mechanism_kind": "unobserved_audit_step",
        "delta_kind": "committed",
        "failed_job": "audit",
        "quantum_seconds": None,
        "exit_code": 1,
        "changed_files": 7,
        "changed_paths_include": (
            "reports/product/CYCLE_50444484969.md",
            "results/product/counter_content_family/CYCLE_50444484969.json",
            "results/product/counter_disclosure_probe/CYCLE_50444484969.json",
            "results/product/live_cache_replay/CYCLE_50444484969/summary.json",
            "results/product/server_slice/50444484969/served.bundle.json",
            "results/product/server_slice/50444484969/summary.json",
            "state/product.json",
        ),
        "cycle_test": "product/tests/test_cycle_50447682700.py",
        "state_block": "cycle_50446642200_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50447682700.json",
        "content_family_expected": {
            "n_bundles": 80,
            "n_decisions": 8000,
            "n_verified": 78,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    # Operational resume of run 50451155125 ("Core product dirV68 repair0").
    # Its TEAM job failed at step 6 "Run lane cycle" after 511.0 s with exit
    # code 67 and the explicit public annotation LEX_ZERO_DELTA_REPAIR (repair
    # round, HEAD unchanged, clean worktree: the producer found nothing to do);
    # state validation and write scope were skipped, the always-run persist
    # step published the UNCHANGED predecessor tree (ZERO_DURABLE_DELTA over
    # 50447682700, both ca48e3bf - so nothing was clobbered this time), and
    # audit/integrate were skipped -> no gate, no audit ref, no accept commit
    # -> UNADJUDICATED.  The mechanism is OBSERVED (public annotation), not
    # inferred.  This cycle's own fresh verification pairs that diagnosis with
    # four regenerated flagship offline slices, the served vertical slice, the
    # grown full-family probe and the recorded-cache replay, all under
    # 50452087716's id.
    "50451155125": {
        "resumed_run_id": "50451155125",
        "predecessor_run_id": "50447682700",
        "raw": ORCH / "CYCLE_50451155125_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50451155125_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50447682700.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50452087716.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_zero_delta",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 67,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50452087716.py",
        "state_block": "cycle_50451155125_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50452087716.json",
        "content_family_expected": {
            "n_bundles": 86,
            "n_decisions": 8600,
            "n_verified": 87,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
    },
    # Operational resume of run 50459013489 ("Core product dirV68 repair0").
    # Its TEAM job failed at step 6 "Run lane cycle" after 241.0 s with exit
    # code 67 and the explicit public annotation LEX_ZERO_DELTA_REPAIR (repair
    # round, HEAD unchanged, clean worktree: the producer found nothing to
    # do); state validation and write scope were skipped, the always-run
    # persist step published the UNCHANGED predecessor tree (snapshot
    # origin/cycle/core/product/50459013489/team and predecessor
    # origin/cycle/core/product/50456284654/team are the same commit
    # 46f8af5a, so ZERO_DURABLE_DELTA and nothing was clobbered), and
    # audit/integrate were skipped -> no gate, no audit ref, no accept commit
    # -> UNADJUDICATED.  The mechanism is OBSERVED (public annotation), not
    # inferred.  Why a repair round existed at all: predecessor 50456284654's
    # own audit job died at "Independent audit" after 16.0 s with exit code 1
    # and one generic annotation - the recorded CP-MODEL-QUOTA-CLASS signature
    # (state control_plane_hardening_items).  This cycle's fresh verification
    # pairs that diagnosis with the served vertical slice, the grown
    # full-family probe (90 fixed-path bundles), the recorded-cache replay
    # and the progressive smoke, all under 50459558607's id.
    "50459013489": {
        "resumed_run_id": "50459013489",
        "predecessor_run_id": "50456284654",
        "raw": ORCH / "CYCLE_50459013489_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50459013489_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50456284654.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50459558607.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed_zero_delta",
        "delta_kind": "zero",
        "failed_job": "team",
        "quantum_seconds": None,
        "exit_code": 67,
        "changed_files": 0,
        "changed_paths_include": (),
        "cycle_test": "product/tests/test_cycle_50459558607.py",
        "state_block": "cycle_50459013489_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50459558607.json",
        "content_family_expected": {
            "n_bundles": 92,
            "n_decisions": 9200,
            "n_verified": 96,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_50459558607" / "summary.json",
        "audit_job_log_evidence": ORCH
                                  / "CYCLE_50456284654_audit_job_log_evidence.json",
    },
    # Operational resume of run 50459558607 ("Core product dirV68 repair0").
    # Its TEAM job's step 6 "Run lane cycle" consumed the whole agent work
    # quantum: 2705.0 s against a 2700 s budget, public annotations
    # "Process completed with exit code 78." +
    # "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2541" (mechanism OBSERVED,
    # not inferred; the job-logs endpoint answered HTTP 403 so no log body is
    # read and no provider/auth cause is claimed).  State validation and write
    # scope therefore ran "skipped", the always-run persist step published the
    # producer's own 24-file tree over predecessor 50459013489 (COMMITTED_DELTA
    # 2cb34f79 vs 46f8af5a, so the snapshot's completed work is preserved), and
    # audit/integrate were skipped -> no gate, no audit ref, no accept commit
    # -> UNADJUDICATED.  This resume diagnoses that stop, re-verifies the
    # shipped query -> result bundle -> sourced answer -> counter-authority ->
    # clickable-map slice on fresh bytes, and publishes the dossier.
    "50459558607": {
        "resumed_run_id": "50459558607",
        "predecessor_run_id": "50459013489",
        "raw": ORCH / "CYCLE_50459558607_run_jobs_raw.json",
        "resume_diag": ORCH / "CYCLE_50459558607_resume_diagnosis.json",
        "inherited_report": ROOT / "reports" / "product"
                            / "CYCLE_50459013489.md",
        "current_report": ROOT / "reports" / "product" / "CYCLE_50463770786.md",
        "classification": "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
        "mechanism_kind": "observed",
        "delta_kind": "committed",
        "failed_job": "team",
        "quantum_seconds": 2700,
        "exit_code": 78,
        "failed_step_seconds": 2705.0,
        "changed_files": 24,
        "changed_paths_include": (
            "reports/product/CYCLE_50459558607.md",
            "product/tests/test_cycle_50459558607.py",
            "results/product/server_slice/50459558607/",
        ),
        "cycle_test": "product/tests/test_cycle_50463770786.py",
        "state_block": "cycle_50463770786_operational_resume",
        "content_family": ROOT / "results" / "product" / "counter_content_family"
                          / "CYCLE_50463770786.json",
        "content_family_expected": {
            "n_bundles": 94,
            "n_decisions": 9400,
            "n_verified": 96,
            "n_verified_defective": 0,
            "false_reject_count": 0,
        },
        "replay_summary": ROOT / "results" / "product" / "live_cache_replay"
                          / "CYCLE_50463770786" / "summary.json",
    },
}

# Active profile; empty means "the module constants above" (the original
# pinned run).  Set by run()/select_profile() only.
PROFILE: dict[str, Any] = {}


def select_profile(run_id: str) -> dict[str, Any]:
    """Resolve the dossier profile for ``run_id`` (aliases are followed).

    A dossier for the wrong run is worse than no dossier: it would re-derive
    another run's claims and label them with this run's id.  Unknown run ids
    therefore fail closed instead of silently inheriting the default profile.
    """
    key = str(run_id)
    prof = PROFILES.get(key)
    while isinstance(prof, dict) and "alias_of" in prof:
        prof = PROFILES.get(str(prof["alias_of"]))
    if prof is None:
        raise SystemExit(
            f"no audit-readiness profile for run {key}; refusing to fall back "
            f"to {DEFAULT_PROFILE_KEY} and publish another run's claims")
    return dict(prof)


def p(field: str, default: Any = None) -> Any:
    """Profile field with a fallback to the pinned module constants."""
    if field in PROFILE:
        return PROFILE[field]
    return default


def _report_paths() -> list[Path]:
    out = []
    for value in (p("inherited_report", INHERITED_REPORT),
                  p("current_report", CURRENT_REPORT)):
        if value is not None:
            out.append(Path(value))
    return out

MVP_CORE_TESTS = (
    "product/tests/test_query_map_mvp.py",
    "product/tests/test_server_query_api.py",
    "product/tests/test_offline_slice.py",
    "product/tests/test_progressive_smoke.py",
    "product/tests/test_adversarial_retrieval.py",
    "product/tests/test_counter_evidence_span.py",
    "product/tests/test_counter_content_rejection_v68.py",
    "product/tests/test_state_contract.py",
    "product/tests/test_progressive_query.py",
    # Cycle 50268474329: the README one-command entry point
    # (product/query_app.py --fixture) driven end to end, plus the
    # discrimination half of its checker.
    "product/tests/test_vertical_slice_e2e.py",
    # Cycle 50278215348: the four query_result_bundle adapter routes added
    # by snapshot d00b792d shipped untested; pin the seam and its checker.
    "product/tests/test_query_bundle_adapter_e2e.py",
    # Cycle 50285904403: the one-shot /api/query/run entry point left those
    # adapter routes cold; pin the _remember seed fix and its socket checker.
    "product/tests/test_query_run_adapter_seed.py",
    # Cycle 50304599037: persistent result count + named empty-filter state on
    # the shipped query map (QUERY_MAP_MVP §9).
    "product/tests/test_result_count.py",
    # Cycle 50307924466: counter-evidence provenance disclosure — the page now
    # prints the bundle's own reason for an unevidenced counter row and the
    # seam's applied/candidates/selected/downgraded line (QUERY_MAP_MVP §6/§9).
    "product/tests/test_counter_evidence_reason.py",
    # Cycle 50323971378: record metadata (title/regeste) is searchable from the
    # map's result-set filter and rendered in the decision detail panel
    # (QUERY_MAP_MVP §9 "search within current result set" + detail panel).
    "product/tests/test_record_metadata.py",
    # Cycle 50333217024: counter-authority emphasis toggle dims the rest of
    # the retrieved map instead of hiding it (QUERY_MAP_MVP §9 "toggle /
    # emphasis for counter-authorities").
    "product/tests/test_counter_emphasis.py",
    # Cycle 50346146787: fast-fail diagnosis of the recurring independent-
    # audit step death (pre-flight gate absence, retry-wrapper auth-class
    # coverage, streak measured from committed snapshots).
    "product/tests/test_audit_fast_fail.py",
    # Cycle 50355469490: query-conditioned proximity explanation — every
    # rendered point names its bounded nearest neighbours as drawn, with the
    # lexical signal behind them (QUERY_MAP_MVP §7).
    "product/tests/test_proximity_explanation.py",
    # Cycle 50383070599: executable v68 ordered-work (2) precondition — the
    # fixed-path shipped-slice inventory is a per-role multiset superset of the
    # frozen 15-member flagship family (offline/rent-default 11 + server/served
    # 4) and the freshly served slice downgrades its defective incumbent.
    "product/tests/test_v68_item2_precondition.py",
    # Cycle 50385426712: operational resume of snapshot 50383070599 — its
    # missing audit-readiness profile is added, the audit-step death is
    # diagnosed from the committed run/jobs snapshot, and the v68
    # rejection/incumbent deliverable is re-verified on fresh bytes without
    # editing the snapshot's claim artifacts.
    "product/tests/test_cycle_50385426712.py",
    # Cycle 50390358850: operational resume of snapshot 50385426712 — the
    # audit-step signature for the run, the public-API core-lane run sweep
    # (denominator beside the committed-snapshot streak) and a fresh
    # vertical-slice / full-family re-verification.
    "product/tests/test_cycle_50390358850.py",
    # Cycle 50390358850: the sweep module itself — paged public run list,
    # conclusion/lane histograms, and the committed-snapshot denominator,
    # all exercised against a stubbed HTTP layer (no network in tests).
    "product/tests/test_core_lane_run_sweep.py",
    # Cycle 50398075984: operational resume of snapshot 50390358850 — its
    # team-step quantum expiry (exit 78) diagnosed from the committed
    # run/jobs snapshot, the snapshot dossier's mvp_core_tests 251/1 FAIL
    # corrected against its report's green claim, the failing-test-name
    # recording fix, and fresh slice/probe/scan/sweep re-verification.
    "product/tests/test_cycle_50398075984.py",
    # Cycle 50404982698: operational resume of snapshot 50398075984 — its
    # audit-job Independent audit step died after 15.0 s (exit 1, generic
    # annotation, logs 403, no gate), diagnosed from the committed run/jobs
    # snapshot, plus fresh slice/probe/scan/sweep re-verification and the
    # cross-cycle state-pin repair in the prior cycle test.
    "product/tests/test_cycle_50404982698.py",
    # Cycle 50408079989: operational resume of the audit-ready 50404982698
    # snapshot.  Team job succeeded (diagnosis-only 2-file commit) then the
    # independent-audit step failed after 16.0 s exit 1; no gate.  UNADJUDICATED.
    "product/tests/test_cycle_50408079989.py",
    # Cycle 50417281221: operational resume of snapshot 50416648708, whose
    # team ref carried ZERO durable delta over 50413625675 and whose lane-cycle
    # step hit the rc-67 LEX_ZERO_DELTA_REPAIR guard.  Additive flag-gated
    # zero-delta promotion, fresh full-family/abstention/slice re-verification,
    # and fail-closed state disclosure are pinned here.
    "product/tests/test_cycle_50417281221.py",
    # Cycle 50444484969: sourced counter-authority disclosure (QUERY_MAP_MVP
    # §8) — the answer names evidenced counter rows with verbatim evidence and
    # unevidenced candidates with their reason, never invents a quote, and the
    # page links every disclosed decision id into the same detail panel.
    "product/tests/test_answer_counter_disclosure.py",
    # Cycle 50447682700: operational resume of snapshot 50446642200, whose
    # team job was green and whose independent-audit step failed after 16.0 s
    # (exit 1, mechanism UNOBSERVED, logs 403) — and whose entire persisted
    # delta clobbered seven PREDECESSOR-named claim-bearing files while
    # writing nothing under its own run id.  The guard fails any changed path
    # encoding a foreign run id unless it is the resumed run's diagnosis/
    # dossier namespace or a byte-identical restoration of a named ref; it
    # reproduces the 50446642200 defect class in a synthetic repository.
    "product/tests/test_cycle_scope_guard.py",
    # The cycle test itself: diagnosis re-derivation, byte-identical
    # restoration of all seven clobbered paths to 8d3962d2, scope-guard
    # verdict, fresh served slice, zero-network replay, full-family re-probe,
    # state block/posture and the audit-readiness dossier.
    "product/tests/test_cycle_50447682700.py",
    # Cycle 50452087716: operational resume of snapshot 50451155125, whose
    # team lane-cycle step hit the rc-67 LEX_ZERO_DELTA_REPAIR guard (public
    # annotation, 511.0 s, exit 67) and whose persisted snapshot is the
    # UNCHANGED predecessor tree (ZERO_DURABLE_DELTA, so no claim-bearing file
    # was destroyed this round).  Pins the observed mechanism, the zero-delta
    # ref fact, the grown full-family probe (four flagship offline slices
    # regenerated on the fixed path) and the fresh slice/replay/dossier
    # verification under this run's own id.
    "product/tests/test_cycle_50452087716.py",
)

STATE_TIMEOUT_S = 180
SMOKE_TIMEOUT_S = 240
PYTEST_TIMEOUT_S = 600
D2_DECISION = "gr_gerichte_ERZ 2010 25"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _run(cmd: list[str], timeout: int) -> dict[str, Any]:
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True,
                              text=True, timeout=timeout, check=False)
        return {
            "command": " ".join(cmd),
            "exit_code": proc.returncode,
            "seconds": round(time.monotonic() - started, 3),
            "stdout_tail": proc.stdout[-4000:],
            "stderr_tail": proc.stderr[-4000:],
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": " ".join(cmd),
            "exit_code": None,
            "seconds": round(time.monotonic() - started, 3),
            "stdout_tail": (exc.stdout or b"").decode("utf-8", "replace")[-4000:]
            if isinstance(exc.stdout, bytes) else (exc.stdout or "")[-4000:],
            "stderr_tail": (exc.stderr or b"").decode("utf-8", "replace")[-4000:]
            if isinstance(exc.stderr, bytes) else (exc.stderr or "")[-4000:],
            "timed_out": True,
        }


def _check(check_id: str, title: str, ok: bool, detail: Any,
           evidence: list[str] | None = None,
           command: str | None = None, seconds: float | None = None,
           mandatory: bool = True) -> dict[str, Any]:
    return {
        "id": check_id,
        "title": title,
        "status": "PASS" if ok else "FAIL",
        "mandatory": mandatory,
        "detail": detail,
        "evidence": evidence or [],
        "command": command,
        "seconds": seconds,
    }


def _skip(check_id: str, title: str, reason: str,
          mandatory: bool = False) -> dict[str, Any]:
    return {
        "id": check_id,
        "title": title,
        "status": "SKIP",
        "mandatory": mandatory,
        "detail": reason,
        "evidence": [],
        "command": None,
        "seconds": None,
    }


def check_state_contract() -> dict[str, Any]:
    cmd = [sys.executable, "product/state_contract.py", "--check",
           "--direction-version", str(DIRECTION_VERSION), "--json"]
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True,
                              text=True, timeout=STATE_TIMEOUT_S, check=False)
        exit_code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        timed_out = False
    except subprocess.TimeoutExpired as exc:  # pragma: no cover - defensive
        exit_code = None
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        timed_out = True
    seconds = round(time.monotonic() - started, 3)
    report: dict[str, Any] = {}
    if stdout.strip():
        try:
            report = json.loads(stdout)
        except json.JSONDecodeError:
            report = {}
    ok = exit_code == 0 and bool(report.get("ok"))
    detail = {
        "timed_out": timed_out,
        "stderr_tail": stderr[-1000:],
        "workflow_validation": report.get("workflow_validation"),
        "write_scope": report.get("write_scope"),
        "audit_artifact_ownership": {
            "ok": (report.get("audit_artifact_ownership") or {}).get("ok"),
            "producer_wrote_audit_paths": (
                report.get("audit_artifact_ownership") or {}
            ).get("producer_wrote_audit_paths"),
        },
        "shadow_state": report.get("shadow_state"),
    }
    return _check("state_contract",
                  "Canonical state satisfies the workflow contract and lane scope",
                  ok, detail, ["state/product.json", "product/state_contract.py"],
                  " ".join(cmd), seconds)


def check_posture() -> dict[str, Any]:
    st = _load(STATE)
    expected = {
        "lane": "product",
        "direction_version": DIRECTION_VERSION,
        "continue_recommended": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
    }
    bad = {k: {"expected": v, "actual": st.get(k)}
           for k, v in expected.items() if st.get(k) != v}
    pointer = accepted_pointer_evidence(st, ROOT)
    ok = not bad and not pointer["problems"]
    return _check(
        "posture",
        "Fail-closed posture and an accepted pointer that still satisfies "
        "both halves of requirement 4",
        ok,
        {"mismatches": bad, "accepted_pointer": pointer},
        ["state/product.json"],
    )


def check_resumed_diagnosis() -> dict[str, Any]:
    raw = Path(p("raw")) if p("raw") else None
    resume_diag = Path(p("resume_diag", RESUME_DIAG))
    resumed_id = p("resumed_run_id", RESUMED_RUN_ID)
    predecessor = p("predecessor_run_id", PREDECESSOR_RUN_ID)
    classification = p("classification", "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    failed_job = p("failed_job", "audit")
    mechanism_kind = p("mechanism_kind", "observed")
    delta_kind = p("delta_kind", "committed")
    diag = _load(resume_diag)
    orch = diag.get("orchestration") or {}
    delta = diag.get("durable_delta") or {}
    adj = diag.get("adjudication") or {}
    problems = []
    if diag.get("run_id") != resumed_id:
        problems.append("run_id")
    if diag.get("predecessor_run_id") != predecessor:
        problems.append("predecessor_run_id")
    if orch.get("classification") != classification:
        problems.append("classification")

    if mechanism_kind == "observed":
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = p("quantum_seconds", 2700)
        exit_code = p("exit_code", 78)
        if mechanism.get("status") != "OBSERVED_QUANTUM_EXPIRED":
            problems.append("mechanism_status")
        if mechanism.get("quantum_expired") is not True:
            problems.append("quantum_expired")
        if mechanism.get("quantum_seconds") != quantum_seconds:
            problems.append("quantum_seconds")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
    elif mechanism_kind == "observed_log":
        # Third real-world failure mode, observed on runs 40263308953 and
        # 40263483436: the logs endpoint answered HTTP 200, the committed job
        # logs show the agent NEVER reached the work quantum, and the log-level
        # cause (a model-gateway rejection) is classified by the lane-cycle
        # log-evidence artifact rather than by check-run annotations.  A
        # dossier that could only say "quantum expiry" or "unobserved" would
        # misreport this run either way, so the third kind is first-class and
        # cross-checked against the evidence file it names.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code")
        if mechanism.get("status") != "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM":
            problems.append("mechanism_status")
        if mechanism.get("logs_available") is not True:
            problems.append("logs_available")
        if mechanism.get("logs_endpoint_status") != 200:
            problems.append("logs_endpoint_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        evidence_path = Path(p("lane_cycle_log_evidence",
                               LANE_CYCLE_LOG_EVIDENCE))
        log_ev = _load(evidence_path) if evidence_path.is_file() else {}
        entry = (log_ev.get("runs") or {}).get(resumed_id) or {}
        if (entry.get("classification")
                != p("lane_cycle_classification",
                     "MODEL_UPSTREAM_REJECTED_REQUEST_PARAMETER")):
            problems.append("lane_cycle_classification")
        codes = entry.get("exit_codes") or []
        if exit_code is not None and exit_code not in codes:
            problems.append("lane_cycle_exit_codes")
        want_sig = p("upstream_signature")
        got_sig = (entry.get("upstream_error") or {}).get("signature")
        if want_sig and got_sig != want_sig:
            problems.append("upstream_signature")
        # The log parser must have separated workflow annotations from text
        # the agent merely *quoted*; a quantum marker seen only as a quote is
        # exactly the misclassification this evidence format exists to stop.
        markers = entry.get("markers") or {}
        if markers.get("quantum_expired") is not False:
            problems.append("log_evidence_quantum_marker")
        if not evidence_path.is_file():
            problems.append("lane_cycle_log_evidence_missing")
    elif mechanism_kind == "observed_scope":
        # Fourth real failure mode, observed on run 40283048553: the
        # lane-cycle agent step SUCCEEDED and the team job died at the
        # workflow's write-scope enforcement because the producer minted an
        # auditor-namespace gate file (results/audit/product/
        # CYCLE_<resumed_run>_GATE.json).  The raw run/jobs snapshot shows
        # the step conclusions directly; no quantum expired and no model
        # gateway was involved.  A quantum or gateway wording would
        # misreport the run, so the scope-enforcement kind is first-class.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code")
        if mechanism.get("status") != "OBSERVED_SCOPE_ENFORCEMENT_FAILED":
            problems.append("mechanism_status")
        if mechanism.get("logs_available") is not True:
            problems.append("logs_available")
        if mechanism.get("logs_endpoint_status") != 200:
            problems.append("logs_endpoint_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("lane_cycle_step_conclusion") != "success":
            problems.append("lane_cycle_step_conclusion")
        if orch.get("failed_step") != "Enforce lane write scope":
            problems.append("failed_step")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if (orch.get("audit") or {}).get("skipped") is not True:
            problems.append("audit_not_skipped")
        # Cross-check the raw snapshot the profile names: the lane-cycle
        # step must read success and the scope step failure there too.
        if raw is not None and raw.is_file():
            raw_doc = _load(raw)
            team = next((j for j in raw_doc.get("jobs") or []
                         if j.get("name") == "team"), None)
            steps = {s.get("name"): s.get("conclusion")
                     for s in (team or {}).get("steps") or []}
            if steps.get("Run lane cycle") != "success":
                problems.append("raw_lane_cycle_not_success")
            if steps.get("Enforce lane write scope") != "failure":
                problems.append("raw_scope_step_not_failure")
        else:
            problems.append("raw_snapshot_missing")
    elif mechanism_kind == "observed_health":
        # Fifth real failure mode, observed on run 50155327092: the workflow
        # refused to dispatch agent work because the free tool-model pool had
        # no healthy model (public annotation
        # LEX_NO_HEALTHY_FREE_TOOL_MODEL, exit 76).  The team job failed in
        # ~1.6 minutes with no agent turn, the always-run persist step
        # published an unchanged tree, and audit/integrate were skipped.  A
        # quantum wording would be false (no quantum was reached) and an
        # "unobserved" wording would contradict the annotation.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 76)
        if mechanism.get("status") != "OBSERVED_MODEL_HEALTH_GATE":
            problems.append("mechanism_status")
        if mechanism.get("model_health_gate") is not True:
            problems.append("model_health_gate")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if (orch.get("audit") or {}).get("conclusion") != "skipped":
            problems.append("audit_not_skipped")
    elif mechanism_kind == "unobserved_no_gate":
        # Ref-level no-gate diagnosis when jobs/annotations/logs are not
        # observable from the execution environment (403/rate limit) but git
        # refs and the committed tree are.  The snapshot ref exists, no audit
        # ref exists, no gate file exists in any ref, and no accept commit
        # exists.  The mechanism is UNOBSERVED (no cause invented) and the
        # diagnosis is anchored on refs, not guessed CI step names.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code")
        if mechanism.get("status") != "UNOBSERVED":
            problems.append("mechanism_status")
        if mechanism.get("cause_observed") is not False:
            problems.append("cause_observed")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if (orch.get("audit") or {}).get("audit_ref_present") is not False:
            problems.append("audit_ref_present")
        if (orch.get("team") or {}).get("team_snapshot_present") is not True:
            problems.append("team_snapshot_present")
        if raw is not None and raw.is_file():
            raw_doc = _load(raw)
            if raw_doc.get("schema") != "product-run-ref-snapshot/1":
                problems.append("raw_schema")
            if str(raw_doc.get("run_id")) != str(resumed_id):
                problems.append("raw_run_id")
            if raw_doc.get("team_snapshot_ref_present") is not True:
                problems.append("raw_team_ref_missing")
            if raw_doc.get("audit_ref_present") is not False:
                problems.append("raw_audit_ref_present")
            if raw_doc.get("gate_file_in_any_ref") is not False:
                problems.append("raw_gate_in_ref")
            if raw_doc.get("accept_commit_on_lab_product") is not False:
                problems.append("raw_accept_commit")
        else:
            problems.append("raw_snapshot_missing")
    elif mechanism_kind in ("unobserved_audit_step",
                            "reproduced_audit_step"):
        # Fifth real failure mode, observed on run 50155721607: the PRODUCER
        # job succeeded and persisted a committed delta, then the independent
        # audit agent step failed after 16 s with exit code 1 and NO
        # annotation naming a work quantum, a model-health gate or a provider
        # cause; the gate reader and persist steps were skipped, so no gate
        # file exists.  The logs endpoint is 403 unauthenticated, so the
        # mechanism is genuinely UNOBSERVED - the honest record is exactly
        # that: the observed facts are asserted and no cause is invented.
        # A quantum wording would be false (no quantum marker exists) and an
        # "unobserved without raw snapshot" wording would hide that the
        # public run/jobs record IS committed and does show the audit step.
        # "reproduced_audit_step" asserts the SAME CI facts (the CI log side
        # is still unread) and adds a fail-closed cross-check of the committed
        # local reproduction artifact; it never upgrades the CI-side status
        # from UNOBSERVED.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 1)
        if mechanism.get("status") != "UNOBSERVED":
            problems.append("mechanism_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if mechanism.get("annotations_available") is not True:
            problems.append("annotations_available")
        if (orch.get("audit") or {}).get("failed_step") != "Independent audit":
            problems.append("audit_failed_step")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if mechanism_kind == "reproduced_audit_step":
            # Local reproduction cross-check: the artifact must exist, must
            # name THIS run and the resumed snapshot, must show a full
            # signature match against the committed CI record, must prove the
            # wrapper cannot retry the reproduced error (its own parsed
            # patterns), and must keep ci_job_logs_read=False so no one can
            # read it as an observation of the CI log.
            repro_path = Path(p("audit_step_reproduction", ""))
            if p("run_id") is None:
                problems.append("reproduction_profile_missing_run_id")
            if not str(repro_path) or not repro_path.is_file():
                problems.append("audit_step_reproduction_missing")
                repro: dict[str, Any] = {}
            else:
                repro = _load(repro_path)
            if repro:
                if (repro.get("schema")
                        != "product-free-usage-limit-reproduction/1"):
                    problems.append("reproduction_schema")
                if str(repro.get("run_id")) != str(p("run_id")):
                    problems.append("reproduction_run_id")
                if repro.get("resumed_run_id") != resumed_id:
                    problems.append("reproduction_resumed_run_id")
                if (repro.get("signature_match") or {}).get("all_equal") is not True:
                    problems.append("reproduction_signature_match")
                if (repro.get("inference") or {}).get("ci_job_logs_read") is not False:
                    problems.append("reproduction_ci_logs_overclaim")
                would_retry = ((repro.get("error_line_classification") or {})
                               .get("origin_main_copy") or {}).get("would_retry")
                if would_retry is not False:
                    problems.append("reproduction_error_not_nonretryable")
                runs = repro.get("reproduction_runs") or {}
                matching = [v for v in runs.values()
                            if v.get("wrapper_reported_rc") == exit_code
                            and v.get("quota_error_line")
                            and v.get("attempts") == 1]
                if not matching:
                    problems.append("reproduction_no_matching_run")
                ci_cross = repro.get("ci_cross_check") or {}
                if ci_cross.get("logs_endpoint_status") != 403:
                    problems.append("reproduction_ci_logs_status")
                if ci_cross.get("annotation_exit_codes") != [exit_code]:
                    problems.append("reproduction_ci_exit_codes")
                if ci_cross.get("lex_markers_in_annotations"):
                    problems.append("reproduction_ci_lex_markers")
    elif mechanism_kind == "signature_audit_step":
        # Sixth real failure mode, observed on run 50181613221: the producer
        # job SUCCEEDED (state validation and write scope both ran green) and
        # the independent-audit agent step then failed after 16.0 s with exit
        # code 1 and one generic annotation.  The CI log side is STILL
        # unread (logs endpoint 403), so the mechanism status stays UNOBSERVED
        # exactly as the unobserved kind asserts it; what is added is a
        # fail-closed cross-check of the committed signature artifact, which
        # COMPUTES (never observes) the wrapper exit path, the slot model each
        # job hashed, and the duration match against the committed local
        # reproduction of the identical command.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 1)
        if mechanism.get("status") != "UNOBSERVED":
            problems.append("mechanism_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if mechanism.get("annotations_available") is not True:
            problems.append("annotations_available")
        if (orch.get("audit") or {}).get("failed_step") != "Independent audit":
            problems.append("audit_failed_step")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if mechanism.get("logs_endpoint_status") != 403:
            problems.append("logs_endpoint_status")
        sig_path = Path(p("audit_step_signature", ""))
        if not str(sig_path) or not sig_path.is_file():
            problems.append("audit_step_signature_missing")
            sig: dict[str, Any] = {}
        else:
            sig = _load(sig_path)
        if sig:
            if sig.get("schema") != "product-audit-step-signature/1":
                problems.append("signature_schema")
            if str(sig.get("run_id")) != str(resumed_id):
                problems.append("signature_run_id")
            if raw is not None:
                try:
                    expected = str(raw.resolve().relative_to(ROOT))
                except ValueError:  # pragma: no cover - defensive
                    expected = str(raw)
                if sig.get("raw_snapshot") != expected:
                    problems.append("signature_raw_snapshot")
            if (sig.get("formula_validation") or {}).get("status") != "REPRODUCED":
                problems.append("signature_formula_not_reproduced")
            slots = sig.get("slot_selections") or {}
            audit_slot = slots.get("audit_job_key") or {}
            team_slot = slots.get("team_job_key") or {}
            if not audit_slot.get("model"):
                problems.append("signature_audit_slot_model_missing")
            if not team_slot.get("model"):
                problems.append("signature_team_slot_model_missing")
            contract = sig.get("workflow_slot_contract") or {}
            if contract.get("audit_step_exports_slot") is not False:
                problems.append("signature_audit_slot_not_run_id")
            if contract.get("team_step_exports_slot") is not True:
                problems.append("signature_team_slot_not_exported")
            ann = sig.get("annotation_signature") or {}
            if ann.get("exit_codes") != [exit_code]:
                problems.append("signature_exit_codes")
            if ann.get("lex_markers_in_annotations"):
                problems.append("signature_lex_markers")
            for flag in ("auth_or_rotation_branch_annotated",
                         "transient_retry_branch_annotated",
                         "quantum_branch_annotated"):
                if ann.get(flag) is not False:
                    problems.append(f"signature_{flag}")
            xcheck = sig.get("committed_reproduction_cross_check") or {}
            if xcheck.get("ci_job_logs_read") is not False:
                problems.append("signature_ci_logs_overclaim")
            if xcheck.get("ci_logs_endpoint_status") != 403:
                problems.append("signature_ci_logs_status")
            would_retry = (xcheck.get(
                "quota_error_against_wrapper_patterns") or {}).get("would_retry")
            if would_retry is not False:
                problems.append("signature_error_not_nonretryable")
            dur = sig.get("duration_match") or {}
            audit_rec = (orch.get("audit") or {})
            if dur.get("this_run_ci_step_seconds") != audit_rec.get(
                    "independent_audit_step_seconds"):
                problems.append("signature_duration_mismatch")
            inference = sig.get("inference") or {}
            if inference.get("kind") != "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION":
                problems.append("signature_inference_kind")
            not_observed = " ".join(inference.get("not_observed") or [])
            if "CI error line" not in not_observed:
                problems.append("signature_inference_unobserved_log")
    elif mechanism_kind == "observed_audit_log":
        # Seventh real failure mode, observed on run 50215773229: the producer
        # job SUCCEEDED end to end (lane cycle, state validation and write
        # scope all green, always-run persist published the committed 9-file
        # delta) and the independent-audit agent step then failed after 17.0 s
        # with exit code 1.  Unlike every earlier audit-step failure, the job
        # logs endpoint answered HTTP 200 to the resuming run's persisted
        # token, so the CI log BODY is committed and read: the OpenCode CLI
        # reported ``Free usage limit reached`` on the pool-selected slot model
        # and the wrapper's own non-retryable fall-through emitted the single
        # generic annotation the public check-run record carries.  That is an
        # OBSERVATION of the CI log (the status says OBSERVED_LOGS_AVAILABLE_
        # NO_QUANTUM, the instrument that classified it is named), not the
        # INFERENCE the local reproduction used to be, and no work quantum,
        # model-health gate or provider/auth cause beyond the log line is
        # asserted.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 1)
        if mechanism.get("status") != "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM":
            problems.append("mechanism_status")
        if mechanism.get("logs_available") is not True:
            problems.append("logs_available")
        if mechanism.get("logs_endpoint_status") != 200:
            problems.append("logs_endpoint_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if mechanism.get("annotations_available") is not True:
            problems.append("annotations_available")
        audit_rec = orch.get("audit") or {}
        if audit_rec.get("failed_step") != "Independent audit":
            problems.append("audit_failed_step")
        if audit_rec.get("conclusion") != "failure":
            problems.append("audit_conclusion")
        if audit_rec.get("gate_file_written") is not False:
            problems.append("gate_file_written")
        if audit_rec.get("gate_step") != "skipped":
            problems.append("gate_step_not_skipped")
        if (orch.get("team") or {}).get("conclusion") != "success":
            problems.append("team_conclusion")
        if raw is not None and raw.is_file():
            raw_doc = _load(raw)
            if raw_doc.get("schema") != "github-actions-run-jobs-snapshot/1":
                problems.append("raw_schema")
            if str((raw_doc.get("run") or {}).get("id")) != str(resumed_id):
                problems.append("raw_run_id")
            if raw_doc.get("logs_endpoint_status") != 200:
                problems.append("raw_logs_endpoint_status")
            audit_job = next((j for j in raw_doc.get("jobs") or []
                              if j.get("name") == "audit"), None)
            steps = {s.get("name"): s.get("conclusion")
                     for s in (audit_job or {}).get("steps") or []}
            if steps.get("Independent audit") != "failure":
                problems.append("raw_independent_audit_not_failure")
            if steps.get("Enforce audit scope and read gate") != "skipped":
                problems.append("raw_gate_step_not_skipped")
        else:
            problems.append("raw_snapshot_missing")
        ev_path = Path(p("audit_job_log_evidence", ""))
        if not str(ev_path) or not ev_path.is_file():
            problems.append("audit_job_log_evidence_missing")
            ev: dict[str, Any] = {}
        else:
            ev = _load(ev_path)
        if ev:
            if ev.get("schema") != "product-audit-job-log-evidence/1":
                problems.append("evidence_schema")
            if str(ev.get("run_id")) != str(resumed_id):
                problems.append("evidence_run_id")
            if (ev.get("classification")
                    != p("audit_job_log_classification",
                         "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED")):
                problems.append("evidence_classification")
            if exit_code not in (ev.get("exit_codes") or []):
                problems.append("evidence_exit_codes")
            markers = ev.get("markers") or {}
            if markers.get("quantum_expired") is not False:
                problems.append("evidence_quantum_marker")
            if markers.get("model_health_gate") is not False:
                problems.append("evidence_model_health_marker")
            if markers.get("free_usage_limit_line_present") is not True:
                problems.append("evidence_quota_line_missing")
            if markers.get("wrapper_non_transient_rc1") is not True:
                problems.append("evidence_wrapper_rc_missing")
            if markers.get("agent_started") is not True:
                problems.append("evidence_agent_not_started")
            wrapper = ev.get("wrapper") or {}
            if wrapper.get("wrapper_reported_rc") != exit_code:
                problems.append("evidence_wrapper_rc_value")
            if not str(wrapper.get("fallthrough_line") or "").startswith(
                    "OpenCode failed without"):
                problems.append("evidence_fallthrough_missing")
            if wrapper.get("would_retry") is not False:
                problems.append("evidence_wrapper_would_retry")
            fetch = ev.get("fetch") or {}
            if fetch.get("logs_endpoint_status") != 200:
                problems.append("evidence_logs_status")
            if fetch.get("ci_job_logs_read") is not True:
                problems.append("evidence_logs_read")
            want_model = p("audit_job_log_model")
            if want_model and ev.get("selected_model") != want_model:
                problems.append("evidence_selected_model")
            if ev.get("slot") != str(resumed_id):
                problems.append("evidence_slot")
            log_ref = (ev.get("log") or {}).get("path")
            log_path = ROOT / str(log_ref) if log_ref else None
            if log_path is None or not log_path.is_file():
                problems.append("evidence_log_missing")
            else:
                if _sha256(log_path) != (ev.get("log") or {}).get("sha256"):
                    problems.append("evidence_log_sha256")
                if log_path.stat().st_size != (ev.get("log") or {}).get("bytes"):
                    problems.append("evidence_log_bytes")
    elif mechanism_kind == "observed_zero_delta":
        # Control-plane rc 67: LEX_ZERO_DELTA_REPAIR.  The workflow's own
        # run-ox-with-retry.sh exits 67 on a repair round when HEAD is
        # unchanged and `git status --porcelain` is empty (factory-wide
        # requirement 4).  This is an OBSERVED, explicit control-plane
        # outcome - not a quantum expiry, not a model-health gate, not an
        # unknown failure.  It means the producer found nothing to do; it is
        # NOT a product, evidence or human-gate defect.  The annotations are
        # public and name the marker; the log body is not required.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 67)
        if mechanism.get("status") != "OBSERVED_ZERO_DELTA_REPAIR":
            problems.append("mechanism_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if mechanism.get("annotations_available") is not True:
            problems.append("annotations_available")
        msgs = mechanism.get("annotation_messages") or []
        if "LEX_ZERO_DELTA_REPAIR" not in msgs:
            problems.append("zero_delta_marker_missing")
        if (orch.get("team") or {}).get("failed_step") != "Run lane cycle":
            problems.append("team_failed_step")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
    elif mechanism_kind == "unobserved_team_step":
        # Producer (team) lane-cycle step failed with a generic exit and no
        # observable quantum/model-health marker (e.g. 50168044333: exit 1
        # after 16 s, only "Process completed with exit code 1.").  The
        # mechanism is UNOBSERVED; we must not invent a cause.  The team job
        # failed but if:always() may still have persisted a (possibly zero)
        # snapshot; the durable-delta fact is checked separately below.
        mechanism = orch.get("mechanism") or {}
        quantum_seconds = None
        exit_code = p("exit_code", 1)
        if mechanism.get("status") != "UNOBSERVED":
            problems.append("mechanism_status")
        if mechanism.get("quantum_expired") is not False:
            problems.append("quantum_expired")
        if mechanism.get("exit_code") != exit_code:
            problems.append("exit_code")
        if mechanism.get("annotations_available") is not True:
            problems.append("annotations_available")
        if (orch.get("team") or {}).get("failed_step") != "Run lane cycle":
            problems.append("team_failed_step")
        if (orch.get("audit") or {}).get("gate_file_written") is not False:
            problems.append("gate_file_written")
    else:
        # Raw-free resume: the public run/jobs snapshot is unavailable. The
        # only honest record is that the mechanism is unobserved; asserting a
        # status would invent a cause the committed evidence cannot show.
        quantum_seconds = None
        exit_code = None
        if orch.get("mechanism_unobserved") is not True:
            problems.append("mechanism_unobserved")
        if "mechanism" in orch:
            problems.append("mechanism_asserted_without_raw")
        if orch.get("raw_snapshot") is not None:
            problems.append("raw_snapshot_path_without_file")
        if raw is not None:
            problems.append("raw_profile_points_at_missing_snapshot")

    if delta_kind == "zero":
        changed_files = 0
        if delta.get("classification") != "ZERO_DURABLE_DELTA":
            problems.append("durable_delta")
        if delta.get("changed_files") != 0:
            problems.append("changed_files")
        if not delta.get("snapshot_head") or (
                delta.get("snapshot_head") != delta.get("predecessor_head")):
            problems.append("snapshot_head_not_equal_predecessor")
    else:
        changed_files = p("changed_files", 9)
        if delta.get("classification") != "COMMITTED_DELTA":
            problems.append("durable_delta")
        if delta.get("changed_files") != changed_files:
            problems.append("changed_files")
        paths_sample = delta.get("changed_paths_sample") or []
        for needle in p("changed_paths_include", ()):
            if not any(str(needle) in str(s) for s in paths_sample):
                problems.append(f"changed_paths_include:{needle}")

    if adj.get("status") != "UNADJUDICATED" or adj.get("accepted") is not False:
        problems.append("adjudication")

    if mechanism_kind == "observed":
        who = ("independent-audit" if failed_job == "audit"
               else "lane-cycle (producer)")
        # Claim discipline: the delta half of the summary must follow
        # delta_kind.  Run 50243146932 observed a quantum expiry AND carried
        # ZERO durable delta, so the unconditional "durable delta present"
        # wording would have published a false claim from a passing dossier.
        delta_half = ("durable delta present"
                      if delta_kind != "zero" else
                      "zero durable delta (persist published the unchanged "
                      "predecessor tree)")
        summary = (f"Resumed run {resumed_id}: {who} work-quantum expiry "
                   f"observed, {delta_half}, run unadjudicated")
    elif mechanism_kind == "observed_log":
        summary = (f"Resumed run {resumed_id}: model-gateway request "
                   "rejection observed in the run's own job logs (no work "
                   "quantum reached), team ref carries zero durable delta "
                   "over its predecessor, run unadjudicated")
    elif mechanism_kind == "observed_scope":
        summary = (f"Resumed run {resumed_id}: lane-cycle agent step "
                   "succeeded, team job failed at write-scope enforcement "
                   "on a producer-minted auditor-namespace gate file (no "
                   "work quantum reached, audit skipped), durable delta "
                   "present, run unadjudicated")
    elif mechanism_kind == "observed_health":
        summary = (f"Resumed run {resumed_id}: model-health dispatch gate "
                   "observed (no healthy free tool model, exit 76), zero "
                   "durable delta, run unadjudicated")
    elif mechanism_kind == "unobserved_audit_step":
        summary = (f"Resumed run {resumed_id}: independent-audit agent step "
                   "failed without an observable mechanism (exit 1, no "
                   "quantum/model-health annotation, no gate written), durable "
                   "delta present, run unadjudicated")
    elif mechanism_kind == "reproduced_audit_step":
        summary = (f"Resumed run {resumed_id}: independent-audit agent step "
                   "failed with an UNOBSERVED CI mechanism (exit 1, no "
                   "quantum/model-health annotation, no gate written, logs "
                   "403) whose signature was reproduced locally from the "
                   "identical command (free-usage-limit rejection, "
                   "non-retryable, rc=1); durable delta present, run "
                   "unadjudicated")
    elif mechanism_kind == "observed_zero_delta":
        summary = (f"Resumed run {resumed_id}: lane-cycle (producer) exited "
                   "rc 67 with the explicit control-plane annotation "
                   "LEX_ZERO_DELTA_REPAIR (repair round, HEAD unchanged, "
                   "git status clean) - producer found nothing to do; NOT a "
                   "product/evidence/human-gate defect. Zero durable delta; "
                   "run unadjudicated; predecessor snapshot remains the "
                   "audit-ready deliverable.")
    elif mechanism_kind == "signature_audit_step":
        summary = (f"Resumed run {resumed_id}: independent-audit agent step "
                   "failed with an UNOBSERVED CI mechanism (exit 1 after 16.0 "
                   "s, no quantum/model-health annotation, no gate written, "
                   "logs 403) whose exit path, slot-model selection and "
                   "duration match were COMPUTED from committed bytes against "
                   "the committed local reproduction; durable delta present, "
                   "run unadjudicated")
    elif mechanism_kind == "observed_audit_log":
        summary = (f"Resumed run {resumed_id}: independent-audit agent step "
                   "failed with the CAUSE OBSERVED in the run's own committed "
                   f"job log (logs endpoint HTTP 200, exit {p('exit_code', 1)}, "
                   "Free usage limit reached on the pool-selected slot model, "
                   "wrapper non-retryable fall-through, no work quantum "
                   "reached, no gate written), producer job green with a "
                   "committed durable delta, run unadjudicated")
    elif mechanism_kind == "unobserved_team_step":
        delta_half = ("durable delta present" if delta_kind != "zero" else
                      "zero durable delta")
        summary = (f"Resumed run {resumed_id}: team lane-cycle step "
                   f"('Run lane cycle') failed with exit "
                   f"{p('exit_code', 1)} and no observable mechanism "
                   "(generic annotation only, logs 403, no quantum/"
                   "model-health marker - UNOBSERVED, no cause invented), "
                   f"{delta_half}, run unadjudicated")
    elif mechanism_kind == "unobserved_no_gate":
        summary = (f"Resumed run {resumed_id}: no audit ref/gate/accept commit "
                   "observable (jobs/annotations/logs API unavailable, 403); "
                   "team snapshot ref present, durable delta preserved, run "
                   "unadjudicated (mechanism UNOBSERVED, not a product defect)")
    else:
        summary = (f"Resumed run {resumed_id}: raw run/jobs snapshot "
                   "unavailable (mechanism unobserved), team ref carries zero "
                   "durable delta over its predecessor, run unadjudicated")
    evidence = ([str(raw.relative_to(ROOT))] if raw is not None else [])
    evidence.append(str(resume_diag.relative_to(ROOT)))
    if mechanism_kind == "observed_log":
        ev = Path(p("lane_cycle_log_evidence", LANE_CYCLE_LOG_EVIDENCE))
        if ev.is_file():
            evidence.append(str(ev.relative_to(ROOT)))
    if mechanism_kind == "reproduced_audit_step":
        ev = Path(p("audit_step_reproduction", ""))
        if str(ev) != "." and ev.is_file():
            evidence.append(str(ev.relative_to(ROOT)))
    if mechanism_kind == "signature_audit_step":
        ev = Path(p("audit_step_signature", ""))
        if str(ev) != "." and ev.is_file():
            evidence.append(str(ev.relative_to(ROOT)))
    if mechanism_kind == "observed_audit_log":
        ev = Path(p("audit_job_log_evidence", ""))
        if str(ev) != "." and ev.is_file():
            evidence.append(str(ev.relative_to(ROOT)))
    return _check(
        "resumed_diagnosis",
        summary,
        not problems,
        {"problems": problems, "failed_job": failed_job,
         "mechanism_kind": mechanism_kind,
         "delta_kind": delta_kind,
         "audit_step_seconds": (
             (orch.get("audit") or {}).get("independent_audit_step_seconds")),
         "failed_step_seconds": ((orch.get("team") or {}).get(
             "failed_step_seconds")),
         "changed_files": delta.get("changed_files"),
         "changed_paths_sample": delta.get("changed_paths_sample")},
        evidence,
    )


def _row(bundle: dict, decision_id: str) -> dict | None:
    return next((r for r in bundle.get("decisions") or []
                 if r.get("decision_id") == decision_id), None)


def check_claim_artifacts() -> dict[str, Any]:
    cf_path = Path(p("content_family", CONTENT_FAMILY))
    expected = dict(p("content_family_expected", CONTENT_FAMILY_EXPECTED))
    before_bundle = Path(p("before_bundle", BEFORE_BUNDLE))
    after_bundle = Path(p("after_bundle", AFTER_BUNDLE))
    d2_decision = str(p("d2_decision", D2_DECISION))
    raw_path = Path(p("raw")) if p("raw") else None
    paths = [
        cf_path, before_bundle, after_bundle,
        Path(p("resume_diag", RESUME_DIAG)),
        *_report_paths(), STATE,
    ]
    if raw_path is not None:
        paths.insert(3, raw_path)
    missing = [str(p.relative_to(ROOT)) for p in paths if not p.is_file()]
    hashes = {str(p.relative_to(ROOT)): _sha256(p)
              for p in paths if p.is_file()}
    problems: list[str] = []
    detail: dict[str, Any] = {}

    if not problems and cf_path.is_file():
        cf = _load(cf_path)
        fp = (cf.get("fixed_path_family") or {}).get("totals") or {}
        try:
            for key in ("n_bundles", "n_decisions", "n_verified",
                        "n_verified_defective"):
                if fp.get(key) != expected[key]:
                    problems.append(f"fixed_path_family.{key}")
            if any(v != 0 for v in (fp.get("defect_histogram") or {}).values()):
                problems.append("fixed_path_family.defect_histogram")
            if cf.get("false_reject_count") != expected["false_reject_count"]:
                problems.append("false_reject_count")
            if not (cf.get("confirmed_set") or {}).get("still_verified"):
                problems.append("confirmed_sound_row")
            if not (cf.get("ordered_work_2_success_rule") or {}).get("met"):
                problems.append("ordered_work_2_success_rule")
            if not (cf.get("ordered_work_2_full_success_rule") or {}).get("met"):
                problems.append("ordered_work_2_full_success_rule")
            if any((cf.get("frozen_predicate_provenance") or {}).get(k) is None
                   for k in ("predicate_source_sha256", "frozen_hypothesis_sha256")):
                problems.append("frozen_predicate_provenance")
        except (TypeError, AttributeError, KeyError):
            problems.append("content_family_shape")
        detail["content_family"] = {
            "path": str(cf_path.relative_to(ROOT)),
            "expected": expected,
            "n_bundles": fp.get("n_bundles"),
            "n_decisions": fp.get("n_decisions"),
            "n_verified": fp.get("n_verified"),
            "n_verified_defective": fp.get("n_verified_defective"),
            "defect_histogram": fp.get("defect_histogram"),
            "false_reject_count": cf.get("false_reject_count"),
        }

    before = after = None
    if before_bundle.is_file() and after_bundle.is_file():
        before = _row(_load(before_bundle), d2_decision)
        after = _row(_load(after_bundle), d2_decision)
        if before is None:
            problems.append("before_row_missing")
        elif before.get("counter_evidence_verified") is not True:
            problems.append("before_row_not_verified")
        if after is None:
            problems.append("after_row_missing")
        else:
            if after.get("counter_evidence_verified") is not False:
                problems.append("after_row_still_verified")
            if after.get("counter_evidence_unevidenced_reason") != "pivot_absent":
                problems.append("after_row_reason")
        detail["d2_before_after"] = {
            "decision_id": d2_decision,
            "before_verified": (before or {}).get("counter_evidence_verified"),
            "after_verified": (after or {}).get("counter_evidence_verified"),
            "after_reason": (after or {}).get("counter_evidence_unevidenced_reason"),
        }
        for path, bundle in ((before_bundle, before), (after_bundle, after)):
            prov = ((_load(path).get("provenance") or {})
                    .get("counter_evidence_span") or {})
            if prov.get("applied") is not True:
                problems.append(f"{path.name}.span_not_applied")
            if prov.get("n_selected") != 0:
                problems.append(f"{path.name}.n_selected")

    return _check(
        "claim_artifacts",
        "Claim-bearing artifacts exist, hash, and re-derive the v68 "
        "before/after D2 rejection",
        not missing and not problems,
        {"missing": missing, "problems": problems, **detail,
         "sha256": hashes},
        [str(p.relative_to(ROOT)) for p in paths],
    )


def _fresh_process_probe(timeout_s: int = 120) -> dict[str, Any]:
    """Probe the runtime the way every *new* process (pytest, the auditor) does.

    The in-process probe of a long-running agent cannot see a user-site install
    that landed after the interpreter started (``query_env.REFRESH_REASON``).
    The dossier's verdict is therefore decided by a fresh interpreter, which is
    the environment the auditor's own commands run in.
    """
    code = (
        "import json,sys;"
        f"sys.path.insert(0, {str(ROOT)!r});"
        "from product import query_env;"
        "d = query_env.probe();"
        "d['pytest'] = query_env.installed_version('pytest');"
        "print(json.dumps(d))"
    )
    started = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT),
                              capture_output=True, text=True,
                              timeout=timeout_s, check=False)
        seconds = round(time.monotonic() - started, 3)
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        return {"ok": bool(payload.get("ok")) and payload.get("pytest") is not None,
                "probe": payload, "exit_code": proc.returncode,
                "seconds": seconds, "timed_out": False,
                "stderr_tail": proc.stderr.strip()[-400:]}
    except (subprocess.SubprocessError, ValueError, IndexError) as exc:
        return {"ok": False, "probe": None, "exit_code": None,
                "seconds": round(time.monotonic() - started, 3),
                "timed_out": isinstance(exc, subprocess.TimeoutExpired),
                "error": f"{type(exc).__name__}: {exc}"}


def check_abstention_invariant() -> dict[str, Any]:
    """Re-run the shipped-bundle population scan and reconcile with its artifact.

    The v68 P0 rejection/incumbent leg is proven on the accepted falsifier
    population by ``test_counter_content_rejection_v68.py``; this check measures
    the SAME invariants over every shipped ``*.bundle.json`` so a regression on
    a bundle the falsifier never sampled still fails closed.  The scan runs
    against a fresh in-memory pass (no repository mutation) and must reconcile
    with the committed artifact field-for-field except ``generated_at``.
    """
    artifact = p("abstention_invariant_artifact")
    problems: list[str] = []
    # Deferred import: only profiles that opt into this check pay for the
    # frozen-predicate module, and a missing optional dep cannot break the
    # dossier's module-level import for every other profile.
    from product import abstention_invariant_scan  # noqa: E402

    fresh = abstention_invariant_scan.scan()
    totals = fresh["totals"]
    relations = fresh["set_relations"]
    if totals.get("n_post_filter_verified_defective"):
        problems.append("post_filter_verified_defective")
    if totals.get("n_post_filter_abstained_verified_defective"):
        problems.append("post_filter_abstained_verified_defective")
    if relations.get("abstention_violating_not_pinned"):
        problems.append("abstention_violating_not_pinned")
    if relations.get("abstention_pinned_not_violating"):
        problems.append("abstention_pinned_not_violating")
    if relations.get("abstained_sound_pinned_not_found"):
        problems.append("abstained_sound_pinned_not_found")

    committed: dict[str, Any] | None = None
    if artifact and Path(artifact).is_file():
        committed = _load(Path(artifact))
        for key in ("totals", "set_relations", "post_filter_verified_defective",
                    "pre_filter_residue", "abstained_sound_retained"):
            if committed.get(key) != fresh.get(key):
                problems.append(f"artifact_mismatch:{key}")
    else:
        problems.append("artifact_missing")

    return _check(
        "abstention_invariant",
        "No shipped bundle leaves a defective incumbent verified on the "
        "regenerated path; pre-fix residue is disclosed, not rewritten",
        not problems,
        {"problems": problems,
         "n_bundles_scanned": totals.get("n_bundles_scanned"),
         "n_post_filter_bundles": totals.get("n_post_filter_bundles"),
         "n_post_filter_verified_defective":
             totals.get("n_post_filter_verified_defective"),
         "n_post_filter_abstained_verified_defective":
             totals.get("n_post_filter_abstained_verified_defective"),
         "n_pre_filter_verified_defective":
             totals.get("n_pre_filter_verified_defective"),
         "n_abstained_verified_defective_bundles":
             totals.get("n_abstained_verified_defective_bundles"),
         "n_abstained_sound_retained": totals.get("n_abstained_sound_retained"),
         "abstention_violating_set": relations.get("abstention_violating_set"),
         "artifact": (str(Path(artifact).relative_to(ROOT))
                      if artifact and Path(artifact).is_file() else None)},
        [str(Path(artifact).relative_to(ROOT))]
        if artifact and Path(artifact).is_file() else [],
        command=("python3 product/abstention_invariant_scan.py --out "
                 "/tmp/lex_abstention_invariant.json"),
    )


def check_runtime_preflight(auto_bootstrap: bool = True) -> dict[str, Any]:
    """Fail closed on the fresh-runner dependency gap before running re-checks.

    ``core-lane.yml`` installs nothing, so a fresh team or audit runner reaches
    the slice with no numpy/sklearn/pytest.  The historical failure mode is
    ``ModuleNotFoundError: No module named 'numpy'`` (see
    ``results/product/reality_check/*missing-deps*.json``), which looks like a
    product defect to an auditor.  This check records the probe, applies the
    lane's own pinned bootstrap when needed, re-syncs the user site
    (``query_env.refresh_user_site``) and re-probes BOTH in-process and in a
    fresh interpreter.  It never weakens a test or a frozen bar; it only makes
    the runtime explicit.

    The fresh-process probe is decisive: on a fresh runner the in-process
    probe alone reported ``missing`` after a bootstrap that had succeeded,
    so the dossier published ``overall_status=FAIL`` and exited 1 (observed
    run 50112742427) - a false FAIL in the one-command dossier the auditor is
    told to run.
    """
    started = time.monotonic()
    before = query_env.probe()
    pytest_before = query_env.installed_version("pytest")
    action: dict[str, Any] | None = None
    refresh: dict[str, Any] | None = None
    after = before
    pytest_after = pytest_before
    if (not before["ok"] or pytest_before is None) and auto_bootstrap:
        action = _run(["bash", "product/bootstrap_query_env.sh"], 600)
        refresh = query_env.refresh_user_site()
        after = query_env.probe()
        pytest_after = query_env.installed_version("pytest")
    fresh = _fresh_process_probe()
    in_process_ok = bool(after["ok"]) and pytest_after is not None
    # The verdict follows the environment the auditor's commands actually run
    # in (a fresh interpreter).  The in-process result is disclosed beside it
    # and still has to agree after the user-site re-sync: if the running
    # process cannot import what a new process can, the re-sync itself failed
    # and that is a real defect, not a disclosure.
    ok = bool(fresh["ok"]) and (in_process_ok or refresh is None)
    if refresh is not None and not refresh.get("ok", False):
        ok = False
    return _check(
        "runtime_preflight",
        "Pinned query runtime (numpy/sklearn/pytest) is present, bootstrapped "
        "with the lane's own free PyPI pins when missing, and visible to a "
        "fresh interpreter",
        ok,
        {
            "before": {"ok": before["ok"], "missing": before["missing"],
                       "installed": before["installed"],
                       "pytest": pytest_before},
            "after": {"ok": after["ok"], "missing": after["missing"],
                      "installed": after["installed"],
                      "pytest": pytest_after},
            "user_site_refresh": refresh,
            "fresh_process_probe": fresh,
            "bootstrap": action,
            "pins": dict(query_env.PINNED),
            "remedy": query_env.REMEDY,
            "workflow_gap": (after or before)["workflow_gap"],
        },
        ["product/bootstrap_query_env.sh", "product/query_env.py",
         "product/requirements-query.txt"],
        (action or {}).get("command") or query_env.REMEDY,
        round(time.monotonic() - started, 3),
    )


def check_cycle_test(cycle_test: str) -> dict[str, Any]:
    """Run the cycle test the snapshot's own report claims it added.

    A report that names a test file that was never committed is an
    audit-readiness defect: the next auditor spends its quantum discovering
    the path is absent.  This check proves the path exists and the test is
    green on the snapshot's own bytes.
    """
    path = ROOT / cycle_test
    if not path.is_file():
        return _check(
            "cycle_test",
            f"Cycle test {cycle_test} exists and is green",
            False,
            {"path": cycle_test, "present": False},
            [cycle_test],
        )
    cmd = [sys.executable, "-m", "pytest", cycle_test, "-q", "--maxfail=1"]
    run = _run(cmd, 300)
    text = run["stdout_tail"] + "\n" + run["stderr_tail"]
    passed = int((_PASSED_RE.search(text) or [0, 0])[1] or 0)
    failed = int((_FAILED_RE.search(text) or [0, 0])[1] or 0)
    errors = int((_ERROR_RE.search(text) or [0, 0])[1] or 0)
    ok = run["exit_code"] == 0 and passed > 0 and failed == 0 and errors == 0
    return _check(
        "cycle_test",
        f"Cycle test {cycle_test} exists and is green",
        ok,
        {"path": cycle_test, "present": True, "passed": passed,
         "failed": failed, "errors": errors,
         "timed_out": run["timed_out"]},
        [cycle_test], run["command"], run["seconds"],
    )


def check_progressive_smoke(run_id: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="lex_audit_smoke_") as td:
        out = Path(td) / "smoke.json"
        cmd = [sys.executable, "product/progressive_smoke.py",
               "--run-id", run_id, "--out", str(out)]
        run = _run(cmd, SMOKE_TIMEOUT_S)
        if not out.is_file():
            return _check("progressive_smoke",
                          "Shipped progressive API answers over a real socket",
                          False, {"run": run}, [], run["command"],
                          run["seconds"])
        art = _load(out)
    by_name = {c["check"]: c for c in art.get("checks") or []}
    problems = []
    if art.get("verdict") != "PASS":
        problems.append("verdict")
    if art.get("checks_passed") != art.get("checks_total"):
        problems.append("checks")
    if (by_name.get("start_first_page_nonempty") or {}).get("detail", 0) < 100:
        problems.append("first_page")
    if (by_name.get("start_has_clusters") or {}).get("detail", 0) < 5:
        problems.append("clusters")
    if (by_name.get("start_points_have_xy") or {}).get("detail") != "100/100":
        problems.append("coordinates")
    if (by_name.get("answer_has_citations") or {}).get("detail", 0) < 1:
        problems.append("citations")
    t = art.get("timings_s") or {}
    if t.get("server_boot_s", 99) >= 3.0:
        problems.append("server_boot_budget")
    if t.get("start_s", 99) >= 1.0:
        problems.append("cached_start_budget")
    return _check(
        "progressive_smoke",
        "Shipped progressive API answers over a real socket (fixture mode)",
        not problems,
        {"problems": problems, "verdict": art.get("verdict"),
         "checks": f"{art.get('checks_passed')}/{art.get('checks_total')}",
         "timings_s": t, "mode": art.get("mode")},
        [], run["command"], run["seconds"],
    )


_PASSED_RE = re.compile(r"(\d+) passed")
_FAILED_RE = re.compile(r"(\d+) failed")
_SKIPPED_RE = re.compile(r"(\d+) skipped")
_ERROR_RE = re.compile(r"(\d+) error")


def parse_pytest_counts(text: str) -> dict[str, Any]:
    """Parse pytest's ``-q`` summary plus the FAILED/ERROR short-summary lines.

    Kept as a pure function so the dossier's counting logic is testable
    without re-running the suite (``test_cycle_50398075984`` pins it with
    representative outputs, including a collect-time ERROR line).
    """
    def _count(rx: re.Pattern) -> int:
        return int((rx.search(text) or [0, 0])[1] or 0)

    return {
        "passed": _count(_PASSED_RE),
        "failed": _count(_FAILED_RE),
        "errors": _count(_ERROR_RE),
        "skipped": _count(_SKIPPED_RE),
        "failed_tests": re.findall(r"^FAILED (\S+)", text, flags=re.M),
        "error_tests": re.findall(r"^ERROR (\S+)", text, flags=re.M),
    }


def check_mvp_tests() -> dict[str, Any]:
    cmd = [sys.executable, "-m", "pytest", *MVP_CORE_TESTS, "-q",
           "--maxfail=1"]
    run = _run(cmd, PYTEST_TIMEOUT_S)
    text = run["stdout_tail"] + "\n" + run["stderr_tail"]
    # Name the failing tests, not just their count.  The committed dossier of
    # run 50390358850 recorded ``251 passed, 1 failed`` and nothing else, so
    # the resuming cycle could only recover the failing test by re-deriving
    # pytest's collect order by arithmetic; a counts-only dossier cannot be
    # reproduced or refuted from its own bytes.  ``--maxfail=1`` still stops
    # at the first failure, so this list is the failing test(s) actually hit.
    counts = parse_pytest_counts(text)
    ok = (run["exit_code"] == 0 and counts["passed"] > 0
          and counts["failed"] == 0 and counts["errors"] == 0)
    detail = dict(counts)
    detail.update({"timed_out": run["timed_out"],
                   "stopped_at_first_failure": bool(counts["failed"]
                                                    or counts["errors"]),
                   "files": list(MVP_CORE_TESTS)})
    return _check(
        "mvp_core_tests",
        "Bounded MVP core pytest set is green",
        ok,
        detail,
        [], run["command"], run["seconds"],
    )


def check_audit_namespace(run_id: str) -> dict[str, Any]:
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run_id}_GATE.json"
    report = (ROOT / "reports" / "audit" / "product"
              / f"CYCLE_{run_id}.md")
    pending = subprocess.run(
        ["git", "status", "--porcelain", "-uall"], cwd=str(ROOT),
        capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    producer_audit = [line[3:] for line in pending
                      if line[3:].startswith(("results/audit/product/",
                                              "reports/audit/product/"))]
    ok = not gate.exists() and not report.exists() and not producer_audit
    return _check(
        "audit_namespace",
        "Producer wrote no auditor-namespace path and minted no gate",
        ok,
        {"gate_exists": gate.exists(), "report_exists": report.exists(),
         "pending_audit_paths": producer_audit},
        [str(gate.relative_to(ROOT)), str(report.relative_to(ROOT))],
    )


def run(run_id: str, direction_version: int = DIRECTION_VERSION,
        include_tests: bool = True, include_smoke: bool = True,
        auto_bootstrap: bool = True) -> dict[str, Any]:
    if direction_version != DIRECTION_VERSION:
        raise SystemExit(
            f"this snapshot was dispatched under direction v{DIRECTION_VERSION}; "
            f"got v{direction_version}"
        )
    PROFILE.clear()
    PROFILE.update(select_profile(run_id))
    resume_diag = Path(p("resume_diag", RESUME_DIAG))
    raw = Path(p("raw")) if p("raw") else None
    resumed_id = p("resumed_run_id", RESUMED_RUN_ID)
    predecessor = p("predecessor_run_id", PREDECESSOR_RUN_ID)
    failed_job = p("failed_job", "audit")
    mechanism_kind = p("mechanism_kind", "observed")
    delta_kind = p("delta_kind", "committed")
    resumed = _load(resume_diag)
    dossier_started = time.monotonic()

    def _timed(call: Any) -> dict[str, Any]:
        """Run one dossier check and record its own wall time.

        The auditor's independent-audit step has a 2700 s work quantum and has
        now expired in it five runs running; a dossier that publishes how long
        each check actually took lets that auditor budget the quantum instead
        of rediscovering where the time goes.
        """
        t0 = time.monotonic()
        check = call()
        check["wall_seconds"] = round(time.monotonic() - t0, 3)
        return check

    checks = [
        _timed(lambda: check_runtime_preflight(auto_bootstrap=auto_bootstrap)),
        _timed(check_state_contract),
        _timed(check_posture),
        _timed(check_resumed_diagnosis),
        _timed(check_claim_artifacts),
    ]
    if p("abstention_invariant_artifact"):
        checks.append(_timed(check_abstention_invariant))
    if include_tests:
        checks.append(_timed(lambda: check_cycle_test(str(p("cycle_test", "")))))
    else:
        checks.append(_skip("cycle_test",
                            "Cycle test exists and is green",
                            "skipped by --skip-tests"))
    if include_smoke:
        checks.append(_timed(lambda: check_progressive_smoke(run_id)))
    else:
        checks.append(_skip("progressive_smoke",
                            "Shipped progressive API answers over a real socket",
                            "skipped by --skip-smoke"))
    if include_tests:
        checks.append(_timed(check_mvp_tests))
    else:
        checks.append(_skip("mvp_core_tests",
                            "Bounded MVP core pytest set is green",
                            "skipped by --skip-tests"))
    checks.append(_timed(lambda: check_audit_namespace(run_id)))
    dossier_wall_s = round(time.monotonic() - dossier_started, 3)

    failed = [c["id"] for c in checks if c["status"] == "FAIL"]
    skipped = [c["id"] for c in checks if c["status"] == "SKIP"]
    overall = "FAIL" if failed else ("PASS" if not skipped else "PARTIAL")
    who = ("audit" if failed_job == "audit" else "team lane-cycle")
    before_bundle = Path(p("before_bundle", BEFORE_BUNDLE))
    after_bundle = Path(p("after_bundle", AFTER_BUNDLE))
    inherited = p("inherited_report", INHERITED_REPORT)
    cycle_test = p("cycle_test", "product/tests/test_cycle_40200882831.py")
    delta_files = ((resumed.get("durable_delta") or {}).get("changed_files"))
    cf_path = Path(p("content_family", CONTENT_FAMILY))
    cf_expected = dict(p("content_family_expected", CONTENT_FAMILY_EXPECTED))
    live_state = _load(STATE)

    # C1 wording follows the observed mechanism kind: the real failure modes
    # this dossier has measured are a work-quantum expiry, an unobserved stop,
    # a model-gateway request rejection, a write-scope enforcement failure and
    # a model-health dispatch gate.  Wording them all as "work quantum" would
    # misreport every one but the first.
    if mechanism_kind == "observed_log":
        log_ev_path = Path(p("lane_cycle_log_evidence",
                             LANE_CYCLE_LOG_EVIDENCE))
        c1_claim = (
            f"Run {resumed_id}'s lane-cycle agent was rejected by the model "
            f"gateway on an unrecognized request parameter ("
            f"{p('upstream_signature', 'unsupported_parameter')!r}: "
            f"{p('upstream_detail', '')!r}) and exited {p('exit_code', 1)} "
            f"after {p('failed_step_seconds')} s, before the independent "
            "audit could run; observed from the run's own job logs "
            "(logs endpoint HTTP 200), not inferred, and no work quantum "
            "was reached. "
            + (p("mechanism_chain_note") or "")
        ).strip()
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))]
            + ([str(log_ev_path.relative_to(ROOT))]
               if log_ev_path.is_file() else []))
    elif mechanism_kind == "observed_scope":
        c1_claim = (
            f"Run {resumed_id}'s lane-cycle agent step SUCCEEDED ("
            f"{p('lane_cycle_step_seconds', 0)} s of a 2700 s quantum) and "
            f"the producer state validation passed, but the team job died "
            f"at 'Enforce lane write scope' (exit "
            f"{p('exit_code', 3)}) because the producer minted "
            "results/audit/product/"
            f"CYCLE_{resumed_id}_GATE.json, a path outside the producer "
            "write scope; audit and integrate were therefore skipped and no "
            "auditor ever ran for that gate's named run. The minted file is "
            "preserved verbatim and quarantined as NON-PROMOTING by "
            "results/product/incidents/"
            "self_minted_gate_40278460732_producer_40283048553."
            "QUARANTINED.json. Observed from the run's own job records "
            "(logs endpoint HTTP 200), not inferred; no work quantum "
            "expired."
        )
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))])
    elif mechanism_kind == "observed":
        c1_claim = (
            f"Run {resumed_id}'s {who} agent ended on the workflow "
            f"work quantum ({p('quantum_seconds', 2700)} s, exit "
            f"{p('exit_code', 78)}) before an independent gate could "
            "be written; observed from the public check-run "
            "annotations, not inferred.")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))])
    elif mechanism_kind == "observed_health":
        c1_claim = (
            f"Run {resumed_id}'s lane-cycle step never started agent work: "
            "the free tool-model pool had no healthy model, so the workflow "
            "refused dispatch (public check-run annotation "
            "'LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass "
            f"before agent work is dispatched.', exit {p('exit_code', 76)}). "
            "No work quantum was reached, audit and integrate were skipped, "
            "and the always-run persist step published an unchanged team ref "
            "(zero durable delta). Observed from the public check-run "
            "annotations, not inferred.")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))])
    elif mechanism_kind == "unobserved_audit_step":
        audit_rec = (resumed.get("orchestration") or {}).get("audit") or {}
        c1_claim = (
            f"Run {resumed_id}'s producer job SUCCEEDED and persisted a "
            f"committed {delta_files}-file delta, but the independent-audit "
            f"agent step failed after {audit_rec.get('independent_audit_step_seconds')} s "
            f"with exit code {p('exit_code', 1)} and no check-run annotation "
            "naming a work quantum, a model-health gate or a provider cause; "
            "the gate reader and audit persist steps were skipped, so no gate "
            "file exists and the run is UNADJUDICATED. Observed from the "
            "public run/jobs snapshot and check-run annotations; the "
            "log-level mechanism is NOT claimed (the logs endpoint requires "
            "admin rights).")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))])
    elif mechanism_kind == "reproduced_audit_step":
        audit_rec = (resumed.get("orchestration") or {}).get("audit") or {}
        repro_path = Path(p("audit_step_reproduction", ""))
        repro = _load(repro_path) if repro_path.is_file() else {}
        faithful = ((repro.get("reproduction_runs") or {})
                    .get("faithful_ci") or {})
        band = (repro.get("signature_match") or {}).get("duration_band") or {}
        c1_claim = (
            f"Run {resumed_id}'s producer job SUCCEEDED and persisted a "
            f"committed {delta_files}-file delta, but the independent-audit "
            f"agent step failed after {audit_rec.get('independent_audit_step_seconds')} s "
            f"with exit code {p('exit_code', 1)} and no check-run annotation "
            "naming a work quantum, a model-health gate or a provider cause; "
            "the gate reader and audit persist steps were skipped, so no gate "
            "file exists and the run is UNADJUDICATED. Observed from the "
            "public run/jobs snapshot and check-run annotations; the CI "
            "log-level mechanism is NOT claimed (the logs endpoint requires "
            "admin rights). Separately, a LOCAL reproduction of the identical "
            "audit command (same wrapper via bootstrap re-exec, same slot key "
            f"GITHUB_RUN_ID, same prompt, same base) exited "
            f"{faithful.get('wrapper_reported_rc')} in "
            f"{faithful.get('elapsed_seconds')} s (CI: {band.get('ci_seconds')} "
            f"s) on {faithful.get('selected_model')} with 'Free usage "
            "limit reached', an error the wrapper's own parsed patterns do "
            "not classify as retryable - a full signature match, recorded as "
            "an INFERENCE about the CI runs, never as an observation of them.")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))]
            + ([str(repro_path.relative_to(ROOT))]
               if repro_path.is_file() else []))
    elif mechanism_kind == "signature_audit_step":
        audit_rec = (resumed.get("orchestration") or {}).get("audit") or {}
        sig_path = Path(p("audit_step_signature", ""))
        sig = _load(sig_path) if sig_path.is_file() else {}
        slot = (sig.get("slot_selections") or {}).get("audit_job_key") or {}
        team_slot = (sig.get("slot_selections") or {}).get("team_job_key") or {}
        dur = sig.get("duration_match") or {}
        c1_claim = (
            f"Run {resumed_id}'s producer job SUCCEEDED and persisted a "
            f"committed {delta_files}-file delta, but the independent-audit "
            f"agent step failed after {audit_rec.get('independent_audit_step_seconds')} s "
            f"with exit code {p('exit_code', 1)} and no check-run annotation "
            "naming a work quantum, a model-health gate or a provider cause; "
            "the gate reader and audit persist steps were skipped, so no gate "
            "file exists and the run is UNADJUDICATED. Observed from the "
            "public run/jobs snapshot and check-run annotations; the CI "
            "log-level mechanism is NOT claimed (the logs endpoint requires "
            "admin rights, HTTP 403). COMPUTED from committed bytes, never "
            "observed: the run's own wrapper copy reaches exit 1 only through "
            "its non-retryable fall-through, the audit step hashed GITHUB_RUN_ID "
            f"and selected {slot.get('model')} while the team step hashed "
            f"{team_slot.get('slot')} -> {team_slot.get('model')} (so a green "
            "team job does not clear the audit's model), and the 16.0 s step "
            f"duration matches the committed local reproduction of the "
            f"identical command ({dur.get('local_reproduction_seconds')} s), "
            "whose error line the wrapper's own parsed patterns classify as "
            "non-retryable - an INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION, "
            "never an observation of the CI log.")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))]
            + ([str(sig_path.relative_to(ROOT))]
               if sig_path.is_file() else []))
    elif mechanism_kind == "observed_audit_log":
        audit_rec = (resumed.get("orchestration") or {}).get("audit") or {}
        ev_path = Path(p("audit_job_log_evidence", ""))
        ev = _load(ev_path) if ev_path.is_file() else {}
        pool = (ev.get("model_pool") or [{}])[-1]
        attempt = (ev.get("attempts") or [{}])[-1]
        log_path = ROOT / str((ev.get("log") or {}).get("path") or "")
        c1_claim = (
            f"Run {resumed_id}'s producer job SUCCEEDED and persisted a "
            f"committed {delta_files}-file delta, but the independent-audit "
            f"agent step failed after {audit_rec.get('independent_audit_step_seconds')} s "
            f"with exit code {p('exit_code', 1)}; the gate reader and audit "
            "persist steps were skipped, so no gate file exists and the run "
            "is UNADJUDICATED. OBSERVED from the run's own committed job log "
            "(logs endpoint HTTP 200, read with the resuming runner's "
            "persisted token), not inferred: the OpenCode CLI printed "
            f"{(ev.get('upstream_error') or {}).get('detail')!r} on slot "
            f"{ev.get('slot')} -> {ev.get('selected_model')} (pool requested "
            f"{pool.get('requested')}, index {pool.get('index')}, attempt "
            f"{attempt.get('attempt')}/{attempt.get('max_attempts')}), and the "
            "wrapper's own non-retryable fall-through "
            f"{(ev.get('wrapper') or {}).get('fallthrough_line')!r} produced "
            "the single generic annotation; the wrapper's parsed "
            "NETWORK_RE/AUTH_RE patterns do not match that line, so the "
            "wrapper could not retry it. No work quantum was reached and no "
            "model-health gate fired."
        )
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))]
            + ([str(ev_path.relative_to(ROOT))] if ev_path.is_file() else [])
            + ([str(log_path.relative_to(ROOT))]
               if log_path.is_file() else []))
    elif mechanism_kind == "unobserved_team_step":
        mech = (resumed.get("orchestration") or {}).get("mechanism") or {}
        team = (resumed.get("orchestration") or {}).get("team") or {}
        delta = resumed.get("durable_delta") or {}
        snap = resumed.get("observed_snapshot") or {}
        dur = team.get("failed_step_seconds")
        head = str(snap.get("snapshot_head") or "")
        c1_claim = (
            f"Run {resumed_id}'s producer team job failed at step "
            f"'Run lane cycle' after {dur} s with exit code "
            f"{p('exit_code', 1)} and only the generic public check-run "
            "annotation 'Process completed with exit code 1.'; the "
            "producer-state validation and write-scope steps were skipped, "
            "so the mechanism is UNOBSERVED (job logs HTTP "
            f"{mech.get('logs_endpoint_status', 403)} requiring admin "
            "rights; no work-quantum, model-health, zero-delta or scope "
            "marker was published, and no provider/auth/timeout/quota cause "
            f"is claimed). The always-run persist step published "
            f"{head[:9] or 'the predecessor HEAD'} as the team ref: "
            f"a committed {delta.get('changed_files')}-file delta authored "
            "by executing run 50299704004 and carrying the 50296963192 "
            f"operational-resume package; run {resumed_id} itself added "
            "zero bytes. Audit and integrate were "
            "skipped; no audit ref, no gate file in any ref and no accept "
            "commit exist, so the run is UNADJUDICATED.")
        c1_artifacts = (
            ([str(raw.relative_to(ROOT))] if raw is not None else [])
            + [str(resume_diag.relative_to(ROOT))])
    else:
        c1_claim = (
            "No public run/jobs snapshot for run "
            f"{resumed_id} was available in the producer checkout, so "
            "the provider/auth/timeout mechanism is UNOBSERVED and no "
            "cause is asserted.")
        c1_artifacts = [str(resume_diag.relative_to(ROOT))]

    return {        "schema": SCHEMA,
        "generated_at": _now(),
        "run_id": str(run_id),
        "resumed_run_id": resumed_id,
        "predecessor_run_id": predecessor,
        "profile": "default" if resumed_id == RESUMED_RUN_ID else resumed_id,
        "direction_version": DIRECTION_VERSION,
        "overall_status": overall,
        "failed_checks": failed,
        "skipped_checks": skipped,
        "checks": checks,
        "budget": {
            "dossier_wall_seconds": dossier_wall_s,
            "per_check_wall_seconds": {c["id"]: c.get("wall_seconds")
                                       for c in checks},
            "audit_work_quantum_seconds": 2700,
            "quantum_note": (
                "Independent-audit agent runs are killed at 2700 s "
                "(LEX_WORK_QUANTUM_EXPIRED, exit 78); this dossier is the "
                "bounded pre-attack re-derivation, published so the auditor "
                "spends its quantum on attacking claims, and "
                "wall_seconds/2700 is the share it may spend here."),
            "budget_ok": dossier_wall_s < 900,
        },
        "resumed_run": {
            "classification": (resumed.get("orchestration") or {}).get(
                "classification"),
            "mechanism": ((resumed.get("orchestration") or {}).get("mechanism")
                          or {}).get("status"),
            "quantum_seconds": p("quantum_seconds"),
            "exit_code": p("exit_code"),
            "failed_job": failed_job,
            "durable_delta": (resumed.get("durable_delta") or {}).get(
                "classification"),
            "adjudication": (resumed.get("adjudication") or {}).get("status"),
        },
        "claims": [
            {"id": "C1",
             "claim": c1_claim,
             "check": "resumed_diagnosis",
             "artifacts": c1_artifacts},
            {"id": "C2",
             "claim": (
                 f"Run {resumed_id} persisted an {delta_files}-file durable "
                 f"delta over {predecessor} and is UNADJUDICATED."
                 if delta_kind != "zero" else
                 f"Run {resumed_id}'s team ref is byte-identical to its "
                 f"predecessor {predecessor}'s team ref: the resumed producer "
                 "added nothing (ZERO_DURABLE_DELTA) and the run is "
                 "UNADJUDICATED."
             ),
             "check": "resumed_diagnosis",
             "artifacts": [str(resume_diag.relative_to(ROOT))]},
            {"id": "C3",
             "claim": "The v68 rejection/incumbent leg flips the D2 letterhead "
                      "row from verified to unverified with reason pivot_absent.",
             "check": "claim_artifacts",
             "artifacts": [str(before_bundle.relative_to(ROOT)),
                           str(after_bundle.relative_to(ROOT)),
                           str(cf_path.relative_to(ROOT))]},
            {"id": "C4",
             "claim": f"The fixed-path family is {cf_expected['n_bundles']} "
                      f"bundles / {cf_expected['n_decisions']} decisions / "
                      f"{cf_expected['n_verified']} verified rows / "
                      f"{cf_expected['n_verified_defective']} "
                      "verified-and-defective, with the sound row retained "
                      "and 0 false rejects (REPORTED-ONLY measurement).",
             "check": "claim_artifacts",
             "artifacts": [str(cf_path.relative_to(ROOT))]},
            {"id": "C5",
             "claim": "The shipped progressive query slice still answers over a "
                      "real socket in fixture mode within the local budgets.",
             "check": "progressive_smoke",
             "artifacts": ["re-run to a temp path (no repository mutation)"]},
            {"id": "C6",
             "claim": "The bounded MVP core pytest set is green.",
             "check": "mvp_core_tests", "artifacts": list(MVP_CORE_TESTS)},
            {"id": "C7",
             "claim": "Posture is fail-closed and the accepted pointer "
                      f"({live_state.get('accepted_run_id')} / "
                      f"{str(live_state.get('accepted_commit') or '')[:9]}) "
                      "satisfies BOTH halves of requirement 4: a committed "
                      "PASS/safe gate and an accept commit.",
             "check": "posture", "artifacts": ["state/product.json"]},
            {"id": "C8",
             "claim": "This run minted no audit gate and wrote no "
                      "auditor-namespace path.",
             "check": "audit_namespace", "artifacts": []},
        ] + ([{
             "id": "C9",
             "claim": "Across every shipped bundle, zero regenerated-path "
                      "bundles leave a verified incumbent carrying a frozen "
                      "D1-D4 content defect and zero leave an abstained, "
                      "defective row verified; the abstention violations that "
                      "remain are exactly the disclosed pre-filter residue, "
                      "and the accepted sound row stays verified.",
             "check": "abstention_invariant",
             "artifacts": (
                 [str(Path(p("abstention_invariant_artifact")).relative_to(ROOT))]
                 if Path(p("abstention_invariant_artifact")).is_file() else [])}]
            if p("abstention_invariant_artifact") else []),
        "audit_entry_points": {
            "one_command": (
                "python3 product/audit_readiness.py --run-id "
                f"{run_id} --out /tmp/lex_audit_readiness.json"
            ),
            "resumed_run_diagnosis": str(resume_diag.relative_to(ROOT)),
            "inherited_report": (str(Path(inherited).relative_to(ROOT))
                                 if inherited else None),
            "current_report": str(Path(
                p("current_report", CURRENT_REPORT)).relative_to(ROOT)),
            "current_cycle_test": f"python3 -m pytest {cycle_test} -q",
            "not_required": (
                "Do not re-derive accepted evaluation 40070818687 / "
                "40068038783 / 40105794124 or the D2 profile 40089391202; "
                "they are consumed findings cited by the lane. Historical "
                "cycle tests that assert predecessor git refs are not part of "
                "this snapshot's claim set and may report REF_ABSENT in the "
                "audit worktree, which fetches only the accepted base and the "
                "current team ref."
            ),
        },
        "posture": {
            "audit_write_scope": "producer wrote only product-owned paths",
            "gate_minted": False,
            "frozen_bar_scored": False,
            "serve_verdict_rerun": False,
            "run_label": "UNADJUDICATED",
            "human_gate_ready": False,
            "machine_gate_ready": False,
        },
        "claim_ceiling": (
            "A bounded audit-readiness dossier, not an audit. It re-derives "
            "or hashes the snapshot's published claims and records the exact "
            "commands; it writes no gate, scores no frozen bar, re-runs no "
            "serve verdict, and labels no run accepted or rejected."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--direction-version", type=int,
                    default=DIRECTION_VERSION)
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--skip-smoke", action="store_true")
    ap.add_argument("--no-bootstrap", action="store_true",
                    help="probe the runtime but do not install the pinned pins")
    args = ap.parse_args(argv)
    rec = run(args.run_id, direction_version=args.direction_version,
              include_tests=not args.skip_tests,
              include_smoke=not args.skip_smoke,
              auto_bootstrap=not args.no_bootstrap)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "overall_status": rec["overall_status"],
        "failed_checks": rec["failed_checks"],
        "skipped_checks": rec["skipped_checks"],
        "checks": {c["id"]: c["status"] for c in rec["checks"]},
    }, indent=2))
    return 0 if rec["overall_status"] in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    raise SystemExit(main())
