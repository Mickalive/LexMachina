#!/usr/bin/env python3
"""Pre-freeze raw public-REST capture for operational-resume run 50354073306.

Resumed snapshot: run 50353776593, team head
e366e0f3c74fa0d1246e1969d3c258556950c7e9 (identical to the deliverable pack of
run 50351760586: the producer leg of 50353776593 produced ZERO durable delta).

Read-only, unauthenticated GitHub REST GETs plus one read-only `git ls-remote`.
No credential is read, used or written.  Writes raw byte-identical bodies plus a
sha256 MANIFEST under results/evaluation/orchestration/50354073306_github_api/.

Usage:
    python3 -m evaluation.rest_capture_50354073306
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50354073306_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})")

# Resumed run (producer leg died fast, exit code 1) and the leg job ids resolved
# from the jobs payload in a second pass (never a guessed id).
TARGETS = [
    ("run_50353776593.json", f"{API}/actions/runs/50353776593"),
    ("jobs_50353776593.json", f"{API}/actions/runs/50353776593/jobs?per_page=100"),
    ("annotations_team_job_155337646621.json",
     f"{API}/check-runs/155337646621/annotations"),
    ("job_logs_155337646621.json", f"{API}/actions/jobs/155337646621/logs"),
    # Predecessor run whose AUDIT leg died fast (exit code 1, 16 s) after a
    # fully successful producer leg; that failure is diagnosed this run too.
    ("run_50351760586.json", f"{API}/actions/runs/50351760586"),
    ("jobs_50351760586.json", f"{API}/actions/runs/50351760586/jobs?per_page=100"),
    ("annotations_audit_job_155336719303.json",
     f"{API}/check-runs/155336719303/annotations"),
    ("job_logs_155336719303.json", f"{API}/actions/jobs/155336719303/logs"),
    # Cross-lane corroboration: a product producer leg failed with the same
    # fast exit-code-1 signature in the same window.
    ("run_50354984139.json", f"{API}/actions/runs/50354984139"),
    ("jobs_50354984139.json", f"{API}/actions/runs/50354984139/jobs?per_page=100"),
    ("annotations_team_job_155341883027.json",
     f"{API}/check-runs/155341883027/annotations"),
    # This resume run's own dispatch record (written before the freeze).
    ("run_50354073306.json", f"{API}/actions/runs/50354073306"),
    ("jobs_50354073306.json", f"{API}/actions/runs/50354073306/jobs?per_page=100"),
    # Census: every core-lane dispatch visible today, for the failure-class
    # frequency record (bounded, read-only).
    ("runs_core_lane_census.json",
     f"{API}/actions/workflows/core-lane.yml/runs?per_page=100"
     "&created=>2026-12-18T00:00:00Z"),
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
            "token_shaped_matches": len(
                TOKEN_RE.findall(body.decode("utf-8", "replace"))),
        })

    # Second pass: annotations for jobs discovered dynamically from the captured
    # payloads (skipped audit job of the resumed run, skipped jobs of the
    # predecessor), never a guessed id.
    for src, tag in (("jobs_50353776593.json", "resumed"),
                     ("jobs_50351760586.json", "predecessor")):
        try:
            doc = json.loads((OUT / src).read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - raw capture is the evidence
            continue
        for job in doc.get("jobs", []):
            if job.get("conclusion") not in ("skipped", "failure"):
                continue
            name = (f"annotations_{job['name'].replace(' ', '_')}_"
                    f"{job['id']}_{tag}.json")
            if any(e["file"] == name for e in entries):
                continue
            url = f"{API}/check-runs/{job['id']}/annotations"
            status, body = get(url)
            (OUT / name).write_bytes(body)
            entries.append({
                "file": name, "url": url, "http_status": status,
                "n_bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "token_shaped_matches": len(
                    TOKEN_RE.findall(body.decode("utf-8", "replace"))),
            })

    ls = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO,
                        capture_output=True, text=True)
    ls_bytes = ls.stdout.encode("utf-8")
    (OUT / "ls_remote_origin_refs.txt").write_bytes(ls_bytes)
    entries.append({
        "file": "ls_remote_origin_refs.txt", "url": "git ls-remote origin",
        "http_status": None, "n_bytes": len(ls_bytes),
        "sha256": hashlib.sha256(ls_bytes).hexdigest(),
        "token_shaped_matches": 0,
        "n_refs": len([l for l in ls.stdout.splitlines() if l.strip()]),
    })

    manifest = {
        "schema": "lex-evaluation-rest-capture/1",
        "run_id": "50354073306",
        "resumed_run_id": "50353776593",
        "captured_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "auth": "unauthenticated public GET only",
        "github_state_written": False,
        "n_entries": len(entries),
        "http_200": sum(1 for e in entries if e["http_status"] == 200),
        "http_403": sum(1 for e in entries if e["http_status"] == 403),
        "git_ls_remote": sum(1 for e in entries if e["http_status"] is None),
        "token_shaped_matches": sum(e["token_shaped_matches"] for e in entries),
        "entries": entries,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in (
        "n_entries", "http_200", "http_403", "git_ls_remote",
        "token_shaped_matches")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
