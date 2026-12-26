#!/usr/bin/env python3
"""Fetch (once) GitHub platform evidence for the operationally failed producer
run 51874691823 and the operational-resume dispatch that produced the current
run 51879788899.

WHY THIS EXISTS (cycle 51879788899, direction v68)
--------------------------------------------------
Run 51874691823's producer snapshot (commit 71d14f10) contains complete, valid
v68 lane work, but the team job failed at ``Run lane cycle`` with exit 78:
the control-plane wrapper's 2700-second work quantum expired
(``LEX_WORK_QUANTUM_EXPIRED``) after the artifacts had been written.  Because
``Run lane cycle`` failed, the workflow skipped state validation and the write
scope guard, skipped audit/integrate, and the resilience job dispatched THIS
resume from snapshot ``cycle/core/evaluation/51874691823/team``.

The failing step text lives only in the GitHub Actions job log, so it is
fetched exactly once, committed verbatim (metadata + hash + excerpt), and all
later diagnosis reads the committed bytes.  Read-only GET requests only; the
token is read from the checkout credential helper and never written.

Exit codes: 0 evidence written, 2 platform/token unavailable.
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
FAILED = 51874691823
SELF = 51879788899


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
    try:
        decoded = base64.b64decode(out.split(" ", 2)[2]).decode()
    except Exception:
        return None
    if ":" not in decoded:
        return None
    return decoded.split(":", 1)[1]


class _StripAuthOnCrossHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        if urllib.parse.urlparse(newurl).netloc != urllib.parse.urlparse(req.full_url).netloc:
            req = urllib.request.Request(
                newurl,
                headers={k: v for k, v in req.headers.items()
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

    for rid in (FAILED, SELF):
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
                "html_url": rec.get("html_url"),
            },
        }
        p = out_dir / f"{SELF}_run_{rid}.json"
        p.write_text(json.dumps(keep, indent=2, sort_keys=True) + "\n")
        written.append(p.name)

    status, body = _get(f"/actions/runs/{FAILED}/jobs?per_page=30", token)
    rec = json.loads(body)
    keep = {
        "fetched_at_utc": stamp,
        "http_status": status,
        "source": f"GET {API}/actions/runs/{FAILED}/jobs?per_page=30",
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
    p = out_dir / f"{SELF}_jobs_{FAILED}.json"
    p.write_text(json.dumps(keep, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    jobs = keep["jobs"]
    team = next((j for j in jobs if j.get("name") == "team"), None)
    if team is None:
        print("EVIDENCE_FETCH_UNAVAILABLE: no team job on failed run", file=sys.stderr)
        return 2
    lstatus, log = _get(f"/actions/jobs/{team['id']}/logs", token)
    text = log.decode("utf-8", "replace")
    needle = "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700"
    i = text.find(needle)
    excerpt = text[max(0, i - 500): i + 900] if i >= 0 else ""
    if i < 0:
        # Fallback: last occurrence of the warning token, never the first
        # occurrence (the first may be the wrapper's own `grep -n` output).
        i = text.rfind("LEX_WORK_QUANTUM_EXPIRED")
        excerpt = text[max(0, i - 500): i + 900] if i >= 0 else ""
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
    p = out_dir / f"{SELF}_team_step_raw_{FAILED}.json"
    p.write_text(json.dumps(raw, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    res = next((j for j in jobs if j.get("name") == "resilience"), None)
    if res is not None:
        try:
            rstatus, rlog = _get(f"/actions/jobs/{res['id']}/logs", token)
            rtext = rlog.decode("utf-8", "replace")
            keep_lines = [ln for ln in rtext.splitlines()
                          if ("Operational recovery dispatched" in ln
                              or "Core finalizer:" in ln
                              or "no producer snapshot survived" in ln
                              or "resume_from_run_id" in ln)]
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
            p = out_dir / f"{SELF}_resilience_raw_{FAILED}.json"
            p.write_text(json.dumps(rraw, indent=2, sort_keys=True) + "\n")
            written.append(p.name)
        except Exception as exc:
            p = out_dir / f"{SELF}_resilience_raw_{FAILED}.json"
            p.write_text(json.dumps({
                "fetched_at_utc": stamp,
                "source": f"GET {API}/actions/jobs/{res['id']}/logs",
                "error": f"{type(exc).__name__}: {exc}",
                "verdict": "RESILIENCE_LOG_UNAVAILABLE",
            }, indent=2, sort_keys=True) + "\n")
            written.append(p.name)

    print(json.dumps({"verdict": "EVIDENCE_FETCHED", "n_files": len(written),
                      "files": written, "fetched_at_utc": stamp}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
