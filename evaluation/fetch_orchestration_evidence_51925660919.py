#!/usr/bin/env python3
"""Fetch (once) GitHub platform evidence for run 51922194968 (the producer
snapshot this operational-resume run 51925660919 resumes) and for this
dispatch run itself.

WHY THIS EXISTS (cycle 51925660919, direction v68)
--------------------------------------------------
Run 51922194968 was dispatched as the operational resume of run 51921296925
and committed 55facb66 ("evaluation cycle 51922194968 repair 0"), a complete
audit-ready deliverable on top of parent snapshot c65eb814
(cycle/core/evaluation/51921296925/team).  Its TEAM job succeeded all 12
steps (including Validate active MVP producer state, Enforce lane write scope
and Persist team snapshot), but its AUDIT job FAILED at step 5 "Independent
audit": the model pool requested opencode/x-preview-f-free, a free provider
returned a quota error, the OpenCode process exited rc=1 and the step ended
with "Process completed with exit code 1".  Audit steps 6/7 and integrate were
SKIPPED, no audit gate/report/ref was written and nothing was promoted; the
resilience job dispatched THIS operational resume from the persisted snapshot
cycle/core/evaluation/51922194968/team.

The audit step text lives only in the GitHub Actions logs.  Job-level
``/actions/jobs/<id>/logs`` answers 401/403 for this checkout token, so the
logs are taken from the run-level ``/actions/runs/<id>/logs`` zip (200) and
the exact per-step log file is extracted from it; the source URL, archive
sha256 and extracted step-file sha256 are recorded so every later diagnosis
reads committed bytes.  Read-only GET requests only; the token is read from
the checkout credential helper and never written to disk or into any artifact.

The failure needle is searched but never assumed: if no needle matches the
record is still written with needle_found=false and a tail excerpt, so the
resume classifies the failure from bytes instead of from a prior run's
wording.

Step ``.txt`` extracts are written for every entry of the log zip using the
established convention ``<run>_<entry with '/' and ' ' -> '_'>``; a later
entry whose derived name is already present is SKIPPED and recorded in
``<run>_step_extract_manifest.json`` so the collision policy is auditable.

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
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "results" / "evaluation" / "orchestration"
API = "https://api.github.com/repos/Mickalive/LexMachina"
FAILED = 51922194968            # resumed run whose AUDIT leg died (rc 1 quota)
SELF = 51925660919             # this operational-resume run
AUDIT_STEP_FILE = "audit/5_Independent audit.txt"
RESILIENCE_STEP_FILE = "resilience/3_Recover failed chain and wake supervisor.txt"
PRIMARY_NEEDLE = "Free usage limit reached"
SECONDARY_NEEDLE = "Process completed with exit code 1"
RC1_NEEDLE = "OpenCode failed without transient/auth signature"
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
    # byte offsets are the canonical measure (the decode above is lossy for
    # non-UTF-8 bytes, so char and byte offsets can differ); publish both.
    offset_b = data.find(needle.encode())
    offset_b2 = data.find(SECONDARY_NEEDLE.encode())
    offset_b3 = data.find(RC1_NEEDLE.encode())
    lines = [ln for ln in text.splitlines()
             if needle in ln or SECONDARY_NEEDLE in ln or RC1_NEEDLE in ln
             or POOL_NEEDLE in ln or "exit code" in ln]
    # the verdict-bearing lines must never be dropped by the cap: append every
    # line carrying the primary/secondary/rc1 needle after the capped list.
    verdict_lines = [ln for ln in text.splitlines()
                     if needle in ln or SECONDARY_NEEDLE in ln
                     or RC1_NEEDLE in ln]
    kept = lines[:40]
    for ln in verdict_lines:
        if ln not in kept:
            kept.append(ln)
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
        "matching_lines": kept,
        "matching_lines_are_verbatim": True,
        "matching_lines_capped_at_40_plus_verdict_lines": True,
        "needle": needle,
        "needle_found": offset >= 0,
        "needle_offset": offset,
        "needle_offset_bytes": offset_b,
        "secondary_needle": SECONDARY_NEEDLE,
        "secondary_needle_offset": text.find(SECONDARY_NEEDLE),
        "secondary_needle_offset_bytes": offset_b2,
        "rc1_needle": RC1_NEEDLE,
        "rc1_needle_offset": text.find(RC1_NEEDLE),
        "rc1_needle_offset_bytes": offset_b3,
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

    # 3. run-level logs zip for the resumed run: extract the step files that
    #    carry the verdict, plus every other entry as a .txt extract under the
    #    established name convention (collision-safe, collisions recorded).
    status, zip_bytes = _get(f"{api}/logs", token)
    archive_sha = _sha(zip_bytes) if status == 200 and zip_bytes[:2] == b"PK" else None
    extracted: dict[str, bytes] = {}
    written_steps: list[dict] = []
    skipped_steps: list[dict] = []
    if archive_sha:
        (out_dir / f"{run}_logs_{target}.zip.sha256").write_text(
            f"{archive_sha}  {api}/logs\n")
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
        for name in sorted(zf.namelist()):
            if name.endswith("/"):
                continue
            data = zf.read(name)
            if name in (AUDIT_STEP_FILE, RESILIENCE_STEP_FILE):
                extracted[name] = data
            flat = name.replace("/", "_").replace(" ", "_")
            dest = out_dir / f"{run}_{flat}"
            if dest.exists():
                if dest.read_bytes() == data:
                    written_steps.append({"zip_entry": name,
                                          "derived_name": dest.name,
                                          "bytes": len(data),
                                          "sha256": _sha(data),
                                          "reused_identical": True})
                else:
                    skipped_steps.append({"zip_entry": name,
                                          "derived_name": dest.name,
                                          "why": "name collision with "
                                                 "different bytes"})
                continue
            dest.write_bytes(data)
            written_steps.append({"zip_entry": name, "derived_name": dest.name,
                                  "bytes": len(data), "sha256": _sha(data)})
    else:
        (out_dir / f"{run}_logs_{target}_http_status.txt").write_text(
            str(status) + "\n")

    (out_dir / f"{run}_step_extract_manifest.json").write_text(
        json.dumps({"schema": "lex-evaluation-step-extract-manifest/1",
                    "run_id": run, "target_run_id": target,
                    "fetched_at_utc": fetched_at,
                    "source": f"GET {api}/logs",
                    "archive_sha256": archive_sha,
                    "n_written": len(written_steps),
                    "n_skipped_collision": len(skipped_steps),
                    "written": written_steps,
                    "skipped": skipped_steps}, indent=2, sort_keys=True) + "\n")

    source = f"GET {api}/logs"
    if AUDIT_STEP_FILE in extracted:
        rec = _step_raw(run=target, job_name="audit", step_file=AUDIT_STEP_FILE,
                        data=extracted[AUDIT_STEP_FILE], needle=PRIMARY_NEEDLE,
                        source=source, archive_sha=archive_sha,
                        fetched_at=fetched_at, http_status=status)
        (out_dir / f"{run}_audit_step_raw_{target}.json").write_text(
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

    # 4. audit job record: it FAILED at step 5 (provider quota / rc 1) and
    #    its write-gate/persist steps plus integrate were skipped.
    audit_job = next((j for j in jobs_by_run.get(target, [])
                      if (j.get("name") or "").lower() == "audit"), None)
    integrate_job = next((j for j in jobs_by_run.get(target, [])
                          if (j.get("name") or "").lower() == "integrate"), None)

    def _steps(job: dict | None) -> list[dict]:
        return [{"number": s.get("number"), "name": s.get("name"),
                 "status": s.get("status"), "conclusion": s.get("conclusion")}
                for s in (job or {}).get("steps", [])]

    audit_text = extracted.get(AUDIT_STEP_FILE, b"").decode("utf-8", "replace")
    quota_lines = [ln for ln in audit_text.splitlines()
                   if PRIMARY_NEEDLE in ln]
    rc1_lines = [ln for ln in audit_text.splitlines()
                 if RC1_NEEDLE in ln]
    exit1_lines = [ln for ln in audit_text.splitlines()
                   if SECONDARY_NEEDLE in ln]
    pool_lines = [ln for ln in audit_text.splitlines()
                  if POOL_NEEDLE in ln]
    (out_dir / f"{run}_audit_job_failed_{target}.json").write_text(
        json.dumps({
            "fetched_at_utc": fetched_at,
            "job_name": "audit",
            "job_id": audit_job.get("id") if audit_job else None,
            "conclusion": audit_job.get("conclusion") if audit_job else "missing",
            "status": audit_job.get("status") if audit_job else "missing",
            "steps": _steps(audit_job),
            "failing_step": "Independent audit (step 5)",
            "write_gate_step": "skipped",
            "persist_audit_snapshot_step": "skipped",
            "integrate_job_conclusion": (integrate_job or {}).get("conclusion"),
            "integrate_job_status": (integrate_job or {}).get("status"),
            "provider_quota_lines": quota_lines,
            "opencode_rc1_lines": rc1_lines,
            "exit_code_1_lines": exit1_lines,
            "model_pool_lines": pool_lines,
            "step_file": AUDIT_STEP_FILE,
            "step_file_exists_in_archive": bool(archive_sha and audit_text),
            "why": ("the audit job reached step 5 'Independent audit' and the "
                    "selected free provider model returned a quota error "
                    "('Free usage limit reached'), the OpenCode process "
                    "exited rc=1 ('OpenCode failed without transient/auth "
                    "signature (rc=1)') and the step ended with 'Process "
                    "completed with exit code 1'; steps 6/7 (write scope and "
                    "persist audit snapshot) were skipped and integrate was "
                    "skipped, so no audit gate/report/ref exists and nothing "
                    "was promoted"),
            "source": f"GET {API}/actions/runs/{target}/jobs",
        }, indent=2, sort_keys=True) + "\n")

    team_steps = {s.get("name"): s.get("conclusion")
                  for j in jobs_by_run.get(target, [])
                  if (j.get("name") or "") == "team"
                  for s in j.get("steps", [])}
    audit_steps = {s.get("name"): s.get("conclusion")
                   for j in jobs_by_run.get(target, [])
                   if (j.get("name") or "") == "audit"
                   for s in j.get("steps", [])}
    summary = {
        "schema": "lex-evaluation-orchestration-fetch/1",
        "run_id": run,
        "target_run_id": target,
        "fetched_at_utc": fetched_at,
        "api": API,
        "log_zip_http_status": status,
        "log_zip_sha256": archive_sha,
        "needles": {"audit_step": PRIMARY_NEEDLE,
                    "audit_step_secondary": SECONDARY_NEEDLE,
                    "audit_step_rc1": RC1_NEEDLE,
                    "resilience_step": RESILIENCE_NEEDLE},
        "audit_step_extracted": AUDIT_STEP_FILE in extracted,
        "resilience_step_extracted": RESILIENCE_STEP_FILE in extracted,
        "team_step_conclusions": team_steps,
        "audit_step_conclusions": audit_steps,
        "n_step_txt_written": len(written_steps),
        "n_step_txt_reused_identical": sum(
            1 for w in written_steps if w.get("reused_identical")),
        "n_step_txt_skipped_collision": len(skipped_steps),
        "jobs_target": [{"name": j.get("name"), "conclusion": j.get("conclusion"),
                         "status": j.get("status"),
                         "steps": [{"name": s.get("name"),
                                    "conclusion": s.get("conclusion")}
                                   for s in j.get("steps", [])]}
                        for j in jobs_by_run.get(target, [])],
        "jobs_self": [{"name": j.get("name"), "conclusion": j.get("conclusion"),
                       "status": j.get("status")}
                      for j in jobs_by_run.get(run, [])],
        "target_run_status": None,
        "target_run_conclusion": None,
        "needles_list": [PRIMARY_NEEDLE, SECONDARY_NEEDLE, RC1_NEEDLE,
                         RESILIENCE_NEEDLE],
    }
    try:
        run_rec = json.loads(
            (out_dir / f"{run}_run_{target}.json").read_text())["run"]
        summary["target_run_status"] = run_rec.get("status")
        summary["target_run_conclusion"] = run_rec.get("conclusion")
        summary["target_run_name"] = run_rec.get("name")
        summary["target_run_head_sha"] = run_rec.get("head_sha")
    except Exception:
        pass
    (out_dir / f"{run}_fetch_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"written": True,
                      "target_conclusion": summary["target_run_conclusion"],
                      "team_step_conclusions": team_steps,
                      "audit_step_conclusions": audit_steps,
                      "audit_step_extracted": summary["audit_step_extracted"],
                      "n_step_txt_written": len(written_steps),
                      "n_step_txt_skipped_collision": len(skipped_steps)},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
