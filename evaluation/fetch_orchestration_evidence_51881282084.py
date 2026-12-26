#!/usr/bin/env python3
"""Fetch (once) GitHub platform evidence for the operationally failed producer
run 51880814588, for the audit-leg failure of run 51879788899, and for this
operational-resume dispatch run 51881282084.

WHY THIS EXISTS (cycle 51881282084, direction v68)
--------------------------------------------------
Run 51880814588 resumed producer snapshot ``cycle/core/evaluation/51880814588/team``
(= 8b78f421, the complete deliverable committed by run 51879788899) and its team
job failed at ``Run lane cycle`` with exit 67 ``LEX_ZERO_DELTA_REPAIR``: the
wrapper's delta guard fired because HEAD and the working tree were unchanged --
the deliverable it was asked to verify was ALREADY committed.  Its
``Validate active MVP producer state`` / ``Enforce lane write scope`` steps were
SKIPPED, audit and integrate were SKIPPED, and ``Persist team snapshot`` reported
``nothing to commit, working tree clean`` before force-pushing the parent head.

The immediately preceding run 51879788899 is the other half of the same stall:
its team job SUCCEEDED and committed 8b78f421, but its ``Independent audit`` step
failed because the auditor model returned ``Free usage limit reached`` and the
wrapper classified it as neither transient nor auth (``rc=1``), so no gate file
was written, no promotion happened and the snapshot is still unaudited.

The failing step text lives only in the GitHub Actions job logs, so it is fetched
exactly once, committed verbatim (metadata + hash + excerpt), and all later
diagnosis reads the committed bytes.  Read-only GET requests only; the token is
read from the checkout credential helper and never written.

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
FAILED = 51880814588            # operationally failed producer/resume run (rc 67)
AUDIT_FAILED = 51879788899      # producer run whose independent audit leg died
SELF = 51881282084              # this operational-resume run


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
            return req
        return super().redirect_request(req, fp, code, msg, newurl, headers)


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


def _run_record(rid: int, stamp: str, token: str) -> dict:
    status, body = _get(f"/actions/runs/{rid}", token)
    rec = json.loads(body)
    return {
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


def _jobs_record(rid: int, stamp: str, token: str) -> dict:
    status, body = _get(f"/actions/runs/{rid}/jobs?per_page=30", token)
    rec = json.loads(body)
    return {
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


def _log_record(job: dict, tag: str, needle: str, stamp: str, token: str,
                out_dir: Path, want_lines: tuple[str, ...] = ()) -> str:
    lstatus, log = _get(f"/actions/jobs/{job['id']}/logs", token)
    text = log.decode("utf-8", "replace")
    i = text.find(needle)
    if i < 0:
        i = text.rfind(needle)          # never silently drop the record
    excerpt = text[max(0, i - 600): i + 1200] if i >= 0 else ""
    raw = {
        "fetched_at_utc": stamp,
        "source": f"GET {API}/actions/jobs/{job['id']}/logs",
        "http_status": lstatus,
        "job_id": job["id"],
        "job_name": job.get("name"),
        "log_bytes": len(log),
        "log_sha256": hashlib.sha256(log).hexdigest(),
        "needle": needle,
        "needle_offset": i,
        "excerpt_is_verbatim_slice": True,
        "excerpt": excerpt,
    }
    if want_lines:
        raw["matching_lines_are_verbatim"] = True
        raw["matching_lines"] = [ln for ln in text.splitlines()
                                 if any(w in ln for w in want_lines)]
    p = out_dir / f"{SELF}_{tag}.json"
    p.write_text(json.dumps(raw, indent=2, sort_keys=True) + "\n")
    return p.name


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

    for rid in (FAILED, AUDIT_FAILED, SELF):
        rec = _run_record(rid, stamp, token)
        p = out_dir / f"{SELF}_run_{rid}.json"
        p.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
        written.append(p.name)

    failed_jobs = _jobs_record(FAILED, stamp, token)
    p = out_dir / f"{SELF}_jobs_{FAILED}.json"
    p.write_text(json.dumps(failed_jobs, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    audit_jobs = _jobs_record(AUDIT_FAILED, stamp, token)
    p = out_dir / f"{SELF}_jobs_{AUDIT_FAILED}.json"
    p.write_text(json.dumps(audit_jobs, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    team = next((j for j in failed_jobs["jobs"] if j.get("name") == "team"), None)
    if team is None:
        print("EVIDENCE_FETCH_UNAVAILABLE: no team job on failed run", file=sys.stderr)
        return 2
    written.append(_log_record(
        team, f"team_step_raw_{FAILED}", "##[error]LEX_ZERO_DELTA_REPAIR",
        stamp, token, out_dir,
        want_lines=("LEX_ZERO_DELTA_REPAIR", "exit code 67",
                    "nothing to commit, working tree clean",
                    "Switched to a new branch 'cycle/core/evaluation/"))) 

    audit = next((j for j in audit_jobs["jobs"] if j.get("name") == "audit"), None)
    if audit is not None:
        written.append(_log_record(
            audit, f"audit_step_raw_{AUDIT_FAILED}",
            "OpenCode failed without transient/auth signature (rc=1)",
            stamp, token, out_dir,
            want_lines=("Free usage limit reached",
                        "OpenCode failed without transient/auth signature",
                        "Independent audit")))

    res = next((j for j in failed_jobs["jobs"] if j.get("name") == "resilience"), None)
    if res is not None:
        written.append(_log_record(
            res, f"resilience_raw_{FAILED}", "Operational recovery dispatched",
            stamp, token, out_dir,
            want_lines=("Operational recovery dispatched", "Core finalizer:",
                        "resume_from_run_id", "no producer snapshot survived")))

    print(json.dumps({"verdict": "EVIDENCE_FETCHED", "n_files": len(written),
                      "files": written, "fetched_at_utc": stamp}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
