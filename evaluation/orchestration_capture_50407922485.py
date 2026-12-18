#!/usr/bin/env python3
"""READ-ONLY public GitHub REST capture for evaluation operational resume 50407922485.

Captures run/job/annotation metadata for the resumed run 50406971436 and the
current resume run 50407922485, the unauthenticated job-log HTTP status (403
admin-gated), and the remote refs delta. No token is used; no repo state is
written; outputs go under results/evaluation/orchestration/50407922485_github_api/.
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
OUT = REPO / "results/evaluation/orchestration/50407922485_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
RESUMED_RUN = "50406971436"
CURRENT_RUN = "50407922485"
AUDIT_JOB = "155526142677"
TEAM_JOB = "155523586090"


def fetch(url: str, timeout: int = 30) -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-resume-capture"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("content-type", "") if e.headers else ""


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
                         "payload": data})
        files.append(name)
        return st, data

    st_run, run = get_json(f"run_{RESUMED_RUN}.json", f"{API}/actions/runs/{RESUMED_RUN}")
    st_jobs, jobs = get_json(f"jobs_{RESUMED_RUN}.json",
                             f"{API}/actions/runs/{RESUMED_RUN}/jobs?per_page=100")
    get_json(f"annotations_audit_{AUDIT_JOB}.json",
             f"{API}/check-runs/{AUDIT_JOB}/annotations")
    get_json(f"annotations_team_{TEAM_JOB}.json",
             f"{API}/check-runs/{TEAM_JOB}/annotations")
    # unauthenticated log probe: record status and body prefix only
    st_log, body, ctype = fetch(f"{API}/actions/jobs/{AUDIT_JOB}/logs")
    save_json("logs_probe_audit_155526142677.json", {
        "_url": f"{API}/actions/jobs/{AUDIT_JOB}/logs",
        "_http_status": st_log, "_content_type": ctype,
        "body_prefix": body[:400].decode("utf-8", "replace"),
        "note": "Unauthenticated job logs endpoint; admin rights required. No token used."
    })
    files.append("logs_probe_audit_155526142677.json")

    get_json(f"run_{CURRENT_RUN}.json", f"{API}/actions/runs/{CURRENT_RUN}")
    get_json(f"jobs_{CURRENT_RUN}.json",
             f"{API}/actions/runs/{CURRENT_RUN}/jobs?per_page=100")

    refs = subprocess.run(
        ["git", "ls-remote", "origin", f"refs/heads/cycle/core/evaluation/{RESUMED_RUN}/*"],
        cwd=str(REPO), capture_output=True, text=True, timeout=60).stdout
    txt = refs
    (OUT / f"remote_refs_{RESUMED_RUN}.txt").write_text(txt, encoding="utf-8")
    files.append(f"remote_refs_{RESUMED_RUN}.txt")

    manifest = {
        "schema": "lex-evaluation-orchestration-capture/1",
        "run_id": CURRENT_RUN,
        "resumed_run_id": RESUMED_RUN,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "network": "read-only public GitHub REST, unauthenticated; no token used",
        "files": {
            f: hashlib.sha256((OUT / f).read_bytes()).hexdigest()
            for f in sorted(set(files))
        },
    }
    save_json("MANIFEST.json", manifest)
    print(json.dumps({"out": str(OUT.relative_to(REPO)), "files": len(manifest["files"]),
                      "resumed_run_http": st_run, "resumed_jobs_http": st_jobs,
                      "audit_log_http": st_log}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
