#!/usr/bin/env python3
"""Descriptive public-API captures for evaluation operational resume run 50201474292.

Writes ONLY under results/evaluation/orchestration/50201474292_github_api/.
No claim-bearing verdict is produced here; this is the input pin set.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2] if False else Path.cwd()
OUT = REPO / "results/evaluation/orchestration/50201474292_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

JOBS = {
    "run_50200808488.json": f"{BASE}/actions/runs/50200808488",
    "jobs_50200808488.json": f"{BASE}/actions/runs/50200808488/jobs?per_page=50",
    "annotations_team_154821413421.json": f"{BASE}/check-runs/154821413421/annotations",
    "annotations_audit_154823555465.json": f"{BASE}/check-runs/154823555465/annotations",
    "annotations_resilience_154823553711.json": f"{BASE}/check-runs/154823553711/annotations",
    "run_50198420080.json": f"{BASE}/actions/runs/50198420080",
    "jobs_50198420080.json": f"{BASE}/actions/runs/50198420080/jobs?per_page=50",
    "run_50201474292_self.json": f"{BASE}/actions/runs/50201474292",
    "jobs_50201474292_self_inprogress.json": f"{BASE}/actions/runs/50201474292/jobs?per_page=50",
    "rate_limit.json": "https://api.github.com/rate_limit",
}


def fetch(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


files: dict[str, dict] = {}
for name, url in JOBS.items():
    status, body = fetch(url)
    (OUT / name).write_bytes(body)
    files[name] = {"url": url, "http_status": status, "bytes": len(body), "sha256": sha(body)}
    time.sleep(0.4)

# job-log endpoints: capture the HTTP status only (expected 403 unauthenticated)
log_status = {}
for job_id, tag in ((154821413421, "team"), (154823555465, "audit")):
    req = urllib.request.Request(
        f"{BASE}/actions/jobs/{job_id}/logs",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code, body = r.status, r.read()[:200]
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read()
    except Exception as e:  # noqa: BLE001
        code, body = 0, str(e).encode()
    name = f"job_logs_{job_id}_{tag}_probe.json"
    payload = json.dumps({"job_id": job_id, "tag": tag, "http_status": code,
                          "body_head": body.decode("utf-8", "replace")[:400],
                          "note": "logs require admin rights; producer has no GH_TOKEN"},
                         indent=1).encode()
    (OUT / name).write_bytes(payload)
    files[name] = {"url": f"{BASE}/actions/jobs/{job_id}/logs", "http_status": code,
                   "bytes": len(payload), "sha256": sha(payload)}
    log_status[tag] = code
    time.sleep(0.4)

manifest = {
    "schema": "lex-evaluation-orchestration-capture-manifest/1",
    "lane": "evaluation",
    "direction_version": 68,
    "run_id": 50201474292,
    "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "auth": "public unauthenticated REST (no GH_TOKEN in the producer environment)",
    "purpose": "operational-resume orchestration/validation diagnosis of run 50200808488 (resumed snapshot)",
    "files": files,
    "job_log_http_status": log_status,
}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
print("wrote", len(files), "captures; job-log status:", log_status)
