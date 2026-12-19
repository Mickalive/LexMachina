#!/usr/bin/env python3
"""Public-REST orchestration capture for operational-resume run 50439579123.

Persists, under results/evaluation/orchestration/:
  * 50438642752_github_api/{MANIFEST.json,run.json,jobs.json,annotations.json}
    - the resumed producer run's orchestration record (team success, audit
      step-5 failure, integrate skipped, resilience success);
  * 50437017118_github_api/{MANIFEST.json,run.json,jobs.json,annotations.json}
    - the run diagnosed by the snapshot's own deliverable, captured fresh so
      that the snapshot's 50437017118 diagnosis/report can be verified against
      public REST;
  * core_lane_audit_leg_census_50439579123/{MANIFEST.json,census24.json,
    core_lane_runs_page50_desc.json} - the frozen sample-boundary census,
    copied byte-for-byte from core_lane_audit_leg_census_50433486525 (NEVER
    re-sampled).

Source is the unauthenticated public GitHub REST API plus read-only
`git ls-remote` ref lookups.  Job logs are HTTP 403 unauthenticated and are
therefore NOT read; any inference about what happened inside a step is
labelled INFERRED in the diagnosis, never established.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
PRIOR = "50437017118"
API = "https://api.github.com/repos/Mickalive/LexMachina"
CENSUS_SRC_DIR = REPO / "results/evaluation/orchestration/core_lane_audit_leg_census_50433486525"
CENSUS_SRC = CENSUS_SRC_DIR / "census24.json"
RUNS_SRC = CENSUS_SRC_DIR / "core_lane_runs_page50_desc.json"


def get(url: str, default=None):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-capture"})
    try:
        with urllib.request.urlopen(req, timeout=60) as f:
            return json.load(f)
    except Exception as exc:  # noqa: BLE001 - record the failure, never mask it
        return default if default is not None else {"error": repr(exc), "url": url}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ls_remote_prefix(run_id: str) -> dict:
    pattern = f"refs/heads/cycle/core/evaluation/{run_id}/*"
    proc = subprocess.run(["git", "ls-remote", "origin", pattern],
                          cwd=REPO, capture_output=True, text=True)
    refs = {}
    for line in proc.stdout.splitlines():
        if "\t" in line:
            sha_part, ref = line.split("\t", 1)
            refs[ref] = sha_part
    return {
        "pattern": pattern,
        "exit_code": proc.returncode,
        "refs": refs,
        "team_ref": f"refs/heads/cycle/core/evaluation/{run_id}/team",
        "team_ref_sha": refs.get(f"refs/heads/cycle/core/evaluation/{run_id}/team"),
        "audit_ref": f"refs/heads/cycle/core/evaluation/{run_id}/audit",
        "audit_branch_exists": f"refs/heads/cycle/core/evaluation/{run_id}/audit" in refs,
    }


def capture(run_id: str, role: str, now: str) -> dict:
    run = get(f"{API}/actions/runs/{run_id}")
    jobs_raw = get(f"{API}/actions/runs/{run_id}/jobs?per_page=50")
    ann_by_job = {}
    for j in jobs_raw.get("jobs", []) if isinstance(jobs_raw, dict) else []:
        ann_by_job[str(j.get("id"))] = get(
            f"{API}/check-runs/{j.get('id')}/annotations", default=[])
    ann_raw = [dict(a, job_id=k) for k, v in ann_by_job.items() if isinstance(v, list)
               for a in v]
    out_dir = REPO / f"results/evaluation/orchestration/{run_id}_github_api"
    out_dir.mkdir(parents=True, exist_ok=True)
    r = run.get("workflow_run", run)
    refs = ls_remote_prefix(run_id)
    manifest = {
        "schema": "lex-evaluation-orchestration-manifest/2",
        "run_id": int(run_id),
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": int(RUN),
        "capture_role": role,
        "captured_at_utc": now,
        "source": "public_github_rest_api_unauthenticated_plus_git_ls_remote",
        "run": {
            "id": r.get("id"),
            "name": r.get("name"),
            "head_branch": r.get("head_branch"),
            "head_sha": r.get("head_sha"),
            "path": r.get("path"),
            "display_title": r.get("display_title"),
            "run_number": r.get("run_number"),
            "event": r.get("event"),
            "status": r.get("status"),
            "conclusion": r.get("conclusion"),
            "workflow_id": r.get("workflow_id"),
            "created_at": r.get("created_at"),
            "updated_at": r.get("updated_at"),
            "run_attempt": r.get("run_attempt"),
            "run_started_at": r.get("run_started_at"),
            "html_url": r.get("html_url"),
        },
        "origin_refs": refs,
        "jobs_total": jobs_raw.get("total_count"),
        "jobs": [
            {
                "id": j.get("id"),
                "name": j.get("name"),
                "status": j.get("status"),
                "conclusion": j.get("conclusion"),
                "started_at": j.get("started_at"),
                "completed_at": j.get("completed_at"),
                "steps": [
                    {
                        "number": s.get("number"),
                        "name": s.get("name"),
                        "conclusion": s.get("conclusion"),
                        "started_at": s.get("started_at"),
                        "completed_at": s.get("completed_at"),
                    }
                    for s in j.get("steps", [])
                ],
            }
            for j in jobs_raw.get("jobs", [])
        ],
        "annotations": [
            {
                "path": a.get("path"),
                "start_line": a.get("start_line"),
                "end_line": a.get("end_line"),
                "annotation_level": a.get("annotation_level"),
                "message": a.get("message"),
                "title": a.get("title"),
                "job_id": a.get("job_id"),
            }
            for a in ann_raw
        ],
        "job_logs_access": {
            "attempted": False,
            "reason": ("job logs require authentication (HTTP 403 observed "
                       "unauthenticated); not read, so no in-step log evidence"),
        },
    }
    (out_dir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "run.json").write_text(
        json.dumps(run, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8")
    (out_dir / "jobs.json").write_text(
        json.dumps(jobs_raw, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "annotations.json").write_text(
        json.dumps(ann_raw, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    m1 = capture(RESUMED, "resumed_producer_run", now)
    m2 = capture(PRIOR, "prior_diagnosed_run_for_snapshot_verification", now)

    cen_dir = REPO / f"results/evaluation/orchestration/core_lane_audit_leg_census_{RUN}"
    cen_dir.mkdir(parents=True, exist_ok=True)
    census = cen_dir / "census24.json"
    shutil.copyfile(CENSUS_SRC, census)
    runs_copy = cen_dir / "core_lane_runs_page50_desc.json"
    shutil.copyfile(RUNS_SRC, runs_copy)
    (cen_dir / "MANIFEST.json").write_text(json.dumps({
        "schema": "lex-evaluation-orchestration-census-manifest/1",
        "produced_by_run_id": int(RUN),
        "captured_at_utc": now,
        "source": "public_github_rest_api_unauthenticated",
        "frozen_in": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        "sample_definition": (
            "the 24 most recent core-lane runs with conclusion=failure listed by "
            "GET /repos/Mickalive/LexMachina/actions/workflows/core-lane.yml/runs"
            "?per_page=50&direction=desc at the prior freeze time; inherited "
            "byte-for-byte via core_lane_audit_leg_census_50433486525 and NOT "
            "re-sampled by this run"),
        "files": {
            "census24.json": {"sha256": sha(census), "copied_from": str(CENSUS_SRC)},
            "core_lane_runs_page50_desc.json": {"sha256": sha(runs_copy),
                                                "copied_from": str(RUNS_SRC)},
        },
        "re_sampling": "PROHIBITED after freeze",
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "resumed_run": RESUMED,
        "resumed_conclusion": m1["run"]["conclusion"],
        "resumed_jobs": {j["name"]: j["conclusion"] for j in m1["jobs"]},
        "resumed_annotations": len(m1["annotations"]),
        "resumed_origin_refs": m1["origin_refs"],
        "prior_run": PRIOR,
        "prior_conclusion": m2["run"]["conclusion"],
        "prior_jobs": {j["name"]: j["conclusion"] for j in m2["jobs"]},
        "prior_annotations": len(m2["annotations"]),
        "census_sha256": sha(census),
        "census_copy_equals_source": sha(census) == sha(CENSUS_SRC),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
