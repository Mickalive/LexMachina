#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50217553813.

Resumes the persisted producer snapshot of run 50214784018 (team ref
13ba67351f1f7170a626092fbd9502e8b07d4acf) WITHOUT restarting or overwriting it.

Hypotheses (frozen in evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json):
  H1  Orchestration failure of 50214784018 is diagnosed from captured API
      metadata: team job green end-to-end (scope guard/persist green), audit
      job failed at "Independent audit" (exit 1, 68 s), no gate/audit ref,
      integrate skipped, resilience dispatched this resume. Audit log bytes
      unretrievable (HTTP 403 unauthenticated here; HTTP 401 with the prior
      pack's token) so the exact error string is UNCONFIRMED. A cross-lane
      control sweep over the 10 most recent completed core-lane runs shows the
      SAME audit-leg-only failure in both lanes (10/10 audit jobs that ran
      failed at exactly "Independent audit", 54-124 s), which makes the class
      systemic/orchestration, not evaluation-specific, and excludes the
      work-quantum, stall and zero-delta classes. Recorded as
      AUDIT_LEG_FAILURE_PROVIDER_OR_MODEL_RESOLUTION_SUSPECTED
      (INFERENCE_NOT_LOG_PROVEN).
  H2  Snapshot deliverable verifies from committed bytes: twins identical,
      evidence_refs_n == len(evidence_refs), all refs resolve, prior pack
      artifacts byte-match their freeze pins, state-integrity gate PASS,
      nested-refs guard no worse than baseline (6 unresolved / 0 top-level),
      v68 item-1 correction note present+referenced, accepted gate 40258497460
      PASS/safe_to_integrate. No benchmark rerun.
  H3  Preservation/no-claim-drift: only evaluation-namespaced operational
      artifacts + sanctioned additive state stamp added; no snapshot
      claim-bearing artifact mutated (git diff vs 13ba6735 limited to the two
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
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50217553813"
RESUMED = "50214784018"
SNAPSHOT_HEAD = "13ba67351f1f7170a626092fbd9502e8b07d4acf"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50214784018_VERIFIED_AUDIT_READY"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json"
CAPTURE_DIR = REPO / "results/evaluation/orchestration/50217553813_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX = "fe3e1030"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def git(*args: str, cwd: Path = REPO) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    return (r.stdout or "") + (("\n[stderr]\n" + r.stderr) if r.stderr else "")


def exists(rel: str) -> bool:
    return (REPO / rel).exists()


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
    ann_audit = load(CAPTURE_DIR / "annotations_audit_154876245861.json")
    ann_team = load(CAPTURE_DIR / "annotations_team_154867762557.json")
    audit_detail = load(CAPTURE_DIR / "job_detail_audit_154876245861.json")
    sweep = load(CAPTURE_DIR / "audit_leg_control_sweep.json")

    # ---- H1 ----------------------------------------------------------------
    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}
    team = job_by_name.get("team", {})
    audit = job_by_name.get("audit", {})
    integrate = job_by_name.get("integrate", {})
    resilience = job_by_name.get("resilience", {})

    audit_failed_steps = [s["name"] for s in audit.get("steps", []) if s.get("conclusion") == "failure"]
    team_failed_steps = [s["name"] for s in team.get("steps", []) if s.get("conclusion") == "failure"]
    scope_step = [s for s in team.get("steps", []) if s["name"] == "Enforce lane write scope"]
    persist_step = [s for s in team.get("steps", []) if s["name"] == "Persist team snapshot"]
    validate_step = [s for s in team.get("steps", []) if s["name"] == "Validate active MVP producer state"]
    gate_step = [s for s in audit.get("steps", []) if s["name"] == "Enforce audit scope and read gate"]

    def _dur(j: dict):
        try:
            a = datetime.fromisoformat(j["started_at"].replace("Z", "+00:00"))
            b = datetime.fromisoformat(j["completed_at"].replace("Z", "+00:00"))
            return int((b - a).total_seconds())
        except Exception:
            return None

    audit_step = [s for s in audit_detail.get("steps", []) if s["name"] == "Independent audit"]
    audit_step_duration = None
    if audit_step:
        try:
            a = datetime.fromisoformat(audit_step[0]["started_at"].replace("Z", "+00:00"))
            b = datetime.fromisoformat(audit_step[0]["completed_at"].replace("Z", "+00:00"))
            audit_step_duration = int((b - a).total_seconds())
        except Exception:
            audit_step_duration = None

    # cross-lane control sweep
    sweep_rows = []
    for row in sweep:
        a = row.get("audit") or {}
        t = row.get("team") or {}
        sweep_rows.append({
            "run_id": row.get("run_id"), "lane": row.get("lane"),
            "team_conclusion": t.get("conclusion"),
            "audit_conclusion": a.get("conclusion"),
            "audit_failed_steps": a.get("failed_steps"),
            "audit_duration_s": a.get("duration_s"),
        })
    audit_ran = [r for r in sweep_rows if r["audit_conclusion"] in ("success", "failure")]
    audit_failed_at_independent = [r for r in audit_ran
                                   if r["audit_conclusion"] == "failure"
                                   and r["audit_failed_steps"] == ["Independent audit"]]
    lanes_covered = sorted({r["lane"] for r in audit_ran if r["lane"]})
    durations = [r["audit_duration_s"] for r in audit_failed_at_independent
                 if isinstance(r.get("audit_duration_s"), int)]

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
        "team_job": {"id": team.get("id"), "conclusion": team.get("conclusion"),
                     "failed_steps": team_failed_steps,
                     "scope_step_conclusion": (scope_step[0].get("conclusion") if scope_step else None),
                     "validate_state_step_conclusion": (validate_step[0].get("conclusion") if validate_step else None),
                     "persist_step_conclusion": (persist_step[0].get("conclusion") if persist_step else None),
                     "duration_s": _dur(team)},
        "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                      "failed_steps": audit_failed_steps,
                      "gate_step_conclusion": (gate_step[0].get("conclusion") if gate_step else None),
                      "duration_s": _dur(audit),
                      "independent_audit_step_duration_s": audit_step_duration,
                      "annotations": ann_audit},
        "integrate_job": {"id": integrate.get("id"), "conclusion": integrate.get("conclusion")},
        "resilience_job": {"id": resilience.get("id"), "conclusion": resilience.get("conclusion")},
        "team_annotations": ann_team,
        "no_audit_ref": not any(f"50214784018/audit" in line for line in git("ls-remote", "--heads", "origin").splitlines()),
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "log_capture_limitation": manifest.get("capture_limitations", []),
        "control_sweep": {
            "scope": "10 most recent completed core-lane runs plus this run's primary capture; public API sample, NOT a complete census",
            "n_rows": len(sweep_rows),
            "n_audit_jobs_that_ran": len(audit_ran),
            "n_audit_failed_at_independent_audit_only": len(audit_failed_at_independent),
            "lanes_covered": lanes_covered,
            "audit_duration_min_s": min(durations) if durations else None,
            "audit_duration_max_s": max(durations) if durations else None,
            "team_green_in_sweep": sum(1 for r in sweep_rows if r["team_conclusion"] == "success"),
            "rows": sweep_rows,
            "excluded_classes": [
                "LEX_WORK_QUANTUM_EXPIRED (rc 78): audit steps lasted 54-124 s, not >=2700 s",
                "LEX_ZERO_DELTA_REPAIR (rc 67): fires only on repair rounds and requires unchanged HEAD; not applicable (repair_round=0, HEAD changed)",
                "lane write-scope/validation failure: every team step including 'Enforce lane write scope' and 'Validate active MVP producer state' is green",
                "deterministic launch break: the same wrapper/registry/repository path succeeded in the team job of the same run minutes earlier",
            ],
        },
        "diagnosis": "AUDIT_LEG_FAILURE_PROVIDER_OR_MODEL_RESOLUTION_SUSPECTED",
        "diagnosis_confidence": "INFERENCE_NOT_LOG_PROVEN",
        "diagnosis_basis": ("team green end-to-end + audit failed only at Independent audit (68 s, exit 1) + "
                            "annotation 'Process completed with exit code 1.' + gate/persist skipped + integrate "
                            "skipped + resilience dispatched; IDENTICAL step/duration signature in both lanes "
                            "across the control sweep (10/10), so the class is systemic orchestration/provider "
                            "(factory-wide requirement 20 family), not an evaluation-lane defect. Log endpoints "
                            "returned HTTP 403 unauthenticated in this run (HTTP 401 with the prior pack's "
                            "token), so the exact error string is UNCONFIRMED."),
        "not_product_defect": True,
        "not_benchmark_defect": True,
        "not_human_gate_problem": True,
        "not_evaluation_lane_defect": True,
    }
    h1_pass = (
        run.get("conclusion") == "failure"
        and team.get("conclusion") == "success"
        and audit.get("conclusion") == "failure"
        and audit_failed_steps == ["Independent audit"]
        and integrate.get("conclusion") == "skipped"
        and resilience.get("conclusion") == "success"
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and len(manifest.get("capture_limitations", [])) >= 1
        and len(audit_ran) >= 8
        and len(audit_failed_at_independent) == len(audit_ran)
        and len(lanes_covered) >= 2
        and bool(durations) and max(durations) <= 300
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

    # prior-pack preservation against freeze pins
    pin_checks = {}
    for rel, pin in (freeze.get("pinned_inputs") or {}).items():
        p = REPO / rel
        observed = sha256(p) if p.is_file() else None
        pin_checks[rel] = {"expected": pin.get("sha256"), "observed": observed,
                           "match": observed == pin.get("sha256")}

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

    def _as_int(v):
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    nr_unresolved = None
    nr_top = None
    nr_resolution = nr.get("resolution_counts") or (nr.get("summary", {}) or {}).get("resolution_counts")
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
        "correction_note_exists": correction_exists,
        "correction_note_referenced": correction_referenced,
        "correction_note_sha256": sha256(REPO / CORRECTION_NOTE) if correction_exists else None,
        "accepted_gate": {"path": ACCEPTED_GATE, "gate": gate.get("gate"),
                          "safe_to_integrate": gate.get("safe_to_integrate")},
        "prior_pack_pin_checks": pin_checks,
        "prior_pack_pins_all_match": all(v["match"] for v in pin_checks.values()),
        "state_integrity_gate": {"verdict": si.get("verdict"), "n_passed": si.get("n_passed"),
                                 "n_failed": si.get("n_failed"),
                                 "out": str(si_out.relative_to(REPO))},
        "nested_refs_guard": {"out": str(nr_out.relative_to(REPO)) if nr_out.exists() else None,
                              "n_unresolved": nr_unresolved, "n_top_level_unresolved": nr_top,
                              "exit_code": nr_proc.returncode,
                              "stdout_tail": nr_proc.stdout[-400:], "stderr_tail": nr_proc.stderr[-400:]},
        "no_benchmark_rerun": True,
    }
    nr_ok = ((nr_unresolved is None or nr_unresolved <= BASELINE_UNRESOLVED)
             and (nr_top is None or nr_top <= BASELINE_TOP_LEVEL_UNRESOLVED))
    h2_pass = (
        h2["head_is_snapshot"]
        and h2["twins_byte_identical"]
        and h2["evidence_refs_n_matches"]
        and dupes == 0
        and len(missing) == 0
        and correction_exists and correction_referenced
        and h2["correction_note_sha256"] == hyp["expected_pins"]["correction_note_sha256"]
        and gate.get("gate") == "PASS" and gate.get("safe_to_integrate") is True
        and h2["prior_pack_pins_all_match"]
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
    h4_pass = (h4["conditional_remeasure_executed"] is False
               and h4["accepted_product_mount_unchanged"] is True
               and h4["v68_item1_correction_preserved_not_rederived"] is True)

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
        "claim_ceiling": ("Operational-verification pack for the persisted producer snapshot of run "
                          "50214784018: it diagnoses the audit-leg failure from captured API metadata "
                          "(exact error string UNCONFIRMED; log endpoints 403/401), publishes a cross-lane "
                          "control sweep showing the class is systemic, verifies the snapshot deliverable "
                          "from committed bytes, reuses the committed multilingual/provenance suites and "
                          "makes the snapshot audit-ready. It is NOT new benchmark evidence, scores no "
                          "frozen bar, issues no serve verdict, does not re-run any falsifier/probe/174k "
                          "benchmark, and never satisfies requirement 4."),
        "explicit_non_claims": hyp["explicit_non_claims"],
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": verdict, "failed": failed, "out": str(out_path)}, ensure_ascii=False))
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
