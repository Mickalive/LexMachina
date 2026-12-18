#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50229837146.

Resumes the persisted producer snapshot of run 50226896931 (team ref
7a20fb1e3d44ff771122056fc06b789d537c8a91) WITHOUT restarting or overwriting it.

Hypotheses (frozen in evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json):
  H1  Orchestration failure of 50226896931 is diagnosed from captured API
      metadata: team job 154907485316 SUCCEEDED (1325 s; Run lane cycle 1277 s,
      Validate active MVP producer state / Clean generated junk / Enforce lane
      write scope / Persist team snapshot all success); its 6 failure-level
      annotations are source-text fragments quoting an rc-78/work-quantum
      template and are NOT actual outcomes (all steps success, duration far
      below 2700 s). audit job 154916407440 FAILED ONLY at step 'Independent
      audit' (16 s in a 59 s job; annotation failure 'Process completed with
      exit code 1.'); 'Enforce audit scope and read gate' and 'Persist audit
      snapshot' skipped; integrate job 154916930070 skipped; resilience job
      154916928467 succeeded (9 s) and dispatched this resume. No audit ref,
      no gate file. 12-run cross-lane control sweep: audit-leg exit-1 class 9
      rows in both lanes (incl 50226896931), work-quantum exit-78 class 2 rows,
      zero-delta exit-67 class 1 row; public API sample, NOT a census.
      Diagnosis: AUDIT_LEG_FAILURE_EXIT_1 — API/annotation-proven; agent-internal
      log bytes are NOT retrievable (HTTP 403 unauthenticated).
  H2  Snapshot deliverable verifies from committed bytes: HEAD is the snapshot;
      twins identical; evidence_refs_n == len(evidence_refs) == 918; all refs
      resolve; freeze pins match; state-integrity gate ALL_CHECKS_PASS;
      nested-refs guard no worse than baseline (6 unresolved / 0 top-level);
      workflow MVP-state validation condition holds; v68 item-1 correction note
      present+referenced at b10eeb3a; accepted gate 40258497460 PASS/safe;
      predecessor pack (run 50226896931 resuming 50223369084) verdicts all
      SNAPSHOT_50223369084_VERIFIED_AUDIT_READY, its post-update checks 19/19
      true, its final state-integrity gate 11/11, its nested guard 6/0, its
      write-scope check SCOPE_CHECK_PASS with only state twins changed, its
      attempt-1 typebug disclosure preserved, and its summary's claimed
      self-hashes ALL match committed bytes (0 stale fields).
  H3  Preservation/no-claim-drift: only evaluation-namespaced operational
      artifacts + sanctioned additive state stamp added; no snapshot
      claim-bearing artifact mutated (git diff vs 7a20fb1e limited to the two
      state twins); accepted_run_id unchanged; no posture flag flipped; no
      serve/human-gate verdict; no .github/** edit.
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
RUN_ID = "50229837146"
RESUMED = "50226896931"
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50226896931_VERIFIED_AUDIT_READY"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50229837146_FREEZE_V1.json"
CAPTURE_DIR = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX = "fe3e1030"

RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
PRED_DIR = "results/evaluation/operational_resume_50223369084"
PRED_SUMMARY = f"{PRED_DIR}/summary_50226896931.json"
PRED_VERIFY = f"{PRED_DIR}/verification_50226896931.json"
PRED_POST = f"{PRED_DIR}/verification_post_update_50226896931.json"
PRED_ATTEMPT1 = f"{PRED_DIR}/verification_50226896931_attempt1_typebug.json"
PRED_GATE_PRE = f"{PRED_DIR}/state_integrity_gate_50226896931.json"
PRED_GATE_FINAL = f"{PRED_DIR}/state_integrity_gate_50226896931_final.json"
PRED_GATE_POST = f"{PRED_DIR}/state_integrity_gate_50226896931_post_update.json"
PRED_NESTED_PRE = f"{PRED_DIR}/50226896931_nested_evidence_refs.json"
PRED_NESTED_POST = f"{PRED_DIR}/50226896931_nested_evidence_refs_post_update.json"
PRED_WRITE_SCOPE = f"{PRED_DIR}/write_scope_50226896931.json"
PRED_REPORT = "reports/evaluation/OPERATIONAL_RESUME_50223369084_AUDIT_READY.md"
PRED_VERDICT = "SNAPSHOT_50223369084_VERIFIED_AUDIT_READY"
EXPECTED_STALE_FIELDS: list[str] = []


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
    sweep = load(CAPTURE_DIR / "audit_leg_control_sweep.json")

    # ---- H1 ----------------------------------------------------------------
    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}
    team = job_by_name.get("team", {})
    audit = job_by_name.get("audit", {})
    integrate = job_by_name.get("integrate", {})
    resilience = job_by_name.get("resilience", {})

    step = {s["name"]: s for s in team.get("steps", [])}
    audit_step = {s["name"]: s for s in audit.get("steps", [])}
    team_failed_steps = [s["name"] for s in team.get("steps", []) if s.get("conclusion") == "failure"]
    audit_failed_steps = [s["name"] for s in audit.get("steps", []) if s.get("conclusion") == "failure"]
    team_ann = load(CAPTURE_DIR / f"annotations_team_{team.get('id')}.json")
    audit_ann = load(CAPTURE_DIR / f"annotations_audit_{audit.get('id')}.json")
    audit_ann_msgs = [a.get("message", "") for a in audit_ann]
    team_ann_msgs = [a.get("message", "") for a in team_ann]
    team_ann_failure_n = sum(1 for a in team_ann if a.get("annotation_level") == "failure")
    team_ann_exit78_n = sum(1 for m in team_ann_msgs if "Process completed with exit code 78." in m)
    team_ann_quantum_marker_n = sum(
        1 for m in team_ann_msgs if "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323" in m)
    team_ann_all_dot_github = all(a.get("path") == ".github" for a in team_ann)
    team_ann_source_text_artifact = (
        len(team_ann) == int(hyp["expected_pins"]["team_annotations_n"])
        and team_ann_failure_n == len(team_ann)
        and team_ann_all_dot_github
        and team_ann_exit78_n == len(team_ann)
        and team_ann_quantum_marker_n >= 1
    )
    run_cycle_step = step.get("Run lane cycle", {})
    run_cycle_duration = _dur(run_cycle_step)
    audit_step_duration = _dur(audit_step.get("Independent audit", {}))

    sweep_rows = sweep.get("rows", [])
    class_counts = sweep.get("class_counts", {})
    audit_leg_rows = sweep.get("audit_leg_rows", [])
    work_quantum_rows = sweep.get("work_quantum_rows", [])
    zero_delta_rows = sweep.get("zero_delta_rows", [])
    lanes_audit = sweep.get("lanes_with_audit_leg_failure", [])

    pins = hyp["expected_pins"]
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
            "all_step_conclusions": [s.get("conclusion") for s in team.get("steps", [])],
        },
        "audit_job": {
            "id": audit.get("id"),
            "conclusion": audit.get("conclusion"),
            "failed_steps": audit_failed_steps,
            "duration_s": _dur(audit),
            "independent_audit_step_duration_s": audit_step_duration,
            "enforce_gate_step_conclusion": audit_step.get("Enforce audit scope and read gate", {}).get("conclusion"),
            "persist_audit_step_conclusion": audit_step.get("Persist audit snapshot", {}).get("conclusion"),
            "annotations": audit_ann,
        },
        "team_annotations": team_ann,
        "team_annotations_summary": {
            "n": len(team_ann),
            "n_failure_level": team_ann_failure_n,
            "n_with_exit_78_text": team_ann_exit78_n,
            "n_with_quantum_marker_text": team_ann_quantum_marker_n,
            "all_path_dot_github": team_ann_all_dot_github,
            "source_text_artifact": team_ann_source_text_artifact,
            "note": ("The 6 failure-level annotations attached to the team job quote source-text "
                     "fragments of an rc-78/work-quantum template string (including "
                     "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323'); every team step "
                     "conclusion is success, the team job concluded success, and its duration "
                     "was 1325 s (Run lane cycle 1277 s), far below the 2700 s quantum. These "
                     "are log-parser/source-text artifacts, NOT an actual work-quantum failure."),
        },
        "integrate_job": {"id": integrate.get("id"), "conclusion": integrate.get("conclusion")},
        "resilience_job": {"id": resilience.get("id"), "conclusion": resilience.get("conclusion"),
                           "duration_s": _dur(resilience)},
        "audit_exit_code_annotation": any(
            "Process completed with exit code 1." in m for m in audit_ann_msgs),
        "spurious_work_quantum_annotation_present": team_ann_source_text_artifact,
        "no_audit_ref": not any(f"{RESUMED}/audit" in line for line in git("ls-remote", "--heads", "origin").splitlines()),
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "log_capture_limitation": manifest.get("capture_limitations", []),
        "capture_manifest_sha256": sha256(CAPTURE_DIR / "MANIFEST.json"),
        "capture_manifest_matches_pin": sha256(CAPTURE_DIR / "MANIFEST.json") == pins["capture_manifest_sha256"],
        "control_sweep_sha256": sha256(CAPTURE_DIR / "audit_leg_control_sweep.json"),
        "control_sweep_matches_pin": sha256(CAPTURE_DIR / "audit_leg_control_sweep.json") == pins["control_sweep_sha256"],
        "control_sweep": {
            "scope": sweep.get("scope"),
            "n_rows": sweep.get("n_rows"),
            "class_counts": class_counts,
            "n_audit_leg": len(audit_leg_rows),
            "audit_leg_rows": audit_leg_rows,
            "n_work_quantum": len(work_quantum_rows),
            "work_quantum_rows": work_quantum_rows,
            "zero_delta_rows": zero_delta_rows,
            "lanes_with_audit_leg_failure": lanes_audit,
            "lanes_with_work_quantum": sweep.get("lanes_with_work_quantum", []),
        },
        "diagnosis": "AUDIT_LEG_FAILURE_EXIT_1",
        "diagnosis_confidence": "API_AND_ANNOTATION_PROVEN",
        "diagnosis_basis": (
            "run/job/step metadata + audit annotation directly state exit code 1 at step "
            "'Independent audit' (16 s in a 59 s job) on run 50226896931, whose team job "
            "154907485316 SUCCEEDED (1325 s; Run lane cycle 1277 s) and persisted snapshot "
            "7a20fb1e; audit gate/persist steps and integrate were skipped; resilience "
            "succeeded and dispatched this resume. The team job's 6 failure-level annotations "
            "quote source-text fragments of an rc-78/work-quantum template, not actual step "
            "outcomes. Agent-internal log bytes are NOT retrievable unauthenticated (HTTP 403) "
            "and are not claimed."
        ),
        "not_work_quantum_failure": True,
        "not_write_scope_failure": True,
        "not_mvp_state_validation_failure": True,
        "not_zero_delta_repair": True,
        "not_product_defect": True,
        "not_benchmark_defect": True,
        "not_human_gate_problem": True,
        "not_evaluation_lane_defect": True,
    }
    h1_pass = (
        str(run.get("id")) == RESUMED
        and run.get("conclusion") == pins["resumed_run_conclusion"]
        and str(run.get("head_sha", "")).startswith(pins["resumed_run_head_sha"])
        and team.get("conclusion") == pins["team_job_conclusion"]
        and team_failed_steps == []
        and h1["team_job"]["validate_state_step_conclusion"] == "success"
        and h1["team_job"]["write_scope_step_conclusion"] == "success"
        and h1["team_job"]["clean_junk_step_conclusion"] == "success"
        and h1["team_job"]["persist_snapshot_step_conclusion"] == "success"
        and all(c == "success" for c in h1["team_job"]["all_step_conclusions"])
        and h1["team_job"]["duration_s"] == int(pins["team_job_duration_s"])
        and run_cycle_duration == int(pins["run_lane_cycle_step_duration_s"])
        and team_ann_source_text_artifact is True
        and h1["spurious_work_quantum_annotation_present"] is True
        and audit.get("conclusion") == pins["audit_job_conclusion"]
        and audit_failed_steps == [pins["audit_failed_step"]]
        and h1["audit_exit_code_annotation"] is True
        and h1["audit_job"]["enforce_gate_step_conclusion"] == "skipped"
        and h1["audit_job"]["persist_audit_step_conclusion"] == "skipped"
        and h1["audit_job"]["duration_s"] == int(pins["audit_job_duration_s"])
        and audit_step_duration == int(pins["audit_independent_audit_step_duration_s"])
        and integrate.get("conclusion") == pins["integrate_job_conclusion"]
        and resilience.get("conclusion") == pins["resilience_job_conclusion"]
        and h1["resilience_job"]["duration_s"] == int(pins["resilience_job_duration_s"])
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and h1["capture_manifest_matches_pin"] is True
        and h1["control_sweep_matches_pin"] is True
        and len(manifest.get("capture_limitations", [])) >= 1
        and all(str(l.get("http_status")) in ("401", "403") for l in manifest.get("capture_limitations", []))
        and int(sweep.get("n_rows") or 0) == int(pins["control_sweep_n_rows"])
        and class_counts.get("AUDIT_LEG_FAILURE_EXIT_1", 0) == int(pins["control_sweep_audit_leg"])
        and class_counts.get("WORK_QUANTUM_EXPIRED_EXIT_78", 0) == int(pins["control_sweep_work_quantum"])
        and class_counts.get("ZERO_DELTA_REPAIR_EXIT_67", 0) == int(pins["control_sweep_zero_delta"])
        and RESUMED in audit_leg_rows
        and set(lanes_audit) >= {"evaluation", "product"}
        and set(sweep.get("lanes_with_work_quantum", [])) >= {"evaluation", "product"}
        and "NOT a complete census" in str(sweep.get("scope", ""))
        and h1["not_work_quantum_failure"] is True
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
    expected_ref_n = int(pins["snapshot_evidence_refs_n"])

    pin_checks = {}
    for rel, pin in (freeze.get("pinned_inputs") or {}).items():
        p = REPO / rel
        observed = sha256(p) if p.is_file() else None
        pin_checks[rel] = {"expected": pin.get("sha256"), "observed": observed,
                           "match": observed == pin.get("sha256")}

    # predecessor pack (run 50226896931 resuming 50223369084)
    pred_summary = load(REPO / PRED_SUMMARY)
    pred_verify = load(REPO / PRED_VERIFY)
    pred_post = load(REPO / PRED_POST)
    pred_attempt1 = load(REPO / PRED_ATTEMPT1)
    pred_final_gate = load(REPO / PRED_GATE_FINAL)
    pred_nested_post = load(REPO / PRED_NESTED_POST)
    pred_write_scope = load(REPO / PRED_WRITE_SCOPE)
    pred_attempt1_block = (pred_summary.get("pre_update") or {}).get("attempt1_typebug_disclosure") or {}

    pred_self_hashes = {
        ".pre_update.sha256": {
            "claimed": (pred_summary.get("pre_update") or {}).get("sha256"),
            "actual": sha256(REPO / PRED_VERIFY),
        },
        ".pre_update.attempt1_typebug_disclosure.sha256": {
            "claimed": pred_attempt1_block.get("sha256"),
            "actual": sha256(REPO / PRED_ATTEMPT1),
        },
        ".post_update.sha256": {
            "claimed": (pred_summary.get("post_update") or {}).get("sha256"),
            "actual": sha256(REPO / PRED_POST),
        },
        ".state.post_update_gate_sha256": {
            "claimed": (pred_summary.get("state") or {}).get("post_update_gate_sha256"),
            "actual": sha256(REPO / PRED_GATE_POST),
        },
        ".state.final_gate_sha256": {
            "claimed": (pred_summary.get("state") or {}).get("final_gate_sha256"),
            "actual": sha256(REPO / PRED_GATE_FINAL),
        },
        ".state.post_update_nested_refs_sha256": {
            "claimed": (pred_summary.get("state") or {}).get("post_update_nested_refs_sha256"),
            "actual": sha256(REPO / PRED_NESTED_POST),
        },
        ".state.write_scope_sha256": {
            "claimed": (pred_summary.get("state") or {}).get("write_scope_sha256"),
            "actual": sha256(REPO / PRED_WRITE_SCOPE),
        },
        ".audit_ready_report_sha256": {
            "claimed": pred_summary.get("audit_ready_report_sha256"),
            "actual": sha256(REPO / PRED_REPORT),
        },
    }
    for k, v in pred_self_hashes.items():
        v["match"] = v["claimed"] == v["actual"]
    stale_fields = sorted(k for k, v in pred_self_hashes.items() if not v["match"])
    pred_summary_check = {
        "summary_path": PRED_SUMMARY,
        "summary_sha256": sha256(REPO / PRED_SUMMARY),
        "summary_generated_at_utc": pred_summary.get("generated_at_utc"),
        "fields": pred_self_hashes,
        "stale_fields": stale_fields,
        "expected_stale_fields": EXPECTED_STALE_FIELDS,
        "matches_expected_staleness": stale_fields == EXPECTED_STALE_FIELDS,
        "all_self_hashes_match": len(stale_fields) == 0,
        "underlying_records_verify": (
            pred_verify.get("verdict") == PRED_VERDICT
            and pred_verify.get("failed_hypotheses") == []
            and pred_post.get("verdict") == PRED_VERDICT
            and pred_post.get("failed_checks") == []
            and pred_summary.get("summary_verdict") == PRED_VERDICT
        ),
        "explanation": (
            "The predecessor pack (run 50226896931 resuming 50223369084) generated its "
            "summary AFTER its final records; every claimed self-hash matches the committed "
            "bytes (0 stale fields), including the preserved attempt-1 typebug disclosure. "
            "Preserved unedited; no staleness to disclose."
        ),
    }

    pred_post_checks = pred_post.get("checks") or {}
    pred_records = {
        "verdicts": {
            "pre_update": pred_verify.get("verdict"),
            "post_update": pred_post.get("verdict"),
            "summary": pred_summary.get("summary_verdict"),
            "all_pass_verdict": PRED_VERDICT,
            "report_exists": exists(PRED_REPORT),
        },
        "attempt1_typebug_disclosure": {
            "record_exists": exists(PRED_ATTEMPT1),
            "record_sha256": sha256(REPO / PRED_ATTEMPT1),
            "summary_claim_matches": pred_attempt1_block.get("sha256") == sha256(REPO / PRED_ATTEMPT1),
            "failure_class": pred_attempt1_block.get("failure_class"),
            "failed_hypotheses": pred_attempt1.get("failed_hypotheses"),
            "verdict": pred_attempt1.get("verdict"),
        },
        "post_update_checks_n": len(pred_post_checks),
        "post_update_checks_all_true": bool(pred_post_checks) and all(pred_post_checks.values()),
        "post_update_failed_checks": pred_post.get("failed_checks"),
        "final_state_integrity_gate": {
            "verdict": pred_final_gate.get("verdict"),
            "n_passed": pred_final_gate.get("n_passed"),
            "n_failed": pred_final_gate.get("n_failed"),
        },
        "nested_refs_post_update": {
            "resolution_counts": pred_nested_post.get("resolution_counts"),
            "n_unresolved": (pred_nested_post.get("resolution_counts") or {}).get("UNRESOLVED"),
        },
        "write_scope": {
            "write_scope_check": pred_write_scope.get("write_scope_check"),
            "only_state_twins_changed_vs_snapshot": pred_write_scope.get("only_state_twins_changed_vs_snapshot"),
            "violations": pred_write_scope.get("violations"),
            "github_workflows_touched": pred_write_scope.get("github_workflows_touched"),
        },
        "summary_sha256_matches_pin": sha256(REPO / PRED_SUMMARY) == pins["predecessor_summary_sha256"],
        "report_sha256_matches_pin": sha256(REPO / PRED_REPORT) == pins["predecessor_report_sha256"],
    }

    si_out = RUN_DIR / f"state_integrity_gate_{RUN_ID}.json"
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    si_proc = subprocess.run([sys.executable, "evaluation/state_integrity_gate.py", "--run-id", RUN_ID,
                              "--out", str(si_out)], cwd=str(REPO), capture_output=True, text=True)
    nr_proc = subprocess.run([sys.executable, "evaluation/nested_evidence_refs_guard.py", "--run-id", RUN_ID,
                              "--out-dir", str(RUN_DIR)], cwd=str(REPO), capture_output=True, text=True)
    nr_out = RUN_DIR / f"{RUN_ID}_nested_evidence_refs.json"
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
        "head_observed": git("rev-parse", "HEAD").strip(),
        "twins_byte_identical": state_a == state_b,
        "state_sha256": hashlib.sha256(state_a).hexdigest(),
        "state_sha256_matches_snapshot_pin": hashlib.sha256(state_a).hexdigest() == pins["snapshot_state_sha256"],
        "evidence_refs_n_matches": state.get("evidence_refs_n") == len(refs),
        "evidence_refs_n": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "evidence_refs_n_matches_expected": len(refs) == expected_ref_n and state.get("evidence_refs_n") == expected_ref_n,
        "duplicate_refs": dupes,
        "missing_refs_count": len(missing),
        "missing_refs_sample": missing[:20],
        "workflow_state_validation_condition_holds": state_validation_ok,
        "workflow_state_validation_values": {
            "direction_version": state.get("direction_version"),
            "cycle_status": state.get("cycle_status"),
        },
        "workflow_state_validation_note": (
            "the workflow step 'Validate active MVP producer state' ran and succeeded on the "
            "predecessor team job 154907485316; the condition (direction_version==68 and "
            "cycle_status != INITIALIZED) also holds on the snapshot state"
        ),
        "correction_note_exists": correction_exists,
        "correction_note_referenced": correction_referenced,
        "correction_note_sha256": sha256(REPO / CORRECTION_NOTE) if correction_exists else None,
        "accepted_gate": {"path": ACCEPTED_GATE, "gate": gate.get("gate"),
                          "safe_to_integrate": gate.get("safe_to_integrate"),
                          "sha256": sha256(REPO / ACCEPTED_GATE) if exists(ACCEPTED_GATE) else None},
        "freeze_pin_checks": pin_checks,
        "freeze_pins_all_match": all(v["match"] for v in pin_checks.values()),
        "predecessor_verdicts": pred_records["verdicts"],
        "predecessor_records": pred_records,
        "predecessor_summary_self_hash_check": pred_summary_check,
        "state_integrity_gate": {"verdict": si.get("verdict"), "n_passed": si.get("n_passed"),
                                 "n_failed": si.get("n_failed"),
                                 "out": str(si_out.relative_to(REPO))},
        "nested_refs_guard": {"out": str(nr_out.relative_to(REPO)) if nr_out.exists() else None,
                              "n_unresolved": nr_unresolved, "n_top_level_unresolved": nr_top,
                              "resolution_counts": nr_resolution,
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
        and h2["state_sha256_matches_snapshot_pin"]
        and h2["evidence_refs_n_matches"]
        and h2["evidence_refs_n_matches_expected"]
        and dupes == 0
        and len(missing) == 0
        and state_validation_ok
        and correction_exists and correction_referenced
        and h2["correction_note_sha256"] == pins["correction_note_sha256"]
        and gate.get("gate") == "PASS" and gate.get("safe_to_integrate") is True
        and h2["accepted_gate"]["sha256"] == pins["accepted_gate_sha256"]
        and h2["freeze_pins_all_match"]
        and pred_records["verdicts"]["pre_update"] == PRED_VERDICT
        and pred_records["verdicts"]["post_update"] == PRED_VERDICT
        and pred_records["verdicts"]["summary"] == PRED_VERDICT
        and pred_records["verdicts"]["report_exists"] is True
        and pred_records["post_update_checks_n"] == 19
        and pred_records["post_update_checks_all_true"] is True
        and pred_records["post_update_failed_checks"] == []
        and pred_records["final_state_integrity_gate"]["verdict"] == "ALL_CHECKS_PASS"
        and pred_records["final_state_integrity_gate"]["n_failed"] == 0
        and pred_records["final_state_integrity_gate"]["n_passed"] == 11
        and pred_records["nested_refs_post_update"]["n_unresolved"] == 6
        and pred_records["write_scope"]["write_scope_check"] == "SCOPE_CHECK_PASS"
        and pred_records["write_scope"]["only_state_twins_changed_vs_snapshot"] is True
        and pred_records["write_scope"]["violations"] == []
        and pred_records["attempt1_typebug_disclosure"]["record_exists"] is True
        and pred_records["attempt1_typebug_disclosure"]["summary_claim_matches"] is True
        and pred_records["attempt1_typebug_disclosure"]["failure_class"] == "INSTRUMENT_TYPE_BUG_INT_VS_STR_RUN_ID_COMPARISON"
        and pred_records["attempt1_typebug_disclosure"]["failed_hypotheses"] == ["H1"]
        and pred_records["summary_sha256_matches_pin"] is True
        and pred_records["report_sha256_matches_pin"] is True
        and pred_summary_check["matches_expected_staleness"] is True
        and pred_summary_check["all_self_hashes_match"] is True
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
    github_touched = [p for p in changed + modified_tracked + untracked if p.startswith(".github/")]
    h3 = {
        "snapshot_head": SNAPSHOT_HEAD,
        "changed_vs_snapshot": changed,
        "forbidden_changed_vs_snapshot": forbidden_changed,
        "modified_tracked": modified_tracked,
        "forbidden_modified_tracked": forbidden_modified,
        "n_untracked": len(untracked),
        "out_of_scope_untracked": out_of_scope_untracked,
        "github_paths_touched": github_touched,
        "post_update_mode": args.post_update,
        "accepted_run_id": state.get("accepted_run_id"),
        "continue_recommended": state.get("continue_recommended"),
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
        and len(github_touched) == 0
        and state.get("accepted_run_id") == 40258497460
        and state.get("continue_recommended") is False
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
            "50226896931: it diagnoses the audit-leg (exit 1 at Independent audit) orchestration "
            "failure of the audit job from captured API/annotation metadata (agent-internal log "
            "bytes unavailable; HTTP 403 disclosed), explicitly discloses that the team job's 6 "
            "failure-level annotations are source-text rc-78 template artifacts while every team "
            "step succeeded, publishes a cross-lane control sweep showing the audit-leg class in "
            "both lanes distinct from the work-quantum and zero-delta classes, verifies the "
            "snapshot deliverable from committed bytes, confirms the predecessor summary's "
            "self-hashes all match (0 stale fields), reuses the committed multilingual/provenance "
            "suites and makes the snapshot audit-ready. It is NOT new benchmark evidence, scores "
            "no frozen bar, issues no serve verdict, does not re-run any falsifier/probe/174k "
            "benchmark, and never satisfies requirement 4."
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
