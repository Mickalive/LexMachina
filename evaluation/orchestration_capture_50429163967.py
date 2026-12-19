#!/usr/bin/env python3
"""Public-REST orchestration capture for the operational resume of run 50424126605
performed by run 50429163967.

Persists, under results/evaluation/orchestration/:
  * 50424126605_github_api/{MANIFEST.json,jobs.json,annotations.json}  - the
    resumed producer run's own orchestration record (same schema as the
    captures for runs 50421952679 / 50417858952 / 50415100084);
  * core_lane_audit_leg_census_50429163967/census24.json              - the
    census frozen by the prior operational resume, copied byte-for-byte from
    core_lane_audit_leg_census_50424126605 (NEVER re-sampled).

Source is the unauthenticated public GitHub REST API only.  Job logs are HTTP 403
unauthenticated and are therefore NOT read; any inference about what happened
inside a step is labelled INFERRED in the diagnosis, never established.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50429163967"
RESUMED = "50424126605"
API = "https://api.github.com/repos/Mickalive/LexMachina"
CENSUS_SRC = REPO / "results/evaluation/orchestration/core_lane_audit_leg_census_50424126605/census24.json"
RUNS_SRC = REPO / "results/evaluation/orchestration/core_lane_audit_leg_census_50424126605/core_lane_runs_page50_desc.json"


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


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run = get(f"{API}/actions/runs/{RESUMED}")
    jobs_raw = get(f"{API}/actions/runs/{RESUMED}/jobs?per_page=50")
    # Annotations are exposed per check-run (job), not per run, on this API.
    ann_by_job = {}
    for j in jobs_raw.get("jobs", []) if isinstance(jobs_raw, dict) else []:
        ann_by_job[str(j.get("id"))] = get(
            f"{API}/check-runs/{j.get('id')}/annotations", default=[])
    ann_raw = [dict(a, job_id=k) for k, v in ann_by_job.items() if isinstance(v, list)
               for a in v]

    out_dir = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
    out_dir.mkdir(parents=True, exist_ok=True)

    r = run.get("workflow_run", run)
    manifest = {
        "schema": "lex-evaluation-orchestration-manifest/1",
        "run_id": int(RESUMED),
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": int(RUN),
        "captured_at_utc": now,
        "source": "public_github_rest_api_unauthenticated",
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
    (out_dir / "jobs.json").write_text(
        json.dumps(jobs_raw, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "annotations.json").write_text(
        json.dumps(ann_raw, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # Frozen sample-boundary artifact: copy the pre-freeze observation byte-for-byte.
    cen_dir = REPO / "results/evaluation/orchestration/core_lane_audit_leg_census_50429163967"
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
            "?per_page=50&direction=desc at freeze time; no run added or dropped "
            "after results were seen"),
        "files": {
            "census24.json": {"sha256": sha(census), "copied_from": str(CENSUS_SRC)},
            "core_lane_runs_page50_desc.json": {"sha256": sha(runs_copy),
                                                "copied_from": str(RUNS_SRC)},
        },
        "re_sampling": "PROHIBITED after freeze",
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "run_id": RESUMED,
        "conclusion": r.get("conclusion"),
        "jobs": {j["name"]: j["conclusion"] for j in manifest["jobs"]},
        "annotations": len(manifest["annotations"]),
        "census_sha256": sha(census),
        "written": [str(p.relative_to(REPO)) for p in
                    sorted(out_dir.glob("*.json")) + sorted(cen_dir.glob("*.json"))],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
