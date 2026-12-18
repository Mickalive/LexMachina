#!/usr/bin/env python3
"""READ-ONLY public GitHub REST capture for evaluation operational resume 50413358031.

Captures run/job/step metadata for the resumed snapshot run 50411380702 and the
current resume run 50413358031, the unauthenticated job-log HTTP status (403
admin-gated), and the remote refs delta. No token is used; no repo state is
written outside this lane namespace; outputs go under
results/evaluation/orchestration/50413358031_github_api/.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50413358031_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
RESUMED_RUN = "50411380702"
CURRENT_RUN = "50413358031"


def fetch(url: str, timeout: int = 30) -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-resume-capture"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("content-type", "") if e.headers else ""
    except Exception as e:  # network failure recorded, never fatal
        return 0, json.dumps({"error": repr(e)}).encode(), ""


def save_json(name: str, obj) -> None:
    (OUT / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n",
                            encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []

    def get_json(name: str, url: str):
        st, body, ctype = fetch(url)
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:
            data = {"_non_json_body_prefix": body[:500].decode("utf-8", "replace")}
        save_json(name, {"_url": url, "_http_status": st, "_content_type": ctype,
                         "captured_at_utc": datetime.now(timezone.utc).strftime(
                             "%Y-%m-%dT%H:%M:%SZ"),
                         "payload": data})
        files.append(name)
        return st, data

    st_run, run = get_json(f"run_{RESUMED_RUN}.json", f"{API}/actions/runs/{RESUMED_RUN}")
    st_jobs, jobs = get_json(f"jobs_{RESUMED_RUN}.json",
                             f"{API}/actions/runs/{RESUMED_RUN}/jobs?per_page=100")
    job_ids = {}
    for j in (jobs.get("jobs") or []) if isinstance(jobs, dict) else []:
        job_ids[j.get("name", "?")] = j.get("id")
        if j.get("id") is not None:
            get_json(f"job_{j['id']}_{j.get('name','job')}.json",
                     f"{API}/actions/jobs/{j['id']}")
    # annotations via the runs/check-runs endpoints (unauthenticated; 404/403 recorded)
    get_json(f"annotations_run_{RESUMED_RUN}.json",
             f"{API}/actions/runs/{RESUMED_RUN}/annotations")
    for name, jid in job_ids.items():
        if jid is None:
            continue
        get_json(f"annotations_checkrun_{jid}_{name}.json",
                 f"{API}/check-runs/{jid}/annotations")
        st_log, body, ctype = fetch(f"{API}/actions/jobs/{jid}/logs")
        save_json(f"logs_probe_{jid}_{name}.json", {
            "_url": f"{API}/actions/jobs/{jid}/logs",
            "_http_status": st_log, "_content_type": ctype,
            "body_prefix": body[:400].decode("utf-8", "replace"),
            "note": "Unauthenticated job logs endpoint; admin rights required. No token used.",
            "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
        files.append(f"logs_probe_{jid}_{name}.json")

    st_cur, _ = get_json(f"run_{CURRENT_RUN}.json", f"{API}/actions/runs/{CURRENT_RUN}")
    get_json(f"jobs_{CURRENT_RUN}.json", f"{API}/actions/runs/{CURRENT_RUN}/jobs?per_page=100")

    refs = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO, capture_output=True,
                          text=True, timeout=120)
    (OUT / "remote_refs_all.txt").write_text(refs.stdout, encoding="utf-8")
    files.append("remote_refs_all.txt")
    for rid in (RESUMED_RUN, CURRENT_RUN):
        sel = "\n".join(ln for ln in refs.stdout.splitlines()
                        if f"/{rid}/" in ln) + ("\n" if any(f"/{rid}/" in ln for ln in refs.stdout.splitlines()) else "")
        (OUT / f"remote_refs_{rid}.txt").write_text(sel, encoding="utf-8")
        files.append(f"remote_refs_{rid}.txt")

    manifest = {
        "schema": "lex-evaluation-orchestration-capture-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "PUBLIC_GITHUB_REST_API_UNAUTHENTICATED_PLUS_GIT_LS_REMOTE",
        "resumed_run_id": RESUMED_RUN,
        "current_run_id": CURRENT_RUN,
        "resumed_run_http_status": st_run,
        "resumed_jobs_http_status": st_jobs,
        "current_run_http_status": st_cur,
        "job_ids": job_ids,
        "files": sorted(set(files)),
        "sha256": {f: hashlib.sha256((OUT / f).read_bytes()).hexdigest()
                   for f in sorted(set(files))},
        "note": "Raw REST captures only; no token, no repo mutation outside this namespace.",
    }
    save_json("MANIFEST.json", manifest)
    print(json.dumps({"run_http": st_run, "jobs_http": st_jobs,
                      "current_run_http": st_cur, "job_ids": job_ids,
                      "n_files": len(manifest["files"])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
