#!/usr/bin/env python3
"""Fetch (once) the GitHub platform evidence for the operationally failed run
51873947997 and its immediate chain, and persist it as committed raw artifacts
under results/evaluation/orchestration/ for run 51874691823.

WHY THIS EXISTS (cycle 51874691823, direction v68)
--------------------------------------------------
The lane's standing claim-discipline rule (factory-wide requirement 33) allows
a numeric/digest/attribution claim only together with (a) the committed machine
artifact, (b) the NAMED run id and (c) the NAMED commit that reproduce it.  The
diagnosis of an ORCHESTRATION failure cannot be recomputed offline from the
repository: the failing step name and its exact error text live only in the
GitHub Actions job log.  So the platform response is fetched exactly once,
committed verbatim (truncated log excerpt + full-log sha256 + byte length), and
every later claim is derived from the committed bytes.

Network: 1 authenticated read-only GitHub REST pass.  No write API call, no
workflow dispatch, no repository mutation.  The token is read from the checkout
credential helper (``git config http.https://github.com/.extraheader``) and is
never written to any artifact.

Exit codes: 0 evidence written, 2 platform/token unavailable (nothing written).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "results" / "evaluation" / "orchestration"

API = "https://api.github.com/repos/Mickalive/LexMachina"
RUNS = (51873947997, 51873253144, 51871290330)
SELF = 51874691823


def _token() -> str | None:
    try:
        out = subprocess.run(
            ["git", "config", "--get", "http.https://github.com/.extraheader"],
            cwd=REPO, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return None
    if not out.lower().startswith("authorization: basic "):
        return None
    b64 = out.split(" ", 2)[2]
    try:
        decoded = base64.b64decode(b64).decode()
    except Exception:
        return None
    if ":" not in decoded:
        return None
    return decoded.split(":", 1)[1]


class _StripAuthOnCrossHostRedirect(urllib.request.HTTPRedirectHandler):
    """The /logs endpoint 302s to an Azure blob URL.  urllib forwards every
    header (including Authorization) to the redirect target, and blob storage
    answers 401 to a GitHub bearer token.  Drop the credential whenever the
    redirect leaves api.github.com -- exactly what curl does by default."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        if urllib.parse.urlparse(newurl).netloc != urllib.parse.urlparse(req.full_url).netloc:
            req = urllib.request.Request(
                newurl, headers={k: v for k, v in req.headers.items()
                                 if k.lower() != "authorization"},
                origin_req_host=req.origin_req_host,
                unverifiable=True,
            )
        else:
            req = super().redirect_request(req, fp, code, msg, headers, newurl)
        return req


def _get(path: str, token: str, accept: str = "application/vnd.github+json"):
    req = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "lex-evaluation-evidence-fetch",
        },
    )
    opener = urllib.request.build_opener(_StripAuthOnCrossHostRedirect())
    with opener.open(req, timeout=60) as resp:
        return resp.status, resp.read()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    args = ap.parse_args(argv)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    token = _token()
    if not token:
        print("EVIDENCE_FETCH_UNAVAILABLE: no readable checkout credential", file=sys.stderr)
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    written: list[str] = []

    # 1. run records (incl. this run's own dispatch inputs -> resume_from_run_id)
    for rid in list(RUNS) + [SELF]:
        status, body = _get(f"/actions/runs/{rid}", token)
        rec = json.loads(body)
        keep = {
            "fetched_at_utc": stamp,
            "http_status": status,
            "source": f"GET {API}/actions/runs/{rid}",
            "run": {
                "id": rec.get("id"),
                "name": rec.get("name"),
                "run_number": rec.get("run_number"),
                "event": rec.get("event"),
                "status": rec.get("status"),
                "conclusion": rec.get("conclusion"),
                "head_branch": rec.get("head_branch"),
                "head_sha": rec.get("head_sha"),
                "created_at": rec.get("created_at"),
                "updated_at": rec.get("updated_at"),
                "run_attempt": rec.get("run_attempt"),
                "inputs": rec.get("inputs"),
                "html_url": rec.get("html_url"),
            },
        }
        p = out_dir / f"51874691823_run_{rid}.json"
        p.write_text(json.dumps(keep, indent=2, sort_keys=True) + "\n")
        written.append(p.name)

    # 2. job/step records for the failed chain
    for rid in RUNS:
        status, body = _get(f"/actions/runs/{rid}/jobs?per_page=30", token)
        rec = json.loads(body)
        keep = {
            "fetched_at_utc": stamp,
            "http_status": status,
            "source": f"GET {API}/actions/runs/{rid}/jobs?per_page=30",
            "total_count": rec.get("total_count"),
            "jobs": [
                {
                    "id": j.get("id"),
                    "name": j.get("name"),
                    "status": j.get("status"),
                    "conclusion": j.get("conclusion"),
                    "started_at": j.get("started_at"),
                    "completed_at": j.get("completed_at"),
                    "steps": [
                        {"name": s.get("name"), "status": s.get("status"),
                         "conclusion": s.get("conclusion"), "number": s.get("number")}
                        for s in (j.get("steps") or [])
                    ],
                }
                for j in (rec.get("jobs") or [])
            ],
        }
        p = out_dir / f"51874691823_jobs_{rid}.json"
        p.write_text(json.dumps(keep, indent=2, sort_keys=True) + "\n")
        written.append(p.name)

    # 3. the failing step's own text, verbatim, from the team job log of 51873947997
    jobs_status, jobs_body = _get("/actions/runs/51873947997/jobs?per_page=30", token)
    jobs = json.loads(jobs_body).get("jobs") or []
    team = next((j for j in jobs if j.get("name") == "team"), None)
    if team is None:
        print("EVIDENCE_FETCH_UNAVAILABLE: no team job on 51873947997", file=sys.stderr)
        return 2
    lstatus, log = _get(f"/actions/jobs/{team['id']}/logs", token,
                        accept="application/vnd.github+json")
    text = log.decode("utf-8", "replace")
    needle = "lane crossed protected scope:"
    i = text.find(needle)
    excerpt = text[max(0, i - 1200): i + 900] if i >= 0 else ""
    raw = {
        "fetched_at_utc": stamp,
        "source": f"GET {API}/actions/jobs/{team['id']}/logs",
        "http_status": lstatus,
        "team_job_id": team["id"],
        "log_bytes": len(log),
        "log_sha256": hashlib.sha256(log).hexdigest(),
        "needle": needle,
        "needle_offset": i,
        "excerpt_is_verbatim_slice": True,
        "excerpt": excerpt,
    }
    p = out_dir / "51874691823_team_step_raw_51873947997.json"
    p.write_text(json.dumps(raw, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    # 4. the resilience job's own text: the platform line that dispatched THIS
    #    run as an operational resume of 51873947997 (the resume provenance).
    res = next((j for j in jobs if j.get("name") == "resilience"), None)
    if res is not None:
        try:
            rstatus, rlog = _get(f"/actions/jobs/{res['id']}/logs", token)
            rtext = rlog.decode("utf-8", "replace")
            keep_lines = [ln for ln in rtext.splitlines()
                          if ("Operational recovery dispatched" in ln
                              or "Core finalizer:" in ln
                              or "no producer snapshot survived" in ln)]
            rraw = {
                "fetched_at_utc": stamp,
                "source": f"GET {API}/actions/jobs/{res['id']}/logs",
                "http_status": rstatus,
                "resilience_job_id": res["id"],
                "log_bytes": len(rlog),
                "log_sha256": hashlib.sha256(rlog).hexdigest(),
                "matching_lines_are_verbatim": True,
                "matching_lines": keep_lines,
            }
            pr = out_dir / "51874691823_resilience_raw_51873947997.json"
            pr.write_text(json.dumps(rraw, indent=2, sort_keys=True) + "\n")
            written.append(pr.name)
        except Exception as exc:  # provenance is recorded, never silently dropped
            pr = out_dir / "51874691823_resilience_raw_51873947997.json"
            pr.write_text(json.dumps({
                "fetched_at_utc": stamp,
                "source": f"GET {API}/actions/jobs/{res['id']}/logs",
                "error": f"{type(exc).__name__}: {exc}",
                "verdict": "RESILIENCE_LOG_UNAVAILABLE",
            }, indent=2, sort_keys=True) + "\n")
            written.append(pr.name)

    print(json.dumps({"verdict": "EVIDENCE_FETCHED", "n_files": len(written),
                      "files": written, "fetched_at_utc": stamp}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
