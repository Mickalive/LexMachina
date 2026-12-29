#!/usr/bin/env python3
"""Commit-ready public run/jobs snapshot for an operational resume.

Why this exists
---------------
The independent-audit step of core product runs 52540242012 and
52542061167 failed after ~16 s with exit 1 while job logs answered HTTP 403
(admin-only).  The public REST endpoints (run, jobs, check-run annotations)
still establish the orchestration facts: which job failed, which step failed,
whether a quantum expired, and whether the team snapshot persisted.

This instrument fetches ONLY public REST data (no token, no job logs) into the
layout consumed by :mod:`product.audit_step_diagnosis.classify`, then writes
the classification beside it.  It never infers a provider/auth mechanism and
never writes ``results/audit/**``.

Usage
-----
    python3 product/fetch_run_jobs_snapshot.py --run-id 52542061167 \\
        --out-dir results/product/orchestration
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_step_diagnosis as asd  # noqa: E402
from product.ci_run_evidence import DEFAULT_REPO, http_fetch  # noqa: E402

Fetch = Callable[[str], tuple[int, Any]]
SCHEMA = "product-run-jobs-snapshot/1"


def capture(
    run_id: int | str,
    *,
    repo: str = DEFAULT_REPO,
    fetch: Fetch = http_fetch,
) -> dict[str, Any]:
    """Fetch public run/jobs/annotations; record HTTP status for log access."""
    base = f"https://api.github.com/repos/{repo}/actions/runs/{run_id}"
    status, run = fetch(base)
    if status != 200 or not isinstance(run, dict):
        raise RuntimeError(f"run {run_id}: REST returned HTTP {status}")
    status, jobs_doc = fetch(f"{base}/jobs?per_page=100")
    if status != 200 or not isinstance(jobs_doc, dict):
        raise RuntimeError(f"run {run_id}: jobs REST returned HTTP {status}")
    jobs = jobs_doc.get("jobs") or []
    annotations: dict[str, list[dict]] = {}
    for job in jobs:
        jid = job.get("id")
        if jid is None:
            continue
        ann_status, ann_doc = fetch(
            f"https://api.github.com/repos/{repo}/check-runs/{jid}/annotations?per_page=100"
        )
        if ann_status == 200 and isinstance(ann_doc, list):
            annotations[str(jid)] = ann_doc
    log_status, _ = fetch(f"{base}/logs")
    return {
        "schema": SCHEMA,
        "source": f"https://github.com/{repo}/actions/runs/{run_id}",
        "fetched_via": "unauthenticated public GitHub REST API (no job logs)",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "logs_endpoint_status": log_status,
        "run": {
            "id": run.get("id", int(run_id)),
            "name": run.get("name"),
            "display_title": run.get("display_title"),
            "event": run.get("event"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "run_started_at": run.get("run_started_at"),
            "updated_at": run.get("updated_at"),
            "head_sha": run.get("head_sha"),
            "head_branch": run.get("head_branch"),
            "run_number": run.get("run_number"),
            "run_attempt": run.get("run_attempt"),
        },
        "jobs": jobs,
        "annotations": annotations,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out-dir", type=Path,
                    default=REPO_ROOT / "results" / "product" / "orchestration")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    args = ap.parse_args(argv)
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = capture(args.run_id, repo=args.repo)
    raw_path = out_dir / f"CYCLE_{args.run_id}_run_jobs_raw.json"
    diag_path = out_dir / f"CYCLE_{args.run_id}_audit_step_diagnosis.json"
    raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    diag_path.write_text(json.dumps(asd.classify(raw), indent=2) + "\n",
                         encoding="utf-8")
    print(json.dumps({"raw": str(raw_path), "diagnosis": str(diag_path),
                      "classification": asd.classify(raw)["classification"],
                      "logs_endpoint_status": raw["logs_endpoint_status"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
