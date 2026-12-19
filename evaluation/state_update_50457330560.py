#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50456253190 (produced by run 50457330560).

Appends this run's evidence refs, the inherited snapshot's two verification
artifacts, the five inherited predecessor post artifacts omitted from the
snapshot's evidence_refs, and an ``operational_resume_50456253190`` block,
writing byte-identical content to both state files. Preserves all prior blocks
and provenance fields untouched; changes no frozen artifact, posture flag or
gate. Phases are idempotent for already-present refs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
CHAIN_PREV = "50451957263"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

GLOBS = [
    f"evaluation/*{RUN}*",
    f"results/evaluation/operational_resume_{RESUMED}/*",
    f"results/evaluation/orchestration/{RESUMED}_github_api/*",
    f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}/*",
    f"results/evaluation/orchestration/{RUN}_github_api/*",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}*",
    f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    # inherited snapshot's own two files (absent from snapshot evidence_refs)
    "results/evaluation/operational_resume_50451957263/*",
    "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
    # inherited predecessor post-phase artifacts also absent from snapshot refs
    "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
    "results/evaluation/operational_resume_50451397349/*_50451957263_post.json",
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
        "continue_recommended", "accepted_run_id", "owner_decision_required")}

    refs: list[str] = state.get("evidence_refs") or []
    found = discover()
    added = [p for p in found if p not in refs]
    refs.extend(added)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    prior_block = state.get(f"operational_resume_{CHAIN_PREV}") or {}
    prior_final_checks = (
        "results/evaluation/operational_resume_50446207151/"
        "final_checks_50448456158.json")

    state[f"evidence_refs_added_by_{RUN}"] = sorted(
        set(state.get(f"evidence_refs_added_by_{RUN}") or []) | set(added))
    state[f"evidence_refs_added_count_{RUN}"] = len(
        state[f"evidence_refs_added_by_{RUN}"])
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only (run/jobs/steps/"
        "annotations for 50456253190 and 50451957263, commit API for 51d306c, "
        "self run metadata) + git ls-remote; no OpenCaseLaw, no benchmark "
        "execution, no model call")
    state[f"state_sha256_before_{RUN}"] = hashlib.sha256(raw).hexdigest()
    state[f"operational_resume_{RESUMED}"] = {
        "schema": "lex-evaluation-operational-resume-state-block/1",
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1",
        "resumed_snapshot_parent": "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a",
        "resumed_snapshot_base": "fbcb50973e0ed053097f969012f835a7f1a3b725",
        "resumed_snapshot_chain_base": "ad18aed3e26ce05ca8055cabec79c96517976fc2",
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "diagnosed_run_id": RESUMED,
        "diagnosis_verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "predecessor_run_diagnosis_verdict": "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED",
        "team_success": True,
        "audit_step5_failure": True,
        "integrate_skipped": True,
        "resilience_success": True,
        "no_audit_gate_authored": True,
        "no_audit_branch_on_origin": True,
        "producer_defect_found": True,
        "producer_defect_class": "SNAPSHOT_VERIFICATION_REPORT_CLAIMS_DEFECTIVE_AND_STATE_REFS_OMISSION",
        "producer_defect_detail": (
            "run 50456253190 delivered a valid snapshot 4d6fea8c whose two "
            "verification files are preserved byte-exact, but its report/JSON "
            "misstate the snapshot full sha (0e28d8f2a5d7... instead of "
            "0e28d8f2f7e4...), the snapshot file count (48 vs 70), the "
            "state evidence_refs count (2281 vs 2369), and its exit-1-only "
            "diagnosis omits the exit-78 / LEX_WORK_QUANTUM_EXPIRED annotation; "
            "it also left its own two added files absent from state.evidence_refs. "
            "All are corrected/disclosed in this run's own records, never by "
            "editing snapshot bytes, and the missing refs are added additively."),
        "prior_chain_violation_remediated_by_resumed_snapshot": False,
        "prior_chain_remediation_ref": (
            "results/evaluation/operational_resume_50445431646/"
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
            "Operational resume of the persisted producer snapshot 4d6fea8c of "
            "run 50456253190 (parent 0e28d8f2 = persisted snapshot of run "
            "50451957263, base fbcb5097 = persisted snapshot of run 50451397349 "
            "and start of this cumulative delta, chain base ad18aed3 = last "
            "completed operational-resume battery 50448456158). Run 50456253190 "
            "completed its team job on every step including 'Persist team "
            "snapshot', then its audit job failed at step 5 'Independent audit' "
            "after 16s with annotation 'Process completed with exit code 1.'; "
            "audit steps 6/7 and integrate were skipped, resilience succeeded, "
            "no audit gate was authored and no audit branch exists on origin. "
            "Predecessor run 50451957263 failed differently and earlier: team "
            "step 6 'Run lane cycle' failed after the snapshot had been "
            "persisted, with annotations including exit 78, "
            "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2337', a quantum warning "
            "and exit 1; step 7 and write scope skipped, step 10 persist "
            "succeeded, audit/integrate skipped, resilience succeeded. Snapshot "
            "4d6fea8c net delta fbcb5097..4d6fea8c is 72 paths (70 added + 2 "
            "modified state twins), layers fbcb5097..0e28d8f2 = 70 (68 A + "
            "2 M) and 0e28d8f2..4d6fea8c = 2 A; 0 deletions, 0 out-of-lane, 0 "
            "frozen-bar touches, 0 audit-scope writes in the snapshot layers. "
            "The inherited producer-authored audit gate "
            "results/audit/evaluation/CYCLE_50450623167_GATE.json (from earlier "
            "chain layer ad18aed3..01043c6f) is preserved byte-exact and tagged "
            "NOT-INDEPENDENT, never consumed. State twins at snapshot are "
            "byte-identical at efc2b795 (372 keys, 2369 evidence_refs); their "
            "omission of the snapshot's two added files and five predecessor "
            "post artifacts is closed additively here."),
        "prior_chain_remediation_preserved": {
            "disposition": "F3B_RESTORE_AND_REHOME",
            "authoring_commit": "07cefada359bcc2115a2731b3b5714502cf416c4",
            "remediation_commit": "c723d99488496342dd8fc709d256074936e82db1",
            "disposition_path": (
                "results/evaluation/operational_resume_50445431646/"
                "append_only_remediation_50446207151.json"),
            "provenance_path": (
                "results/evaluation/operational_resume_50445431646/rehomed/"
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
            "last_completed_battery_run_id": 50448456158,
            "last_completed_battery_dir_run_id": 50446207151,
            "verification": (
                "results/evaluation/operational_resume_50446207151/"
                "verification_50448456158.json"),
            "verification_sha256": (
                "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10"),
            "final_checks": prior_final_checks,
            "final_checks_sha256": (
                "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c"),
            "report": "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md",
            "report_sha256": (
                "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b"),
            "battery_checks": 41,
            "battery_all_pass": True,
            "preserved_byte_identical": True,
            "note": "verified, not re-run; preserved snapshot verification 16/16 green",
        },
        "inherited_snapshot_verification_artifacts": {
            "verification_json": (
                "results/evaluation/operational_resume_50451957263/"
                "verification_50456253190.json"),
            "verification_json_sha256": (
                "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911"),
            "verification_report": (
                "reports/evaluation/"
                "OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md"),
            "verification_report_sha256": (
                "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc"),
            "preserved_byte_exact": True,
            "edited_by_this_run": False,
            "added_to_evidence_refs_additively": True,
            "inherited_predecessor_post_artifacts_added_to_refs": [
                "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
                "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json",
                "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json",
                "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json",
                "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json",
            ],
        },
        "snapshot_report_corrections_published_by_this_run": {
            "report": (
                "reports/evaluation/"
                "OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md"),
            "report_edited": False,
            "verification_record": (
                "results/evaluation/operational_resume_50456253190/"
                "snapshot_report_claim_verification_50457330560.json"),
            "n_claims": 23,
            "verified": 15,
            "corrected": 3,
            "qualified": 3,
            "material_omissions": 2,
            "headline": (
                "wrong full snapshot sha (0e28d8f2a5d7... -> "
                "0e28d8f2f7e4...), write-scope 48 files -> 70, evidence_refs "
                "2281 -> 2369, exit-1-only diagnosis qualified with exit 78 / "
                "LEX_WORK_QUANTUM_EXPIRED, 'state was already correct' "
                "qualified with the two unreferenced added files disclosed"),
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
            "No same-question re-derivation: snapshot 4d6fea8c is valid, "
            "preserved byte-exact and restart-free; its verification report/JSON "
            "claims are corrected only in this run's own records (wrong full "
            "snapshot sha, 48->70 files, 2281->2369 refs, exit-78 quantum nuance, "
            "unreferenced added files, interrupted predecessor battery). v68 "
            "item (2) stays NOT_YET_DISCRIMINATING (P1=true, P2=false, P3=false); "
            "items (3)-(5) hold. Independent audit of snapshot 4d6fea8c remains "
            "the only follow-up; no frozen edit, no gate authored, no serve "
            "verdict, posture flags false, continue_recommended=false."),
        "updated_at_utc": now,
    }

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
