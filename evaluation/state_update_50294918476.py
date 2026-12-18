#!/usr/bin/env python3
"""Additive state pass for operational-resume run 50294918476.

No key or evidence_ref is removed. accepted_run_id and all posture flags are
unchanged. Both state twins are written from one identical byte string.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
RUN = "50294918476"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50294918476_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50294918476_FREEZE_V1.json",
    "tests/evaluation/test_operational_resume_50294918476.py",
    "evaluation/nested_evidence_refs_check_50294918476.py",
    "evaluation/state_update_50294918476.py",
    "results/evaluation/orchestration/50294918476_pytest_shim.json",
    "results/evaluation/orchestration/50294918476_nested_evidence_refs.json",
    "results/evaluation/operational_resume_50294918476/state_validation_50294918476.json",
    "results/evaluation/operational_resume_50294918476/write_scope_50294918476.json",
    "results/evaluation/operational_resume_50294918476/diagnosis_50294918476.json",
    "results/evaluation/operational_resume_50294918476/item1_claim_recheck.json",
    "results/evaluation/operational_resume_50294918476/verification_50294918476.json",
    "results/evaluation/operational_resume_50294918476/summary_50294918476.json",
    "reports/evaluation/OPERATIONAL_RESUME_50294918476_AUDIT_READY.md",
    "reports/evaluation/ITEM1_CORRECTION_FOLLOWUP_50294918476.md",
]


def main() -> int:
    original_bytes = STATE.read_bytes()
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    d = json.loads(original_bytes)
    original_keys = set(d.keys())
    original_refs = list(d.get("evidence_refs", []))

    # Preserve mutable pointer values under named, run-scoped keys.
    d[f"prior_next_recommendation_before_{RUN}"] = d.get("next_recommendation")
    d[f"prior_proposed_run_id_before_{RUN}"] = d.get("proposed_run_id")
    d[f"prior_github_run_before_{RUN}"] = d.get("github_run")
    d[f"state_sha256_before_{RUN}"] = original_sha

    d["proposed_run_id"] = RUN
    d["github_run"] = RUN
    d[f"github_run_advance_{RUN}"] = True

    d[f"operational_resume_{RUN}"] = {
        "run_id": RUN,
        "resumed_snapshot_run_id": "50293279626",
        "resumed_snapshot_head": "ad056798b5aec6a2ff0dea1056d90f055e2aacd5",
        "direction_version": 68,
        "verdict": "SNAPSHOT_50293279626_VERIFIED_AUDIT_READY",
        "diagnosis": "Promotion failure diagnosed from committed bytes: team job committed ad056798 (11 audit-readiness files), no CYCLE_50293279626_GATE.json, no accept commit, state last written at 364e041d. Exact audit-job step/exit code is INFERENCE (no GH_TOKEN to re-fetch REST); jq // dead-code guard (requirement 13) explains re-dispatch. Operational/control-plane class, not a verdict (requirement 20).",
        "item_1": "PRESERVED byte-exact at b10eeb3a...; mechanism and 4/5 histogram reproduce; companion instrument verdict CORRECTION_NOT_CONFIRMED (CC6/CC7 commit-attribution gap) disclosed in reports/evaluation/ITEM1_CORRECTION_FOLLOWUP_50294918476.md per the CYCLE_40133253347_GATE.json required fix. Falsifier not re-run.",
        "item_2": "NOT_YET_DISCRIMINATING: P1 true (rejection/incumbent leg landed at mount fe3e1030), P2 false (server/served frozen 4 vs post-repair 3, deficit 1; frozen_total 15, post_repair_total 52), P3 false (packet-of-record 0 scored counter candidates). No falsifier/D2/174k re-execution.",
        "workflow_validations_reproduced": "state validation PASS; write scope PASS (0 out-of-scope paths)",
        "nested_evidence_refs": "ALL_RESOLVE: 1125 top-level, 1486 nested checked, 0 unresolved",
        "contract_tests": "shim SHIM_FAIL: own file 9/9 pass; reused multilingual/provenance files 23/25 pass with 2 successor-invalid pin-drift failures and 5 fixture-dependent cases UNSUPPORTED; all failures preserved, none suppressed, no predecessor test edited",
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
    }

    new_refs = [r for r in NEW_REFS if r not in d["evidence_refs"]]
    d["evidence_refs"] = d["evidence_refs"] + new_refs
    d[f"evidence_refs_added_count_{RUN}"] = len(new_refs)
    d[f"evidence_refs_total_before_{RUN}"] = len(original_refs)

    d["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN} verified the persisted producer snapshot of run 50293279626 "
        "(head ad056798) and made it audit-ready: diagnosis artifact, both skipped workflow validations "
        "reproduced PASS, nested evidence_refs ALL_RESOLVE, reused multilingual/provenance tests executed "
        "under the documented no-pytest shim with both successor-invalid pin-drift failures preserved, "
        "v68 item (1) correction preserved byte-exact with the CC6/CC7 commit-attribution gap disclosed "
        "additively, and v68 item (2) re-confirmed NOT_YET_DISCRIMINATING (P1 true, P2 false server/served "
        "deficit 1, P3 false vacuous). No falsifier re-run, no frozen edit, no bar movement, no serve "
        "verdict; accepted_run_id stays 40258497460; all posture flags false; continue_recommended stays "
        "false. No same-question successor is justified until Product regenerates the full 15-member "
        "flagship family and the packet-of-record is non-vacuous; the promotion/re-dispatch failure is a "
        "control-plane gap recorded, not edited."
    )

    # Additive-only assertion: every original key and every original ref survives.
    assert original_keys.issubset(set(d.keys()))
    assert set(original_refs).issubset(set(d["evidence_refs"]))
    assert d["accepted_run_id"] == 40258497460
    assert d["continue_recommended"] is False
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag

    payload = (json.dumps(d, indent=2) + "\n").encode("utf-8")
    STATE.write_bytes(payload)
    TWIN.write_bytes(payload)
    print(json.dumps({
        "run_id": RUN,
        "state_sha256_before": original_sha,
        "state_sha256_after": hashlib.sha256(payload).hexdigest(),
        "keys_before": len(original_keys),
        "keys_after": len(d.keys()),
        "refs_before": len(original_refs),
        "refs_after": len(d["evidence_refs"]),
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
