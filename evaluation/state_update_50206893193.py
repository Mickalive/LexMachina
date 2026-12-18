#!/usr/bin/env python3
"""State update for evaluation operational resume run 50206893193.

Resumes snapshot 50201474292. Additive only: no key or evidence ref of the
accepted base is removed (tests/evaluation/test_state_preservation_guard.py),
``evidence_refs_n`` is recomputed to the real entry count, the two state copies
stay byte-identical, and the root/lane parity fields
(``accepted_run_id``, ``direction_version``, ``github_run``) stay equal.

Run stamps advance to 50206893193 / resumed 50201474292. ``accepted_run_id``
does NOT advance: both halves of requirement 4 for 40258497460 (gate
PASS in tree, accept commit 64208e15 ancestor of lab head) were re-read from
bytes and the recorded non-advance decision stands. This run is
PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false.

Idempotent: safe to run more than once; refs are de-duplicated and the
``prior_*`` / ``*_advance_*`` blocks are written only once.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50206893193
RESUMED = 50201474292
SNAPSHOT_HEAD = "e63f5d0f17c1acd7086cda1ac2b8c23e4f2e33b9"
RUN_DIR = "results/evaluation/operational_resume_50201474292"
API = "results/evaluation/orchestration/50206893193_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50201474292_AUDIT_READY.md"
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50206893193.py",
    "evaluation/orchestration_capture_50206893193.py",
    "evaluation/state_update_50206893193.py",
    "tests/evaluation/test_operational_resume_50206893193.py",
    REPORT,
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/verification_attempt1_h3_scope_bug.json",
    f"{RUN_DIR}/verification_attempt2_o6_extractor_false_positive.json",
    f"{RUN_DIR}/state_integrity_gate_recheck.json",
    f"{RUN_DIR}/50206893193_nested_evidence_refs.json",
    f"{RUN_DIR}/test_execution_summary.json",
    f"{RUN_DIR}/side_effect_incident_replay_record_restored.json",
    f"{RUN_DIR}/negative_guard_7_vs_6_mis_cited_record.json",
    f"{RUN_DIR}/verification_post_update_attempt1_failed.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_attempt1.json",
]
NEW_REFS += [f"{API}/{n}" for n in sorted(
    p.name for p in (REPO / API).iterdir() if p.is_file())]
NEW_REFS += [f"results/evaluation/orchestration/{p.name}" for p in sorted(
    (REPO / "results/evaluation/orchestration").glob(f"{RUN}_*.json"))]
NEW_REFS = list(dict.fromkeys(NEW_REFS))

# Written by later steps of this run; picked up automatically on re-run.
LATE_REFS = [
    f"{RUN_DIR}/nested_refs_guard_after.json",
    f"{RUN_DIR}/state_integrity_post_update.json",
    f"{RUN_DIR}/state_integrity_gate_post_update.json",
    f"{RUN_DIR}/verification_post_update_recheck.json",
]

NEXT = (
    "OPERATIONAL RESUME run 50206893193 resumed the persisted producer snapshot of run "
    "50201474292 (team ref e63f5d0f; origin/lab/evaluation unmoved at 84ad0cee; no "
    "/audit ref for 50201474292). ROOT CAUSE OF THE SNAPSHOT'S AUDIT-LEG FAILURE, now read "
    "from the audit job's OWN log bytes (authenticated capture, HTTP 200, no longer the "
    "403 inference of earlier packs): step 'Independent audit' died 63 s in with the exact "
    "production error 'Free usage limit reached. Connect a provider or subscribe to OpenCode "
    "Go to keep going, or switch models.' plus 'OpenCode failed without transient/auth "
    "signature (rc=1)', on pool model opencode/mimo-v2.6-flash-free (slot 50201474292, "
    "requested opencode/x-preview-f-free, LEX_OX_ATTEMPT=1/8). The TEAM job of the same run "
    "was fully green (scope guard SCOPE_CHECK_PASS, snapshot persisted as e63f5d0f), audit "
    "gate/persist steps skipped, integrate skipped, resilience dispatched this resume. This "
    "is factory-wide requirement 20 class (provider quota): NOT an audit verdict, NOT a "
    "product or benchmark defect, and a DIFFERENT failure class from run 50200808488's "
    "team-side write-scope exit 3. VERIFIED from committed bytes, no benchmark re-executed: "
    "every predecessor pin re-hashes, its recorded reproduction still equals the committed "
    "benchmark record field-by-field (BENCHMARK_VALID_NO_FALSIFICATION, leg1 PASS_NO_REGRESSION "
    "label 5/65, leg2 FAIL_REGRESSION, leg3 FAIL_REGRESSION 0/65), its verification verdicts "
    "read exit 0, fresh accepted-gate re-runs report state integrity ALL_CHECKS_PASS and the "
    "nested-refs guard no worse than 6 unresolved / 0 top-level. v68 item (1) correction note "
    "re-verified at sha256 b10eeb3a with the standing falsifier 40105794124 (fd25345b) "
    "preserved and NOT re-run. v68 item (2) precondition re-read on mount fe3e1030: P1 true, "
    "P2 false (full flagship family not regenerated), P3 false (0 scored counter candidates) "
    "so the frozen rule still reads NOT_YET_DISCRIMINATING and NO conditional re-measure ran; "
    "the precondition gate's own verdict remains INTEGRITY_FAILURE on the stale frozen input "
    "pin mount:state/product.json (frozen at mount b8190ef9), recorded, never smoothed. "
    "accepted_run_id stays 40258497460: both halves re-read (gate PASS in tree, accept commit "
    "64208e15 ancestor of lab head). Standing negatives unchanged: LABEL_SOUND 5/65 unmet, "
    "GEOMETRY_SOUND 0/3 unmet, both DO-NOT-SERVE orders stand, comparative map-vs-ranked-list "
    "half vacuous, 4/5 defective bundles, continue_recommended=false, all posture flags false. "
    "RECOMMENDATION: remain in operational-resume mode only - no new same-question cycle; the "
    "next discriminating action is v68 item (2) ONLY after Product lands the rejection/"
    "incumbent leg AND regenerates the full flagship family with a non-vacuous packet-of-record. "
    "Control-plane items (audit-leg provider quota killing the auditor session, retry script "
    "treating rc=1 without transient/auth signature as final, always()-guarded persist) are "
    "recorded, never edited from this lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification.json"
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json"
    amend_path = REPO / "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json"
    hyp_path = REPO / "evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    freeze_hyp = json.loads(hyp_path.read_text(encoding="utf-8"))

    missing = [r for r in NEW_REFS if not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"missing NEW_REFS: {missing}")

    refs_to_add = list(dict.fromkeys(NEW_REFS + [r for r in LATE_REFS if (REPO / r).is_file()]))

    h1 = verification["H1_orchestration_root_cause"]
    h2 = verification["H2_snapshot_deliverable_verifies"]
    h3 = verification["H3_preserved_completed_work"]
    h4 = verification["H4_item2_precondition_current_mount"]
    o5 = verification["O5_orchestration_chain_reported_only"]
    o6 = verification["O6_claim_corrections"]

    guard_path = REPO / RUN_DIR / "50206893193_nested_evidence_refs.json"
    guard_counts = None
    if guard_path.is_file():
        g = json.loads(guard_path.read_text(encoding="utf-8"))
        guard_counts = {"n_unresolved": g.get("n_unresolved"),
                        "resolution_counts": g.get("resolution_counts"),
                        "top_level_unresolved": g.get("n_top_level_unresolved")}

    state = json.loads(ROOT_STATE.read_text(encoding="utf-8"))

    # ---- run stamps (additive; prior values preserved in advance blocks) ----
    prior_run = state.get("github_run")
    prior_proposed = state.get("proposed_run_id")
    prior_resumed = state.get("resumed_run_id")
    if "github_run_advance_50206893193" not in state:
        state["github_run_advance_50206893193"] = {
            "schema": "lex-evaluation-github-run-advance/1",
            "from": prior_run, "to": RUN,
            "resumed_from": prior_resumed, "resumed_to": RESUMED,
            "proposed_run_id_from": prior_proposed, "proposed_run_id_to": RUN,
            "snapshot_head": SNAPSHOT_HEAD,
            "direction_version": 68,
            "note": ("operational resume of the persisted producer snapshot of run "
                     f"{RESUMED}; run stamps advanced additively, no prior value deleted"),
        }
    state["github_run"] = RUN
    state["proposed_run_id"] = RUN
    state["resumed_run_id"] = RESUMED
    state["operational_resume_of"] = RESUMED
    state["direction_version"] = 68

    # ---- prior recommendation preserved, new one published ----
    if "prior_next_recommendation_before_50206893193" not in state:
        state["prior_next_recommendation_before_50206893193"] = state.get("next_recommendation")
    state["next_recommendation"] = NEXT

    # ---- resume chain (disclosed staleness; only ever appended to) ----
    chain = state.get("resume_chain") or []
    if RUN not in chain:
        state["resume_chain"] = list(chain) + [RUN]
    state["resume_chain_staleness_disclosure_50206893193"] = (
        "resume_chain stopped being appended after run 40234421521; the intervening "
        "operational resumes (40237863325 .. 50201474292) are recorded individually under "
        "their operational_resume_<run_id> / prior_next_recommendation_before_<run_id> keys. "
        "This run appends only itself and does not backfill, so the list is known-incomplete "
        "by disclosure rather than silently reconstructed."
    )

    # ---- audit status of THIS run ----
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"

    # ---- the resume block ----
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
        "verification_record": f"{RUN_DIR}/verification.json",
        "verification_sha256": sha(ver_path),
        "preserved_failed_attempts": [
            {"record": f"{RUN_DIR}/verification_attempt1_h3_scope_bug.json",
             "exit_code": 2, "failed_hypotheses": ["H3"],
             "cause": "H3 allow-list could not distinguish snapshot edits from this run's "
                      "own freeze-first additions"},
            {"record": f"{RUN_DIR}/verification_attempt2_o6_extractor_false_positive.json",
             "exit_code": 0, "failed_hypotheses": [],
             "cause": "O5 conflated a producer-authored gate file with requirement-4 half I; "
                      "O6 extractor over-matched git-ref shorthands and a mount pin name"},
            {"record": f"{RUN_DIR}/verification_post_update_attempt1_failed.json",
             "exit_code": 2,
             "failed_hypotheses": ["H2", "H3"],
             "cause": "caught TWO live side effects of this run at once: the neighbour sweep's "
                      "re-executed prior instrument rewrote its committed replay record (H3), "
                      "and this run's own state block mis-cited a shim record filename, pushing "
                      "the nested-refs guard from 6 to 7 unresolved (H2); both fixed and "
                      "re-verified, records preserved"},
        ],
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "freeze_amendment_record": "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json",
        "freeze_amendment_sha256": sha(amend_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(hyp_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50206893193.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50206893193.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "audit_leg_root_cause": {
            "reported_only": True,
            "failed_step": "Independent audit",
            "job_id": 154840767345,
            "exit_code": 1,
            "duration_seconds": h1["audit_job"]["duration_seconds"],
            "exact_production_error": h1["exact_production_error"],
            "annotations": [a["message"] for a in h1["audit_job"]["annotations"]],
            "jobs": h1["job_summary"],
            "team_job_green": h1["checks"]["team_success"],
            "team_scope_guard_green": h1["checks"]["team_scope_guard_step_present_and_green"],
            "audit_branch_exists": False,
            "gate_of_record_exists": False,
            "classification": h1["classification"],
            "statement": h1["root_cause"],
            "distinct_from_predecessor_failure": h1["distinct_from_predecessor_failure"],
        },
        "snapshot_verification": {
            "classification": h2["reproduction_equality"]["classification"],
            "all_pins_match": h2["checks"]["all_pins_match"],
            "reproduction_equals_committed_record": h2["checks"]["reproduction_equals_committed_record"],
            "predecessor_verdicts": h2["predecessor_verdicts"],
            "fresh_gate_recheck": h2["fresh_gate_recheck"],
            "fresh_nested_guard_recheck": h2["fresh_nested_guard_recheck"],
            "new_evidence": False,
            "frozen_bar_result": False,
        },
        "v68_ordered_work": {
            "item1_correction_note": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "item1_correction_note_sha256": freeze_hyp["expected_pins"]["correction_note_sha256"],
            "item1_falsifier_preserved_not_rerun": True,
            "item2_disposition": h4.get("disposition"),
            "item2_gate_own_verdict": h4.get("gate_verdict"),
            "item2_gate_failed_controls": h4.get("failed_controls"),
            "item2_preconditions": h4.get("preconditions"),
            "item2_record": f"results/evaluation/v68_item2_precondition_gate/{RUN}.json",
            "item2_input_pin_drift": {
                "failed_control": "C1_frozen_family_pins_match",
                "mismatching_pin": "mount:state/product.json",
                "expected_sha256": "5638e579fda4dabbb9fc97ab81c8097341ae088d8fc33b8b9f2c0c79f3fc600b",
                "actual_sha256": "31100e105eb0d389ca358c5c3f9809fb164811c39b334885ed1416066f9a70ab",
                "mount_head_when_pinned": "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50",
                "mount_head_now": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
                "pins_matching": "17/18",
                "pins_before_equal_after": True,
                "freeze_amendment": "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json",
                "frozen_input_re_frozen_by_this_run": False,
            },
            "item3_standing_falsification_preserved": True,
            "item4_required_fixes_report_only": True,
            "item5_new_same_question_cycle_opened": False,
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "universal_174k_benchmark_rerun": False,
        },
        "claim_corrections": {
            "originals_overwritten": False,
            "prior_report_citations_resolved": o6["cited_paths_checked"],
            "unexpected_missing": o6["unexpected_missing"],
            "excluded_non_path_tokens": o6["excluded_non_path_tokens"],
            "documented_absent": o6["documented_absent"],
        },
        "accepted_run_id_reconfirmation": {
            "accepted_run_id": state.get("accepted_run_id"),
            "advanced_by_this_run": False,
            "both_halves_re_read_for": 40258497460,
            "half_i_audit_gate": "results/audit/evaluation/CYCLE_40258497460_GATE.json gate=PASS safe_to_integrate=true required_fixes=[] (in tree)",
            "half_ii_accept_commit": "origin/lab/evaluation commit 64208e15 'accept evaluation cycle 40258497460', ancestor of lab head 84ad0cee",
            "decision": ("the recorded, reasoned non-advance stands; this run re-verifies the "
                         "same both-halves reading and does not reverse a recorded decision "
                         "without new information"),
        },
        "orchestration_chain_reported_only": o5["chain"],
        "state_integrity": {
            "twins_byte_identical": True,
            "evidence_refs_n_recomputed": True,
            "nested_refs_guard": guard_counts,
            "new_unresolved_refs_added_by_this_run": 0,
        },
        "test_execution": {
            "summary": f"{RUN_DIR}/test_execution_summary.json",
            "runner": ("evaluation/no_pytest_runner.py - pytest is ABSENT in the producer "
                       "image (standing disclosure, unchanged by this run); the shim runs "
                       "plain no-parameter tests and counts unsupported constructs as "
                       "NOT-RUN, never as passed"),
            "this_run_contract_test": {
                "record": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
                "verdict": "SHIM_PASS",
                "passed": 10,
                "failed": 0,
            },
            "negative_results_preserved": [
                {"file": "tests/evaluation/test_state_preservation_guard.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_state_preservation_guard.json",
                 "failing_test": "test_root_and_lane_state_carry_the_same_run_identity",
                 "status": "PRE_EXISTING_FAILURE_NOT_CAUSED_BY_THIS_RUN",
                 "detail": ("hard-pins accepted_run_id to 40159747851 and github_run to the "
                            "STRING '40258497460'; both were already false on snapshot "
                            "e63f5d0f (accepted_run_id=40258497460 int, github_run=50201474292 "
                            "int). The other tests in that file PASS. NOT edited - weakening a "
                            "frozen contract test to make it pass is forbidden")},
                {"file": "tests/evaluation/test_operational_resume_50196463343.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_operational_resume_50196463343.json",
                 "failing_test": "test_state_files_synced_and_integrity_gate_passes",
                 "status": "PRE_EXISTING_AT_SNAPSHOT_STALE_RUN_IDENTITY_PIN",
                 "detail": ("written by run 50198420080, it pins proposed_run_id/github_run to "
                            "50198420080 and resumed_run_id to 50196463343; ALREADY RED on "
                            "snapshot e63f5d0f (stamped 50201474292) before this run's stamp "
                            "advance - measured pre-update at 7 passed / 1 failed. The other 7 "
                            "assertions pass. NOT edited - rewriting another run's "
                            "claim-bearing test is forbidden")},
            ],
        },
        "posture": {
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
            "serve_verdict_issued": False,
            "posture_flags_changed": False,
        },
        "side_effects_detected_and_reversed": {
            "record": f"{RUN_DIR}/side_effect_incident_replay_record_restored.json",
            "file": "results/evaluation/operational_resume_50189253107/replay_50185398798_verification.json",
            "cause": ("the neighbour-test sweep imported tests/evaluation/"
                      "test_operational_resume_50189253107.py, whose module-level code "
                      "re-executes run 50189253107's instrument as a live import, and that "
                      "instrument rewrites its own committed replay record (ref_sources "
                      "lab_evaluation 'local' -> 'captured_remote_refs', diff_paths_observed "
                      "loses one entry)"),
            "detected_by": "H3 of the post-update verification pass (git diff --name-status e63f5d0f listed 3 modified paths instead of the 2 state files)",
            "remediation": "git checkout e63f5d0f -- <path> (byte-for-byte restoration of the snapshot blob)",
            "restored_sha256": "b2ec99936e731deee1773b433010bcc99847ad36f53e416adf4265868fcdbe21",
            "snapshot_blob_sha256": "b2ec99936e731deee1773b433010bcc99847ad36f53e416adf4265868fcdbe21",
            "reverified": "post-update recheck H3.all_pass=true with illegal_tracked_changes=[] after restoration",
            "bytes_lost": False,
            "edited_frozen_or_claim_bearing_files": False,
            "neighbour_sweep_rerun_after_restoration": False,
        },
        "claim_ceiling": verification["claim_ceiling"],
    }

    # ---- evidence refs (additive, de-duplicated, count recomputed) ----
    refs = list(state.get("evidence_refs") or [])
    before_n = len(refs)
    refs = list(dict.fromkeys(refs + refs_to_add))
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state["evidence_refs_added_by_50206893193"] = sorted(set(refs_to_add))
    state["evidence_refs_added_count_50206893193"] = len(refs_to_add)
    state["evidence_refs_total_before_50206893193"] = before_n

    raw = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    ROOT_STATE.write_text(raw, encoding="utf-8")
    LANE_STATE.write_text(raw, encoding="utf-8")

    # ---- self-check: twins identical, counts consistent ----
    twin_ok = ROOT_STATE.read_bytes() == LANE_STATE.read_bytes()
    reloaded = json.loads(ROOT_STATE.read_text(encoding="utf-8"))
    checks = {
        "twins_byte_identical": twin_ok,
        "evidence_refs_n_matches": reloaded["evidence_refs_n"] == len(reloaded["evidence_refs"]),
        "no_duplicate_refs": len(reloaded["evidence_refs"]) == len(set(reloaded["evidence_refs"])),
        "all_new_refs_exist": all((REPO / r).is_file() for r in refs_to_add),
        "run_stamps": reloaded["github_run"] == RUN and reloaded["proposed_run_id"] == RUN
                      and reloaded["resumed_run_id"] == RESUMED,
        "accepted_run_id_unchanged": reloaded["accepted_run_id"] == 40258497460,
        "posture_flags_false": reloaded["human_gate_ready"] is False
                               and reloaded["machine_gate_ready"] is False
                               and reloaded["ready_for_owner_session"] is False,
        "continue_recommended_false": reloaded["continue_recommended"] is False,
        "baseline_keys_preserved": all(k in reloaded for k in
                                       ("lane", "direction_version", "evidence_tier",
                                        "cycle_status", "accepted_run_id", "evidence_refs",
                                        "evidence_refs_resolution", "next_recommendation",
                                        "metrics_summary", "frozen_protocol_digest",
                                        "no_universal_174k_benchmarks")),
    }
    out = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": checks,
        "all_pass": all(checks.values()),
        "evidence_refs_before": before_n,
        "evidence_refs_after": len(refs),
        "refs_added_this_run": sorted(set(refs_to_add)),
        "accepted_run_id": reloaded["accepted_run_id"],
        "accepted_run_id_advanced": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
    }
    dst = REPO / RUN_DIR / "state_integrity_post_update.json"
    dst.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
