#!/usr/bin/env python3
"""Fetch (once) GitHub platform evidence for run 51911082237 (the producer
snapshot this operational-resume run 51911582052 resumes) and for this
dispatch run itself.

WHY THIS EXISTS (cycle 51911582052, direction v68)
--------------------------------------------------
Run 51911082237 was dispatched as the operational resume of run 51907488794
(snapshot 35f19f378 == cycle/core/evaluation/51907488794/team).  Its persisted
producer snapshot cycle/core/evaluation/51911082237/team is STILL 35f19f378
-- byte-identical to its predecessor -- so the run committed no durable delta.
The step text lives only in the GitHub Actions logs: job-level
``/actions/jobs/<id>/logs`` answers 401/403 for this checkout token, so the
logs are taken from the run-level ``/actions/runs/<id>/logs`` zip (200) and
the exact per-step file is extracted; source URL, archive sha256 and extracted
step-file sha256 are recorded so every later diagnosis reads committed bytes.
Read-only GET requests only; the token is read from the checkout credential
helper and never written to disk or into any artifact.

The failure needle is searched but never assumed: if no needle matches, the
record is still written with needle_found=false and a tail excerpt, so the
resume classifies the failure from bytes instead of from a prior run's
wording.  Because run 51911082237 died on the TEAM leg (audit never ran), the
team-cycle step file is the primary evidence and the audit job record is
written as an explicit "audit job skipped" record rather than a fabricated
step excerpt.

Exit codes: 0 evidence written, 2 platform/token unavailable.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "results" / "evaluation" / "orchestration"
API = "https://api.github.com/repos/Mickalive/LexMachina"
FAILED = 51911082237            # producer run whose team leg died (rc 67)
SELF = 51911582052             # this operational-resume run
TEAM_STEP_FILE = "team/6_Run lane cycle.txt"
RESILIENCE_STEP_FILE = "resilience/3_Recover failed chain and wake supervisor.txt"
PRIMARY_NEEDLE = "LEX_ZERO_DELTA_REPAIR"
RESILIENCE_NEEDLE = "Operational recovery dispatched"
POOL_NEEDLE = "LEX_MODEL_POOL"
NOTE = ("job-level /actions/jobs/<id>/logs answers 401/403 for this checkout "
        "token, so the run-level logs zip is used and the exact per-step file "
        "is extracted from it; hashes below are over that extracted step file "
        "bytes")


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
            return urllib.request.Request(
                newurl,
                headers={k: v for k, v in req.headers.items()
                         if k.lower() != "authorization"},
                origin_req_host=req.origin_req_host, unverifiable=True)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _get(url: str, token: str, accept: str = "application/vnd.github+json") -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": accept,
        "User-Agent": "lex-evaluation-fetch",
    })
    opener = urllib.request.build_opener(_StripAuthOnCrossHostRedirect())
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _step_raw(*, run: int, job_name: str, step_file: str, data: bytes,
              needle: str, source: str, archive_sha: str | None,
              fetched_at: str, http_status: int) -> dict:
    text = data.decode("utf-8", "replace")
    offset = text.find(needle)
    lines = [ln for ln in text.splitlines()
             if needle in ln or POOL_NEEDLE in ln or "exit code" in ln]
    if offset >= 0:
        start = max(0, offset - 400)
        end = min(len(text), offset + 600)
        excerpt, tail = text[start:end], False
    else:
        excerpt, tail = text[-800:], True
    return {
        "archive_sha256": archive_sha,
        "excerpt": excerpt,
        "excerpt_is_tail_fallback": tail,
        "excerpt_is_verbatim_slice": not tail,
        "fetched_at_utc": fetched_at,
        "http_status": http_status,
        "job_name": job_name,
        "log_archive_source_note": NOTE,
        "log_bytes": len(data),
        "log_sha256": _sha(data),
        "matching_lines": lines[:40],
        "matching_lines_are_verbatim": True,
        "needle": needle,
        "needle_found": offset >= 0,
        "needle_offset": offset,
        "run_id": run,
        "source": source,
        "step_file": step_file,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, default=SELF)
    ap.add_argument("--target", type=int, default=FAILED)
    ap.add_argument("--out", type=str, default=str(OUT_DIR))
    args = ap.parse_args()

    token = _token()
    if not token:
        print("token unavailable", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    target, run = args.target, args.run
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    api = f"{API}/actions/runs/{target}"

    # 1. run records (schema kept identical to prior cycles: run + source)
    for rid in (target, run):
        status, body = _get(f"{API}/actions/runs/{rid}", token)
        try:
            record = json.loads(body)
        except Exception:
            record = {"http_status": status,
                      "raw_head": body[:500].decode("utf-8", "replace")}
        (out_dir / f"{run}_run_{rid}.json").write_text(
            json.dumps({"fetched_at_utc": fetched_at,
                        "http_status": status,
                        "body_sha256": _sha(body),
                        "source": f"GET {API}/actions/runs/{rid}",
                        "run": record}, indent=2, sort_keys=True) + "\n")

    # 2. jobs (full job records, as prior cycles stored them)
    jobs_by_run: dict[int, list[dict]] = {}
    for rid in (target, run):
        status, body = _get(f"{API}/actions/runs/{rid}/jobs?per_page=100", token)
        try:
            payload = json.loads(body)
            jobs = payload.get("jobs", [])
            total = payload.get("total_count")
        except Exception:
            jobs, total = [], None
        jobs_by_run[rid] = jobs
        (out_dir / f"{run}_jobs_{rid}.json").write_text(
            json.dumps({"fetched_at_utc": fetched_at,
                        "http_status": status,
                        "source": f"GET {API}/actions/runs/{rid}/jobs",
                        "total_count": total,
                        "jobs": jobs}, indent=2, sort_keys=True) + "\n")

    # 3. run-level logs zip: extract the two step files that carry the verdict
    status, zip_bytes = _get(f"{api}/logs", token)
    archive_sha = _sha(zip_bytes) if status == 200 and zip_bytes[:2] == b"PK" else None
    extracted: dict[str, bytes] = {}
    if archive_sha:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
        for name in zf.namelist():
            if name in (TEAM_STEP_FILE, RESILIENCE_STEP_FILE):
                extracted[name] = zf.read(name)
        (out_dir / f"{run}_logs_{target}.zip.sha256").write_text(
            f"{archive_sha}  {api}/logs\n")
    else:
        (out_dir / f"{run}_logs_{target}_http_status.txt").write_text(
            str(status) + "\n")

    source = f"GET {api}/logs"
    if TEAM_STEP_FILE in extracted:
        rec = _step_raw(run=target, job_name="team", step_file=TEAM_STEP_FILE,
                        data=extracted[TEAM_STEP_FILE], needle=PRIMARY_NEEDLE,
                        source=source, archive_sha=archive_sha,
                        fetched_at=fetched_at, http_status=status)
        (out_dir / f"{run}_team_step_raw_{target}.json").write_text(
            json.dumps(rec, indent=2, sort_keys=True) + "\n")
    if RESILIENCE_STEP_FILE in extracted:
        rec = _step_raw(run=target, job_name="resilience",
                        step_file=RESILIENCE_STEP_FILE,
                        data=extracted[RESILIENCE_STEP_FILE],
                        needle=RESILIENCE_NEEDLE, source=source,
                        archive_sha=archive_sha, fetched_at=fetched_at,
                        http_status=status)
        (out_dir / f"{run}_resilience_raw_{target}.json").write_text(
            json.dumps(rec, indent=2, sort_keys=True) + "\n")

    # 4. audit job record: it never executed (needs.team != success)
    audit_job = next((j for j in jobs_by_run.get(target, [])
                      if (j.get("name") or "").lower() == "audit"), None)
    (out_dir / f"{run}_audit_job_skipped_{target}.json").write_text(
        json.dumps({
            "fetched_at_utc": fetched_at,
            "job_name": "audit",
            "job_id": audit_job.get("id") if audit_job else None,
            "conclusion": audit_job.get("conclusion") if audit_job else "missing",
            "status": audit_job.get("status") if audit_job else "missing",
            "steps": audit_job.get("steps", []) if audit_job else [],
            "why": ("the audit job is gated on needs.team.result == 'success'; "
                    "the team job of the resumed run failed at 'Run lane cycle' "
                    "with rc 67, so the audit job never executed and no "
                    "step-level audit log exists to fetch"),
            "step_file_exists_in_archive": False,
            "source": f"GET {API}/actions/runs/{target}/jobs",
        }, indent=2, sort_keys=True) + "\n")

    team_steps = {s.get("name"): s.get("conclusion")
                  for j in jobs_by_run.get(target, [])
                  if (j.get("name") or "") == "team"
                  for s in j.get("steps", [])}
    summary = {
        "schema": "lex-evaluation-orchestration-fetch/1",
        "run_id": run,
        "target_run_id": target,
        "fetched_at_utc": fetched_at,
        "api": API,
        "log_zip_http_status": status,
        "log_zip_sha256": archive_sha,
        "needles": {"team_step": PRIMARY_NEEDLE,
                    "resilience_step": RESILIENCE_NEEDLE},
        "team_step_extracted": TEAM_STEP_FILE in extracted,
        "resilience_step_extracted": RESILIENCE_STEP_FILE in extracted,
        "team_step_conclusions": team_steps,
        "jobs_target": [{"name": j.get("name"), "conclusion": j.get("conclusion"),
                         "steps": [{"name": s.get("name"),
                                    "conclusion": s.get("conclusion")}
                                   for s in j.get("steps", [])]}
                        for j in jobs_by_run.get(target, [])],
        "jobs_self": [{"name": j.get("name"), "conclusion": j.get("conclusion")}
                      for j in jobs_by_run.get(run, [])],
        "target_run_status": None,
        "target_run_conclusion": None,
        "needles_list": [PRIMARY_NEEDLE, RESILIENCE_NEEDLE],
    }
    try:
        run_rec = json.loads(
            (out_dir / f"{run}_run_{target}.json").read_text())["run"]
        summary["target_run_status"] = run_rec.get("status")
        summary["target_run_conclusion"] = run_rec.get("conclusion")
        summary["target_run_name"] = run_rec.get("name")
    except Exception:
        pass
    (out_dir / f"{run}_fetch_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"written": True,
                      "target_conclusion": summary["target_run_conclusion"],
                      "team_step_conclusions": team_steps,
                      "team_step_extracted": summary["team_step_extracted"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
