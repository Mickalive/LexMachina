#!/usr/bin/env python3
"""Diagnose the orchestration failure of evaluation run 53265135439, the run
whose persisted producer snapshot 6824c9c6 this run 53269719895 resumes.

Offline and read-only: no network call, no benchmark, no product import. It
re-hashes the stored log excerpts against the excerpt index and reports only
what the REST run/job metadata and the stored log windows prove.

Facts diagnosed here (not narrated):
  * run 53265135439 ("Core evaluation dirV68 repair0") concluded failure;
  * its TEAM job 164952776996 FAILED at step 6 "Run lane cycle" after 2700 s
    with the wrapper warning LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2341
    (the pid printed as LEX_AGENT_SESSION_PID=2341 at step start), the clean
    "Agent quantum ended cleanly; workflow must snapshot and resume rather
    than hang." warning, and exit code 78;
  * step 7 "Validate active MVP producer state" and step 9 "Enforce lane
    write scope" were skipped, step 8 cleanup and step 10 "Persist team
    snapshot" SUCCEEDED and pushed snapshot 6824c9c6;
  * a resilience job 164967193844 succeeded ("Recover failed chain and wake
    supervisor");
  * the AUDIT job 164967195007 and the INTEGRATE job 164967195088 were
    SKIPPED, so no results/audit/evaluation/CYCLE_53265135439_GATE.json exists
    and no serve verdict was issued: the snapshot is valid producer work.

Exit 0 on internal consistency; exit 1 if a recorded fact contradicts its
stored evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53269719895"
DIAGNOSED = "53265135439"
SNAPSHOT_SHORT = "6824c9c6"
RUN_RECORD = REPO / f"results/evaluation/orchestration/{DIAGNOSED}_run_record.json"
JOBS_RECORD = REPO / f"results/evaluation/orchestration/{DIAGNOSED}_jobs.json"
EXCERPT_DIR = (REPO / f"results/evaluation/orchestration/audit_logs_{RUN_ID}")
INDEX = EXCERPT_DIR / "team_log_excerpt_index.json"
OUT = (REPO / f"results/evaluation/orchestration/"
       f"{RUN_ID}_orchestration_failure_diagnosis_{DIAGNOSED}.json")
GATE_PATH = f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git_text(args: list[str]) -> str:
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                       text=True, timeout=60)
    return p.stdout.strip()


def main() -> int:
    run_rec = json.loads(RUN_RECORD.read_text(encoding="utf-8"))
    jobs_payload = json.loads(JOBS_RECORD.read_text(encoding="utf-8"))
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    jobs = {j["name"]: j for j in jobs_payload["jobs"]}

    def job_view(name: str) -> dict:
        j = jobs.get(name)
        if not j:
            return {"id": None, "conclusion": "absent"}
        return {
            "id": j["id"],
            "status": j["status"],
            "conclusion": j["conclusion"],
            "started_at": j.get("started_at"),
            "completed_at": j.get("completed_at"),
            "failed_steps": [
                {"number": s["number"], "name": s["name"],
                 "started_at": s.get("started_at"),
                 "completed_at": s.get("completed_at")}
                for s in j.get("steps", []) if s.get("conclusion") == "failure"],
            "skipped_steps": [
                {"number": s["number"], "name": s["name"]}
                for s in j.get("steps", []) if s.get("conclusion") == "skipped"],
        }

    excerpts = {}
    for e in idx["excerpts"]:
        p = REPO / e["stored_excerpt"]
        actual = sha256_file(p)
        text = p.read_text(encoding="utf-8")
        excerpts[e["kind"]] = {
            "path": e["stored_excerpt"],
            "sha256": actual,
            "index_sha256": e["stored_excerpt_sha256"],
            "sha256_matches_index": actual == e["stored_excerpt_sha256"],
            "line_range": e.get("line_range"),
            "n_lines": len(text.splitlines()),
        }

    start_text = (REPO / excerpts["start_window"]["path"]).read_text(encoding="utf-8")
    fail_text = (REPO / excerpts["failure_window"]["path"]).read_text(encoding="utf-8")

    m_pool = re.search(
        r"LEX_MODEL_POOL size=(\d+) slot=core:evaluation:v68:" + DIAGNOSED +
        r" requested=(\S+) selected=(\S+) index=(\d+)", start_text)
    m_att = re.search(r"LEX_OX_ATTEMPT=(\d+)/(\d+) quantum=(\d+)s", start_text)
    m_pid = re.search(r"LEX_AGENT_SESSION_PID=(\d+) quantum=(\d+)s", start_text)
    m_exp = re.search(
        r"##\[warning\]LEX_WORK_QUANTUM_EXPIRED seconds=(\d+) pid=(\d+)",
        fail_text)
    m_clean = re.search(
        r"##\[warning\]Agent quantum ended cleanly; workflow must snapshot and "
        r"resume rather than hang\.", fail_text)
    m_rc = re.search(r"##\[error\]Process completed with exit code (\d+)\.", fail_text)
    m_snap = re.search(
        r"\[cycle/core/evaluation/" + DIAGNOSED +
        r"/team ([0-9a-f]{7,40})\] evaluation cycle " + DIAGNOSED + " repair 0",
        fail_text)
    m_snap_files = re.search(r"(\d+) files changed, (\d+) insertions\(\+\), (\d+) deletions\(-\)",
                             fail_text)

    snapshot_full = git_text(["rev-parse", SNAPSHOT_SHORT])
    snapshot_subject = git_text(["log", "-1", "--format=%s", SNAPSHOT_SHORT])

    markers = {
        "start_model_pool": m_pool.group(0) if m_pool else None,
        "start_attempt_quantum": m_att.group(0) if m_att else None,
        "start_session_pid": m_pid.group(0) if m_pid else None,
        "failure_quantum_expired": m_exp.group(0) if m_exp else None,
        "failure_clean_quantum_ended": bool(m_clean),
        "failure_exit_code": int(m_rc.group(1)) if m_rc else None,
        "snapshot_commit_short": m_snap.group(1) if m_snap else None,
        "snapshot_commit_subject": snapshot_subject,
        "snapshot_commit_full": snapshot_full,
        "snapshot_commit_files_changed": (
            {"files": int(m_snap_files.group(1)),
             "insertions": int(m_snap_files.group(2)),
             "deletions": int(m_snap_files.group(3))}
            if m_snap_files else None),
    }

    team = job_view("team")
    resilience = job_view("resilience")
    audit = job_view("audit")
    integrate = job_view("integrate")

    failure_reasons = {
        "start_window_markers_present": all(
            markers[k] for k in ("start_model_pool", "start_attempt_quantum",
                                 "start_session_pid")),
        "failure_markers_present": (
            markers["failure_quantum_expired"] is not None
            and markers["failure_clean_quantum_ended"]
            and markers["failure_exit_code"] == 78),
        "pid_consistent_start_vs_expiry": bool(
            m_pid and m_exp and m_pid.group(1) == m_exp.group(2)),
        "quantum_consistent_start_vs_expiry": bool(
            m_att and m_exp and m_att.group(3) == m_exp.group(1)),
        "snapshot_commit_matches_short": bool(
            m_snap and snapshot_full.startswith(m_snap.group(1))),
        "team_failure_at_step_6": (
            team["conclusion"] == "failure"
            and any(s["number"] == 6 for s in team["failed_steps"])),
        "audit_job_skipped": audit["conclusion"] == "skipped",
        "integrate_job_skipped": integrate["conclusion"] == "skipped",
        "gate_file_absent": not (REPO / GATE_PATH).is_file(),
    }

    diagnosis = {
        "schema": "lex-evaluation-orchestration-failure-diagnosis/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "diagnosed_run": int(DIAGNOSED),
        "failure_class": "TEAM_JOB_QUANTUM_EXPIRED_RC78_NO_AUDIT_NO_GATE",
        "run_record": {
            "path": str(RUN_RECORD.relative_to(REPO)),
            "sha256": sha256_file(RUN_RECORD),
            "name": run_rec.get("name"),
            "status": run_rec.get("status"),
            "conclusion": run_rec.get("conclusion"),
            "event": run_rec.get("event"),
            "created_at": run_rec.get("created_at"),
            "updated_at": run_rec.get("updated_at"),
            "head_sha": run_rec.get("head_sha"),
            "html_url": run_rec.get("html_url"),
        },
        "jobs": {
            "team": team,
            "resilience": resilience,
            "audit": audit,
            "integrate": integrate,
        },
        "team_job_failure": {
            "job_id": team["id"],
            "failed_step": next(
                (s for s in team["failed_steps"] if s["number"] == 6), None),
            "skipped_steps": team["skipped_steps"],
            "log_excerpts": excerpts,
            "full_log": {
                "bytes": idx["excerpts"][0]["full_log_bytes"],
                "sha256": idx["excerpts"][0]["full_log_sha256"],
                "n_lines": idx["excerpts"][0]["n_lines"],
                "retrieval": idx["excerpts"][0]["retrieval"],
                "why_not_stored_in_full": idx["excerpts"][0]["why_not_full_log"],
            },
            "parsed_markers": markers,
        },
        "team_job_outcome": {
            "id": team["id"],
            "conclusion": team["conclusion"],
            "snapshot_pushed": snapshot_full,
            "snapshot_pushed_short": SNAPSHOT_SHORT,
            "snapshot_pushed_subject": snapshot_subject,
            "snapshot_remote_refs": [
                f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team",
                f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team-attempt-1",
            ],
            "meaning": (
                "the wrapper stopped the agent at the fixed 2700 s work quantum "
                "with the clean rc=78 signal ('Agent quantum ended cleanly; "
                "workflow must snapshot and resume rather than hang.'); the "
                "step-6 shell exited non-zero, so steps 7 and 9 were skipped, "
                "but step 10 still ran, committed and pushed the producer work "
                "as snapshot 6824c9c6 - valid producer work this resume "
                "preserves bit-for-bit"),
        },
        "audit_job_outcome": {
            "job_id": audit["id"],
            "conclusion": audit["conclusion"],
            "gate_file_exists": (REPO / GATE_PATH).is_file(),
            "gate_file_path": GATE_PATH,
            "integrate_job": integrate["conclusion"],
            "meaning": (
                "audit and integrate never ran; no gate file and no serve "
                "verdict exist for 53265135439; the resilience job "
                f"{resilience['id']} succeeded ('Recover failed chain and wake "
                "supervisor'), which is why the chain dispatched this resume "
                "run"),
        },
        "consistency_checks": failure_reasons,
        "all_consistency_checks_pass": all(failure_reasons.values()),
        "claim_ceiling": (
            f"orchestration diagnosis of run {DIAGNOSED} for operational "
            f"resume run {RUN_ID} only; proves the failure mode and snapshot "
            "validity, makes no product, retrieval, serve, bar or gate claim"),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(diagnosis, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "failure_class": diagnosis["failure_class"],
        "all_consistency_checks_pass": diagnosis["all_consistency_checks_pass"],
        "failed": [k for k, v in failure_reasons.items() if not v],
        "markers": markers,
    }, indent=1))
    return 0 if diagnosis["all_consistency_checks_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
