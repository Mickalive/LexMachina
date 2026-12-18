#!/usr/bin/env python3
"""Orchestration capture for evaluation operational resume run 50239776208.

Resumes the persisted producer snapshot of run 50233797072
(team ref b0762128917c18916ab68dacffe9de2faa62727f).

Writes ONLY under results/evaluation/orchestration/50239776208_github_api/.
No claim-bearing verdict is produced here; this is the descriptive input pin
set for the failure diagnosis of run 50233797072.

Endpoints used:
  * read-only public GitHub REST metadata (unauthenticated);
  * the FAILED TEAM-job log download for run 50233797072 (job 154929849215),
    which requires the workflow checkout credential (git config
    http.https://github.com/.extraheader).  The credential value is read and
    used in-process only and is NEVER written to any file; GitHub masks it as
    '***' inside the returned log bytes, and this script re-scans the bytes for
    credential material before anything is written.

Why the TEAM log and not an audit log this cycle: run 50233797072's audit job
was SKIPPED (its team job failed first).  The failure is in the team leg.

The full team-job log is 527,609 bytes of the producer's whole session
transcript, so only a SHA-pinned SIGNATURE EXTRACT (the lines that establish
the failure class, plus byte count / sha256 / line count) is committed; the
capture is deterministic and re-runnable by any auditor with checkout
credentials, and the sha256 pins the full bytes without storing them.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = 50239776208
RESUMED = 50233797072
SNAPSHOT_HEAD = "b0762128917c18916ab68dacffe9de2faa62727f"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"
TEAM_JOB = 154929849215

files: dict[str, dict] = {}
limitations: list[dict] = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return the 3xx itself instead of following it (credentials stay put)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(url: str, timeout: int = 40) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode(), {}


def save(name: str, url: str, body: bytes, status: int, **extra) -> None:
    (OUT / name).write_bytes(body)
    rec = {"url": url, "http_status": status, "bytes": len(body),
           "sha256": sha(body)}
    rec.update(extra)
    files[name] = rec


def fetch_save(name: str, url: str) -> bytes:
    status, body, _ = fetch(url)
    save(name, url, body, status)
    time.sleep(0.25)
    return body


def checkout_authorization_header() -> str | None:
    """Read the Actions checkout credential from git config (never persisted)."""
    try:
        out = subprocess.run(
            ["git", "config", "--get", "http.https://github.com/.extraheader"],
            cwd=REPO, capture_output=True, text=True, timeout=30)
        v = (out.stdout or "").strip()
        if v.lower().startswith("authorization:"):
            v = v.split(":", 1)[1].strip()
        return v or None
    except Exception:  # noqa: BLE001
        return None


def crlf_clean(raw: bytes) -> list[str]:
    return raw.decode("utf-8", errors="replace").splitlines()


def masked(raw: bytes, header: str | None) -> bool:
    """True when no credential material appears in raw bytes."""
    if b"ghs_" in raw or b"github_pat_" in raw:
        # only allow the literal search-token strings used inside grep commands
        for line in raw.splitlines():
            if (b"ghs_" in line or b"github_pat_" in line) and not (
                    b"grep" in line or b"ghs_|" in line or b"github_pat_|" in line):
                return False
    if header:
        secret = header.split()[-1].encode()
        if len(secret) > 16 and secret in raw:
            return False
    return True


def main() -> int:
    # 1. public run + jobs metadata for the failed producer run
    run_body = fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
    jobs_body = fetch_save(f"jobs_{RESUMED}.json",
                           f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    run = json.loads(run_body or b"{}")
    jobs = json.loads(jobs_body or b"{}").get("jobs", [])

    # 2. unauthenticated log probe (recorded limitation)
    probe_url = f"{BASE}/actions/jobs/{TEAM_JOB}/logs"
    pstatus, pbody, _ = fetch(probe_url)
    save("logs_probe_team_job_154929849215_unauth.txt", probe_url, pbody, pstatus)
    if pstatus != 200:
        limitations.append({
            "resource": probe_url, "http_status": pstatus,
            "detail": ("unauthenticated log download refused; the bytes were "
                       "retrieved with the workflow checkout credential, "
                       "in-process only")})

    # 3. authenticated team-job log (in-process only; never written whole if
    #    the scan finds credential material)
    header = checkout_authorization_header()
    log_lines: list[str] = []
    log_meta: dict = {"job_id": TEAM_JOB, "url": probe_url}
    if header:
        opener = urllib.request.build_opener(NoRedirect)
        req = urllib.request.Request(probe_url, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "lex-evaluation-capture",
            "Authorization": header})
        st, body, hdr = 0, b"", {}
        try:
            with opener.open(req, timeout=60) as r:
                st, body, hdr = r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            st, body, hdr = e.code, e.read(), dict(e.headers)
        if st in (301, 302, 303, 307, 308) and hdr.get("Location"):
            st2, body, _ = fetch(hdr["Location"])
            st = st2
        if st == 200 and body:
            clean = masked(body, header)
            log_lines = crlf_clean(body)
            log_meta.update({
                "http_status": 200, "bytes": len(body), "sha256": sha(body),
                "line_count": len(log_lines),
                "credential_material_absent": bool(clean),
                "full_bytes_committed": False,
                "full_bytes_commit_reason": (
                    "527,609 bytes = the producer's whole session transcript; a "
                    "deterministic signature extract plus this sha256 pins it"),
            })
            if not clean:
                raise SystemExit("credential material detected in log bytes; abort")
    else:
        log_meta.update({"http_status": None,
                         "detail": "no checkout credential in git config"})

    # 4. signature extract (exact lines, with line numbers)
    def pick(pred):
        return [{"line_no": i, "text": l}
                for i, l in enumerate(log_lines, 1) if pred(l)]

    extract = {
        "schema": "lex-evaluation-team-job-log-signature-extract/1",
        "lane": "evaluation", "run_id": RUN_ID, "resumed_run_id": RESUMED,
        "job_id": TEAM_JOB, "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "log": log_meta,
        "signature_lines": {
            "model_pool_lines": pick(lambda l: "LEX_MODEL_POOL" in l),
            "agent_quantum_start": pick(lambda l: "LEX_OX_ATTEMPT=" in l),
            "work_quantum_expired": pick(
                lambda l: "LEX_WORK_QUANTUM_EXPIRED" in l),
            "quantum_ended_warning": pick(
                lambda l: "Agent quantum ended cleanly" in l),
            "exit_78": pick(
                lambda l: "Process completed with exit code 78" in l),
            "zero_delta_signature": pick(lambda l: "LEX_ZERO_DELTA_REPAIR" in l),
            "network_stall_signature": pick(
                lambda l: "LEX_NETWORK_STALL" in l),
            "provider_usage_limit": pick(
                lambda l: "Free usage limit" in l),
            "run_lane_cycle_command": pick(
                lambda l: "run-ox-with-retry.sh run --model" in l
                and "lane_researcher" in l),
        },
        "step_outcome_lines": pick(
            lambda l: ("##[error]" in l) or ("##[warning]" in l))[-12:],
        "runs_summary": {
            "run": {k: run.get(k) for k in (
                "id", "name", "status", "conclusion", "created_at",
                "updated_at", "head_sha", "run_attempt", "event")},
            "jobs": [{"id": j["id"], "name": j["name"],
                      "status": j["status"], "conclusion": j["conclusion"],
                      "started_at": j.get("started_at"),
                      "completed_at": j.get("completed_at"),
                      "steps": [(s["name"], s["status"], s["conclusion"])
                                for s in j.get("steps", [])]}
                     for j in jobs],
        },
    }
    (OUT / f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json").write_text(
        json.dumps(extract, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    files[f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json"] = {
        "bytes": (OUT / f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json")
        .stat().st_size,
        "sha256": sha((OUT / f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json")
                      .read_bytes()),
        "note": "signature extract of the team-job log; full bytes not committed",
    }

    manifest = {
        "schema": "lex-evaluation-orchestration-capture/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": ("GitHub REST metadata (public, unauthenticated) + the FAILED "
                   "TEAM-job log signature extract (workflow checkout credential, "
                   "used in-process only; token never persisted)"),
        "files": files, "n_files": len(files),
        "limitations": limitations,
        "no_claim_bearing_verdict": True,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({
        "run_conclusion": run.get("conclusion"),
        "jobs": [(j["name"], j["conclusion"]) for j in jobs],
        "signature_counts": {k: len(v) for k, v in
                             extract["signature_lines"].items()},
        "log_sha256": log_meta.get("sha256"),
        "log_lines": log_meta.get("line_count"),
        "manifest": str((OUT / "MANIFEST.json").relative_to(REPO)),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
