#!/usr/bin/env python3
"""State update for evaluation operational resume run 50214784018.

Resumes persisted producer snapshot of run 50213053153 (team head 6f3c922d).
Additive only: no key or evidence ref of the accepted base is removed; twins
stay byte-identical; evidence_refs_n is recomputed. accepted_run_id stays at
40258497460; no posture flag flips; this run is PENDING_INDEPENDENT_AUDIT with
accepted_as_evidence=false. Idempotent on re-run.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50214784018
RESUMED = 50213053153
SNAPSHOT_HEAD = "6f3c922da556c6000febe7db35a836f9d1240b61"
RUN_DIR = "results/evaluation/operational_resume_50213053153"
API = "results/evaluation/orchestration/50214784018_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50213053153_AUDIT_READY.md"
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50214784018_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50214784018_FREEZE_V1.json",
    "evaluation/operational_resume_50214784018.py",
    "evaluation/state_update_50214784018.py",
    "tests/evaluation/test_operational_resume_50214784018.py",
    REPORT,
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/state_integrity_gate_50214784018.json",
    f"{RUN_DIR}/50214784018_nested_evidence_refs.json",
    f"{RUN_DIR}/state_integrity_gate_50214784018_post_update.json",
    f"{RUN_DIR}/verification_post_update.json",
    f"{RUN_DIR}/state_integrity_gate_50214784018_final.json",
    f"{RUN_DIR}/state_integrity_gate_50214784018_final2.json",
    f"{RUN_DIR}/write_scope_50214784018.json",
    f"{RUN_DIR}/summary_50214784018.json",
    "results/evaluation/orchestration/50214784018_pytest_shim.json",
]
NEW_REFS += [f"{API}/{n}" for n in sorted(p.name for p in (REPO / API).iterdir() if p.is_file())]
NEW_REFS = list(dict.fromkeys(NEW_REFS))

NEXT = (
    "OPERATIONAL RESUME run 50214784018 resumed the persisted producer snapshot of run "
    "50213053153 (team ref 6f3c922d; no cycle/core/evaluation/50213053153/audit ref and no "
    "results/audit/evaluation/CYCLE_50213053153_GATE.json). ORCHESTRATION FAILURE of the "
    "snapshot: team job 154862031181 green on every step (scope guard SCOPE_CHECK_PASS, "
    "snapshot persisted as 6f3c922d and force-pushed), audit job 154867055312 failed ONLY at "
    "step 'Independent audit' (exit 1, annotation 'Process completed with exit code 1.'), "
    "audit scope/gate + persist steps skipped, integrate skipped, resilience succeeded and "
    "dispatched this resume. The audit job's log bytes were NOT retrievable with this "
    "workflow token (HTTP 401 on the logs endpoint), so the exact error string is UNCONFIRMED; "
    "the step/annotation pattern matches the log-confirmed provider-quota audit-leg failures "
    "(e.g. 50201474292, factory-wide requirement 20), recorded as AUDIT_LEG_FAILURE_PROVIDER_QUOTA_SUSPECTED "
    "with confidence INFERENCE_NOT_LOG_PROVEN. NOT an audit verdict, product defect, benchmark "
    "defect or human-gate problem. SNAPSHOT DELIVERABLE verified from committed bytes, no "
    "benchmark re-executed: twins byte-identical, evidence_refs_n == len(evidence_refs) == 808, "
    "all refs resolve, state-integrity gate ALL_CHECKS_PASS (11/11), nested-refs guard no worse "
    "than baseline 6 unresolved / 0 top-level, v68 item-(1) correction note present+referenced, "
    "accepted gate 40258497460 PASS/safe_to_integrate in tree, all posture flags false. v68 item "
    "(1) correction note (bypass clause superseded as explanation, 4/5 defects measurement stands) "
    "is PRESERVED and NOT re-derived. v68 item (2) conditional re-measure remains "
    "NOT_YET_DISCRIMINATING: no accepted product evidence in this snapshot proves the rejection/"
    "incumbent leg landed on the full flagship family AND the family regenerated; no synthetic "
    "stand-in, no frozen-bar movement, no serve verdict. accepted_run_id stays 40258497460 "
    "(both-halves reading unchanged). Standing negatives unchanged: LABEL_SOUND 5/65 unmet, "
    "GEOMETRY_SOUND 0/3 unmet, both DO-NOT-SERVE orders stand, comparative map-vs-ranked-list half "
    "vacuous, continue_recommended=false. RECOMMENDATION: remain in operational-resume mode, no "
    "new same-question cycle; the next discriminating action is v68 item (2) ONLY after Product "
    "lands the rejection/incumbent leg AND regenerates the full flagship family. Control-plane "
    "items (audit-leg provider quota, retry script treating rc=1 without transient/auth signature "
    "as final) recorded, never edited from this lane."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50214784018_FREEZE_V1.json"
    hyp_path = REPO / "evaluation/OPERATIONAL_RESUME_50214784018_HYPOTHESIS_V1.json"
    manifest_path = REPO / API / "MANIFEST.json"

    # Core refs must exist; post-update records are produced by later steps and
    # are picked up automatically on an idempotent re-run (matching the standing
    # LATE_REFS convention of the predecessor state-update instruments).
    core_required = [r for r in NEW_REFS if "post_update" not in r]
    missing = [r for r in core_required if not (REPO / r).is_file()]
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
            "note": "operational resume of the persisted producer snapshot of run 50213053153; run stamps advanced additively, no prior value deleted",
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
        "are recorded under their own operational_resume_<run_id> / prior_next_recommendation_before_<run_id> keys."
    )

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
        "verification_record": f"{RUN_DIR}/verification.json",
        "verification_sha256": sha(ver_path),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_50214784018_HYPOTHESIS_V1.json",
        "hypothesis_sha256": sha(hyp_path),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50214784018_FREEZE_V1.json",
        "freeze_sha256": sha(freeze_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50214784018.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50214784018.py"),
        "audit_ready_report": REPORT,
        "orchestration_capture_manifest": f"{API}/MANIFEST.json",
        "orchestration_capture_manifest_sha256": sha(manifest_path),
        "orchestration_failure": {
            "reported_only": True,
            "failed_step": "Independent audit",
            "audit_job_id": 154867055312,
            "team_job_id": 154862031181,
            "diagnosis": verification["H1_orchestration_failure"]["diagnosis"],
            "diagnosis_confidence": verification["H1_orchestration_failure"]["diagnosis_confidence"],
            "log_capture_limitation": verification["H1_orchestration_failure"]["log_capture_limitation"],
            "jobs": {
                "team": verification["H1_orchestration_failure"]["team_job"]["conclusion"],
                "audit": verification["H1_orchestration_failure"]["audit_job"]["conclusion"],
                "integrate": verification["H1_orchestration_failure"]["integrate_job"]["conclusion"],
                "resilience": verification["H1_orchestration_failure"]["resilience_job"]["conclusion"],
            },
            "no_audit_ref": verification["H1_orchestration_failure"]["no_audit_ref"],
            "no_gate_file": verification["H1_orchestration_failure"]["no_gate_file"],
            "not_product_or_benchmark_or_human_defect": True,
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
            "nested_refs_guard": {
                "n_unresolved": verification["H2_snapshot_deliverable_verifies"]["nested_refs_guard"]["n_unresolved"],
                "n_top_level_unresolved": verification["H2_snapshot_deliverable_verifies"]["nested_refs_guard"]["n_top_level_unresolved"],
            },
            "new_unresolved_refs_added_by_this_run": 0,
        },
        "test_execution": {
            "runner": "evaluation/no_pytest_runner.py (pytest ABSENT in producer image; standing disclosure unchanged)",
            "record": "results/evaluation/orchestration/50214784018_pytest_shim.json",
            "verdict": "SHIM_PASS",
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
    state[f"evidence_refs_total_before_{RUN}"] = before

    raw = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    ROOT_STATE.write_text(raw, encoding="utf-8")
    LANE_STATE.write_text(raw, encoding="utf-8")

    twin_ok = ROOT_STATE.read_bytes() == LANE_STATE.read_bytes()
    reloaded = json.loads(ROOT_STATE.read_text(encoding="utf-8"))
    checks = {
        "twins_byte_identical": twin_ok,
        "evidence_refs_n_matches": reloaded["evidence_refs_n"] == len(reloaded["evidence_refs"]),
        "no_duplicate_refs": len(reloaded["evidence_refs"]) == len(set(reloaded["evidence_refs"])),
        "all_new_refs_exist": all((REPO / r).is_file() for r in refs_to_add),
        "run_stamps": reloaded["github_run"] == RUN and reloaded["proposed_run_id"] == RUN and reloaded["resumed_run_id"] == RESUMED,
        "accepted_run_id_unchanged": reloaded["accepted_run_id"] == 40258497460,
        "posture_flags_false": all(reloaded.get(k) is False for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session", "owner_decision_required")),
        "continue_recommended_false": reloaded["continue_recommended"] is False,
        "baseline_keys_preserved": all(k in reloaded for k in ("lane", "direction_version", "evidence_tier", "cycle_status", "accepted_run_id", "evidence_refs", "evidence_refs_resolution", "next_recommendation", "metrics_summary", "frozen_protocol_digest", "no_universal_174k_benchmarks")),
    }
    out = {
        "schema": "lex-evaluation-state-update/1", "lane": "evaluation", "direction_version": 68,
        "run_id": RUN, "resumed_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": checks, "all_pass": all(checks.values()),
        "evidence_refs_before": before, "evidence_refs_after": len(refs),
        "refs_added_this_run": sorted(set(refs_to_add)),
        "accepted_run_id": reloaded["accepted_run_id"], "accepted_run_id_advanced": False,
        "audit_status": "PENDING_INDEPENDENT_AUDIT", "accepted_as_evidence": False,
    }
    dst = REPO / RUN_DIR / "state_integrity_gate_50214784018_post_update.json"
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=2))
    return 0 if out["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
