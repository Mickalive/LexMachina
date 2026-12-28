#!/usr/bin/env python3
"""Capture a public GitHub Actions run/jobs snapshot for orchestration diagnosis.

Why this exists
---------------
Every operational resume in this lane has had to record
``RAW_SNAPSHOT_UNAVAILABLE`` / ``mechanism_unobserved`` for the run it resumed,
because the job *logs* endpoint needs admin rights (HTTP 403 for this producer)
and the lane assumed that meant the whole run record was unreachable.

It is not.  ``GET /repos/<owner>/<repo>/actions/runs/<id>`` and
``.../runs/<id>/jobs`` are PUBLIC for a public repository and carry the step
conclusions and step timestamps that :mod:`product.audit_step_diagnosis`
classifies on.  Only the *logs* and *annotations* endpoints need rights.  This
module fetches the public half and writes it in the exact shape the existing
diagnosis instruments already read (``github-actions-run-jobs-snapshot/1``), so
the mechanism question is answered from observed step facts instead of from
absence.

What it does NOT do
-------------------
* it never downloads job logs or claims a log-derived mechanism when the logs
  endpoint refuses;
* it never writes ``results/audit/**``, never mints a gate, never labels a run
  accepted/rejected;
* it records ``logs_endpoint_status`` and ``annotations_endpoint_status``
  verbatim, so "not observable" stays visible in the artifact.

Usage
-----
    python3 product/run_jobs_snapshot.py --run-id 52206511268 \\
        --out results/product/orchestration/CYCLE_52206511268_run_jobs_raw.json

    # several runs in one chain file (a resume diagnosis chain):
    python3 product/run_jobs_snapshot.py --run-id 52200744387 --run-id ... \\
        --out results/product/orchestration/CYCLE_<run>_audit_chain_jobs_raw.json
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "github-actions-run-jobs-snapshot/1"
API_ROOT = "https://api.github.com/repos/Mickalive/LexMachina"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "lexmachina-product-lane",
}


def _get(url: str) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # 403/404 are recorded, not raised
        body = exc.read().decode("utf-8", "replace")[:300]
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, {"raw": body}
    except Exception as exc:  # network failure is recorded, never invented
        return 0, {"error": f"{type(exc).__name__}: {exc}"}


def _status_probe(url: str) -> int:
    """Status of an endpoint we deliberately do not consume (logs/annotations)."""
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:
        return 0


def _step(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "status": s.get("status"),
        "conclusion": s.get("conclusion"),
        "number": s.get("number"),
        "started_at": s.get("started_at"),
        "completed_at": s.get("completed_at"),
    }


def _job(j: dict) -> dict:
    return {
        "id": j.get("id"),
        "run_id": j.get("run_id"),
        "name": j.get("name"),
        "status": j.get("status"),
        "conclusion": j.get("conclusion"),
        "started_at": j.get("started_at"),
        "completed_at": j.get("completed_at"),
        "steps": [_step(s) for s in (j.get("steps") or [])],
    }


def capture(run_ids: list[str]) -> dict[str, Any]:
    runs: dict[str, Any] = {}
    jobs_by_run: dict[str, list[dict]] = {}
    logs_status: dict[str, int] = {}
    ann_status: dict[str, int] = {}
    for run_id in run_ids:
        code, run = _get(f"{API_ROOT}/actions/runs/{run_id}")
        if code != 200:
            runs[run_id] = {"error": f"run endpoint HTTP {code}", "payload": run}
            jobs_by_run[run_id] = []
            continue
        runs[run_id] = {
            "id": run.get("id"),
            "node_id": run.get("node_id"),
            "head_sha": run.get("head_sha"),
            "run_attempt": run.get("run_attempt"),
            "event": run.get("event"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "display_title": run.get("display_title"),
            "created_at": run.get("created_at"),
            "updated_at": run.get("updated_at"),
        }
        jcode, jobs = _get(f"{API_ROOT}/actions/runs/{run_id}/jobs?per_page=50")
        jobs_by_run[run_id] = [_job(j) for j in (jobs.get("jobs") or [])] if jcode == 200 else []
        # product.audit_step_diagnosis treats logs_endpoint_status==200 as
        # "the producer actually downloaded the job logs", so this probe must
        # hit the JOB LOGS endpoint (admin-only here, HTTP 403), never the
        # public jobs-list endpoint that we just read successfully.
        audit_job_id = next(
            (j.get("id") for j in (jobs.get("jobs") or []) if j.get("name") == "audit"),
            (jobs.get("jobs") or [{}])[0].get("id") if jobs.get("jobs") else None,
        )
        logs_status[run_id] = (
            _status_probe(f"{API_ROOT}/actions/jobs/{audit_job_id}/logs")
            if audit_job_id else 0
        )
        ann_status[run_id] = (
            _status_probe(f"{API_ROOT}/actions/jobs/{audit_job_id}/annotations")
            if audit_job_id else 0
        )

    multi = len(run_ids) > 1
    snapshot: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_from": f"{API_ROOT}/actions/runs/{{id}}",
        "fetched_via": "GitHub REST actions API (public endpoints, unauthenticated)",
        "artifact_note": (
            "Public run/jobs snapshot captured by the product lane's own "
            "instrument product/run_jobs_snapshot.py. Job logs and check-run "
            "annotations require repository admin rights on this repository and "
            "are NOT part of this artifact: their endpoint statuses are recorded "
            "in logs_endpoint_status / annotations_endpoint_status, so any "
            "log-derived mechanism stays unobserved rather than invented."
        ),
        "runs": runs,
        "jobs_by_run": jobs_by_run,
        "logs_endpoint_status": logs_status,
        "annotations_endpoint_status": ann_status,
    }
    if not multi:
        # Single-run shape: exactly what product.audit_step_diagnosis reads.
        only = run_ids[0]
        snapshot["run"] = runs[only]
        snapshot["jobs"] = jobs_by_run[only]
        snapshot["logs_endpoint_status"] = logs_status[only]
        snapshot["annotations_endpoint_status"] = ann_status[only]
    return snapshot


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", action="append", required=True,
                    help="repeat for a chain of runs")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    snap = capture(args.run_id)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "runs": args.run_id,
        "job_counts": {rid: len(snap["jobs_by_run"][rid]) for rid in args.run_id},
        "logs_endpoint_status": snap["logs_endpoint_status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
