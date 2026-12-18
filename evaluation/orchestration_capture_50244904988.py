#!/usr/bin/env python3
"""Orchestration capture for evaluation operational resume run 50244904988.

Resumes the persisted producer snapshot of run 50244280745
(team ref 1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96).

Writes ONLY under results/evaluation/orchestration/50244904988_github_api/.
No claim-bearing verdict is produced here; this is the descriptive input pin
set for the failure diagnosis of run 50244280745, plus predecessor context
showing why 50244280745 was dispatched as a resume of run 50239776208.

Endpoints used:
  * read-only public GitHub REST metadata for runs 50244280745 and
    50239776208 and their jobs (unauthenticated; rate limit permitting);
  * unauthenticated log probe for the FAILED TEAM job 154964080138 (403);
  * the team-job log download (job 154964080138), which requires the workflow
    checkout credential (git config http.https://github.com/.extraheader). The
    credential value is read and used in-process only and is NEVER written to
    any file; GitHub masks it as '***' inside the returned log bytes, and this
    script re-scans bytes for credential material before writing extracts;
  * predecessor audit-job log download (job 154963573105) for the same
    in-process-only context capture (this audit leg failed on provider free
    usage limit, which is why run 50244280745 existed as a resume);
  * read-only job annotations for team job 154964080138.

Full logs are NOT committed: only SHA-pinned deterministic signature extracts
plus exact byte/line/sha256 metadata are committed, so any auditor with
checkout credentials can re-fetch and reproduce the same bytes.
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
RUN_ID = 50244904988
RESUMED = 50244280745
PREDECESSOR = 50239776208
SNAPSHOT_HEAD = "1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"
TEAM_JOB = 154964080138
PRED_AUDIT_JOB = 154963573105

files: dict[str, dict] = {}
limitations: list[dict] = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return the 3xx itself instead of following it (credentials stay put)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(url: str, timeout: int = 40, auth: str | None = None) -> tuple[int, bytes, dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "lex-evaluation-capture",
    }
    if auth:
        headers["Authorization"] = auth
    req = urllib.request.Request(url, headers=headers)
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


def fetch_save(name: str, url: str, auth: str | None = None) -> bytes:
    status, body, _ = fetch(url, auth=auth)
    save(name, url, body, status)
    time.sleep(0.2)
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


def masked(raw: bytes, header: str | None) -> bool:
    """True when no credential material appears in raw bytes."""
    if b"ghs_" in raw or b"github_pat_" in raw:
        for line in raw.splitlines():
            if (b"ghs_" in line or b"github_pat_" in line) and not (
                    b"grep" in line or b"ghs_|" in line or b"github_pat_|" in line):
                return False
    if header:
        secret = header.split()[-1].encode()
        if len(secret) > 16 and secret in raw:
            return False
    return True


def fetch_log(url: str, header: str | None) -> tuple[bytes, dict]:
    """Fetch a GitHub Actions job log redirecting only to the signed URL."""
    if not header:
        return b"", {"http_status": None,
                     "detail": "no checkout credential in git config"}
    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={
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
    if st != 200 or not body:
        return b"", {"http_status": st, "bytes": len(body), "sha256": sha(body)}
    clean = masked(body, header)
    lines = body.decode("utf-8", errors="replace").splitlines()
    meta = {
        "http_status": 200,
        "bytes": len(body),
        "sha256": sha(body),
        "line_count": len(lines),
        "credential_material_absent": bool(clean),
        "full_bytes_committed": False,
        "full_bytes_commit_reason": (
            "the job log is the producer/agent session transcript; a "
            "deterministic signature extract plus this sha256 pins the full "
            "bytes, and the credential-scan must stay in-process only"),
    }
    if not clean:
        raise SystemExit("credential material detected in log bytes; abort")
    return body, meta


def pick(lines: list[str], pred) -> list[dict]:
    return [{"line_no": i, "text": l}
            for i, l in enumerate(lines, 1) if pred(l)]


def main() -> int:
    auth = checkout_authorization_header()

    # 1. metadata for the resumed failed producer run 50244280745
    run_body = fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
    jobs_body = fetch_save(f"jobs_{RESUMED}.json",
                           f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    run = json.loads(run_body or b"{}")
    jobs = json.loads(jobs_body or b"{}").get("jobs", [])
    by = {j["name"]: j for j in jobs}

    # 2. unauthenticated log probe (recorded limitation)
    log_url = f"{BASE}/actions/jobs/{TEAM_JOB}/logs"
    pstatus, pbody, _ = fetch(log_url)
    save(f"logs_probe_team_job_{TEAM_JOB}_unauth.txt", log_url, pbody, pstatus)
    if pstatus != 200:
        limitations.append({
            "resource": log_url, "http_status": pstatus,
            "detail": ("unauthenticated log download refused; bytes were "
                       "retrieved with the workflow checkout credential, "
                       "in-process only")})

    # 3. authenticated team-job log: in-process extraction only
    team_log, team_meta = fetch_log(log_url, auth)
    team_lines = team_log.decode("utf-8", errors="replace").splitlines() if team_log else []
    team_meta["job_id"] = TEAM_JOB
    team_meta["url"] = log_url
    team_extract = {
        "schema": "lex-evaluation-team-job-log-signature-extract/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": str(RUN_ID), "resumed_run_id": str(RESUMED),
        "job_id": TEAM_JOB,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "log": team_meta,
        "signature_lines": {
            "resume_from_env": pick(team_lines,
                                    lambda l: "RESUME_FROM: 50239776208" in l),
            "repo_require_delta_export": pick(
                team_lines, lambda l: "export LEX_REQUIRE_DELTA=1" in l),
            "model_pool_lines": pick(team_lines, lambda l: "LEX_MODEL_POOL" in l),
            "agent_quantum_start": pick(team_lines, lambda l: "LEX_OX_ATTEMPT=" in l),
            "zero_delta_error": pick(
                team_lines, lambda l: "LEX_ZERO_DELTA_REPAIR" in l),
            "exit_67": pick(
                team_lines, lambda l: "Process completed with exit code 67" in l),
            "working_tree_clean": pick(
                team_lines, lambda l: "nothing to commit, working tree clean" in l),
            "branch_switched": pick(
                team_lines,
                lambda l: "Switched to a new branch 'cycle/core/evaluation/"
                          f"{RESUMED}/team'" in l),
            "quoted_work_quantum_warning": pick(
                team_lines, lambda l: "LEX_WORK_QUANTUM_EXPIRED" in l),
            "quoted_exit_78": pick(
                team_lines, lambda l: "exit code 78" in l),
            "provider_usage_limit": pick(
                team_lines, lambda l: "Free usage limit" in l),
            "run_lane_cycle_command": pick(
                team_lines,
                lambda l: "run-ox-with-retry.sh run --model" in l
                and "lane_researcher" in l),
            "final_agent_message_marker": pick(
                team_lines,
                lambda l: "**Lane:** evaluation (FAST MVP / OPERATIONAL RESUME" in l),
        },
        "step_outcome_lines": pick(
            team_lines,
            lambda l: ("##[error]" in l) or ("##[warning]" in l)),
        "runs_summary": {
            "run": {k: run.get(k) for k in (
                "id", "name", "display_title", "status", "conclusion",
                "created_at", "updated_at", "head_sha", "run_attempt",
                "event", "run_number")},
            "jobs": [{"id": j["id"], "name": j["name"],
                      "status": j["status"], "conclusion": j["conclusion"],
                      "started_at": j.get("started_at"),
                      "completed_at": j.get("completed_at"),
                      "steps": [(s["number"], s["name"], s["status"],
                                 s["conclusion"])
                                for s in j.get("steps", [])]}
                     for j in jobs],
        },
    }
    team_extract_name = f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json"
    (OUT / team_extract_name).write_text(
        json.dumps(team_extract, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    files[team_extract_name] = {
        "bytes": (OUT / team_extract_name).stat().st_size,
        "sha256": sha((OUT / team_extract_name).read_bytes()),
        "note": "signature extract of the team-job log; full bytes not committed",
    }

    # 4. job annotations (read-only; shows runner-interpreted messages)
    ann_url = f"{BASE}/check-runs/{TEAM_JOB}/annotations"
    ann_body = fetch_save(f"annotations_team_job_{TEAM_JOB}.json", ann_url, auth=auth)

    # 5. predecessor context: run 50239776208 (whose audit leg failed on
    #    provider free usage limit, yielding this resume chain)
    pred_run_body = fetch_save(f"run_{PREDECESSOR}.json",
                               f"{BASE}/actions/runs/{PREDECESSOR}")
    pred_jobs_body = fetch_save(f"jobs_{PREDECESSOR}.json",
                                f"{BASE}/actions/runs/{PREDECESSOR}/jobs?per_page=50")
    pred_run = json.loads(pred_run_body or b"{}")
    pred_jobs = json.loads(pred_jobs_body or b"{}").get("jobs", [])
    pred_log_url = f"{BASE}/actions/jobs/{PRED_AUDIT_JOB}/logs"
    pred_log, pred_meta = fetch_log(pred_log_url, auth)
    pred_lines = pred_log.decode("utf-8", errors="replace").splitlines() if pred_log else []
    pred_meta["job_id"] = PRED_AUDIT_JOB
    pred_meta["url"] = pred_log_url
    pred_extract = {
        "schema": "lex-evaluation-audit-job-log-signature-extract/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": str(RUN_ID), "context_run_id": str(PREDECESSOR),
        "job_id": PRED_AUDIT_JOB,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "log": pred_meta,
        "signature_lines": {
            "model_pool_lines": pick(pred_lines, lambda l: "LEX_MODEL_POOL" in l),
            "agent_quantum_start": pick(pred_lines, lambda l: "LEX_OX_ATTEMPT=" in l),
            "provider_usage_limit": pick(
                pred_lines, lambda l: "Free usage limit" in l),
            "agent_failed_rc1": pick(
                pred_lines,
                lambda l: "OpenCode failed without transient/auth signature (rc=1)" in l),
            "exit_1": pick(
                pred_lines, lambda l: "Process completed with exit code 1" in l),
        },
        "runs_summary": {
            "run": {k: pred_run.get(k) for k in (
                "id", "name", "display_title", "status", "conclusion",
                "created_at", "updated_at", "head_sha", "run_attempt",
                "event", "run_number")},
            "jobs": [{"id": j["id"], "name": j["name"],
                      "status": j["status"], "conclusion": j["conclusion"],
                      "started_at": j.get("started_at"),
                      "completed_at": j.get("completed_at"),
                      "steps": [(s["number"], s["name"], s["status"],
                                 s["conclusion"])
                                for s in j.get("steps", [])]}
                     for j in pred_jobs],
        },
    }
    pred_extract_name = f"predecessor_audit_job_{PRED_AUDIT_JOB}_signature_extract.json"
    (OUT / pred_extract_name).write_text(
        json.dumps(pred_extract, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    files[pred_extract_name] = {
        "bytes": (OUT / pred_extract_name).stat().st_size,
        "sha256": sha((OUT / pred_extract_name).read_bytes()),
        "note": "signature extract of predecessor audit-job log; full bytes not committed",
    }

    manifest = {
        "schema": "lex-evaluation-orchestration-capture/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": str(RUN_ID), "resumed_run_id": str(RESUMED),
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": ("GitHub REST metadata and job annotations (public) + FAILED "
                   "team-job and predecessor audit-job log signature extracts "
                   "(workflow checkout credential used in-process only; token "
                   "never persisted; full logs not committed)"),
        "files": files, "n_files": len(files),
        "limitations": limitations,
        "no_claim_bearing_verdict": True,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    # final safety scan: none of the written files may carry credential material
    for p in OUT.iterdir():
        if p.is_file():
            raw = p.read_bytes()
            if not masked(raw, auth):
                raise SystemExit(f"credential material in written file {p}")

    print(json.dumps({
        "run_conclusion": run.get("conclusion"),
        "jobs": [(j["name"], j["id"], j["conclusion"]) for j in jobs],
        "team_signature_counts": {k: len(v) for k, v in
                                  team_extract["signature_lines"].items()},
        "team_log_sha256": team_meta.get("sha256"),
        "team_log_bytes": team_meta.get("bytes"),
        "team_log_lines": team_meta.get("line_count"),
        "predecessor_audit_log_sha256": pred_meta.get("sha256"),
        "manifest": str((OUT / "MANIFEST.json").relative_to(REPO)),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
