#!/usr/bin/env python3
"""READ-ONLY public GitHub REST capture for evaluation operational resume 50417858952.

Captures run/job/step metadata for the resumed snapshot run 50415100084 (now
completed, conclusion=failure, team job success / audit job step-5 failure) and
the current resume run 50417858952, the unauthenticated job-log HTTP status
(403 admin-gated), the remote refs delta, and a bounded cross-lane run-history
sample used to test whether the audit-leg fast failure is evaluation-specific or
lane-wide. No token is used; no repo state is written outside this lane
namespace; outputs go under results/evaluation/orchestration/50417858952_github_api/.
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
OUT = REPO / "results/evaluation/orchestration/50417858952_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
RESUMED_RUN = "50415100084"
CURRENT_RUN = "50417858952"
HISTORY_SAMPLE = 12  # most recent completed core-lane runs, bounded API budget


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
                         "captured_at_utc": now(), "payload": data})
        files.append(name)
        return st, data

    st_run, run = get_json(f"run_{RESUMED_RUN}.json", f"{API}/actions/runs/{RESUMED_RUN}")
    st_jobs, jobs = get_json(f"jobs_{RESUMED_RUN}.json",
                             f"{API}/actions/runs/{RESUMED_RUN}/jobs?per_page=100")
    job_ids = {}
    for j in (jobs.get("jobs") or []) if isinstance(jobs, dict) else []:
        job_ids[j.get("name", "?")] = j.get("id")
        if j.get("id") is not None:
            get_json(f"annotations_checkrun_{j['id']}_{j.get('name','job')}.json",
                     f"{API}/check-runs/{j['id']}/annotations")
            st_log, body, ctype = fetch(f"{API}/actions/jobs/{j['id']}/logs")
            save_json(f"logs_probe_{j['id']}_{j.get('name','job')}.json", {
                "_url": f"{API}/actions/jobs/{j['id']}/logs",
                "_http_status": st_log, "_content_type": ctype,
                "body_prefix": body[:400].decode("utf-8", "replace"),
                "note": "Unauthenticated job logs endpoint; admin rights required. No token used.",
                "captured_at_utc": now(),
            })
            files.append(f"logs_probe_{j['id']}_{j.get('name','job')}.json")

    st_cur, _ = get_json(f"run_{CURRENT_RUN}.json", f"{API}/actions/runs/{CURRENT_RUN}")
    get_json(f"jobs_{CURRENT_RUN}.json", f"{API}/actions/runs/{CURRENT_RUN}/jobs?per_page=100")

    # Bounded cross-lane history sample: does the audit-leg fast failure recur
    # outside the evaluation lane? One list request + one jobs request per run.
    st_list, listing = get_json(
        "runs_core_lane_recent.json",
        f"{API}/actions/workflows/core-lane.yml/runs?per_page=40&status=completed")
    history = []
    for r in ((listing.get("workflow_runs") or []) if isinstance(listing, dict) else [])[:HISTORY_SAMPLE]:
        rid = r.get("id")
        if rid is None:
            continue
        _, jr = get_json(f"jobs_hist_{rid}.json", f"{API}/actions/runs/{rid}/jobs?per_page=100")
        entry = {
            "run_id": rid,
            "name": r.get("name"),
            "run_conclusion": r.get("conclusion"),
            "head_sha": r.get("head_sha"),
            "created_at": r.get("created_at"),
            "jobs": [
                {
                    "name": j.get("name"),
                    "conclusion": j.get("conclusion"),
                    "duration_s": (
                        None if not (j.get("started_at") and j.get("completed_at"))
                        else int((__import__("datetime").datetime.fromisoformat(
                            j["completed_at"].replace("Z", "+00:00"))
                            - __import__("datetime").datetime.fromisoformat(
                                j["started_at"].replace("Z", "+00:00"))).total_seconds())),
                    "failed_steps": [s.get("name") for s in (j.get("steps") or [])
                                     if s.get("conclusion") == "failure"],
                }
                for j in ((jr.get("jobs") or []) if isinstance(jr, dict) else [])
            ],
        }
        history.append(entry)
    save_json("audit_leg_history_sample.json", {
        "schema": "lex-evaluation-audit-leg-history-sample/1",
        "captured_at_utc": now(),
        "source": "PUBLIC_GITHUB_REST_API_UNAUTHENTICATED",
        "list_http_status": st_list,
        "sample_size": len(history),
        "runs": history,
        "note": "Bounded sample of the most recent completed core-lane runs; "
                "job-log bodies are NOT accessible unauthenticated (HTTP 403), so "
                "failure MECHANISM remains INFERRED_NOT_OBSERVED.",
    })
    files.append("audit_leg_history_sample.json")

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
        "generated_at_utc": now(),
        "source": "PUBLIC_GITHUB_REST_API_UNAUTHENTICATED_PLUS_GIT_LS_REMOTE",
        "resumed_run_id": RESUMED_RUN,
        "current_run_id": CURRENT_RUN,
        "resumed_run_http_status": st_run,
        "resumed_jobs_http_status": st_jobs,
        "current_run_http_status": st_cur,
        "history_list_http_status": st_list,
        "job_ids": job_ids,
        "files": sorted(set(files)),
        "sha256": {f: hashlib.sha256((OUT / f).read_bytes()).hexdigest()
                   for f in sorted(set(files))},
        "note": "Raw REST captures only; no token, no repo mutation outside this namespace.",
    }
    save_json("MANIFEST.json", manifest)
    print(json.dumps({"run_http": st_run, "jobs_http": st_jobs,
                      "current_run_http": st_cur, "history_list_http": st_list,
                      "job_ids": job_ids, "history_sample": len(history),
                      "n_files": len(manifest["files"])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
