#!/usr/bin/env python3
"""Additive multi-phase state update for the operational resume of run
50451397349 (produced by run 50451957263).

Appends this run's evidence refs and an ``operational_resume_50451397349``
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
RUN = "50451957263"
RESUMED = "50451397349"
CHAIN_PREV = "50450623167"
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

    # last COMPLETED operational-resume battery of this chain (run 50448456158)
    LAST_BATTERY_RUN = "50448456158"
    LAST_BATTERY_DIR = "50446207151"
    prior_block = state.get(f"operational_resume_{LAST_BATTERY_DIR}") or {}
    prior_final_checks = (
        f"results/evaluation/operational_resume_{LAST_BATTERY_DIR}/"
        f"final_checks_{LAST_BATTERY_RUN}.json")

    state[f"evidence_refs_added_by_{RUN}"] = sorted(
        set(state.get(f"evidence_refs_added_by_{RUN}") or []) | set(added))
    state[f"evidence_refs_added_count_{RUN}"] = len(
        state[f"evidence_refs_added_by_{RUN}"])
    state[f"network_calls_this_resume_kind_{RUN}"] = (
        "public_github_rest_api_unauthenticated_read_only (run/jobs/steps/"
        "annotations for 50451397349 and 50450623167, commit API for 51d306c, "
        "self run metadata) + git ls-remote; no OpenCaseLaw, no benchmark "
        "execution, no model call")
    state[f"state_sha256_before_{RUN}"] = hashlib.sha256(raw).hexdigest()
    state[f"operational_resume_{RESUMED}"] = {
        "schema": "lex-evaluation-operational-resume-state-block/1",
        "producing_run_id": int(RUN),
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "fbcb50973e0ed053097f969012f835a7f1a3b725",
        "resumed_snapshot_parent": "01043c6fe6f9e5e2de5e24f1612bd09af5e4b751",
        "resumed_snapshot_base": "ad18aed3e26ce05ca8055cabec79c96517976fc2",
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "diagnosed_run_id": RESUMED,
        "diagnosis_verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "predecessor_run_diagnosis_verdict": "TEAM_WRITE_SCOPE_FAILURE_AUDIT_SKIPPED",
        "team_success": True,
        "audit_step5_failure": True,
        "integrate_skipped": True,
        "resilience_success": True,
        "no_audit_gate_authored": True,
        "no_audit_branch_on_origin": True,
        "producer_defect_found": True,
        "producer_defect_class": "OUT_OF_LANE_AUDITOR_NAMESPACE_WRITE",
        "producer_defect_detail": (
            "the inherited snapshot layer ad18aed3..01043c6f (producer run "
            "50450623167) contains results/audit/evaluation/"
            "CYCLE_50450623167_GATE.json, a file in the AUDITOR-owned "
            "namespace authored by the producer for a run whose independent "
            "audit was SKIPPED; it is PRESERVED byte-exact, disclosed as "
            "NOT-INDEPENDENT, and never edited or deleted by this run"),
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
            "Operational resume of the persisted producer snapshot fbcb5097 of "
            "run 50451397349 (parent 01043c6f = persisted snapshot of run "
            "50450623167, base ad18aed3 = last completed operational-resume "
            "battery of this chain, run 50448456158). Run 50451397349 failed "
            "at audit job step 5 'Independent audit' (check-run annotation "
            "'Process completed with exit code 1.', step elapsed 17s) after the "
            "team job completed every step successfully; audit steps 6/7 and "
            "integrate were skipped, resilience succeeded, no audit gate was "
            "authored and no audit branch exists on origin. Its predecessor run "
            "50450623167 failed EARLIER and DIFFERENTLY: team step 'Enforce "
            "lane write scope' failed with annotations 'lane crossed protected "
            "scope:' and 'Process completed with exit code 3.', and the audit "
            "job was skipped entirely; the single rejected path is "
            "results/audit/evaluation/CYCLE_50450623167_GATE.json, i.e. a "
            "producer-self-authored audit gate for a run whose independent "
            "audit never ran. Net delta ad18aed3..fbcb5097 is 7 ADDED paths "
            "(0 modified, 0 deleted) with exactly 1 out-of-lane path (the "
            "inherited producer-authored audit gate), 0 frozen-bar touches and "
            "0 writes under reports/audit/. Layer deltas: ad18aed3..01043c6f = "
            "6 added (producer 50450623167), 01043c6f..fbcb5097 = 1 added "
            "(reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md, producer "
            "50451397349). Job logs for all jobs of both runs are HTTP 403 "
            "unauthenticated and were NOT read, so no in-step log line is "
            "claimed. Prior operational-resume battery (run 50448456158) is "
            "preserved 41/41 green and byte-identical; state twins are "
            "byte-identical and additive with 0 keys/refs removed vs base "
            "ad18aed3."),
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
            "producing_run_id": 50448456158,
            "verification": (
                "results/evaluation/operational_resume_50446207151/"
                "verification_50448456158.json"),
            "verification_sha256": (
                "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10"),
            "final_checks": (
                "results/evaluation/operational_resume_50446207151/"
                "final_checks_50448456158.json"),
            "final_checks_sha256": (
                "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c"),
            "report": (
                "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md"),
            "report_sha256": (
                "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b"),
            "battery_checks": 41,
            "battery_all_pass": True,
            "preserved_byte_identical": True,
            "note": ("verified, not re-run; preserved snapshot verification "
                     "11/11 green with measurement_rerun=false"),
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
            "is present and re-verified (8/8 checks, fresh public commit-API "
            "capture for 51d306c closing the prior CC6/CC7 gap); v68 item (2) "
            "conditional re-measure stays NOT_YET_DISCRIMINATING (P1 landed on "
            "mount head fe3e1030; P2 server/served frozen 4 vs post-repair 3, "
            "deficit 1; P3 packet 39319405429 vacuous at 0 candidates) until "
            "Core Product regenerates the full 15-bundle flagship family and a "
            "non-vacuous packet of record exists; items (3)-(5) hold (standing "
            "PRODUCT_FALSIFIED record byte-stable, item-(4) NOT_TRIGGERED, "
            "cycle recorded OPERATIONAL). Snapshot fbcb5097 preserves all prior "
            "work byte-exact and carries one inherited out-of-lane "
            "producer-authored audit gate that is disclosed, never consumed. No "
            "frozen edit, no serve verdict, posture flags false, "
            "continue_recommended=false until Product ships."),
        "snapshot_report_corrections_published_by_this_run": {
            "report": "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md",
            "report_edited": False,
            "verification_record": (
                f"results/evaluation/operational_resume_{RESUMED}/"
                f"snapshot_report_claim_verification_{RUN}.json"),
            "n_claims": 23,
            "verified": 16,
            "corrected": 2,
            "qualified": 2,
            "material_omissions": 3,
            "headline": ("PRODUCT_FALSIFIED, the 18/11/3/4 gate tally and the "
                         "vacuous-packet finding ADOPTED (reproduced); the "
                         "server/served frozen count (4 not 3), the two "
                         "non-existent protocol section citations (§13/§20), "
                         "the mangled §13 quote, the CONTINUE heading and the "
                         "40567681 digest-prefix-as-id reading CORRECTED or "
                         "QUALIFIED; the producer-authored audit gate, the two "
                         "orchestration failures and the broken sentence "
                         "disclosed as material omissions"),
        },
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
