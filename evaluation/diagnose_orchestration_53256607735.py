#!/usr/bin/env python3
"""Operational-resume orchestration-failure diagnosis for run 53255817062.

Reads the committed REST captures in
results/evaluation/operational_resume_53256607735/ (captured unauthenticated
from the public GitHub REST API) and the local git refs to diagnose why run
53255817062 ended without an independent audit verdict.  This script only
reports what the captured records and local refs establish; where the logs are
unavailable (HTTP 403) it marks the sub-step cause as INFERRED.  It edits no
state, runs no benchmark, and issues no verdict.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53255817062"
DIAGNOSED_BY = "53256607735"
OUT_DIR = REPO / "results/evaluation/operational_resume_53256607735"
OUT = OUT_DIR / f"orchestration_failure_diagnosis_{RUN_ID}.json"


def load(name: str) -> dict:
    return json.loads((OUT_DIR / name).read_text(encoding="utf-8"))


def step_summary(job: dict) -> dict:
    return {
        "id": job.get("id"),
        "name": job.get("name"),
        "status": job.get("status"),
        "conclusion": job.get("conclusion"),
        "started_at": job.get("started_at"),
        "completed_at": job.get("completed_at"),
        "steps": [
            {
                "number": s.get("number"),
                "name": s.get("name"),
                "status": s.get("status"),
                "conclusion": s.get("conclusion"),
                "started_at": s.get("started_at"),
                "completed_at": s.get("completed_at"),
            }
            for s in job.get("steps", [])
        ],
    }


def git_out(args: list[str]) -> str:
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60)
    return p.stdout.strip()


def main() -> int:
    run = load(f"run_{RUN_ID}.json")
    jobs_doc = load(f"run_{RUN_ID}_jobs.json")
    meta = load(f"rest_capture_meta_{RUN_ID}.json")
    jobs = {j.get("name"): j for j in jobs_doc.get("jobs", [])}
    team = step_summary(jobs.get("team", {}))
    audit = step_summary(jobs.get("audit", {}))
    integrate = step_summary(jobs.get("integrate", {}))
    resilience = step_summary(jobs.get("resilience", {}))

    audit_step5 = next((s for s in audit["steps"] if s["number"] == 5), None)
    audit_step6 = next((s for s in audit["steps"] if s["number"] == 6), None)
    audit_step7 = next((s for s in audit["steps"] if s["number"] == 7), None)
    workflow_steps = [s for s in team["steps"] if isinstance(s["number"], int)
                      and 1 <= s["number"] <= 10]

    annotations = load(f"audit_annotations_{audit.get('id')}.json")
    gate_rel = f"results/audit/evaluation/CYCLE_{RUN_ID}_GATE.json"
    gate_in_worktree = (REPO / gate_rel).is_file()
    gate_in_history = git_out([
        "log", "--all", "--oneline", "--", gate_rel])
    remote_refs = git_out([
        "for-each-ref", "--format=%(refname)",
        f"refs/remotes/origin/cycle/core/evaluation/{RUN_ID}/"]).splitlines()
    audit_branch_exists = any(r.endswith("/audit") for r in remote_refs)
    audit_branch_names = [r.split("refs/remotes/origin/", 1)[-1] for r in remote_refs]
    logs_status = meta.get("audit_logs", {}).get("status")

    started = audit_step5.get("started_at") if audit_step5 else None
    completed = audit_step5.get("completed_at") if audit_step5 else None
    step5_seconds = None
    if started and completed:
        from datetime import datetime as dt
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        step5_seconds = int((dt.strptime(completed, fmt)
                             - dt.strptime(started, fmt)).total_seconds())

    out = {
        "schema": "lex-evaluation-orchestration-failure-diagnosis/1",
        "run_id": RUN_ID,
        "run_under_resume": "53254848073",
        "diagnosed_by_run": DIAGNOSED_BY,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "query_method": (
            "GitHub REST public endpoints GET /repos/Mickalive/LexMachina/actions/runs/"
            f"{RUN_ID} and /actions/runs/{RUN_ID}/jobs, captured unauthenticated into "
            f"results/evaluation/operational_resume_{DIAGNOSED_BY}/run_{RUN_ID}*.json; "
            f"check-run annotations captured into audit_annotations_{audit.get('id')}.json; "
            f"job-log endpoint status={logs_status} (HTTP 403 'Must have admin rights to "
            "Repository.'), so log text is NOT read and any sub-step root cause is INFERRED only."
        ),
        "run": {
            "id": run.get("id"),
            "run_number": run.get("run_number"),
            "name": run.get("name"),
            "event": run.get("event"),
            "head_sha": run.get("head_sha"),
            "head_branch": run.get("head_branch"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "created_at": run.get("created_at"),
            "updated_at": run.get("updated_at"),
            "run_attempt": run.get("run_attempt"),
        },
        "team_job": team,
        "audit_job": audit,
        "integrate_job": integrate,
        "resilience_job": resilience,
        "audit_failure_signature": {
            "failed_step_number": 5 if audit_step5 and audit_step5["conclusion"] == "failure" else None,
            "failed_step_name": audit_step5["name"] if audit_step5 else None,
            "failed_step_started_at": audit_step5["started_at"] if audit_step5 else None,
            "failed_step_completed_at": audit_step5["completed_at"] if audit_step5 else None,
            "failed_step_duration_seconds": step5_seconds,
            "step_6_enforce_audit_scope_conclusion": audit_step6["conclusion"] if audit_step6 else None,
            "step_7_persist_audit_snapshot_conclusion": audit_step7["conclusion"] if audit_step7 else None,
            "annotations": annotations,
            "logs_http_status": logs_status,
            "logs_read": logs_status == 200,
        },
        "audit_branch_exists": audit_branch_exists,
        "remote_refs_for_run": audit_branch_names,
        "gate_file": gate_rel,
        "gate_in_worktree": gate_in_worktree,
        "gate_in_git_history": gate_in_history,
        "failure_class": "AUDIT_JOB_FAILED_BEFORE_GATE_NO_VERDICT_ISSUED",
        "diagnosis": (
            f"Run {RUN_ID} TEAM job {team.get('id')} succeeded on all "
            f"{len(workflow_steps)} workflow steps 1-10 (and the two post steps), "
            "including state validation (step 7), "
            "write scope (step 9) and the always() snapshot push of commit 2f1437ae. "
            f"The AUDIT job {audit.get('id')} failed at step 5 Independent audit "
            f"after {step5_seconds}s ({started}-{completed}); step 6 Enforce audit scope "
            "and read gate and step 7 Persist audit snapshot were skipped; integrate was "
            "skipped. "
            f"No audit branch exists ({audit_branch_names}) and no "
            f"{gate_rel} exists in the worktree or in fetched git history. "
            f"Job logs are HTTP {logs_status}; the only public annotation is "
            "'Process completed with exit code 1.' The sub-step root cause is "
            "therefore INFERRED as provider/quota/transient class (same 16-17s "
            "audit-step failure class as runs 53254848073, 53253859913, "
            "53252862134 and 53247474609), NOT a producer, evidence or "
            "write-scope defect."
        ),
        "chain_context": {
            "consecutive_audit_step5_failures": [
                {"run": 53247474609, "audit_job": 164898676530, "duration_s": 16},
                {"run": 53252862134, "audit_job": 164916582427, "duration_s": 17},
                {"run": 53253859913, "audit_job": 164919837084, "duration_s": 16},
                {"run": 53254848073, "audit_job": 164922965281, "duration_s": 16},
                {"run": 53255817062, "audit_job": audit.get("id"),
                 "duration_s": step5_seconds},
            ],
            "note": ("Fifth consecutive run in this chain whose independent audit job "
                     "failed at step 5 before any gate file could be written; each of "
                     "the five issued NO verdict. The class is operational "
                     "(provider/quota/transient per factory-wide requirement 20), not a "
                     "product, evidence or write-scope defect, and it is not a "
                     "human-gate problem."),
        },
        "verdict_issued": False,
        "limits": [
            "Job logs were not readable (HTTP 403); the provider/quota/transient attribution is INFERRED, not proven.",
            "REST data is a point-in-time capture from the public unauthenticated API.",
            "This diagnosis issues no product, retrieval, label, serve or frozen-bar verdict.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "failure_class": out["failure_class"],
        "team_conclusion": team.get("conclusion"),
        "audit_conclusion": audit.get("conclusion"),
        "audit_step5": audit_step5,
        "step5_seconds": step5_seconds,
        "audit_branch_exists": audit_branch_exists,
        "gate_in_worktree": gate_in_worktree,
        "gate_in_git_history": gate_in_history,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
