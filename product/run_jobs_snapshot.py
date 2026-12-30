#!/usr/bin/env python3
"""Capture the public GitHub run/jobs snapshot an operational resume diagnoses.

Why this exists
---------------
Every operational-resume cycle starts by answering one question: *why did the
previous run stop before an independent audit gate?*  The only evidence the
lane can read is the **public** REST surface (job logs are admin-only and
answer HTTP 403), and that surface is volatile: jobs and annotations are
retained for a bounded period and a run that is never re-observed eventually
becomes unresolvable (HTTP 404).

The raw snapshots this diagnosis depends on were previously captured by hand,
so each cycle re-derived the same three HTTP calls with slightly different
shapes.  This module is the one reusable capture: run record + per-job step
timings + the failing job's check-run annotations + an explicit logs probe,
written verbatim under the schema every committed raw snapshot already uses.

It deliberately:

* writes ONLY a raw observation (``github-actions-run-jobs-snapshot/1``);
* never classifies, never names a cause, never mints or reads a gate;
* records the logs endpoint's HTTP status instead of pretending logs exist;
* fails closed: a run that does not resolve writes nothing and exits non-zero,
  so a 404 can never be mistaken for "the run had no jobs".

Usage
-----
    python3 product/run_jobs_snapshot.py --run-id 52700786391 \\
        --out results/product/orchestration/CYCLE_52704618253_run52700786391_jobs_raw.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product.ci_run_evidence import DEFAULT_REPO, http_fetch  # noqa: E402

SCHEMA = "github-actions-run-jobs-snapshot/1"
DEFAULT_OUT_DIR = REPO_ROOT / "results" / "product" / "orchestration"

Fetch = Callable[[str], tuple[int, Any]]
TextFetch = Callable[[str], tuple[int, str]]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_text(url: str, timeout: float = 20.0) -> tuple[int, str]:
    """GET ``url`` and return ``(status, body_text)`` without JSON parsing.

    Job logs are plain text, so the JSON-shaped fetcher cannot read them even
    when the endpoint answers 200.
    """
    request = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json", "User-Agent": "lexmachina"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.read().decode("utf-8", "replace")
        except Exception:  # pragma: no cover - unreadable error body
            return exc.code, ""
    except Exception as exc:  # pragma: no cover - network resilience
        return 0, f"{type(exc).__name__}: {exc}"


def _logs_probe(job: dict, repo: str, text_fetch: TextFetch) -> dict:
    """Probe the job-logs endpoint and report what the lane can actually see.

    Job logs are the one surface that would name the innermost failure, and
    they are admin-only on this repository.  Recording the probe (status +
    body) keeps "logs unreadable" an observation instead of an assumption, and
    a future environment that CAN read them gets the fact for free.
    """
    url = f"https://api.github.com/repos/{repo}/actions/jobs/{job.get('id')}/logs"
    try:
        status, body = text_fetch(url)
    except Exception as exc:  # pragma: no cover - network resilience
        return {"readable": False, "error": f"{type(exc).__name__}: {exc}"}
    return {
        "readable": status == 200,
        "http_status": status,
        "body": (body or "")[:600],
    }


def build_snapshot(*, run: dict, jobs_payload: dict, annotations: dict | None,
                   logs_probe: dict | None, repo: str, fetched_at: str | None = None,
                   fetch_method: str) -> dict:
    """Assemble the raw snapshot document (pure; no network, no judgement)."""
    jobs = list(jobs_payload.get("jobs") or [])
    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "fetched_at": fetched_at or _now(),
        "fetched_from": "public GitHub REST API (HTTP 200)",
        "fetch_method": fetch_method,
        "repo": repo,
        "total_count": jobs_payload.get("total_count", len(jobs)),
        "run": run,
        "jobs": jobs,
    }
    if annotations is not None:
        doc["annotations"] = annotations
    if logs_probe is not None:
        doc["logs_probe"] = logs_probe
    return doc


def fetch_snapshot(run_id: int | str, *, repo: str = DEFAULT_REPO,
                   fetch: Fetch = http_fetch, text_fetch: TextFetch = http_text) -> dict:
    """Fetch the public record of ``run_id`` and return the raw snapshot.

    Raises ``RuntimeError`` when the run or its jobs cannot be read, so the
    caller writes nothing rather than a partial document that reads as a
    complete observation.
    """
    base = f"https://api.github.com/repos/{repo}"
    status, run_payload = fetch(f"{base}/actions/runs/{run_id}")
    if status == 404:
        raise RuntimeError(f"run {run_id} is not resolvable (HTTP 404)")
    if status != 200 or not isinstance(run_payload, dict):
        raise RuntimeError(f"run fetch returned HTTP {status}")
    status, jobs_payload = fetch(f"{base}/actions/runs/{run_id}/jobs?per_page=100")
    if status != 200 or not isinstance(jobs_payload, dict):
        raise RuntimeError(f"jobs fetch returned HTTP {status}")

    jobs = list(jobs_payload.get("jobs") or [])
    failing = [j for j in jobs if j.get("conclusion") in {"failure", "timed_out"}]
    target = next((j for j in failing if str(j.get("name")) == "audit"), None) \
        or (failing[0] if failing else None)

    annotations: dict | None = None
    logs: dict | None = None
    if target is not None:
        a_status, a_payload = fetch(
            f"{base}/check-runs/{target.get('id')}/annotations?per_page=100"
        )
        annotations = {
            "job_id": target.get("id"),
            "job": target.get("name"),
            "http_status": a_status,
            "records": a_payload if isinstance(a_payload, list) else [],
        }
        logs = _logs_probe(target, repo, text_fetch)

    return build_snapshot(
        run=run_payload,
        jobs_payload=jobs_payload,
        annotations=annotations,
        logs_probe=logs,
        repo=repo,
        fetch_method="unauthenticated fetch on GITHUB_API_URL/api.github.com; no token required",
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-id", required=True, help="the run to observe")
    ap.add_argument("--out", required=True, help="raw snapshot path (relative to repo root ok)")
    ap.add_argument("--repo", default=os.environ.get("LEX_GITHUB_REPO", DEFAULT_REPO))
    args = ap.parse_args(argv)

    try:
        doc = fetch_snapshot(args.run_id, repo=args.repo)
    except RuntimeError as exc:
        print(f"[fail] {exc}", file=sys.stderr)
        return 2

    out = Path(args.out)
    if not out.is_absolute():
        out = REPO_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    jobs = doc.get("jobs") or []
    print(f"[ok] run={args.run_id} jobs={len(jobs)} -> {out}")
    for job in jobs:
        print(f"    {job.get('name')}: {job.get('conclusion')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
