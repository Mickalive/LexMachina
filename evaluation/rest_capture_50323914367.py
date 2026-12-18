#!/usr/bin/env python3
"""Pre-freeze raw public-REST capture for operational-resume run 50323914367.

Read-only, unauthenticated GitHub REST GETs only. No credential is read, used
or written. Writes raw byte-identical bodies plus a sha256 MANIFEST under
results/evaluation/orchestration/50323914367_github_api/.

Usage:
    python3 -m evaluation.rest_capture_50323914367
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50323914367_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})")

TARGETS = [
    ("run_50320794545.json", f"{API}/actions/runs/50320794545"),
    ("jobs_50320794545.json", f"{API}/actions/runs/50320794545/jobs?per_page=100"),
    ("annotations_audit_job_155232507627.json",
     f"{API}/check-runs/155232507627/annotations"),
    ("job_logs_155232507627.json", f"{API}/actions/jobs/155232507627/logs"),
    ("run_50318348070.json", f"{API}/actions/runs/50318348070"),
    ("jobs_50318348070.json", f"{API}/actions/runs/50318348070/jobs?per_page=100"),
    # Audit-leg census over the recent evaluation dispatches (same lane, same
    # direction version) so this run's diagnosis is not read in isolation.
    ("jobs_50311916911.json", f"{API}/actions/runs/50311916911/jobs?per_page=100"),
    ("jobs_50313408717.json", f"{API}/actions/runs/50313408717/jobs?per_page=100"),
    ("jobs_50317381408.json", f"{API}/actions/runs/50317381408/jobs?per_page=100"),
    ("run_50317381408.json", f"{API}/actions/runs/50317381408"),
    ("annotations_team_job_155214321196.json",
     f"{API}/check-runs/155214321196/annotations"),
    ("runs_recent_30.json",
     f"{API}/actions/runs?per_page=30&created=>2026-12-18T13:00:00Z"),
    ("run_50323914367.json", f"{API}/actions/runs/50323914367"),
    ("jobs_50323914367.json", f"{API}/actions/runs/50323914367/jobs?per_page=100"),
    # Negative control: the snapshot artifact file name claims this run id.
    ("run_50318348072.json", f"{API}/actions/runs/50318348072"),
]


def get(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, url in TARGETS:
        status, body = get(url)
        (OUT / name).write_bytes(body)
        entries.append({
            "file": name,
            "url": url,
            "http_status": status,
            "n_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "token_shaped_matches": len(TOKEN_RE.findall(body.decode("utf-8", "replace"))),
        })
    manifest = {
        "schema": "lex-evaluation-rest-capture/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": "50323914367",
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "auth": "unauthenticated public GET only; no credential read, used or stored",
        "github_state_written": False,
        "job_log_body_retrievable": False,
        "job_log_limitation": ("REST job-logs endpoint requires admin rights "
                               "(HTTP 403 recorded in job_logs_155232507627.json); "
                               "no job log line is quoted by this run"),
        "entries": entries,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"n": len(entries),
                      "statuses": {e["file"]: e["http_status"] for e in entries},
                      "token_matches": sum(e["token_shaped_matches"] for e in entries)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
