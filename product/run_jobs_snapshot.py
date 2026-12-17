#!/usr/bin/env python3
"""Capture the public GitHub Actions run/jobs snapshot for one core-lane run.

Why this exists
---------------
Every operational-resume cycle needs the same bounded input: the run record,
the per-job/per-step conclusions, the check-run annotations (which carry the
literal ``Process completed with exit code N`` line) and the job-logs endpoint
status.  Job LOGS are admin-only (HTTP 403 unauthenticated), so the snapshot
records that fact instead of pretending the log was read.

The snapshot is the *only* input :mod:`product.audit_step_diagnosis` and
:mod:`product.resume_snapshot_diagnosis` consume, so it is captured once,
committed, and re-read offline by the auditor.

REUSE: HTTP layer and job observation come from :mod:`product.ci_run_evidence`
and annotations from :mod:`product.orchestration_evidence`; nothing here
re-implements the REST parsing.

It never writes ``results/audit/**`` and never classifies anything.

Usage
-----
    python3 product/run_jobs_snapshot.py --run-id 50168530808 \\
        --out results/product/orchestration/CYCLE_50168530808_run_jobs_raw.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product.ci_run_evidence import DEFAULT_REPO, http_fetch, observe_run  # noqa: E402

SCHEMA = "github-actions-run-jobs-snapshot/1"


def observe_annotation_objects(jobs: list[dict], repo: str) -> dict[str, list[dict]]:
    """Full public annotation objects keyed by check-run (job) id.

    Same REST surface as :func:`product.orchestration_evidence.observe_annotations`,
    but the raw snapshot keeps the verbatim annotation fields (path/line/
    raw_details) that the committed snapshots of record carry.
    """
    out: dict[str, list[dict]] = {}
    for job in jobs:
        if not isinstance(job, dict) or not job.get("id"):
            continue
        try:
            status, payload = http_fetch(
                f"https://api.github.com/repos/{repo}/check-runs/{job['id']}"
                "/annotations?per_page=100")
        except Exception:  # pragma: no cover - network resilience, never fatal
            continue
        if status != 200 or not isinstance(payload, list):
            continue
        rows = [{k: ann.get(k) for k in
                 ("path", "start_line", "end_line", "annotation_level",
                  "message", "raw_details")}
                for ann in payload if isinstance(ann, dict)]
        if rows:
            out[str(job["id"])] = rows
    return out


def observe_jobs_payload(run_id: str, repo: str) -> dict:
    status, payload = http_fetch(
        f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")
    if status != 200 or not isinstance(payload, dict):
        raise RuntimeError(f"jobs endpoint returned HTTP {status} for run {run_id}")
    return payload


def logs_endpoint_status(job_id: int, repo: str) -> int:
    """HTTP status of the admin-only job-log endpoint (403 unauthenticated)."""
    try:
        status, _ = http_fetch(
            f"https://api.github.com/repos/{repo}/actions/jobs/{job_id}/logs")
        return int(status)
    except Exception:  # pragma: no cover - network resilience
        return 0


def build(run_id: str, repo: str = DEFAULT_REPO, captured_by: str = "") -> dict:
    run = observe_run(run_id, repo=repo)
    jobs_payload = observe_jobs_payload(run_id, repo)
    jobs = jobs_payload.get("jobs") or []
    ann_by_check = observe_annotation_objects(jobs, repo)
    audit_job = next((j for j in jobs if j.get("name") == "audit"), None)
    return {
        "schema": SCHEMA,
        "run": {
            "id": int(run.get("run_id") or run_id),
            "name": run.get("name"),
            "conclusion": run.get("conclusion"),
            "status": run.get("status"),
            "head_sha": run.get("head_sha"),
            "head_branch": run.get("head_branch"),
            "event": run.get("event"),
            "html_url": f"https://github.com/{repo}/actions/runs/{run_id}",
            "created_at": run.get("created_at"),
            "run_attempt": 1,
        },
        "jobs": jobs,
        "annotations": ann_by_check,
        "logs_endpoint_status": (logs_endpoint_status(int(audit_job["id"]), repo)
                                 if audit_job else None),
        "capture": {
            "captured_by": captured_by or "product.run_jobs_snapshot",
            "source": "github_actions_jobs_api+check_run_annotations",
            "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "repo": repo,
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--captured-by", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true", help="write (default: dry run)")
    args = ap.parse_args(argv)
    doc = build(args.run_id, repo=args.repo, captured_by=args.captured_by)
    text = json.dumps(doc, indent=2, sort_keys=False)
    print(text[:2000])
    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
