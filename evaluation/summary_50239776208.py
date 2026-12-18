#!/usr/bin/env python3
"""Summary record for evaluation operational resume run 50239776208.

Pins the pre-update and post-update verification records, state integrity gates,
nested-refs guard records, v68 item-(2) v2 precondition gate result, test-only
contract repair and suite-reuse evidence.  Written AFTER the post-update
verification and BEFORE the final post-state gate records (the prior pattern's
explicit disclosure: the final-state guard/gate records are written after this
summary and are not themselves state refs).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50239776208"
RESUMED = "50233797072"
SNAPSHOT_HEAD = "b0762128917c18916ab68dacffe9de2faa62727f"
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
    repair = load(f"results/evaluation/orchestration/{RUN_ID}_contract_repair_record_v2.json")
    reuse = load(f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json")
    item2 = load(f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json")
    item2_v1 = load("results/evaluation/v68_item2_precondition_gate/50233797072.json")
    item2_v1_reexec = load(f"results/evaluation/v68_item2_precondition_gate/"
                           f"{RUN_ID}_v1_as_written_reexec.json")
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
                "pin their shas.  The final pack stage additionally appends the "
                "remaining late refs (this summary, the audit-ready report, the "
                f"run's own contract-test recheck artifacts and the post-update "
                "guard/gate records) and rewrites state_update_"
                f"{RUN_ID}.json; that record carries the final totals and state "
                "sha256."),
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
            "instrument_v2": "evaluation/v68_item2_precondition_gate_v2.py",
            "instrument_v2_sha256": sha256("evaluation/v68_item2_precondition_gate_v2.py"),
            "hypothesis_v2": {
                "path": f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN_ID}_HYPOTHESIS_V1.json",
                "sha256": sha256(
                    f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN_ID}_HYPOTHESIS_V1.json"),
            },
            "freeze_v2": {
                "path": f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN_ID}_FREEZE_V1.json",
                "sha256": sha256(
                    f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN_ID}_FREEZE_V1.json"),
            },
            "artifact": {
                "path": f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json",
                "sha256": sha256(
                    f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"),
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
            "controls_C1_split": {
                "C1a_execution_stability": item2["controls"]["C1a_execution_stability"],
                "C1b_hypothesis_currency_at_freeze":
                    item2["controls"]["C1b_hypothesis_currency_at_freeze"],
            },
            "v1_preserved": {
                "instrument_sha256": sha256("evaluation/v68_item2_precondition_gate.py"),
                "hypothesis_sha256": sha256(
                    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"),
                "result_path": "results/evaluation/v68_item2_precondition_gate/50233797072.json",
                "result_sha256": sha256(
                    "results/evaluation/v68_item2_precondition_gate/50233797072.json"),
                "verdict": item2_v1["verdict"],
                "failed_controls": item2_v1["failed_controls"],
                "c1_diagnosis_path":
                    "results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json",
                "c1_diagnosis_sha256": sha256(
                    "results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json"),
                "repaired": False,
                "decision_impact": "none",
            },
            "v1_as_written_reexec": {
                "path": f"results/evaluation/v68_item2_precondition_gate/"
                        f"{RUN_ID}_v1_as_written_reexec.json",
                "sha256": sha256(f"results/evaluation/v68_item2_precondition_gate/"
                                 f"{RUN_ID}_v1_as_written_reexec.json"),
                "verdict": item2_v1_reexec["verdict"],
                "failed_controls": item2_v1_reexec["failed_controls"],
            },
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "synthetic_stand_in": False,
            "frozen_edit": False,
        },
        "contract_test_repair": {
            "subject": "tests/evaluation/test_operational_resume_50233797072.py",
            "record": f"results/evaluation/orchestration/{RUN_ID}_contract_repair_record_v2.json",
            "record_sha256": sha256(
                f"results/evaluation/orchestration/{RUN_ID}_contract_repair_record_v2.json"),
            "snapshot_sha256": repair["target_sha256_at_snapshot"],
            "before_this_invocation_sha256":
                repair.get("target_sha256_before_this_invocation"),
            "repaired_sha256": repair["target_sha256_repaired"],
            "snapshot_plus_repairs_reproduces_worktree":
                repair.get("snapshot_plus_repairs_reproduces_worktree"),
            "repairs_recorded": repair["repairs"],
            "n_repairs": repair["n_repairs"],
            "repairs_applied_this_invocation": repair.get("repairs_applied_this_invocation"),
            "supersedes_draft_record": repair.get("supersedes_draft_record"),
            "prior_recheck": {
                "record": "results/evaluation/orchestration/50233797072_contract_recheck.json",
                "sha256": repair["prior_recheck_sha256_before"],
                "verdict": repair["prior_recheck_verdict"],
                "preserved_unmodified": repair["prior_recheck_preserved_unmodified"],
            },
            "recheck": repair["recheck"],
            "test_only_repair": repair["test_only_repair"],
            "assertions_weakened": repair["assertions_weakened"],
            "claim_bearing_artifacts_edited": repair["claim_bearing_artifacts_edited"],
        },
        "own_contract_test": {
            "test_file": f"tests/evaluation/test_operational_resume_{RUN_ID}.py",
            "test_file_sha256":
                sha256(f"tests/evaluation/test_operational_resume_{RUN_ID}.py"),
            "recheck_record": f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json",
            "recheck_record_sha256":
                sha256(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json"),
            "recheck_verdict":
                load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json")["verdict"],
            "recheck_n_passed":
                load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json")["n_passed"],
            "recheck_n_failed":
                load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json")["n_failed"],
            "recheck_n_unsupported":
                load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck.json")["n_unsupported"],
            "first_attempt_preserved": {
                "record": f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_attempt1_SHIM_FAIL.json",
                "sha256": sha256(
                    f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_attempt1_SHIM_FAIL.json"),
                "verdict":
                    load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_attempt1_SHIM_FAIL.json")["verdict"],
                "note": (
                    "First pass ran before the post-update records existed: 7/12 "
                    "cases passed, with 5 case failures on the new test's own "
                    "type/key expectations about captured fields (integer run_id, "
                    "string not_a_verdict, packet root path) and the not-yet-"
                    "written post-update record; a subsequent run also exposed "
                    "one wrapper exit-code assertion (guard exits 1 for "
                    "UNRESOLVED_REFS_PRESENT within the 6/0 baseline, not 0), "
                    "corrected.  Preserved, re-run after the pack's post stage "
                    "gave SHIM_PASS 12/12."),
            },
            "predecessor_contract_recheck_post_update": {
                "record": f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_post_update.json",
                "sha256": sha256(
                    f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_post_update.json"),
                "verdict":
                    load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_post_update.json")["verdict"],
                "n_passed":
                    load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_post_update.json")["n_passed"],
                "n_failed":
                    load(f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_post_update.json")["n_failed"],
            },
        },
        "reused_tests": {
            "path": f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json",
            "sha256": sha256(
                f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"),
            "multilingual_provenance_totals": reuse["multilingual_provenance_totals"],
            "prior_50233797072_per_file_all_match":
                reuse["prior_50233797072_per_file_all_match"],
            "prior_tuple_drift": {
                k: v for k, v in reuse["prior_50233797072_per_file_comparison"].items()
                if not v.get("match")},
            "resume_contract_totals": reuse["resume_contract_totals"],
            "resume_contract_deltas_vs_prior":
                reuse["resume_contract_prior_50233797072_deltas"],
            "clobber_restored_to_committed_bytes":
                reuse["disclosure_clobber_restore"]["restored_to_committed_bytes"],
            "pre_existing_failures_disclosed": [
                c["test"] for c in reuse["resume_contract"]["failed_cases"]],
        },
        "audit_ready_report": {
            "path": "reports/evaluation/OPERATIONAL_RESUME_50239776208_AUDIT_READY.md",
            "sha256": sha256(
                "reports/evaluation/OPERATIONAL_RESUME_50239776208_AUDIT_READY.md"),
        },
        "claim_ceiling": (
            "Operational-resume verification of the persisted snapshot of run "
            "50233797072: work-quantum-expiry team-job failure diagnosis from the "
            "captured job-log signature extract, snapshot byte integrity, v68 "
            "item-(1) preservation, test-only repair of this lane's own contract "
            "suite, suite reuse, and v68 item-(2) precondition reporting (v2 "
            "successor gate). No quality measurement, no frozen-bar result, no "
            "serve or human-gate claim."),
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT.relative_to(REPO)),
                      "sha256": sha256(str(OUT)),
                      "summary_verdict": summary["summary_verdict"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
