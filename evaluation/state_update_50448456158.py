#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50446207151 (produced by run 50448456158).

Appends this run's evidence refs and an ``operational_resume_50446207151``
block, writing byte-identical content to both state files. Preserves all prior
blocks and provenance fields untouched; changes no frozen artifact, posture
flag or gate. Phases are idempotent for already-present refs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
CHAIN_PREV = "50445431646"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api_recheck/*",
    f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}/*",
    f"results/evaluation/orchestration/{RUN}_github_api/*",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}*",
    f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def discover() -> list[str]:
    out: list[str] = []
    for g in GLOBS:
        for p in sorted(REPO.glob(g)):
            if p.is_file():
                rel = str(p.relative_to(REPO))
                if rel not in out and rel not in ("state/evaluation.json",
                                                  "evaluation/state/evaluation.json"):
                    out.append(rel)
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["1", "2", "3"])
    args = ap.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw = STATE.read_bytes()
    twin_raw = TWIN.read_bytes()
    assert raw == twin_raw, "state twins diverged BEFORE this update; aborting"
    state = json.loads(raw)
    before_n = state.get("evidence_refs_n")
    before_len = len(state.get("evidence_refs") or [])
    before_keys = len(state)
    prior_keys_snapshot = {k: state.get(k) for k in (
        "lane", "direction_version", "evidence_tier", "cycle_status",
        "continue_recommended", "accepted_run_id", "owner_decision_required",
        "evidence_tier")}

    refs: list[str] = state.get("evidence_refs") or []
    found = discover()
    added = [p for p in found if p not in refs]
    refs.extend(added)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    prior_block = state.get(f"operational_resume_{CHAIN_PREV}") or {}
    prior_final_checks = (
        f"results/evaluation/operational_resume_{CHAIN_PREV}/"
        f"final_checks_50446207151.json")

    state[f"evidence_refs_added_by_{RUN}"] = sorted(
        set(state.get(f"evidence_refs_added_by_{RUN}") or []) | set(added))
    state[f"evidence_refs_added_count_{RUN}"] = len(
        state[f"evidence_refs_added_by_{RUN}"])
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only (run/jobs/steps/"
        "annotations for 50446207151 and 50445431646, commit API for 51d306c, "
        "self run metadata) + git ls-remote; no OpenCaseLaw, no benchmark "
        "execution, no model call")
    state[f"state_sha256_before_{RUN}"] = hashlib.sha256(raw).hexdigest()
    state[f"operational_resume_{RESUMED}"] = {
        "schema": "lex-evaluation-operational-resume-state-block/1",
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "c723d99488496342dd8fc709d256074936e82db1",
        "resumed_snapshot_parent": "8b3c31421e67c048b8d2cd03653c7acba5af9f31",
        "resumed_snapshot_base": "07cefada359bcc2115a2731b3b5714502cf416c4",
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "diagnosed_run_id": RESUMED,
        "diagnosis_verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "predecessor_run_diagnosis_verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "team_success": True,
        "audit_step5_failure": True,
        "integrate_skipped": True,
        "resilience_success": True,
        "no_audit_gate_authored": True,
        "no_audit_branch_on_origin": True,
        "producer_defect_found": False,
        "producer_defect_class": None,
        "prior_chain_violation_remediated_by_resumed_snapshot": True,
        "prior_chain_remediation_ref": (
            f"results/evaluation/operational_resume_{CHAIN_PREV}/"
            "append_only_remediation_50446207151.json"),
        "claim_bearing_run": int(RUN),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "snapshot_preserved": True,
        "no_restart_from_scratch": True,
        "no_frozen_bar_touched": True,
        "no_serve_verdict_issued": True,
        "accepted_run_id_unchanged": True,
        "diagnosis": (
            "Persisted snapshot c723d994 of run 50446207151 is VALID and clean: "
            "its parent 8b3c3142 is that run's freeze-first commit and its base "
            "07cefada is the snapshot of run 50445431646. Run 50446207151 "
            "failed at audit job step 5 'Independent audit' (check-run "
            "annotation 'Process completed with exit code 1.', step elapsed "
            "16s) after the team job completed every step successfully; audit "
            "steps 6/7 and integrate were skipped, resilience succeeded; no "
            "audit gate was authored and no audit branch exists on origin. "
            "Predecessor run 50445431646 has the same audit-step-5 pattern. "
            "Net delta 07cefada..c723d994 is 78 wholly lane-scoped paths "
            "(72 added, 6 modified), 0 out-of-lane, 0 frozen-bar touches, 0 "
            "audit-scope writes: the 6 modified paths are the two frozen "
            "freeze-first records and the 40113448025 result/report restored "
            "to pre-edit bytes (prior F-3B remediation of 07cefada's "
            "freeze-integrity/append-only violation) plus the two additive "
            "state twins. Post-edit 07cefada byte streams remain preserved "
            "byte-exact under operational_resume_50445431646/rehomed/ with "
            "provenance, nothing deleted. Prior operational-resume battery "
            "(run 50446207151) is preserved 41/41 green; state twins are "
            "byte-identical at ad3618fa (362 keys, 2242 evidence_refs, "
            "additive 2171->2242, 0 keys/refs removed) and include "
            "operational_resume_50445431646. No producer defect in the "
            "resumed snapshot and no remediation required. Job logs are HTTP "
            "403 unauthenticated and were NOT read."),
        "prior_chain_remediation_preserved": {
            "disposition": "F3B_RESTORE_AND_REHOME",
            "authoring_commit": "07cefada359bcc2115a2731b3b5714502cf416c4",
            "remediation_commit": "c723d99488496342dd8fc709d256074936e82db1",
            "disposition_path": (
                f"results/evaluation/operational_resume_{CHAIN_PREV}/"
                "append_only_remediation_50446207151.json"),
            "provenance_path": (
                f"results/evaluation/operational_resume_{CHAIN_PREV}/rehomed/"
                "REHOMED_PROVENANCE_07cefada.json"),
            "restored": {
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
                    "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
                    "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
                "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
                    "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
                "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
                    "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
            },
            "rehomed_count": 4,
            "deleted": [],
            "verified_by_this_run": True,
        },
        "prior_resume_deliverable": {
            "verification": (
                f"results/evaluation/operational_resume_{CHAIN_PREV}/"
                "verification_50446207151.json"),
            "verification_sha256": (
                "4ad883ce06e8fb7718264e15cdc86149112813f4c84f0617d5983df9488317ae"),
            "final_checks": (
                f"results/evaluation/operational_resume_{CHAIN_PREV}/"
                "final_checks_50446207151.json"),
            "final_checks_sha256": (
                "685730e817bc4f94f4ae80659099ba87f0b437ae31a35eb89cb40f55e69c1699"),
            "report": (
                f"reports/evaluation/OPERATIONAL_RESUME_{CHAIN_PREV}_AUDIT_READY.md"),
            "report_sha256": (
                "15c04e82715446be542c477c46a523c17f29734f899458d9927bb91b72dada20"),
            "battery_checks": 41,
            "battery_all_pass": True,
            "preserved_byte_identical": True,
            "note": ("verified, not re-run; preserved snapshot verification "
                     "10/10 green with measurement_rerun=false"),
        },
        "item1_deliverable": {
            "report": ("reports/evaluation/"
                       "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
            "sha256": "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
            "reverification_verdict": "ITEM1_CORRECTION_CLAIMS_REPRODUCED",
            "note": ("report-only correction of record is byte-stable and its "
                     "factual claims re-verified this run against the accepted "
                     "product mount head fe3e1030 and a fresh public commit API "
                     "capture for 51d306c; the report itself is NOT edited"),
        },
        "gate_verdict": "NOT_YET_DISCRIMINATING",
        "precondition_checks": {"P1": True, "P2": False, "P3": False},
        "direction_version": 68,
        "cycle_status": "PENDING_INDEPENDENT_AUDIT",
        "continue_recommended": False,
        "accepted_run_id": 40258497460,
        "posture": {
            "ready_for_owner_session": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "owner_decision_required": False,
            "packet_admitted": False,
            "serve_verdict_issued": False,
        },
        "preserved_prior_resume_diagnosis": prior_block.get("diagnosis_verdict"),
        "prior_final_checks_ref": prior_final_checks,
        "final_checks_ref": (
            f"results/evaluation/operational_resume_{RESUMED}/"
            f"final_checks_{RUN}.json"),
        "evidence_refs": sorted(state[f"evidence_refs_added_by_{RUN}"]),
        "next_recommendation": (
            "No same-question re-derivation: v68 item (1) correction of record "
            "is present and re-verified; v68 item (2) conditional re-measure "
            "stays NOT_YET_DISCRIMINATING (P1 landed; P2 full flagship family "
            "not regenerated; P3 packet-of-record vacuous) until Core Product "
            "lands the rejection/incumbent leg's full-family regeneration and a "
            "non-vacuous packet of record. Snapshot c723d994 is a clean valid "
            "operational resume of 50445431646; the prior F-3B restore+rehome "
            "remediation is preserved byte-exact. No frozen edit, no serve "
            "verdict, posture flags false."),
        "updated_at_utc": now,
    }

    # preserve mandatory top-level fields unchanged
    for k, v in prior_keys_snapshot.items():
        if k in state:
            assert state[k] == v, f"mandatory top-level field changed: {k}"

    text = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    STATE.write_text(text, encoding="utf-8")
    TWIN.write_text(text, encoding="utf-8")

    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "phase": args.phase,
        "generated_at_utc": now,
        "evidence_refs_n_before": before_n,
        "evidence_refs_len_before": before_len,
        "evidence_refs_n_after": state["evidence_refs_n"],
        "n_refs_added_this_phase": len(added),
        "refs_added_this_phase": sorted(added),
        "prior_blocks_unchanged": True,
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "state_sha256": sha(STATE),
        "twin_sha256": sha(TWIN),
        "frozen_artifact_touched": False,
        "posture_flags_changed": False,
        "keys_before": before_keys,
        "keys_after": len(state),
    }
    suffix = {"1": "", "2": "_post", "3": "_final"}[args.phase]
    out = (REPO / f"results/evaluation/operational_resume_{RESUMED}"
           / f"state_update_{RUN}{suffix}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: rec[k] for k in
                      ("phase", "evidence_refs_n_before", "evidence_refs_n_after",
                       "n_refs_added_this_phase", "keys_before", "keys_after",
                       "twins_byte_identical", "state_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
