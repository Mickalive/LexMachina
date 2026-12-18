#!/usr/bin/env python3
"""Descriptive public-API captures for evaluation operational resume run 50226896931.

Resumes the persisted producer snapshot of run 50223369084 (team head
3876d1670ab7c6e38ec7aa57d54c4cd66850b00f).

Writes ONLY under results/evaluation/orchestration/50226896931_github_api/.
No claim-bearing verdict is produced here; this is the descriptive input pin set.
No benchmark, falsifier, retrieval, OpenCaseLaw or model call is made.

Endpoints used are read-only public GitHub REST metadata (unauthenticated; no
credential present in the team-job environment). Job/run log endpoints are
probed only to record the unauthenticated HTTP status limitation.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = 50226896931
RESUMED = 50223369084
SNAPSHOT_HEAD = "3876d1670ab7c6e38ec7aa57d54c4cd66850b00f"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
PRIOR_API = REPO / "results/evaluation/orchestration/50223369084_github_api"
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

files: dict[str, dict] = {}
limitations: list[dict] = []
log_status: dict[str, int] = {}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(url: str, timeout: int = 30) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def save(name: str, url: str, body: bytes, status: int) -> str:
    (OUT / name).write_bytes(body)
    files[name] = {"url": url, "http_status": status, "bytes": len(body), "sha256": sha(body)}
    return name


def fetch_save(name: str, url: str) -> bytes:
    status, body = fetch(url)
    save(name, url, body, status)
    time.sleep(0.25)
    return body


# ---- 1. Primary run under resume: 50223369084 -----------------------------
run_body = fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
jobs_body = fetch_save(f"jobs_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=100")
jobs = json.loads(jobs_body)
job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}

for name in ("team", "audit", "integrate", "resilience"):
    j = job_by_name.get(name)
    if not j:
        continue
    jid = j["id"]
    ann_body = fetch_save(f"annotations_{name}_{jid}.json",
                          f"{BASE}/check-runs/{jid}/annotations")
    # job detail re-fetch is unnecessary: jobs list already carries all steps.

# log endpoint probes (expected 403 unauthenticated; record only)
for name, j in job_by_name.items():
    jid = j["id"]
    url = f"{BASE}/actions/jobs/{jid}/logs"
    status, body = fetch(url)
    log_status[f"job_{name}_{jid}"] = status
    text = (f"HTTP {status}\n{body.decode('utf-8', 'replace')[:500]}\n").encode()
    fn = f"logs_probe_job_{name}_{jid}_unauth.txt"
    (OUT / fn).write_bytes(text)
    files[fn] = {"url": url, "http_status": status, "bytes": len(text), "sha256": sha(text)}
    limitations.append({
        "resource": url, "http_status": status,
        "body": body.decode("utf-8", "replace")[:400],
        "detail": (f"Job log bytes for run {RESUMED} job {name} ({jid}) NOT retrievable "
                   "unauthenticated in this run."),
    })
    time.sleep(0.25)

url = f"{BASE}/actions/runs/{RESUMED}/logs"
status, body = fetch(url)
log_status["run"] = status
text = (f"HTTP {status}\n{body.decode('utf-8', 'replace')[:500]}\n").encode()
fn = f"logs_probe_run_{RESUMED}_unauth.txt"
(OUT / fn).write_bytes(text)
files[fn] = {"url": url, "http_status": status, "bytes": len(text), "sha256": sha(text)}
limitations.append({
    "resource": url, "http_status": status,
    "body": body.decode("utf-8", "replace")[:400],
    "detail": "Whole-run log download requires admin; not used as evidence.",
})

# ---- 2. Current run self capture (in progress) ----------------------------
fetch_save(f"run_{RUN_ID}_self_inprogress.json", f"{BASE}/actions/runs/{RUN_ID}")
fetch_save(f"jobs_{RUN_ID}_self_inprogress.json",
           f"{BASE}/actions/runs/{RUN_ID}/jobs?per_page=100")

# ---- 3. Completed core-lane sweep -----------------------------------------
runs_body = fetch_save("core_lane_runs_completed.json",
                       f"{BASE}/actions/workflows/core-lane.yml/runs?status=completed&per_page=20")
runs = json.loads(runs_body).get("workflow_runs", [])

# 12 most recent completed core-lane runs (the established sample size)
sweep_runs = runs[:12]
sweep_ids = [str(r["id"]) for r in sweep_runs]

prior_ids = {
    p.stem.replace("sweep_run_", "")
    for p in PRIOR_API.glob("sweep_run_*.json")
}

for r in sweep_runs:
    rid = str(r["id"])
    if rid != str(RESUMED):
        run_name = f"sweep_run_{rid}.json"
        # copy predecessor capture if present (pinned provenance), else fetch fresh
        prior_run = PRIOR_API / f"sweep_run_{rid}.json"
        if prior_run.is_file() and rid in prior_ids:
            b = prior_run.read_bytes()
            (OUT / run_name).write_bytes(b)
            files[run_name] = {
                "url": f"prior capture {prior_run.relative_to(REPO)}",
                "http_status": 200, "bytes": len(b), "sha256": sha(b),
                "reused_from": str(prior_run.relative_to(REPO)),
            }
        else:
            fetch_save(run_name, f"{BASE}/actions/runs/{rid}")

        jobs_name = f"sweep_jobs_{rid}.json"
        prior_jobs = PRIOR_API / f"sweep_jobs_{rid}.json"
        if prior_jobs.is_file() and rid in prior_ids:
            b = prior_jobs.read_bytes()
            (OUT / jobs_name).write_bytes(b)
            files[jobs_name] = {
                "url": f"prior capture {prior_jobs.relative_to(REPO)}",
                "http_status": 200, "bytes": len(b), "sha256": sha(b),
                "reused_from": str(prior_jobs.relative_to(REPO)),
            }
        else:
            fetch_save(jobs_name, f"{BASE}/actions/runs/{rid}/jobs?per_page=100")

        # For newly-fetched sweep runs, also capture team/audit annotations (light)
        if rid not in prior_ids:
            jobs_doc = json.loads((OUT / jobs_name).read_text(encoding="utf-8"))
            for j in jobs_doc.get("jobs", []):
                if j.get("name") in ("team", "audit"):
                    jid = j["id"]
                    fetch_save(f"annotations_sweep_{j['name']}_{rid}_{jid}.json",
                               f"{BASE}/check-runs/{jid}/annotations")

# ---- 4. Manifest -----------------------------------------------------------
manifest = {
    "schema": "lex-evaluation-orchestration-capture/1",
    "run_id": str(RUN_ID),
    "lane": "evaluation",
    "direction_version": 68,
    "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "auth_mode": "unauthenticated public GitHub REST API (no credential present in the team-job environment)",
    "run_under_resume": str(RESUMED),
    "snapshot_head": SNAPSHOT_HEAD,
    "capture_limitations": limitations,
    "network_scope": ("Read-only GitHub REST API metadata needed to diagnose the orchestration "
                      "failure of run 50223369084. No benchmark, falsifier, retrieval, "
                      "OpenCaseLaw or model call."),
    "sweep_run_ids": sweep_ids,
    "sweep_reuse_note": ("Run/job captures for sweep rows already present in the predecessor "
                         "committed capture results/evaluation/orchestration/50223369084_github_api/ "
                         "are reused byte-identically with provenance recorded per file; the two "
                         "newest product runs are captured fresh."),
    "job_log_http_status": log_status,
    "n_files": len(files) + 1,
    "files": files,
}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")
print(json.dumps({"out": str(OUT), "n_files": len(files) + 1,
                  "log_status": log_status, "sweep_ids": sweep_ids}, indent=2))
