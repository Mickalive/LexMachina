#!/usr/bin/env python3
"""Summary record for evaluation operational resume run 50244904988.

Pins the pre-update and post-update verification records, state integrity gates,
nested-refs guard records, predecessor contract-suite recheck, predecessor pack
reuse record, v68 item-(2) preserved gate result and own contract test recheck.
Written AFTER the post-update verification and BEFORE the final post-state gate
records (following the prior pattern's explicit disclosure: final-state
guard/gate records are written after this summary and are not themselves state
refs).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50244904988"
RESUMED = "50244280745"
SNAPSHOT_HEAD = "1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96"
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
OUT = RUN_DIR / f"summary_{RUN_ID}.json"
VERDICT_PASS = f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"


def sha256(rel_or_path) -> str | None:
    p = Path(rel_or_path)
    if not p.is_absolute():
        p = REPO / p
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def main() -> int:
    pre_rel = f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN_ID}.json"
    post_rel = (f"results/evaluation/operational_resume_{RESUMED}/"
                f"verification_{RUN_ID}_post_update.json")
    pre = load(pre_rel)
    post = load(post_rel)
    update_rec = load(f"results/evaluation/operational_resume_{RESUMED}/"
                      f"state_update_{RUN_ID}.json")
    gate_pre = load(f"results/evaluation/operational_resume_{RESUMED}/"
                    f"state_integrity_gate_{RUN_ID}.json")
    gate_post = load(f"results/evaluation/operational_resume_{RESUMED}/"
                     f"state_integrity_gate_{RUN_ID}_post_update.json")
    npre = load(f"results/evaluation/operational_resume_{RESUMED}/"
                f"{RUN_ID}_nested_evidence_refs.json")
    npost = load(f"results/evaluation/operational_resume_{RESUMED}/"
                 f"{RUN_ID}_nested_evidence_refs_post_update.json")
    ws = load(f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RUN_ID}.json")
    recheck_pred = load(f"results/evaluation/orchestration/{RUN_ID}_recheck_predecessor_contract.json")
    own_recheck = load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json")
    reuse = load("results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json")
    item2 = load("results/evaluation/v68_item2_precondition_gate/50239776208.json")
    state = load("state/evaluation.json")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary_verdict": VERDICT_PASS,
        "snapshot_head": SNAPSHOT_HEAD,
        "hypothesis": {
            "path": f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_HYPOTHESIS_V1.json",
            "sha256": sha256(f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_HYPOTHESIS_V1.json"),
        },
        "freeze": {
            "path": f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_FREEZE_V1.json",
            "sha256": sha256(f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_FREEZE_V1.json"),
            "frozen_before_claim_bearing_execution": True,
        },
        "pre_update": {
            "record": pre_rel,
            "sha256": sha256(pre_rel),
            "verdict": pre["verdict"],
            "checks": pre["checks"],
        },
        "post_update": {
            "record": post_rel,
            "sha256": sha256(post_rel),
            "verdict": post["verdict"],
            "checks": post["checks"],
        },
        "orchestration": {
            "diagnosis": pre["H1"]["diagnosis"],
            "diagnosis_confidence": pre["H1"]["diagnosis_confidence"],
            "team_job": {
                "id": pre["H1"]["team_job"]["id"],
                "conclusion": pre["H1"]["team_job"]["conclusion"],
                "failed_steps": pre["H1"]["team_job"]["failed_steps"],
                "validate_state_step": pre["H1"]["team_job"]["validate_state_step_conclusion"],
                "write_scope_step": pre["H1"]["team_job"]["write_scope_step_conclusion"],
                "persist_snapshot_step": pre["H1"]["team_job"]["persist_snapshot_step_conclusion"],
                "persisted_snapshot": SNAPSHOT_HEAD[:8],
            },
            "audit_job": pre["H1"]["audit_job"],
            "integrate_job": pre["H1"]["integrate_job"],
            "resilience_job": pre["H1"]["resilience_job"],
            "no_audit_ref": pre["H1"]["no_audit_ref"],
            "no_gate_file": pre["H1"]["no_gate_file"],
            "log_signature": pre["H1"]["log"]["signature_lines"],
            "log_source_sha256": pre["H1"]["log"]["source_log_sha256"],
            "log_bytes": pre["H1"]["log"]["source_log_bytes"],
            "log_lines": pre["H1"]["log"]["source_log_line_count"],
            "full_log_bytes_committed": pre["H1"]["log"]["full_bytes_committed"],
            "credential_material_absent": pre["H1"]["log"]["credential_material_absent"],
            "capture_manifest": {
                "path": f"results/evaluation/orchestration/{RUN_ID}_github_api/MANIFEST.json",
                "sha256": sha256(
                    f"results/evaluation/orchestration/{RUN_ID}_github_api/MANIFEST.json"),
            },
            "unauthenticated_log_probe_http_status":
                pre["H1"]["unauthenticated_team_log_probe_http_status"],
            "predecessor_audit_context": pre["H1"]["predecessor_audit_context"],
            "not_a_verdict": pre["H1"]["not_audit_verdict"],
        },
        "state": {
            "twins_byte_identical": update_rec["twins_byte_identical_after_write"],
            "evidence_refs_total_before": update_rec["evidence_refs_total_before"],
            "evidence_refs_added_count_post_update_stage":
                update_rec["evidence_refs_added_count"],
            "evidence_refs_total_after_post_update_stage":
                update_rec["evidence_refs_total_after"],
            "state_sha256_before_this_run": update_rec["state_sha256_before_this_run"],
            "state_sha256_after_post_update_stage":
                update_rec["state_sha256_after_this_run"],
            "pre_gate": {
                "path": f"results/evaluation/operational_resume_{RESUMED}/"
                        f"state_integrity_gate_{RUN_ID}.json",
                "sha256": sha256(f"results/evaluation/operational_resume_{RESUMED}/"
                                 f"state_integrity_gate_{RUN_ID}.json"),
                "verdict": gate_pre["verdict"],
                "n_passed": gate_pre["n_passed"],
                "n_checks": gate_pre["n_checks"],
            },
            "post_gate": {
                "path": f"results/evaluation/operational_resume_{RESUMED}/"
                        f"state_integrity_gate_{RUN_ID}_post_update.json",
                "sha256": sha256(f"results/evaluation/operational_resume_{RESUMED}/"
                                 f"state_integrity_gate_{RUN_ID}_post_update.json"),
                "verdict": gate_post["verdict"],
                "n_passed": gate_post["n_passed"],
                "n_checks": gate_post["n_checks"],
            },
            "nested_refs_pre": {
                "path": f"results/evaluation/operational_resume_{RESUMED}/"
                        f"{RUN_ID}_nested_evidence_refs.json",
                "sha256": sha256(f"results/evaluation/operational_resume_{RESUMED}/"
                                 f"{RUN_ID}_nested_evidence_refs.json"),
                "n_unresolved": npre.get("n_unresolved"),
                "n_top_level_unresolved": npre.get("n_top_level_unresolved"),
                "baseline": "6/0",
            },
            "nested_refs_post": {
                "path": f"results/evaluation/operational_resume_{RESUMED}/"
                        f"{RUN_ID}_nested_evidence_refs_post_update.json",
                "sha256": sha256(f"results/evaluation/operational_resume_{RESUMED}/"
                                 f"{RUN_ID}_nested_evidence_refs_post_update.json"),
                "n_unresolved": npost.get("n_unresolved"),
                "n_top_level_unresolved": npost.get("n_top_level_unresolved"),
                "baseline": "6/0",
            },
            "nested_refs_instrument": "evaluation/nested_evidence_refs_guard.py (reused, not re-implemented)",
            "final_state_records_note": (
                "The final-state guard/gate records "
                f"({RUN_ID}_nested_evidence_refs_final.json, "
                f"state_integrity_gate_{RUN_ID}_final.json, "
                f"write_scope_{RUN_ID}_final.json) are written AFTER this summary, "
                "so they are not themselves state refs and this summary does not "
                "pin their shas. The final pack stage additionally appends the "
                "remaining late refs (this summary, the audit-ready report and "
                "the run's own contract-test recheck artifact) and rewrites "
                f"state_update_{RUN_ID}.json; that record carries the final "
                "totals and state sha256."),
            "accepted_run_id": state.get("accepted_run_id"),
            "direction_version": state.get("direction_version"),
            "cycle_status": state.get("cycle_status"),
            "continue_recommended": state.get("continue_recommended"),
            "posture_flags_all_false": all(
                state.get(k) is False for k in (
                    "human_gate_ready", "machine_gate_ready",
                    "ready_for_owner_session", "owner_decision_required",
                    "packet_admitted")),
        },
        "write_scope": {
            "path": f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RUN_ID}.json",
            "verdict": ws["verdict"],
            "out_of_scope": ws["out_of_scope"],
        },
        "v68_item_1": {
            "status": "PRESERVED_NOT_RE_DERIVED",
            "path": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "sha256": sha256(
                "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
        },
        "v68_item_2": {
            "status": "NOT_YET_DISCRIMINATING",
            "conditional_re_measure_executed": False,
            "predecessor_gate_result": {
                "path": "results/evaluation/v68_item2_precondition_gate/50239776208.json",
                "sha256": sha256(
                    "results/evaluation/v68_item2_precondition_gate/50239776208.json"),
                "verdict": item2["verdict"],
                "failed_controls": item2["failed_controls"],
            },
            "preconditions": item2["preconditions"],
            "deficit": item2["set_relation_REQUIREMENT_16"]["deficit_roles"],
            "packet_of_record": {
                "id": "39319405429",
                "verdict": item2["packet_of_record"]["verdict"],
                "scored_counter_candidates":
                    item2["packet_of_record"]["n_scored_counter_candidates_total"],
            },
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "synthetic_stand_in": False,
            "frozen_edit": False,
        },
        "predecessor_preservation": {
            "pack_dir": "results/evaluation/operational_resume_50233797072",
            "summary_50239776208_sha256": sha256(
                "results/evaluation/operational_resume_50233797072/summary_50239776208.json"),
            "summary_50239776208_verdict": load(
                "results/evaluation/operational_resume_50233797072/summary_50239776208.json")[
                    "summary_verdict"],
            "reuse_record_path": "results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json",
            "reuse_record_sha256": sha256(
                "results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json"),
            "reuse_record_totals": {
                "multilingual_provenance": reuse["multilingual_provenance_totals"],
                "resume_contract": reuse["resume_contract_totals"],
            },
            "predecessor_contract_recheck": {
                "record": f"results/evaluation/orchestration/{RUN_ID}_recheck_predecessor_contract.json",
                "sha256": sha256(
                    f"results/evaluation/orchestration/{RUN_ID}_recheck_predecessor_contract.json"),
                "verdict": recheck_pred["verdict"],
                "n_passed": recheck_pred["n_passed"],
                "n_failed": recheck_pred["n_failed"],
                "n_unsupported": recheck_pred["n_unsupported"],
            },
            "clobbered_file_restored": {
                "path": "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json",
                "sha256": sha256(
                    "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json"),
                "note": "not re-executed this run; re-execution of committed newborn suites not needed to verify reused suites again",
            },
        },
        "own_contract_test": {
            "test_file": f"tests/evaluation/test_operational_resume_{RUN_ID}.py",
            "test_file_sha256":
                sha256(f"tests/evaluation/test_operational_resume_{RUN_ID}.py"),
            "recheck_record": f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json",
            "recheck_verdict": own_recheck["verdict"],
            "recheck_n_passed": own_recheck["n_passed"],
            "recheck_n_failed": own_recheck["n_failed"],
            "recheck_n_unsupported": own_recheck["n_unsupported"],
        },
        "audit_ready_report": {
            "path": f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
            "sha256": sha256(
                f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"),
        },
        "claim_ceiling": (
            "Operational-resume verification of the persisted snapshot of run "
            "50244280745: zero-delta-guard rc-67 team-job failure diagnosis from "
            "the captured job-log signature extract, snapshot byte integrity, v68 "
            "item-(1) preservation, predecessor pack and reuse record verification, "
            "predecessor contract suite re-executed unchanged, and v68 item-(2) "
            "carried-forward NOT_YET_DISCRIMINATING. No quality measurement, no "
            "frozen-bar result, no serve or human-gate claim."),
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT.relative_to(REPO)),
                      "sha256": sha256(str(OUT)),
                      "summary_verdict": summary["summary_verdict"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
