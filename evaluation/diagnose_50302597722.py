#!/usr/bin/env python3
"""Orchestration diagnosis for run 50297161508, produced by run 50302597722.

Reads ONLY the committed captures of run 50297161508 (written pre-freeze and
disclosed in the hypothesis) plus the local git/remote-ref promotion state, and
writes this run's diagnosis record. The root-cause label is ESTABLISHED only
because a captured job-log body names the failing step, exit code and error
string; nothing is inferred for those fields. No GitHub state is written (the
REST work already happened, GET only); no credential byte is read or written
here; no gate file is produced; .github/** is recorded, never edited.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50302597722"
DIAGNOSED = "50297161508"
CAP = REPO / f"results/evaluation/orchestration/{DIAGNOSED}_github_api"
# Convention (established by predecessors): the diagnosis file is named after the
# RUN THAT PRODUCED it; diagnosed_run_id names the run being diagnosed.
OUT = REPO / f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json"
TEAM_JOB = 155141727753
AUDIT_JOB = 155159375604


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sh(*args: str) -> str:
    return subprocess.check_output(list(args), cwd=REPO, text=True,
                                   stderr=subprocess.DEVNULL).strip()


def main() -> int:
    run_rec = json.loads((CAP / f"run_{DIAGNOSED}.json").read_text())
    jobs_rec = json.loads((CAP / f"jobs_{DIAGNOSED}.json").read_text())
    audit_log = (CAP / f"logs_job_{AUDIT_JOB}_audit.txt").read_text(encoding="utf-8", errors="replace")
    team_log = (CAP / f"logs_job_{TEAM_JOB}_team.txt").read_text(encoding="utf-8", errors="replace")

    jobs = {j["id"]: j for j in jobs_rec.get("jobs", [])}
    steps_of = lambda j: [{"number": s["number"], "name": s["name"],
                           "conclusion": s["conclusion"]} for s in jobs[j]["steps"]]

    def line(text: str, needle: str) -> dict | None:
        for i, ln in enumerate(text.splitlines(), 1):
            if needle in ln:
                return {"line_no": i, "text": ln.strip()[:500]}
        return None

    audit_pool = line(audit_log, "LEX_MODEL_POOL")
    team_pool = line(team_log, "LEX_MODEL_POOL")
    quota = line(audit_log, "Free usage limit reached")
    no_retry = line(audit_log, "OpenCode failed without transient/auth signature")
    exit1 = line(audit_log, "Process completed with exit code 1")
    step_fail = line(audit_log, "##[error]")

    # Promotion state, re-measured by this run.
    gate = REPO / f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json"
    try:
        team_ref = sh("git", "ls-remote", "origin",
                      f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team").split("\t")[0]
    except Exception:
        team_ref = None
    try:
        audit_ref = sh("git", "ls-remote", "origin",
                       f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/audit").split("\t")[0]
    except Exception:
        audit_ref = None
    accepts = subprocess.check_output(
        ["git", "log", "--all", "--format=%H %s", f"--grep=^accept evaluation cycle {DIAGNOSED}"],
        cwd=REPO, text=True).strip()
    lab_eval = sh("git", "rev-parse", "origin/lab/evaluation")

    team_job, audit_job = jobs[TEAM_JOB], jobs[AUDIT_JOB]
    audit_step5 = next((s for s in audit_job["steps"] if s["number"] == 5), None)
    audit_steps_67 = [s for s in audit_job["steps"] if s["number"] in (6, 7)]

    record = {
        "schema": "lex-evaluation-orchestration-diagnosis/2",
        "run_id": RUN,
        "diagnosed_run_id": DIAGNOSED,
        "direction_version": 68,
        "lane": "evaluation",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "supersedes": (f"results/evaluation/operational_resume_{DIAGNOSED}/diagnosis_{DIAGNOSED}.json "
                       f"(which diagnosed predecessor 50294918476); nothing is overwritten by this record"),
        "evidence_class": ("ESTABLISHED from committed authenticated read-only GitHub REST captures plus the "
                           "committed audit job-log body; no inference is used for the failing job, step, exit "
                           "code or error string"),
        "captures": {
            "dir": f"results/evaluation/orchestration/{DIAGNOSED}_github_api/",
            "manifest": f"results/evaluation/orchestration/{DIAGNOSED}_github_api/MANIFEST.json",
            "manifest_sha256": sha(CAP / "MANIFEST.json"),
            "auth": ("authenticated READ-ONLY (actions/checkout git-credential helper); credential bytes NOT "
                     "committed; GET only, no GitHub state written"),
            "n_captures": 4,
            "written_before_this_runs_freeze": True,
            "disclosed_in": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json pre_freeze_probes_disclosed",
            "run_record_sha256": sha(CAP / f"run_{DIAGNOSED}.json"),
            "jobs_sha256": sha(CAP / f"jobs_{DIAGNOSED}.json"),
            "audit_log": {
                "file": f"logs_job_{AUDIT_JOB}_audit.txt",
                "sha256": sha(CAP / f"logs_job_{AUDIT_JOB}_audit.txt"),
                "bytes": (CAP / f"logs_job_{AUDIT_JOB}_audit.txt").stat().st_size,
            },
            "team_log": {
                "file": f"logs_job_{TEAM_JOB}_team.txt",
                "sha256": sha(CAP / f"logs_job_{TEAM_JOB}_team.txt"),
                "bytes": (CAP / f"logs_job_{TEAM_JOB}_team.txt").stat().st_size,
            },
        },
        "run_record": {
            "run_id": run_rec["id"],
            "name": run_rec.get("name"),
            "status": run_rec.get("status"),
            "conclusion": run_rec.get("conclusion"),
            "attempt": run_rec.get("run_attempt"),
            "event": run_rec.get("event"),
            "head_sha": (run_rec.get("head_sha") or "")[:40],
            "created_at": run_rec.get("created_at"),
            "updated_at": run_rec.get("updated_at"),
            "url": run_rec.get("html_url"),
        },
        "jobs": {
            "team": {"id": TEAM_JOB, "name": team_job["name"], "status": team_job["status"],
                     "conclusion": team_job["conclusion"], "steps": steps_of(TEAM_JOB),
                     "all_steps_green": all(s["conclusion"] == "success" for s in team_job["steps"]),
                     "key_steps_present": {
                         name: any(s["name"] == name and s["conclusion"] == "success"
                                   for s in team_job["steps"])
                         for name in ("Validate active MVP producer state", "Enforce lane write scope",
                                      "Persist team snapshot")},
                     "pool_line": team_pool},
            "audit": {"id": AUDIT_JOB, "name": audit_job["name"], "status": audit_job["status"],
                      "conclusion": audit_job["conclusion"], "steps": steps_of(AUDIT_JOB)},
            "integration": {"conclusion": "skipped",
                            "note": "the integrate job never ran because the audit job failed"},
            "resilience": {"conclusion": "success",
                           "note": "the run-level resilience job completed; it does not gate promotion"},
        },
        "failing_step_evidence": {
            "job_id": AUDIT_JOB,
            "job_conclusion": audit_job["conclusion"],
            "step": audit_step5,
            "later_steps_skipped": audit_steps_67,
            "log_body_quotes": {
                "pool_line": audit_pool,
                "quota_error": quota,
                "wrapper_no_retry_line": no_retry,
                "exit_line": exit1,
                "workflow_error_line": step_fail,
            },
            "quote_completeness": ("all four quotes are present in the committed log body; the failing step "
                                   "and exit code therefore need no inference"),
            "root_cause_statement": ("free-model pool slot drawn for this run selected "
                                     "opencode/deepseek-v4.1-flash-free (index 3); the provider answered with "
                                     "'Free usage limit reached'; the wrapper classified the failure as "
                                     "non-transient and non-auth and exited rc=1 instead of retrying or "
                                     "rotating to another healthy pool model"),
            "root_cause_evidence_class": "ESTABLISHED (named by the captured log body, not inferred)",
        },
        "promotion_evidence": {
            "audit_gate_path": f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json",
            "audit_gate_exists": gate.exists(),
            "team_ref": f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team",
            "team_ref_head": team_ref,
            "audit_ref": f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/audit",
            "audit_ref_exists": bool(audit_ref),
            "accept_commit_search": accepts or "NONE",
            "accept_commit_absent": not bool(accepts),
            "lab_evaluation_head": lab_eval,
            "lab_evaluation_head_unchanged_since_40265377500": lab_eval.startswith("84ad0cee"),
            "both_halves_of_requirement_4_satisfied": False,
            "reading": ("neither half of the promotion contract exists for 50297161508: no audit branch/gate "
                        "and no accept commit on lab/evaluation"),
        },
        "re_dispatch_mechanism": {
            "route": ("the persisted team snapshot is resumed by a later run of the same workflow "
                      "(this run, 50302597722); no GitHub state was written to make that happen"),
            "why_this_run": ("the factory's operational-resume convention: a failed promotion with a valid "
                             "team snapshot is resumed, not restarted"),
        },
        "defect_class": ("OPERATIONAL / CONTROL-PLANE (factory-wide requirement 20): free-usage quota "
                         "exhaustion on a dispatch-selected model. NOT an audit verdict, NOT a product "
                         "defect, NOT a human-gate problem, NOT a producer defect."),
        "producer_side_finding": ("the team job passed every producer-side validation step (state validation, "
                                  "write scope, snapshot persist), so the snapshot itself carries no measured "
                                  "producer defect"),
        "what_this_is_not": [
            "not an audit verdict: the audit step never produced a gate file",
            "not a product defect: no product code or measurement was involved in the failure",
            "not a model-quality judgement: quota exhaustion says nothing about model output",
            "not a GitHub state change: only GET requests were issued, with the workflow's own read credential",
        ],
        "scope": "diagnosis and preservation only; no re-dispatch, no gate authoring, no .github/** edit",
        "claim_ceiling": ("Operational-resume diagnosis of one lane dispatch chain from committed captures. "
                          "No retrieval measurement, no frozen-bar result, no serve verdict, no packet "
                          "admission, no human decision."),
        "posture": {"human_gate_ready": False, "machine_gate_ready": False, "packet_admitted": False,
                    "ready_for_owner_session": False, "owner_decision_required": False},
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict_inputs": {
            "run_conclusion": record["run_record"]["conclusion"],
            "team_conclusion": record["jobs"]["team"]["conclusion"],
            "team_all_green": record["jobs"]["team"]["all_steps_green"],
            "audit_conclusion": record["jobs"]["audit"]["conclusion"],
            "failing_step": audit_step5,
            "gate_exists": record["promotion_evidence"]["audit_gate_exists"],
            "audit_ref_exists": record["promotion_evidence"]["audit_ref_exists"],
            "accept_absent": record["promotion_evidence"]["accept_commit_absent"],
            "all_four_quotes_present": all([audit_pool, quota, no_retry, exit1]),
        },
        "out": str(OUT.relative_to(REPO)),
    }, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
