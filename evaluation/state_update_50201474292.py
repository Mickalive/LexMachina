#!/usr/bin/env python3
"""State update for evaluation operational resume run 50201474292.

Resumes snapshot 50200808488. Additive only: no key or evidence ref of the
accepted base is removed (tests/evaluation/test_state_preservation_guard.py),
``evidence_refs_n`` is recomputed to the real entry count, the two state copies
stay byte-identical, and the root/lane parity fields
(``accepted_run_id``, ``direction_version``, ``github_run``) stay equal.

Run stamps advance to 50201474292 / resumed 50200808488. ``accepted_run_id``
does NOT advance: both halves of requirement 4 for 40265377500 were re-verified
from bytes and the recorded, reasoned non-advance decision of the prior cycle
stands (reversing it here would be a silent re-adjudication). This run is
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
RUN = 50201474292
RESUMED = 50200808488
SNAPSHOT_HEAD = "d4ac6b83922f23a96fb9aa1cff50559eaf5bafe8"
RUN_DIR = "results/evaluation/operational_resume_50200808488"
API = "results/evaluation/orchestration/50201474292_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50200808488_AUDIT_READY.md"
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50201474292.py",
    "evaluation/orchestration_capture_50201474292.py",
    "evaluation/state_update_50201474292.py",
    "tests/evaluation/test_operational_resume_50201474292.py",
    REPORT,
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/verification_replication.json",
    f"{RUN_DIR}/reproduced_benchmark/resume_{RUN}.json",
    f"{RUN_DIR}/reproduced_benchmark/resume_{RUN}_leg1_served_baseline.json",
    f"{RUN_DIR}/reproduced_benchmark/resume_{RUN}_leg2_hostile_geometry.json",
    f"{RUN_DIR}/reproduced_benchmark/resume_{RUN}_leg3_blanked_evidence.json",
    f"{RUN_DIR}/reproduced_benchmark/RETRIEVAL_CA_BENCHMARK_resume_{RUN}.md",
    f"{RUN_DIR}/nested_refs_guard_before.json",
    f"{RUN_DIR}/preexisting_test_failure_state_preservation_guard.json",
    f"{RUN_DIR}/test_execution_summary.json",
    f"{RUN_DIR}/side_effect_incident_replay_record_restored.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}.json",
]
NEW_REFS += [f"{API}/{n}" for n in sorted(
    p.name for p in (REPO / API).iterdir() if p.is_file())]
# pytest-shim execution records for this run (orchestration namespace)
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
    "OPERATIONAL RESUME run 50201474292 resumed the persisted producer snapshot of run "
    "50200808488 (team ref d4ac6b83; origin/lab/evaluation unmoved at 84ad0cee; no "
    "/audit ref for 50200808488). ROOT CAUSE OF THE SNAPSHOT'S TEAM FAILURE, replayed "
    "from bytes: step 'Enforce lane write scope' exited 3 with annotations 'Process "
    "completed with exit code 3.' and 'lane crossed protected scope:' because exactly two "
    "producer-authored files sit in the independent auditor's namespace "
    "(reports/audit/evaluation/CYCLE_50200808488.md, "
    "results/audit/evaluation/CYCLE_50200808488_GATE.json); they were untracked at check "
    "time, the always()-guarded persist then committed them, so audit and integrate were "
    "skipped and no gate of record exists. Not a benchmark defect, not an audit verdict, "
    "not a model/provider failure. VERIFIED: the FAST-MVP retrieval/counter-authority "
    "deliverable reproduces field-by-field from committed bytes via the accepted entry "
    "point (verdict BENCHMARK_VALID_NO_FALSIFICATION; leg1 0 PASS_NO_REGRESSION with label "
    "5/65 and geometry de6/fr5/it5; leg2 1 FAIL_REGRESSION regressed de-kapitalverletzung "
    "and fr-bail-entretien; leg3 1 FAIL_REGRESSION 0/65 UNBACKED) - OPERATIONAL "
    "verification only, never new evidence, and an OLD-PACKET measurement served from "
    "gate_packet/38839347028, NOT the packet-of-record 39319405429 (same packet basis as "
    "accepted run 40175266143). v68 item (1) correction note re-verified at sha256 "
    "b10eeb3a with the standing falsifier 40105794124 preserved and NOT re-run. v68 item "
    "(2) precondition re-read on mount fe3e1030: P1 true, P2 false (server/served deficit "
    "1), P3 false (0 scored counter candidates) so the frozen rule still reads "
    "NOT_YET_DISCRIMINATING and NO conditional re-measure ran; the precondition gate's own "
    "verdict this run is INTEGRITY_FAILURE because its frozen input pin "
    "mount:state/product.json (5638e579 pinned at mount b8190ef9) no longer matches the "
    "legitimately advanced mount state (31100e10 at fe3e1030), recorded by freeze "
    "amendment rather than by touching anything frozen. The two producer-authored "
    "audit-namespace files are RETAINED IN PLACE and disclosed as a producer-authored "
    "self-check proposal that never satisfies requirement 4. Two snapshot claim defects "
    "are corrected in new records without overwriting originals: the producer audit report "
    "cites two artifact paths that exist in no worktree and no git ref (the real files "
    "carry the test_ prefix), and the snapshot state stamped run 50198420080. accepted_run_id "
    "stays 40258497460: both halves for 40265377500 (gate PASS in tree, accept commit "
    "ea98384e) were re-read and the prior recorded non-advance decision stands. Standing "
    "negatives unchanged: LABEL_SOUND 5/65 unmet, GEOMETRY_SOUND 0/3 unmet, both "
    "DO-NOT-SERVE orders stand, continue_recommended=false, all posture flags false. "
    "RECOMMENDATION: remain in operational-resume mode only - no new same-question cycle; "
    "the next discriminating action is v68 item (2) ONLY after Product lands the "
    "rejection/incumbent leg AND regenerates the full flagship family with a non-vacuous "
    "packet-of-record. Control-plane items (scope guard sees only uncommitted state, "
    "always()-persist publishes after a failed check, audit-leg bare exit 1 with 403 logs) "
    "are recorded, never edited from this lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification.json"
    repl_path = REPO / RUN_DIR / "verification_replication.json"
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json"
    amend_path = REPO / "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    freeze_hyp = json.loads((REPO / "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json")
                            .read_text(encoding="utf-8"))

    missing = [r for r in NEW_REFS if not (REPO / r).is_file()]
    if missing:
        raise SystemExit(f"missing NEW_REFS: {missing}")

    refs_to_add = list(dict.fromkeys(NEW_REFS + [r for r in LATE_REFS if (REPO / r).is_file()]))

    h1 = verification["H1_write_scope_root_cause"]
    h2 = verification["H2_benchmark_deliverable_reproduces"]
    h3 = verification["H3_preserved_completed_work"]
    h4 = verification["H4_precondition_on_current_mount"]
    o5 = verification["O5_orchestration_chain_reported_only"]
    o6 = verification["O6_claim_corrections"]

    guard_before = REPO / RUN_DIR / "nested_refs_guard_before.json"
    guard_before_counts = None
    if guard_before.is_file():
        g = json.loads(guard_before.read_text(encoding="utf-8"))
        guard_before_counts = {"n_unresolved": g.get("n_unresolved"),
                               "resolution_counts": g.get("resolution_counts"),
                               "top_level_unresolved": g.get("top_level_unresolved")}
    guard_after = REPO / RUN_DIR / "nested_refs_guard_after.json"
    guard_after_counts = None
    if guard_after.is_file():
        g = json.loads(guard_after.read_text(encoding="utf-8"))
        guard_after_counts = {"n_unresolved": g.get("n_unresolved"),
                              "resolution_counts": g.get("resolution_counts"),
                              "top_level_unresolved": g.get("top_level_unresolved")}

    state = json.loads(ROOT_STATE.read_text(encoding="utf-8"))

    # ---- run stamps (additive; prior values preserved in advance blocks) ----
    prior_run = state.get("github_run")
    prior_proposed = state.get("proposed_run_id")
    prior_resumed = state.get("resumed_run_id")
    if "github_run_advance_50201474292" not in state:
        state["github_run_advance_50201474292"] = {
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
    if "prior_next_recommendation_before_50201474292" not in state:
        state["prior_next_recommendation_before_50201474292"] = state.get("next_recommendation")
    state["next_recommendation"] = NEXT

    # ---- resume chain (disclosed staleness; only ever appended to) ----
    chain = state.get("resume_chain") or []
    if RUN not in chain:
        state["resume_chain"] = list(chain) + [RUN]
    state["resume_chain_staleness_disclosure_50201474292"] = (
        "resume_chain stopped being appended after run 40234421521; the intervening "
        "operational resumes (40237863325 .. 50198420080) are recorded individually under "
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
        "replication_record": f"{RUN_DIR}/verification_replication.json",
        "replication_sha256": sha(repl_path),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "freeze_amendment_record": "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json",
        "freeze_amendment_sha256": sha(amend_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(REPO / "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json"),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50201474292.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50201474292.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "write_scope_root_cause": {
            "reported_only": True,
            "failed_step": "Enforce lane write scope",
            "exit_code": 3,
            "out_of_scope_paths": h1["out_of_scope_paths"],
            "annotations": [a["message"] for a in h1["annotations"]],
            "jobs": h1["job_summary"],
            "audit_branch_exists": False,
            "gate_of_record_exists": False,
            "disposition_of_producer_authored_audit_files": h3[
                "disposition_of_producer_authored_audit_files"],
            "statement": h1["root_cause"],
        },
        "benchmark_reproduction": {
            "classification": h2["classification"],
            "reproduction_record": h2["reproduction_record"],
            "all_verdict_bearing_fields_equal": h2["all_pass"],
            "committed_record": h2["committed_record"],
            "verdict": h2["top_level"]["verdict"]["committed"],
            "served_packet_dir": h2["top_level"]["served_packet_dir"]["committed"],
            "packet_disclosure": ("OLD-PACKET / REGRESSION MEASUREMENT: served from the "
                                  "instrument default gate_packet/38839347028, NOT the "
                                  "packet-of-record 39319405429; same packet basis as "
                                  "accepted run 40175266143 (requirement 39)"),
            "new_evidence": False,
            "frozen_bar_result": False,
        },
        "v68_ordered_work": {
            "item1_correction_note": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "item1_correction_note_sha256": freeze_hyp["expected_pins"]["correction_note_sha256"],
            "item1_falsifier_preserved_not_rerun": True,
            "item2_disposition": "NOT_YET_DISCRIMINATING",
            "item2_gate_own_verdict": h4.get("verdict"),
            "item2_gate_exit_code": h4.get("exit_code"),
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
                "freeze_amendment": "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json",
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
            "cited_but_missing": ("Cited-but-missing, never present on any ref: the producer "
                                  "audit report of 50200808488 names benchmark result "
                                  "retrieval_counter_authority_benchmark/50200808488.json and "
                                  "human report RETRIEVAL_CA_BENCHMARK_50200808488.md under "
                                  "results/evaluation/ and reports/evaluation/ respectively; "
                                  "neither resolves in any worktree or git ref"),
            "real_artifacts": o6["real_artifacts"],
            "snapshot_state_stamp_repaired": True,
        },
        "accepted_run_id_reconfirmation": {
            "accepted_run_id": state.get("accepted_run_id"),
            "advanced_by_this_run": False,
            "both_halves_re_read_for": 40265377500,
            "half_i_audit_gate": "results/audit/evaluation/CYCLE_40265377500_GATE.json gate=PASS safe_to_integrate=true required_fixes=[] (in tree)",
            "half_ii_accept_commit": "origin/lab/evaluation commit ea98384e 'accept evaluation cycle 40265377500', ancestor of lab head 84ad0cee",
            "decision": ("the prior cycle's recorded, reasoned non-advance (block "
                         "accepted_run_id_advance_40265377500: 40265377500 is an "
                         "operational/test cycle) stands; this run re-verifies the same both-"
                         "halves reading and does not reverse a recorded decision without new "
                         "information"),
        },
        "orchestration_chain_reported_only": o5["chain"],
        "state_integrity": {
            "twins_byte_identical": True,
            "evidence_refs_n_recomputed": True,
            "nested_refs_guard_before": guard_before_counts,
            "nested_refs_guard_after": guard_after_counts,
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
            "neighbour_guard_tests": [
                {"file": "tests/evaluation/test_nested_evidence_refs_guard.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_nested_evidence_refs_guard.json",
                 "verdict": "SHIM_PASS (2 passed, 2 fixture tests UNSUPPORTED/NOT-RUN)"},
                {"file": "tests/evaluation/test_state_integrity_gate.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_state_integrity_gate.json",
                 "verdict": "SHIM_PASS (2 passed, 10 fixture tests UNSUPPORTED/NOT-RUN)"},
                {"file": "tests/evaluation/test_benchmark_retrieval_counter_authority.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_benchmark_retrieval_counter_authority.json",
                 "verdict": "SHIM_PASS (5 passed, 1 UNSUPPORTED/NOT-RUN)"},
            ],
            "negative_results_preserved": [
                {"file": "tests/evaluation/test_state_preservation_guard.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_state_preservation_guard.json",
                 "failing_test": "test_root_and_lane_state_carry_the_same_run_identity",
                 "status": "PRE_EXISTING_FAILURE_NOT_CAUSED_BY_THIS_RUN",
                 "probe": f"{RUN_DIR}/preexisting_test_failure_state_preservation_guard.json",
                 "detail": ("the test hard-pins accepted_run_id to 40159747851 and github_run to "
                            "the STRING '40258497460'; the persisted snapshot d4ac6b83 already "
                            "carried accepted_run_id=40258497460 (int) and github_run=50198420080 "
                            "(int), so both assertions were already false before this run. The "
                            "5 other tests in that file PASS, including the accepted-base "
                            "key/ref preservation checks. NOT edited - weakening a frozen "
                            "contract test to make it pass is forbidden")},
                {"file": "tests/evaluation/test_operational_resume_50196463343.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_predecessor_50196463343.json",
                 "failing_test": "test_state_files_synced_and_integrity_gate_passes",
                 "status": "STALE_RUN_IDENTITY_PIN_TURNED_RED_BY_THIS_RUNS_STAMP_ADVANCE",
                 "detail": ("written by run 50198420080, it pins proposed_run_id/github_run to "
                            "50198420080 and resumed_run_id to 50196463343. Those assertions "
                            "were green at snapshot d4ac6b83 and go red when this run advances "
                            "the run stamps - the same fate already shared by every older "
                            "run-pinned contract test (40034814235, 40044626742, "
                            "operational_resume_provenance_rebind, ... all red at snapshot). "
                            "Its other 7 assertions still pass, including accepted_run_id "
                            "40258497460, evidence_refs_n/len/set integrity, all posture flags "
                            "false and evaluation.state_integrity_gate exit 0. NOT edited - "
                            "rewriting another run's claim-bearing test is forbidden")},
                {"file": "tests/evaluation/test_operational_resume_40094203248.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_operational_resume_40094203248.json",
                 "failing_test": "test_state_run_identity_and_posture",
                 "status": "PRE_EXISTING_FAILURE_NOT_CAUSED_BY_THIS_RUN",
                 "detail": ("requires the state key run_identity_history (absent from the "
                            "current state lineage), direction_version==67 and "
                            "accepted_run_id=='40084716045'; all three were already false on "
                            "snapshot d4ac6b83")},
                {"file": "tests/evaluation/test_operational_resume_50189253107.py",
                 "record": f"results/evaluation/orchestration/{RUN}_pytest_shim_test_operational_resume_50189253107.json",
                 "failing_test": "test_failure_mode_diagnostics_and_local_candidate_only",
                 "status": "PRE_EXISTING_CONTROL_PLANE_DRIFT_NOT_CAUSED_BY_THIS_RUN",
                 "detail": ("25/28 checks true; the 3 false ones "
                            "(control_plane_workflow_sha_matches_diagnostic, "
                            "audit_job_does_not_export_lex_require_delta, "
                            "team_job_exports_lex_require_delta) read only "
                            "origin/main:.github/workflows/core-lane.yml and a pinned "
                            "diagnostic record and never read state/evaluation.json, so this "
                            "run's state update cannot affect them")},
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
            "cause": ("the neighbour-test sweep re-executed a prior run's instrument as a live "
                      "import, and that instrument rewrites its own committed replay record"),
            "detected_by": "git diff --name-only d4ac6b83 after the sweep (3 paths instead of 2)",
            "remediation": "git checkout d4ac6b83 -- <path> (byte-for-byte restoration of the snapshot blob)",
            "restored_sha256": "b2ec99936e731deee1773b433010bcc99847ad36f53e416adf4265868fcdbe21",
            "snapshot_blob_sha256": "b2ec99936e731deee1773b433010bcc99847ad36f53e416adf4265868fcdbe21",
            "reverified": ("post-update recheck H3.all_pass=true with illegal_tracked_changes=[]; "
                           "git diff d4ac6b83 lists only the two state files"),
            "bytes_lost": False,
            "edited_frozen_or_claim_bearing_files": False,
        },
        "claim_ceiling": verification["claim_ceiling"],
    }

    # ---- evidence refs (additive, de-duplicated, count recomputed) ----
    refs = list(state.get("evidence_refs") or [])
    before_n = len(refs)
    refs = list(dict.fromkeys(refs + refs_to_add))
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state["evidence_refs_added_by_50201474292"] = sorted(set(refs_to_add))
    state["evidence_refs_added_count_50201474292"] = len(refs_to_add)
    state["evidence_refs_total_before_50201474292"] = before_n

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
