#!/usr/bin/env python3
"""Descriptive public-API captures for evaluation operational resume run 50229837146.

Resumes the persisted producer snapshot of run 50226896931 (team head
7a20fb1e3d44ff771122056fc06b789d537c8a91).

Writes ONLY under results/evaluation/orchestration/50229837146_github_api/.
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
RUN_ID = 50229837146
RESUMED = 50226896931
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
PRIOR_API_DIRS = [
    REPO / "results/evaluation/orchestration/50226896931_github_api",
    REPO / "results/evaluation/orchestration/50223369084_github_api",
]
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


def save(name: str, url: str, body: bytes, status: int, **extra) -> str:
    (OUT / name).write_bytes(body)
    rec = {"url": url, "http_status": status, "bytes": len(body), "sha256": sha(body)}
    rec.update(extra)
    files[name] = rec
    return name


def fetch_save(name: str, url: str) -> bytes:
    status, body = fetch(url)
    save(name, url, body, status)
    time.sleep(0.25)
    return body


def copy_prior(name: str, prior_name: str) -> bytes | None:
    for d in PRIOR_API_DIRS:
        p = d / prior_name
        if p.is_file():
            b = p.read_bytes()
            save(name, f"prior capture {p.relative_to(REPO)}", b, 200,
                 reused_from=str(p.relative_to(REPO)))
            return b
    return None


# ---- 1. Primary run under resume: 50226896931 -----------------------------
run_body = fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
jobs_body = fetch_save(f"jobs_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=100")
jobs = json.loads(jobs_body)
job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}

# Also copy the run-under-resume captures as sweep rows for self-consistency.
save(f"sweep_run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}", run_body, 200)
save(f"sweep_jobs_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=100",
     jobs_body, 200)

for name in ("team", "audit", "integrate", "resilience"):
    j = job_by_name.get(name)
    if not j:
        continue
    jid = j["id"]
    ann_body = fetch_save(f"annotations_{name}_{jid}.json",
                          f"{BASE}/check-runs/{jid}/annotations")
    if name in ("team", "audit"):
        save(f"annotations_sweep_{name}_{RESUMED}_{jid}.json",
             f"{BASE}/check-runs/{jid}/annotations", ann_body, 200)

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

# Reuse prior committed captures (50226896931's own prior sweep dir, then
# 50223369084's) when present; capture fresh rows otherwise.
for r in sweep_runs:
    rid = str(r["id"])
    run_name = f"sweep_run_{rid}.json"
    jobs_name = f"sweep_jobs_{rid}.json"
    if run_name not in files and jobs_name not in files:
        if not (copy_prior(run_name, f"sweep_run_{rid}.json")
                or copy_prior(run_name, f"run_{rid}.json")):
            fetch_save(run_name, f"{BASE}/actions/runs/{rid}")
        if not (copy_prior(jobs_name, f"sweep_jobs_{rid}.json")
                or copy_prior(jobs_name, f"jobs_{rid}.json")):
            fetch_save(jobs_name, f"{BASE}/actions/runs/{rid}/jobs?per_page=100")
        # For newly-fetched sweep runs, also capture team/audit annotations (light)
        prior_ann_seen = False
        for d in PRIOR_API_DIRS:
            if any(d.glob(f"annotations_sweep_*_{rid}_*.json")):
                prior_ann_seen = True
                break
        if not prior_ann_seen:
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
                      "failure of run 50226896931. No benchmark, falsifier, retrieval, "
                      "OpenCaseLaw or model call."),
    "sweep_run_ids": sweep_ids,
    "sweep_reuse_note": ("Run/job captures for sweep rows already present in the predecessor "
                         "committed captures results/evaluation/orchestration/50226896931_github_api/ "
                         "or 50223369084_github_api/ are reused byte-identically with provenance "
                         "recorded per file; rows absent from prior captures are captured fresh "
                         "(including the resumed run 50226896931 itself)."),
    "job_log_http_status": log_status,
    "n_files": len(files) + 1,
    "files": files,
}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")
print(json.dumps({"out": str(OUT), "n_files": len(files) + 1,
                  "log_status": log_status, "sweep_ids": sweep_ids}, indent=2))
