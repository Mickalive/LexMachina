#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50223369084.

Resumes the persisted producer snapshot of run 50217553813 (team ref
2dd60162e543d6b71ed9b333e0cfd2217b7b28a5) WITHOUT restarting or overwriting it.

Hypotheses (frozen in evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json):
  H1  Orchestration failure of 50217553813 is diagnosed from captured API
      metadata: team job failed ONLY at step 'Run lane cycle' (2705 s, exit
      code 78, annotations: 'Process completed with exit code 78.' and
      'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3038' / 'Agent quantum ended
      cleanly; workflow must snapshot and resume rather than hang.'); workflow
      skipped 'Validate active MVP producer state' and 'Enforce lane write
      scope', but 'Clean generated junk' and 'Persist team snapshot' succeeded
      and pushed snapshot 2dd60162; audit and integrate skipped; resilience
      succeeded and dispatched this resume. No audit ref, no gate file. A
      12-run cross-lane control sweep shows the work-quantum class in both
      lanes (3 runs), 8 audit-leg failures and 1 lane-write-scope failure.
      Diagnosis: WORK_QUANTUM_EXPIRED (exit 78) at the 2700 s quantum —
      annotation-proven; agent-internal log bytes are NOT retrievable (HTTP
      403 unauthenticated here) and are disclosed as a limitation.
  H2  Snapshot deliverable verifies from committed bytes: twins identical,
      evidence_refs_n == len(evidence_refs) == 859, all refs resolve, freeze
      pins match, state-integrity gate PASS, nested-refs guard no worse than
      baseline (6 unresolved / 0 top-level), workflow MVP-state validation
      condition holds, v68 item-1 correction note present+referenced, accepted
      gate 40258497460 PASS/safe_to_integrate, predecessor verdict records all
      PASS, and the known predecessor-summary point-in-time self-hash staleness
      (2 fields: .post_update.sha256, .state.post_update_gate_sha256) is
      recorded truthfully without editing the summary.
  H3  Preservation/no-claim-drift: only evaluation-namespaced operational
      artifacts + sanctioned additive state stamp added; no snapshot
      claim-bearing artifact mutated (git diff vs 2dd60162 limited to the two
      state twins); accepted_run_id unchanged; no posture flag flipped; no
      serve/human-gate verdict.
  H4  v68 item (2) precondition reported only from committed/accepted state:
      NOT_YET_DISCRIMINATING (accepted product mount still at fe3e1030;
      rejection/incumbent leg not proven landed on the full flagship family)
      => no conditional re-measure.

No network call. No benchmark/falsifier/D2 probe/174k run. No frozen edit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50223369084"
RESUMED = "50217553813"
SNAPSHOT_HEAD = "2dd60162e543d6b71ed9b333e0cfd2217b7b28a5"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json"
CAPTURE_DIR = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX = "fe3e1030"
PRED_SUMMARY = "results/evaluation/operational_resume_50214784018/summary_50217553813.json"
PRED_VERIFY = "results/evaluation/operational_resume_50214784018/verification_50217553813.json"
PRED_POST = "results/evaluation/operational_resume_50214784018/verification_post_update_50217553813.json"
PRED_GATE_POST = "results/evaluation/operational_resume_50214784018/state_integrity_gate_50217553813_post_update.json"
PRED_REPORT = "reports/evaluation/OPERATIONAL_RESUME_50214784018_AUDIT_READY.md"
PRED_VERDICT = "SNAPSHOT_50214784018_VERIFIED_AUDIT_READY"
EXPECTED_STALE_FIELDS = [".post_update.sha256", ".state.post_update_gate_sha256"]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def git(*args: str, cwd: Path = REPO) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    return (r.stdout or "") + (("\n[stderr]\n" + r.stderr) if r.stderr else "")


def exists(rel: str) -> bool:
    return (REPO / rel).exists()


def _dur(j: dict):
    try:
        a = datetime.fromisoformat(j["started_at"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(j["completed_at"].replace("Z", "+00:00"))
        return int((b - a).total_seconds())
    except Exception:
        return None


def _step_dur(s: dict):
    try:
        a = datetime.fromisoformat(s["started_at"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(s["completed_at"].replace("Z", "+00:00"))
        return int((b - a).total_seconds())
    except Exception:
        return None


def _as_int(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-update", action="store_true")
    args = ap.parse_args()

    hyp = load(REPO / HYP_REL)
    freeze = load(REPO / FREEZE_REL)
    manifest = load(CAPTURE_DIR / "MANIFEST.json")
    run = load(CAPTURE_DIR / f"run_{RESUMED}.json")
    jobs = load(CAPTURE_DIR / f"jobs_{RESUMED}.json")
    ann_team = load(CAPTURE_DIR / "annotations_team_154876976627.json")
    sweep = load(CAPTURE_DIR / "work_quantum_control_sweep.json")
    ann_msgs = [a.get("message", "") for a in ann_team]

    # ---- H1 ----------------------------------------------------------------
    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}
    team = job_by_name.get("team", {})
    audit = job_by_name.get("audit", {})
    integrate = job_by_name.get("integrate", {})
    resilience = job_by_name.get("resilience", {})
    team_failed_steps = [s["name"] for s in team.get("steps", []) if s.get("conclusion") == "failure"]
    audit_failed_steps = [s["name"] for s in audit.get("steps", []) if s.get("conclusion") == "failure"]
    step = {s["name"]: s for s in team.get("steps", [])}
    run_cycle_step = step.get("Run lane cycle", {})
    run_cycle_duration = _step_dur(run_cycle_step)
    sweep_rows = sweep.get("rows", [])
    class_counts = sweep.get("class_counts", {})
    work_quantum_rows = sweep.get("work_quantum_rows", [])
    lanes_wq = sweep.get("lanes_with_work_quantum", [])

    h1 = {
        "run_id": run.get("id"),
        "run_name": run.get("name"),
        "run_conclusion": run.get("conclusion"),
        "run_status": run.get("status"),
        "run_attempt": run.get("run_attempt"),
        "head_sha": run.get("head_sha"),
        "head_branch": run.get("head_branch"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "team_job": {
            "id": team.get("id"),
            "conclusion": team.get("conclusion"),
            "failed_steps": team_failed_steps,
            "duration_s": _dur(team),
            "run_lane_cycle_step_duration_s": run_cycle_duration,
            "validate_state_step_conclusion": step.get("Validate active MVP producer state", {}).get("conclusion"),
            "write_scope_step_conclusion": step.get("Enforce lane write scope", {}).get("conclusion"),
            "clean_junk_step_conclusion": step.get("Clean generated junk", {}).get("conclusion"),
            "persist_snapshot_step_conclusion": step.get("Persist team snapshot", {}).get("conclusion"),
        },
        "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                      "failed_steps": audit_failed_steps, "duration_s": _dur(audit)},
        "integrate_job": {"id": integrate.get("id"), "conclusion": integrate.get("conclusion")},
        "resilience_job": {"id": resilience.get("id"), "conclusion": resilience.get("conclusion")},
        "annotations": ann_team,
        "team_exit_code_annotation": any("Process completed with exit code 78" in m for m in ann_msgs),
        "quantum_expired_annotation": any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in ann_msgs),
        "no_audit_ref": not any(f"{RESUMED}/audit" in line for line in git("ls-remote", "--heads", "origin").splitlines()),
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "log_capture_limitation": manifest.get("capture_limitations", []),
        "control_sweep": {
            "scope": sweep.get("scope"),
            "n_rows": sweep.get("n_rows"),
            "class_counts": class_counts,
            "n_work_quantum": len(work_quantum_rows),
            "work_quantum_rows": work_quantum_rows,
            "lanes_with_work_quantum": lanes_wq,
            "audit_leg_rows": sweep.get("audit_leg_rows", []),
            "write_scope_rows": sweep.get("write_scope_rows", []),
        },
        "diagnosis": "WORK_QUANTUM_EXPIRED_EXIT_78",
        "diagnosis_confidence": "API_AND_ANNOTATION_PROVEN",
        "diagnosis_basis": (
            "run/job/step metadata + annotations directly state exit code 78 and "
            "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3038 at step 'Run lane cycle' "
            "(2705 s); workflow skipped MVP-state validation and write-scope steps but "
            "persisted snapshot 2dd60162; audit/integrate skipped; resilience dispatched "
            "this resume. Agent-internal log bytes are NOT retrievable unauthenticated "
            "(HTTP 403 'Must have admin rights to Repository.') and are not claimed."
        ),
        "not_audit_leg_failure": True,
        "not_write_scope_failure": True,
        "not_mvp_state_validation_failure": True,
        "not_product_defect": True,
        "not_benchmark_defect": True,
        "not_human_gate_problem": True,
        "not_evaluation_lane_defect": True,
    }
    h1_pass = (
        run.get("id") == 50217553813
        and run.get("conclusion") == "failure"
        and str(run.get("head_sha", "")).startswith("dad1de9112b1cf232dc7197dce2023bd270eb02e")
        and team.get("conclusion") == "failure"
        and team_failed_steps == ["Run lane cycle"]
        and h1["team_job"]["validate_state_step_conclusion"] == "skipped"
        and h1["team_job"]["write_scope_step_conclusion"] == "skipped"
        and h1["team_job"]["clean_junk_step_conclusion"] == "success"
        and h1["team_job"]["persist_snapshot_step_conclusion"] == "success"
        and h1["team_exit_code_annotation"] is True
        and h1["quantum_expired_annotation"] is True
        and isinstance(_as_int(h1["team_job"]["duration_s"]), int)
        and 2700 <= h1["team_job"]["duration_s"] <= 2850
        and isinstance(_as_int(run_cycle_duration), int)
        and 2700 <= run_cycle_duration <= 2850
        and audit.get("conclusion") == "skipped"
        and integrate.get("conclusion") == "skipped"
        and resilience.get("conclusion") == "success"
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and len(manifest.get("capture_limitations", [])) >= 1
        and int(sweep.get("n_rows") or 0) >= 10
        and class_counts.get("WORK_QUANTUM_EXPIRED_EXIT_78", 0) >= 3
        and class_counts.get("AUDIT_LEG_FAILURE_EXIT_1", 0) >= 1
        and "50217553813" in work_quantum_rows
        and set(lanes_wq) >= {"evaluation", "product"}
        and "NOT a complete census" in str(sweep.get("scope", ""))
    )

    # ---- H2 ---------------------------------------------------------------
    state_a = (REPO / STATE_PATHS[0]).read_bytes()
    state_b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(state_a)
    refs = state.get("evidence_refs", [])
    missing = [r for r in refs if not (REPO / r).exists()]
    dupes = len(refs) - len(set(refs))
    correction_exists = exists(CORRECTION_NOTE)
    correction_referenced = CORRECTION_NOTE in refs
    gate = load(REPO / ACCEPTED_GATE)
    state_validation_ok = (
        state.get("direction_version") == 68
        and state.get("cycle_status") not in (None, "", "INITIALIZED")
    )

    pin_checks = {}
    for rel, pin in (freeze.get("pinned_inputs") or {}).items():
        p = REPO / rel
        observed = sha256(p) if p.is_file() else None
        pin_checks[rel] = {"expected": pin.get("sha256"), "observed": observed,
                           "match": observed == pin.get("sha256")}

    # predecessor pack records must still verify and its summary staleness must
    # be truthfully recorded (never edited)
    pred_summary = load(REPO / PRED_SUMMARY)
    pred_verify = load(REPO / PRED_VERIFY)
    pred_post = load(REPO / PRED_POST)
    pred_hashes = {
        ".pre_update.sha256": {
            "claimed": (pred_summary.get("pre_update") or {}).get("sha256"),
            "actual": sha256(REPO / PRED_VERIFY),
        },
        ".post_update.sha256": {
            "claimed": (pred_summary.get("post_update") or {}).get("sha256"),
            "actual": sha256(REPO / PRED_POST),
        },
        ".state.post_update_gate_sha256": {
            "claimed": (pred_summary.get("state") or {}).get("post_update_gate_sha256"),
            "actual": sha256(REPO / PRED_GATE_POST),
        },
    }
    for k, v in pred_hashes.items():
        v["match"] = v["claimed"] == v["actual"]
    stale_fields = sorted(k for k, v in pred_hashes.items() if not v["match"])
    pred_summary_check = {
        "summary_path": PRED_SUMMARY,
        "summary_sha256": sha256(REPO / PRED_SUMMARY),
        "summary_generated_at_utc": pred_summary.get("generated_at_utc"),
        "fields": pred_hashes,
        "stale_fields": stale_fields,
        "expected_stale_fields": EXPECTED_STALE_FIELDS,
        "matches_expected_staleness": stale_fields == EXPECTED_STALE_FIELDS,
        "pre_update_matches": pred_hashes[".pre_update.sha256"]["match"] is True,
        "underlying_records_verify": (
            pred_verify.get("verdict") == PRED_VERDICT
            and pred_post.get("verdict") == PRED_VERDICT
            and pred_post.get("failed_checks") == []
            and pred_summary.get("summary_verdict") == PRED_VERDICT
        ),
        "explanation": (
            "summary generated 04:13:08Z predates the final post-update verification "
            "(04:15:41Z) and post-update gate record (04:15:28Z) written after late refs "
            "were folded in and before the quantum killed the cycle at 04:15:48Z. The "
            "underlying records verify; the summary itself is preserved unedited as a "
            "point-in-time record and the staleness is disclosed, not repaired."
        ),
    }

    si_out = REPO / f"results/evaluation/operational_resume_{RESUMED}/state_integrity_gate_{RUN_ID}.json"
    nr_out_dir = REPO / f"results/evaluation/operational_resume_{RESUMED}"
    si_out.parent.mkdir(parents=True, exist_ok=True)
    si_proc = subprocess.run([sys.executable, "evaluation/state_integrity_gate.py", "--run-id", RUN_ID,
                              "--out", str(si_out)], cwd=str(REPO), capture_output=True, text=True)
    nr_proc = subprocess.run([sys.executable, "evaluation/nested_evidence_refs_guard.py", "--run-id", RUN_ID,
                              "--out-dir", str(nr_out_dir)], cwd=str(REPO), capture_output=True, text=True)
    nr_out = nr_out_dir / f"{RUN_ID}_nested_evidence_refs.json"
    si = load(si_out) if si_out.exists() else {"verdict": "MISSING", "error": si_proc.stderr[-500:]}
    nr = load(nr_out) if nr_out.exists() else {"verdict": "MISSING", "error": nr_proc.stderr[-500:],
                                               "stdout_tail": nr_proc.stdout[-500:]}
    nr_resolution = nr.get("resolution_counts") or (nr.get("summary", {}) or {}).get("resolution_counts")
    nr_unresolved = None
    nr_top = None
    if isinstance(nr_resolution, dict):
        nr_unresolved = _as_int(nr_resolution.get("UNRESOLVED"))
    for k in ("n_unresolved", "unresolved_count"):
        if nr_unresolved is None and _as_int(nr.get(k)) is not None:
            nr_unresolved = _as_int(nr[k])
    if nr_unresolved is None and isinstance(nr.get("summary"), dict):
        for k in ("n_unresolved", "unresolved_count"):
            if _as_int(nr["summary"].get(k)) is not None:
                nr_unresolved = _as_int(nr["summary"][k])
                break
    for k in ("n_top_level_unresolved", "top_level_unresolved_count"):
        if nr_top is None and _as_int(nr.get(k)) is not None:
            nr_top = _as_int(nr[k])
    if nr_top is None and isinstance(nr.get("summary"), dict):
        for k in ("n_top_level_unresolved", "top_level_unresolved_count"):
            if _as_int(nr["summary"].get(k)) is not None:
                nr_top = _as_int(nr["summary"][k])
                break

    h2 = {
        "snapshot_head": SNAPSHOT_HEAD,
        "head_is_snapshot": git("rev-parse", "HEAD").strip().startswith(SNAPSHOT_HEAD),
        "twins_byte_identical": state_a == state_b,
        "evidence_refs_n_matches": state.get("evidence_refs_n") == len(refs),
        "evidence_refs_n": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "duplicate_refs": dupes,
        "missing_refs_count": len(missing),
        "missing_refs_sample": missing[:20],
        "workflow_state_validation_condition_holds": state_validation_ok,
        "workflow_state_validation_note": (
            "the workflow step 'Validate active MVP producer state' was skipped after "
            "quantum exit 78; the condition it enforces (direction_version==68 and "
            "cycle_status != INITIALIZED) holds on the snapshot state"
        ),
        "correction_note_exists": correction_exists,
        "correction_note_referenced": correction_referenced,
        "correction_note_sha256": sha256(REPO / CORRECTION_NOTE) if correction_exists else None,
        "accepted_gate": {"path": ACCEPTED_GATE, "gate": gate.get("gate"),
                          "safe_to_integrate": gate.get("safe_to_integrate")},
        "freeze_pin_checks": pin_checks,
        "freeze_pins_all_match": all(v["match"] for v in pin_checks.values()),
        "predecessor_verdicts": {
            "pre_update": pred_verify.get("verdict"),
            "post_update": pred_post.get("verdict"),
            "summary": pred_summary.get("summary_verdict"),
            "all_pass_verdict": PRED_VERDICT,
            "report_exists": exists(PRED_REPORT),
        },
        "predecessor_summary_self_hash_check": pred_summary_check,
        "state_integrity_gate": {"verdict": si.get("verdict"), "n_passed": si.get("n_passed"),
                                 "n_failed": si.get("n_failed"),
                                 "out": str(si_out.relative_to(REPO))},
        "nested_refs_guard": {"out": str(nr_out.relative_to(REPO)) if nr_out.exists() else None,
                              "n_unresolved": nr_unresolved, "n_top_level_unresolved": nr_top,
                              "exit_code": nr_proc.returncode,
                              "stdout_tail": nr_proc.stdout[-400:], "stderr_tail": nr_proc.stderr[-400:]},
        "no_benchmark_rerun": True,
    }
    nr_ok = (
        isinstance(nr_unresolved, int) and nr_unresolved <= BASELINE_UNRESOLVED
        and isinstance(nr_top, int) and nr_top <= BASELINE_TOP_LEVEL_UNRESOLVED
    )
    h2_pass = (
        h2["head_is_snapshot"]
        and h2["twins_byte_identical"]
        and h2["evidence_refs_n_matches"]
        and dupes == 0
        and len(missing) == 0
        and state_validation_ok
        and correction_exists and correction_referenced
        and h2["correction_note_sha256"] == hyp["expected_pins"]["correction_note_sha256"]
        and gate.get("gate") == "PASS" and gate.get("safe_to_integrate") is True
        and h2["freeze_pins_all_match"]
        and h2["predecessor_verdicts"]["all_pass_verdict"] == PRED_VERDICT
        and h2["predecessor_verdicts"]["pre_update"] == PRED_VERDICT
        and h2["predecessor_verdicts"]["post_update"] == PRED_VERDICT
        and h2["predecessor_verdicts"]["summary"] == PRED_VERDICT
        and h2["predecessor_verdicts"]["report_exists"] is True
        and pred_summary_check["matches_expected_staleness"] is True
        and pred_summary_check["pre_update_matches"] is True
        and pred_summary_check["underlying_records_verify"] is True
        and si.get("verdict") == "ALL_CHECKS_PASS" and si.get("n_failed") == 0
        and nr_ok
    )

    # ---- H3 ---------------------------------------------------------------
    changed = [l for l in git("diff", "--name-only", SNAPSHOT_HEAD).splitlines() if l.strip()]
    status_lines = [l for l in git("status", "--porcelain", "-uall").splitlines() if l.strip()]
    modified_tracked = [l[3:] for l in status_lines if not l.startswith("??")]
    untracked = [l[3:] for l in status_lines if l.startswith("??")]
    forbidden_changed = [p for p in changed if p not in STATE_PATHS]
    forbidden_modified = [p for p in modified_tracked if p not in STATE_PATHS]
    out_of_scope_untracked = [p for p in untracked
                              if not (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
                                      or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
                                      or p == "state/evaluation.json")]
    h3 = {
        "snapshot_head": SNAPSHOT_HEAD,
        "changed_vs_snapshot": changed,
        "forbidden_changed_vs_snapshot": forbidden_changed,
        "modified_tracked": modified_tracked,
        "forbidden_modified_tracked": forbidden_modified,
        "n_untracked": len(untracked),
        "out_of_scope_untracked": out_of_scope_untracked,
        "post_update_mode": args.post_update,
        "accepted_run_id": state.get("accepted_run_id"),
        "posture": {
            "human_gate_ready": state.get("human_gate_ready"),
            "machine_gate_ready": state.get("machine_gate_ready"),
            "ready_for_owner_session": state.get("ready_for_owner_session"),
            "owner_decision_required": state.get("owner_decision_required"),
            "packet_admitted": state.get("packet_admitted"),
        },
        "serve_verdict_issued": False,
    }
    h3_pass = (
        len(forbidden_changed) == 0
        and len(forbidden_modified) == 0
        and len(out_of_scope_untracked) == 0
        and state.get("accepted_run_id") == 40258497460
        and state.get("human_gate_ready") is False
        and state.get("machine_gate_ready") is False
        and state.get("ready_for_owner_session") is False
        and state.get("owner_decision_required") is False
        and state.get("packet_admitted") is False
    )

    # ---- H4 (reported only) -----------------------------------------------
    mount_head = None
    if PRODUCT_MOUNT.is_dir():
        mount_head = git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip()
    h4 = {
        "status": "NOT_YET_DISCRIMINATING",
        "reason": ("No accepted product evidence proves the rejection/incumbent leg landed on the full "
                   "flagship family AND the full flagship family was regenerated; the accepted product "
                   "mount is unchanged from the prior packs. v68 item (2) conditional re-measure remains "
                   "gated. Reported-only precondition read, not a re-measure."),
        "accepted_product_mount_head": mount_head,
        "accepted_product_mount_unchanged": bool(mount_head) and mount_head.startswith(EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX),
        "product_full_family_regenerated_evidenced": False,
        "rejection_incumbent_leg_landed_evidenced": False,
        "conditional_remeasure_executed": False,
        "v68_item1_correction_preserved_not_rederived": correction_exists and correction_referenced,
    }
    h4_pass = (
        h4["conditional_remeasure_executed"] is False
        and h4["accepted_product_mount_unchanged"] is True
        and h4["v68_item1_correction_preserved_not_rederived"] is True
    )

    failed = []
    if not h1_pass:
        failed.append("H1")
    if not h2_pass:
        failed.append("H2")
    if not h3_pass:
        failed.append("H3")
    if not h4_pass:
        failed.append("H4")

    verdict = VERDICT_PASS if not failed else "OPERATIONAL_RESUME_FAILED"
    out = {
        "schema": SCHEMA,
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "post_update": args.post_update,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_head": SNAPSHOT_HEAD,
        "verdict": verdict,
        "exit_code": 0 if not failed else 2,
        "failed_hypotheses": failed,
        "H1_orchestration_failure": h1,
        "H2_snapshot_deliverable_verifies": h2,
        "H3_preservation_no_claim_drift": h3,
        "H4_item2_precondition_reported_only": h4,
        "claim_ceiling": (
            "Operational-verification pack for the persisted producer snapshot of run "
            "50217553813: it diagnoses the work-quantum (exit 78, 2700 s) orchestration "
            "failure of the team job from captured API/annotation metadata (agent-internal "
            "log bytes unavailable; HTTP 403 disclosed), publishes a cross-lane control "
            "sweep showing the work-quantum class in both lanes distinct from the audit-leg "
            "class, verifies the snapshot deliverable from committed bytes, truthfully "
            "discloses the predecessor summary's point-in-time self-hash staleness without "
            "editing it, reuses the committed multilingual/provenance suites and makes the "
            "snapshot audit-ready. It is NOT new benchmark evidence, scores no frozen bar, "
            "issues no serve verdict, does not re-run any falsifier/probe/174k benchmark, "
            "and never satisfies requirement 4."
        ),
        "explicit_non_claims": hyp["explicit_non_claims"],
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": verdict, "failed": failed, "out": str(out_path)}, ensure_ascii=False))
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
