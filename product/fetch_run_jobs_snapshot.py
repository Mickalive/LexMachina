#!/usr/bin/env python3
"""Capture the committed public run/jobs snapshot a resume diagnosis consumes.

Why this exists
---------------
Every operational resume in this lane starts with the same question: *why did
the previous run stop before a gate?*  The answer is only honest when it comes
from the public GitHub run/jobs record, so the raw snapshot has to exist as a
committed artifact before any diagnosis runs.

Historically those snapshots were captured by hand and pasted into
``results/product/orchestration/CYCLE_<run>_run_jobs_raw.json``.  That worked,
but it made the capture step unreproducible: there was no command an auditor
could re-run to check the bytes.  This module is that command.

It records, verbatim and unauthenticated:

* the run record (``GET /repos/{repo}/actions/runs/{id}``);
* every job with its steps and per-step conclusions/timings
  (``.../runs/{id}/jobs?per_page=100``);
* each job's public check-run annotations
  (``/repos/{repo}/check-runs/{job_id}/annotations``) — the only public
  place the workflow names ``LEX_WORK_QUANTUM_EXPIRED`` / ``LEX_ZERO_DELTA_REPAIR``
  when the job-logs endpoint needs admin rights;
* the job-logs endpoint status (``/repos/{repo}/actions/jobs/{job_id}/logs``),
  probed so a
  later diagnosis can say ``logs_endpoint_status: 403`` as an observed fact
  instead of guessing.

It deliberately does NOT download job logs (403 unauthenticated), classify the
failure, write anything outside ``results/product/orchestration/`` or touch the
auditor namespace.  Classification is :mod:`product.audit_step_diagnosis`'s job;
the durable-delta fact is :mod:`product.resume_snapshot_diagnosis`'s job.

Usage
-----
    python3 product/fetch_run_jobs_snapshot.py --run-id 53261357998
    python3 product/fetch_run_jobs_snapshot.py --run-id 53259815360 \\
        --out results/product/orchestration/CYCLE_53259815360_run_jobs_raw.json

Network failures are recorded as HTTP status codes, never as invented facts:
a run that cannot be read is reported with ``run: null`` and the caller must
treat the snapshot as unusable rather than as "the run succeeded".
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product.ci_run_evidence import DEFAULT_REPO, http_fetch  # noqa: E402

SCHEMA = "lex-github-run-jobs-snapshot/1"
DEFAULT_OUT_DIR = REPO_ROOT / "results" / "product" / "orchestration"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _job_fields(job: dict) -> dict:
    """The job fields the lane's diagnosis instruments actually read."""
    return {
        "id": job.get("id"),
        "run_id": job.get("run_id"),
        "name": job.get("name"),
        "status": job.get("status"),
        "conclusion": job.get("conclusion"),
        "started_at": job.get("started_at"),
        "completed_at": job.get("completed_at"),
        "steps": [
            {
                "name": step.get("name"),
                "status": step.get("status"),
                "conclusion": step.get("conclusion"),
                "number": step.get("number"),
                "started_at": step.get("started_at"),
                "completed_at": step.get("completed_at"),
            }
            for step in job.get("steps") or []
        ],
    }


def capture(run_id: str | int, repo: str = DEFAULT_REPO,
            fetch=http_fetch) -> dict[str, Any]:
    """Fetch the run/jobs/annotations snapshot for ``run_id`` (network)."""
    base = f"https://api.github.com/repos/{repo}/actions/runs/{run_id}"
    run_status, run_payload = fetch(base)
    jobs_status, jobs_payload = fetch(f"{base}/jobs?per_page=100")
    run = None
    if run_status == 200 and isinstance(run_payload, dict):
        run = {
            key: run_payload.get(key)
            for key in (
                "id", "name", "display_title", "event", "status", "conclusion",
                "run_started_at", "updated_at", "head_sha", "head_branch",
                "run_attempt", "html_url",
            )
        }
    jobs: list[dict] = []
    raw_jobs: list[dict] = []
    if jobs_status == 200 and isinstance(jobs_payload, dict):
        raw_jobs = [j for j in jobs_payload.get("jobs") or []
                    if isinstance(j, dict)]
        jobs = [_job_fields(j) for j in raw_jobs]

    annotations: dict[str, list] = {}
    for job in raw_jobs:
        job_id = job.get("id")
        if job_id is None:
            continue
        status, payload = fetch(
            f"https://api.github.com/repos/{repo}/check-runs/{job_id}"
            f"/annotations?per_page=100"
        )
        if status == 200 and isinstance(payload, list):
            annotations[str(job_id)] = payload

    # Probe the job-logs endpoint on the first job: unauthenticated runners
    # get 403 here, and the committed status is what lets a later diagnosis
    # say "logs unavailable" as an observed fact.  The logs endpoint is
    # /actions/jobs/{job_id}/logs (NOT nested under the run), which is why an
    # early version of this probe recorded a meaningless 404.
    logs_status = None
    if raw_jobs and raw_jobs[0].get("id") is not None:
        logs_status, _ = fetch(
            f"https://api.github.com/repos/{repo}/actions/jobs/"
            f"{raw_jobs[0]['id']}/logs"
        )

    return {
        "schema": SCHEMA,
        "fetched_at": _now(),
        "source": base,
        "fetched_via": (
            "GitHub public REST API (unauthenticated) via "
            "product/fetch_run_jobs_snapshot.py; job logs endpoint probed "
            "unauthenticated (admin rights required), so no job log text is "
            "included; check-run annotations captured from "
            f"/repos/{repo}/check-runs/<job_id>/annotations"
        ),
        "http_status": {"run": run_status, "jobs": jobs_status,
                        "logs_endpoint_status": logs_status},
        "logs_endpoint_status": logs_status,
        "run": run,
        "jobs": jobs,
        "annotations": annotations,
        "claim_ceiling": (
            "Verbatim public REST capture of one workflow run. It classifies "
            "nothing, writes no gate, and makes no product, legal or verdict "
            "claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--out", default=None,
                    help="default: results/product/orchestration/"
                         "CYCLE_<run_id>_run_jobs_raw.json")
    args = ap.parse_args(argv)
    snapshot = capture(args.run_id, repo=args.repo)
    if snapshot["run"] is None:
        print(json.dumps({"error": "run not readable",
                          "http_status": snapshot["http_status"]}, indent=2))
        return 1
    out = Path(args.out) if args.out else (
        DEFAULT_OUT_DIR / f"CYCLE_{args.run_id}_run_jobs_raw.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out.relative_to(REPO_ROOT)),
        "run": snapshot["run"].get("id"),
        "conclusion": snapshot["run"].get("conclusion"),
        "jobs": {j["name"]: j["conclusion"] for j in snapshot["jobs"]},
        "annotations": {k: len(v) for k, v in snapshot["annotations"].items()},
        "logs_endpoint_status": snapshot["logs_endpoint_status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
