#!/usr/bin/env python3
"""State update for evaluation operational resume run 50229837146.

Resumes persisted producer snapshot of run 50226896931 (team head
7a20fb1e3d44ff771122056fc06b789d537c8a91). Additive only: no key or evidence
ref of the accepted base is removed; twins stay byte-identical; evidence_refs_n
is recomputed. accepted_run_id stays at 40258497460; no posture flag flips;
this run is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false.
Idempotent on re-run (late refs are folded in by later passes).

Run-order note: this script is executed AFTER the frozen pre-update
verification; its LATE_REFS are produced by the post-update verification,
final integrity gates, summary, write-scope and report steps; later idempotent
passes fold them into evidence_refs.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50229837146
RESUMED = 50226896931
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"
RUN_DIR = "results/evaluation/operational_resume_50226896931"
API = "results/evaluation/orchestration/50229837146_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50226896931_AUDIT_READY.md"
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"

CORE_REFS = [
    "evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50229837146_FREEZE_V1.json",
    "evaluation/operational_resume_50229837146.py",
    "evaluation/state_update_50229837146.py",
    "evaluation/run_reused_multiling_prov_tests_50229837146.py",
    "evaluation/orchestration_capture_50229837146.py",
    "evaluation/orchestration_sweep_50229837146.py",
    "tests/evaluation/test_operational_resume_50229837146.py",
    f"{RUN_DIR}/verification_{RUN}.json",
    f"{RUN_DIR}/state_integrity_gate_{RUN}.json",
    f"{RUN_DIR}/{RUN}_nested_evidence_refs.json",
    "results/evaluation/orchestration/50229837146_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/50229837146_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50229837146_multiling_prov_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/50229837146_local_reexec.json",
    f"{API}/MANIFEST.json",
    f"{API}/audit_leg_control_sweep.json",
]

LATE_REFS = [
    REPORT,
    "evaluation/operational_resume_50229837146_post_update.py",
    "evaluation/run_preexisting_state_test_check_50229837146.py",
    "evaluation/write_scope_50229837146.py",
    f"{RUN_DIR}/state_integrity_gate_{RUN}_post_update.json",
    f"{RUN_DIR}/verification_post_update_{RUN}.json",
    f"{RUN_DIR}/state_integrity_gate_{RUN}_final.json",
    f"{RUN_DIR}/{RUN}_nested_evidence_refs_post_update.json",
    f"{RUN_DIR}/preexisting_state_test_failures_{RUN}.json",
    f"{RUN_DIR}/write_scope_{RUN}.json",
    f"{RUN_DIR}/summary_{RUN}.json",
]

NEW_REFS = list(dict.fromkeys(CORE_REFS + LATE_REFS))

NEXT = (
    "OPERATIONAL RESUME run 50229837146 resumed the persisted producer snapshot of run "
    "50226896931 (team ref 7a20fb1e and team-attempt-1; no cycle/core/evaluation/50226896931/"
    "audit ref and no results/audit/evaluation/CYCLE_50226896931_GATE.json). ORCHESTRATION "
    "FAILURE of the snapshot: its team job 154907485316 SUCCEEDED in 1325 s (Run lane cycle "
    "1277 s; Validate active MVP producer state, Clean generated junk, Enforce lane write scope "
    "and Persist team snapshot all success; snapshot 7a20fb1e pushed), while audit job "
    "154916407440 FAILED in 59 s at its ONLY failing step 'Independent audit' (16 s, annotation "
    "failure 'Process completed with exit code 1.'); the following steps 'Enforce audit scope "
    "and read gate' and 'Persist audit snapshot' were skipped, integrate job 154916930070 was "
    "skipped, and resilience job 154916928467 succeeded (9 s) and dispatched this resume. "
    "Disclosure: the team job carries 6 failure-level annotations at path .github which quote "
    "source-text fragments of an rc-78/work-quantum template (including "
    "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323'); these are log-parser/source-text "
    "artifacts, NOT an actual work-quantum failure: every team step conclusion is success, the "
    "team job concluded success, and its duration was 1325 s (Run lane cycle 1277 s), far below "
    "2700 s. Diagnosis: AUDIT_LEG_FAILURE_EXIT_1 at the independent-audit step, confidence "
    "API_AND_ANNOTATION_PROVEN; NOT team work-quantum expiry (no real rc 78 / 2700 s), NOT "
    "write-scope failure (exit 3), NOT MVP-state validation failure (exit 69, the validate "
    "step succeeded), NOT zero-delta repair (rc 67), NOT a product/benchmark/human-gate or "
    "evaluation-lane defect. Agent-internal log bytes are NOT retrievable unauthenticated "
    "(job/run log endpoints HTTP 403 'Must have admin rights to Repository.') and are not "
    "claimed. A fresh 12-run public-API cross-lane control sweep of the most recent completed "
    "core-lane runs (sample, NOT a complete census) shows AUDIT_LEG_FAILURE_EXIT_1 9 rows in "
    "BOTH lanes (including 50226896931), WORK_QUANTUM_EXPIRED_EXIT_78 2 rows "
    "(50217791825, 50217553813) and ZERO_DELTA_REPAIR_EXIT_67 1 row (50225896581), so the "
    "audit-leg class is systemic orchestration and distinct from the work-quantum and "
    "zero-delta classes. SNAPSHOT DELIVERABLE verified from committed bytes, no benchmark "
    "re-executed: HEAD is 7a20fb1e, twins byte-identical, evidence_refs_n == len(evidence_refs) "
    "== 918 at snapshot freeze, 0 duplicates, 0 missing, all freeze pins match, state-integrity "
    "gate ALL_CHECKS_PASS (11/11), nested-refs guard 6 unresolved / 0 top-level (baseline), "
    "workflow MVP-state validation condition holds, v68 item-(1) correction note preserved+"
    "referenced at b10eeb3a, accepted gate 40258497460 PASS/safe_to_integrate in tree, all "
    "posture flags false. Predecessor pack (run 50226896931 resuming 50223369084) records all "
    "verify: pre-update, attempt-1 typebug disclosure preserved unedited and post-update and "
    "summary verdicts SNAPSHOT_50223369084_VERIFIED_AUDIT_READY, post-update checks 19/19, final "
    "state gate 11/11, nested 6/0, write-scope SCOPE_CHECK_PASS with only state twins changed, "
    "and its summary's claimed self-hashes ALL match committed bytes (0 stale fields; preserved "
    "unedited). v68 item (1) correction preserved, NOT re-derived. v68 item (2) conditional "
    "re-measure remains NOT_YET_DISCRIMINATING: accepted product mount unchanged at fe3e1030; "
    "no rejection/incumbent leg + full-family regeneration evidence; no synthetic stand-in, no "
    "frozen-bar movement, no serve verdict. accepted_run_id stays 40258497460. Standing "
    "negatives unchanged: LABEL_SOUND 5/65 unmet, GEOMETRY_SOUND 0/3 unmet, both DO-NOT-SERVE "
    "orders stand, continue_recommended=false. Test reuse: multilingual/provenance suites "
    "unchanged under the no-pytest shim (pytest absent); their per-file tuples match run "
    "50226896931 exactly incl the standing pre-existing test_mount_provenance_gate.py 8 pass / "
    "1 fail / 4 unsupported; disclosure-clobber restored and re-homed to "
    "50229837146_local_reexec.json. Operational-resume contract suites: new "
    "test_operational_resume_50229837146.py 14/14 pass; historical failures are PRE-EXISTING "
    "at snapshot head 7a20fb1e (proven by arm-B worktree re-execution): stale hardcoded "
    "run-identity in test_state_preservation_guard.py, run-bound stamp fixture in "
    "test_operational_resume_50206893193.py, and snapshot-diff baseline fixtures in "
    "test_operational_resume_50214784018.py, test_operational_resume_50217553813.py, "
    "test_operational_resume_50223369084.py and test_operational_resume_50226896931.py; no "
    "regression introduced, none edited. RECOMMENDATION: remain in operational-resume mode; the "
    "next discriminating action is v68 item (2) ONLY after Product lands the rejection/incumbent "
    "leg AND regenerates the full flagship family. Control-plane items (audit-leg exit-1 class "
    "recurring in both lanes; unauthenticated job logs unavailable; stale durable state guard "
    "and historical run-bound fixtures; spurious rc-78 annotations on successful team jobs) "
    "recorded, never edited from this lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / f"verification_{RUN}.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50229837146_FREEZE_V1.json"
    hyp_path = REPO / "evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json"
    manifest_path = REPO / API / "MANIFEST.json"

    missing = [r for r in CORE_REFS if not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"missing core NEW_REFS: {missing}")
    refs_to_add = [r for r in NEW_REFS if (REPO / r).is_file()]

    state = json.loads(ROOT_STATE.read_text(encoding="utf-8"))

    if f"github_run_advance_{RUN}" not in state:
        state[f"github_run_advance_{RUN}"] = {
            "schema": "lex-evaluation-github-run-advance/1",
            "from": state.get("github_run"), "to": RUN,
            "resumed_from": state.get("resumed_run_id"), "resumed_to": RESUMED,
            "proposed_run_id_from": state.get("proposed_run_id"), "proposed_run_id_to": RUN,
            "snapshot_head": SNAPSHOT_HEAD, "direction_version": 68,
            "note": "operational resume of the persisted producer snapshot of run 50226896931; "
                    "run stamps advanced additively, no prior value deleted",
        }
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["resumed_run_id"] = RESUMED
    state["operational_resume_of"] = RESUMED
    state["direction_version"] = 68

    if f"prior_next_recommendation_before_{RUN}" not in state:
        state[f"prior_next_recommendation_before_{RUN}"] = state.get("next_recommendation")
    state["next_recommendation"] = NEXT
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"

    chain = state.get("resume_chain") or []
    if RUN not in chain:
        state["resume_chain"] = list(chain) + [RUN]
    state[f"resume_chain_staleness_disclosure_{RUN}"] = (
        "resume_chain is known-incomplete and is only ever appended to; intervening resumes "
        "are recorded under their own operational_resume_<run_id> / "
        "prior_next_recommendation_before_<run_id> keys."
    )

    h1 = verification["H1_orchestration_failure"]
    h2 = verification["H2_snapshot_deliverable_verifies"]

    state[f"operational_resume_{RUN}"] = {
        "schema": "lex-evaluation-operational-resume-run-state/1",
        "lane": "evaluation",
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "claim_bearing_run": RESUMED,
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "verdict": verification["verdict"],
        "exit_code": verification["exit_code"],
        "failed_hypotheses": verification["failed_hypotheses"],
        "verification_record": f"{RUN_DIR}/verification_{RUN}.json",
        "verification_sha256": sha(ver_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(hyp_path),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50229837146_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50229837146.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50229837146.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "orchestration_capture_manifest_sha256": sha(manifest_path),
        "orchestration_failure": {
            "reported_only": True,
            "failure_class": "AUDIT_LEG_FAILURE_EXIT_1",
            "failed_step": "Independent audit",
            "exit_code": 1,
            "team_job_id": 154907485316,
            "team_job_conclusion": h1["team_job"]["conclusion"],
            "team_job_duration_s": h1["team_job"]["duration_s"],
            "run_lane_cycle_step_duration_s": h1["team_job"]["run_lane_cycle_step_duration_s"],
            "team_failed_steps": h1["team_job"]["failed_steps"],
            "team_skipped_steps": [],
            "validate_state_step": h1["team_job"]["validate_state_step_conclusion"],
            "write_scope_step": h1["team_job"]["write_scope_step_conclusion"],
            "clean_junk_step": h1["team_job"]["clean_junk_step_conclusion"],
            "persist_snapshot_step": h1["team_job"]["persist_snapshot_step_conclusion"],
            "team_annotations_n": h1["team_annotations_summary"]["n"],
            "team_annotations_source_text_artifact": h1["team_annotations_summary"]["source_text_artifact"],
            "team_annotations_note": h1["team_annotations_summary"]["note"],
            "audit_job_id": 154916407440,
            "audit_job_conclusion": h1["audit_job"]["conclusion"],
            "audit_job_duration_s": h1["audit_job"]["duration_s"],
            "independent_audit_step_duration_s": h1["audit_job"]["independent_audit_step_duration_s"],
            "audit_skipped_steps": [
                "Enforce audit scope and read gate",
                "Persist audit snapshot",
            ],
            "integrate_job_id": 154916930070,
            "integrate_job_conclusion": h1["integrate_job"]["conclusion"],
            "resilience_job_id": 154916928467,
            "resilience_job_conclusion": h1["resilience_job"]["conclusion"],
            "diagnosis": h1["diagnosis"],
            "diagnosis_confidence": h1["diagnosis_confidence"],
            "log_capture_limitation": h1["log_capture_limitation"],
            "cross_lane_control_sweep": {
                "n_rows": h1["control_sweep"]["n_rows"],
                "class_counts": h1["control_sweep"]["class_counts"],
                "audit_leg_rows": h1["control_sweep"]["audit_leg_rows"],
                "work_quantum_rows": h1["control_sweep"]["work_quantum_rows"],
                "zero_delta_rows": h1["control_sweep"]["zero_delta_rows"],
                "lanes_with_audit_leg_failure": h1["control_sweep"]["lanes_with_audit_leg_failure"],
                "lanes_with_work_quantum": h1["control_sweep"]["lanes_with_work_quantum"],
                "scope": h1["control_sweep"]["scope"],
                "note": (
                    "Fresh public-API capture; rows 50226896931 and 50226453430 captured "
                    "fresh, remaining rows reuse prior committed captures with provenance. "
                    "Row 50217553813 is classified WORK_QUANTUM_EXPIRED_EXIT_78 from the "
                    "prior committed annotation capture (copied byte-identically with "
                    "reused_from provenance) whose team annotation states rc 78 and a "
                    "2700 s quantum marker; the sweep is a 12-run sample, NOT a census."),
            },
            "jobs": {
                "team": h1["team_job"]["conclusion"],
                "audit": h1["audit_job"]["conclusion"],
                "integrate": h1["integrate_job"]["conclusion"],
                "resilience": h1["resilience_job"]["conclusion"],
            },
            "no_audit_ref": h1["no_audit_ref"],
            "no_gate_file": h1["no_gate_file"],
            "not_product_or_benchmark_or_human_defect": True,
        },
        "predecessor_summary_self_hash_disclosure": {
            "summary_path": h2["predecessor_summary_self_hash_check"]["summary_path"],
            "summary_sha256": h2["predecessor_summary_self_hash_check"]["summary_sha256"],
            "stale_fields": h2["predecessor_summary_self_hash_check"]["stale_fields"],
            "expected_stale_fields": h2["predecessor_summary_self_hash_check"]["expected_stale_fields"],
            "all_self_hashes_match": h2["predecessor_summary_self_hash_check"]["all_self_hashes_match"],
            "edited": False,
            "underlying_records_verify": h2["predecessor_summary_self_hash_check"]["underlying_records_verify"],
            "explanation": (
                "Predecessor pack (run 50226896931 resuming 50223369084) generated its summary "
                "after its final records; all claimed self-hashes match committed bytes (0 stale "
                "fields), including the preserved attempt-1 typebug disclosure. Preserved "
                "unedited; no staleness to disclose."),
        },
        "v68_ordered_work": {
            "item1_correction_note": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "item1_correction_note_preserved_not_derived": True,
            "item2_disposition": "NOT_YET_DISCRIMINATING",
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "universal_174k_benchmark_rerun": False,
            "no_frozen_bar_or_serve_verdict": True,
        },
        "state_integrity": {
            "twins_byte_identical": True,
            "evidence_refs_n_recomputed": True,
            "evidence_refs_n_at_snapshot_freeze": 918,
            "nested_refs_guard": {
                "n_unresolved": h2["nested_refs_guard"]["n_unresolved"],
                "n_top_level_unresolved": h2["nested_refs_guard"]["n_top_level_unresolved"],
            },
            "new_unresolved_refs_added_by_this_run": 0,
        },
        "test_execution": {
            "runner": "evaluation/no_pytest_runner.py (pytest ABSENT in producer image; "
                      "standing disclosure unchanged)",
            "reuse_record": "results/evaluation/orchestration/50229837146_reused_tests_multiling_prov.json",
            "standing_preexisting_multiling_failure": "tests/evaluation/test_mount_provenance_gate.py "
                                                      "(8 pass / 1 fail / 4 unsupported; identical "
                                                      "tuple to runs 48875118218, 50158548544, "
                                                      "50162312530, 50217553813, 50223369084, "
                                                      "50226896931)",
            "new_contract_suite": "tests/evaluation/test_operational_resume_50229837146.py (14/14 pass)",
            "preexisting_state_test_failures_record":
                f"{RUN_DIR}/preexisting_state_test_failures_{RUN}.json",
            "pytest": "ABSENT",
        },
        "posture": {
            "human_gate_ready": False, "machine_gate_ready": False,
            "ready_for_owner_session": False, "owner_decision_required": False,
            "serve_verdict_issued": False, "posture_flags_changed": False,
        },
        "claim_ceiling": verification["claim_ceiling"],
    }

    before = len(state.get("evidence_refs") or [])
    refs = list(dict.fromkeys(list(state.get("evidence_refs") or []) + refs_to_add))
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state[f"evidence_refs_added_by_{RUN}"] = sorted(set(refs_to_add))
    state[f"evidence_refs_added_count_{RUN}"] = len(set(refs_to_add))
    if f"evidence_refs_total_before_{RUN}" not in state:
        state[f"evidence_refs_total_before_{RUN}"] = before

    raw = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    ROOT_STATE.write_text(raw, encoding="utf-8")
    LANE_STATE.write_text(raw, encoding="utf-8")

    twin_ok = ROOT_STATE.read_bytes() == LANE_STATE.read_bytes()
    reloaded = json.loads(ROOT_STATE.read_text(encoding="utf-8"))
    missing_refs = [r for r in reloaded["evidence_refs"] if not (REPO / r).exists()]
    checks = {
        "twins_byte_identical": twin_ok,
        "evidence_refs_n_matches": reloaded["evidence_refs_n"] == len(reloaded["evidence_refs"]),
        "no_duplicate_refs": len(reloaded["evidence_refs"]) == len(set(reloaded["evidence_refs"])),
        "all_refs_resolve": missing_refs == [],
        "all_new_refs_exist": all((REPO / r).is_file() for r in refs_to_add),
        "run_stamps": (reloaded["github_run"] == RUN
                       and reloaded["proposed_run_id"] == RUN
                       and reloaded["resumed_run_id"] == RESUMED),
        "accepted_run_id_unchanged": reloaded["accepted_run_id"] == 40258497460,
        "posture_flags_false": all(reloaded.get(k) is False for k in (
            "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
            "owner_decision_required", "packet_admitted")),
        "continue_recommended_false": reloaded["continue_recommended"] is False,
        "baseline_keys_preserved": all(k in reloaded for k in (
            "lane", "direction_version", "evidence_tier", "cycle_status", "accepted_run_id",
            "evidence_refs", "evidence_refs_resolution", "next_recommendation",
            "metrics_summary", "frozen_protocol_digest", "no_universal_174k_benchmarks")),
        "accepted_gate_untouched": sha(REPO / "results/audit/evaluation/CYCLE_40258497460_GATE.json")
                                   == "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964",
        "correction_note_untouched":
            sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        "predecessor_summary_untouched":
            sha(REPO / "results/evaluation/operational_resume_50223369084/summary_50226896931.json")
            == "7fdf2f932f3faa4333711a7f27c2e3a97e44f2b7cac293bf8462110ce84b0217",
        "predecessor_report_untouched":
            sha(REPO / "reports/evaluation/OPERATIONAL_RESUME_50223369084_AUDIT_READY.md")
            == "029a66df003d30c0a7c72a19bde579297e3c2b7c66892859d16f4fea7f050ad6",
    }
    out = {
        "schema": "lex-evaluation-state-update/1", "lane": "evaluation", "direction_version": 68,
        "run_id": RUN, "resumed_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": checks, "all_pass": all(checks.values()),
        "evidence_refs_before": before, "evidence_refs_after": len(refs),
        "refs_added_this_run": sorted(set(refs_to_add)),
        "late_refs_still_absent": sorted(set(LATE_REFS) - set(refs_to_add)),
        "missing_refs": missing_refs[:20],
        "accepted_run_id": reloaded["accepted_run_id"], "accepted_run_id_advanced": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT", "accepted_as_evidence": False,
    }
    dst = REPO / RUN_DIR / f"state_integrity_gate_{RUN}_post_update.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=2))
    return 0 if out["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
