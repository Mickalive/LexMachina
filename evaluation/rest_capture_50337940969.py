#!/usr/bin/env python3
"""Pre-freeze raw public-REST capture for operational-resume run 50337940969.

Read-only, unauthenticated GitHub REST GETs only. No credential is read, used
or written. Writes raw byte-identical bodies plus a sha256 MANIFEST under
results/evaluation/orchestration/50337940969_github_api/.

Usage:
    python3 -m evaluation.rest_capture_50337940969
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
OUT = REPO / "results/evaluation/orchestration/50337940969_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})")

# Failed run being resumed: team leg succeeded, audit leg failed at step 5.
TARGETS = [
    ("run_50332727115.json", f"{API}/actions/runs/50332727115"),
    ("jobs_50332727115.json", f"{API}/actions/runs/50332727115/jobs?per_page=100"),
    ("annotations_audit_job_155281626167.json",
     f"{API}/check-runs/155281626167/annotations"),
    ("annotations_team_job_155264432520.json",
     f"{API}/check-runs/155264432520/annotations"),
    ("job_logs_155281626167.json", f"{API}/actions/jobs/155281626167/logs"),
    # This resume run's own dispatch record (written before the freeze).
    ("run_50337940969.json", f"{API}/actions/runs/50337940969"),
    ("jobs_50337940969.json", f"{API}/actions/runs/50337940969/jobs?per_page=100"),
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
        "run_id": "50337940969",
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "auth": "unauthenticated public GET only; no credential read, used or stored",
        "github_state_written": False,
        "disclosure": (
            "run_50337940969* entries are a pre-freeze snapshot of this run's own dispatch "
            "record; its team job was still in progress at capture time, so those two "
            "entries are partial-by-construction and are never used as a completion claim."),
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
