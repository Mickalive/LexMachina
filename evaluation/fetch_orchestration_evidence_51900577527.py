#!/usr/bin/env python3
"""Fetch (once) GitHub platform evidence for run 51899528771 and for this
operational-resume dispatch run 51900577527.

WHY THIS EXISTS (cycle 51900577527, direction v68)
--------------------------------------------------
Run 51899528771 was dispatched as an operational resume of run 51897611594
(snapshot ee100c41 == cycle/core/evaluation/51897611594/team).  Its **team job
succeeded completely** (all steps success, including ``Validate active MVP
producer state``, ``Clean generated junk``, ``Enforce lane write scope`` and
``Persist team snapshot``) and committed three new in-scope files (commit
538af278): ``evaluation/minimal_falsifier_v68.py``,
``results/evaluation/minimal_falsifier_v68/test_51897611594.json`` and
``results/evaluation/minimal_falsifier_v68/test_51897611594.md`` -- a repeat of
the closed mapping-free retrieval/counter-authority measurement (direction v68
ordered item 5: a further same-question cycle is zero delta and must be
recorded as operational, not as evidence; the measurement functions are reused
unchanged from ``evaluation.mapping_free_recall_falsifier``).  Its **audit job
failed** at ``Independent audit`` with the LLM provider's ``Free usage limit
reached.`` message followed by ``OpenCode failed without transient/auth
signature (rc=1)`` -- so the audit step never wrote
``reports/audit/evaluation/CYCLE_51899528771.md`` or
``results/audit/evaluation/CYCLE_51899528771_GATE.json``, the scope/read-gate
and audit-snapshot steps were skipped, integrate was skipped, no ``/audit`` ref
exists, and lab/evaluation was not promoted.  The resilience job then dispatched
this resume from the persisted snapshot
``cycle/core/evaluation/51899528771/team``.

That audit-leg failure is the same provider-quota rc-1 class diagnosed on runs
51879788899, 51886336530, 51893327853 and 51897005683.  The checkout credential
works for run 51899528771, so the exact step log is fetched and hashed here so
every later diagnosis reads committed bytes.

The audit job's step text lives only in the GitHub Actions logs.  Job-level
``/actions/jobs/<id>/logs`` answers 401/403 for this checkout token, so the logs
are taken from the run-level ``/actions/runs/<id>/logs`` zip (200) and the exact
per-step log file is extracted from it; the source URL, archive sha256 and
extracted step-file sha256 are recorded so every later diagnosis reads committed
bytes and can tell which surface was used.  Read-only GET requests only; the
token is read from the checkout credential helper and never written to disk or
into any artifact.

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
FAILED = 51899528771            # producer/resume run whose audit leg died
SELF = 51900577527              # this operational-resume run
AUDIT_STEP_FILE = "audit/5_Independent audit.txt"
RESILIENCE_STEP_FILE = "resilience/3_Recover failed chain and wake supervisor.txt"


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
        return super().redirect_request(req, fp, code, msg, headers, newurl)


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
    with opener.open(req, timeout=120) as resp:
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
            "path": rec.get("path"),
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


def _run_logs(rid: int, token: str) -> tuple[bytes, str]:
    """Return (zip bytes, source url) for the run-level logs archive."""
    status, blob = _get(f"/actions/runs/{rid}/logs", token)
    if status != 200 or blob[:2] != b"PK":
        raise RuntimeError(f"run-level logs unavailable for {rid}: status={status}")
    return blob, f"GET {API}/actions/runs/{rid}/logs"


def _step_log_record(rid: int, job_name: str, step_file: str, tag: str,
                     needle: str, stamp: str, token: str, out_dir: Path,
                     want_lines: tuple[str, ...] = ()) -> str:
    blob, source = _run_logs(rid, token)
    zf = zipfile.ZipFile(io.BytesIO(blob))
    names = zf.namelist()
    if step_file not in names:
        raise RuntimeError(f"step file {step_file} not in {rid} logs: {names}")
    text = zf.read(step_file).decode("utf-8", "replace")
    i = text.find(needle)
    if i < 0:
        i = text.rfind(needle)          # never silently drop the record
    excerpt = text[max(0, i - 500): i + 1700] if i >= 0 else ""
    raw = {
        "fetched_at_utc": stamp,
        "source": source,
        "log_archive_source_note": (
            "job-level /actions/jobs/<id>/logs answers 401/403 for this "
            "checkout token, so the run-level logs zip is used and the exact "
            "per-step file is extracted from it; hashes below are over that "
            "extracted step file bytes"),
        "http_status": 200,
        "run_id": rid,
        "job_name": job_name,
        "step_file": step_file,
        "archive_sha256": hashlib.sha256(blob).hexdigest(),
        "log_bytes": len(text.encode("utf-8")),
        "log_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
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

    for rid in (FAILED, SELF):
        rec = _run_record(rid, stamp, token)
        p = out_dir / f"{SELF}_run_{rid}.json"
        p.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
        written.append(p.name)

    failed_jobs = _jobs_record(FAILED, stamp, token)
    p = out_dir / f"{SELF}_jobs_{FAILED}.json"
    p.write_text(json.dumps(failed_jobs, indent=2, sort_keys=True) + "\n")
    written.append(p.name)

    audit_job = next((j for j in failed_jobs["jobs"] if j.get("name") == "audit"), None)
    if audit_job is None:
        print("EVIDENCE_FETCH_UNAVAILABLE: no audit job on failed run", file=sys.stderr)
        return 2
    written.append(_step_log_record(
        FAILED, "audit", AUDIT_STEP_FILE, f"audit_step_raw_{FAILED}",
        "Free usage limit reached", stamp, token, out_dir,
        want_lines=("Free usage limit reached", "OpenCode failed without transient/auth signature",
                    "Process completed with exit code 1", "LEX_MODEL_POOL",
                    "selected=opencode/")))

    resil = next((j for j in failed_jobs["jobs"] if j.get("name") == "resilience"), None)
    if resil is not None:
        written.append(_step_log_record(
            FAILED, "resilience", RESILIENCE_STEP_FILE,
            f"resilience_raw_{FAILED}", "Operational recovery dispatched",
            stamp, token, out_dir,
            want_lines=("Operational recovery dispatched", "Core finalizer:",
                        "https://github.com/Mickalive/LexMachina/actions/runs/")))

    print(json.dumps({"verdict": "EVIDENCE_FETCHED", "n_files": len(written),
                      "files": written, "fetched_at_utc": stamp}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
