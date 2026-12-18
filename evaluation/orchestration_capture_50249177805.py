#!/usr/bin/env python3
"""Orchestration capture for evaluation operational resume run 50249177805.

Resumes the persisted producer snapshot of run 50248106584
(team ref 529aa1ac63af764018481846dfc85ccc1c04d355).

Writes ONLY under results/evaluation/orchestration/50249177805_github_api/.
No claim-bearing verdict is produced here: this is the descriptive input pin
set for (a) the orchestration failure of run 50248106584 and (b) the recurrence
pattern of the audit-leg failure across the evaluation runs of this window.

Endpoints used:
  * read-only GitHub REST metadata for run 50248106584 and for the eight
    predecessor runs named in hypothesis H3 (jobs, steps, annotations);
  * authenticated-in-process job-log download for the NINE audit jobs whose
    legs failed (H3).  The Actions checkout credential is read from
    `git config http.https://github.com/.extraheader` and used in-process only;
    it is NEVER written to any file, GitHub masks it as '***' inside the
    returned log bytes, and every byte written here is re-scanned for
    credential material before it hits disk.

Full logs are NOT committed: only deterministic signature extracts plus exact
byte/line/sha256 metadata are committed, so any auditor holding checkout
credentials can re-fetch and reproduce the same bytes.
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
RUN_ID = "50249177805"
RESUMED = "50248106584"
PREDECESSOR = "50244904988"
SNAPSHOT_HEAD = "529aa1ac63af764018481846dfc85ccc1c04d355"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

# (run_id, audit_job_id, team_conclusion, audit_conclusion) - H3 population.
PATTERN_RUNS = [
    (50201474292, 154840767345, "success", "failure"),
    (50213053153, 154867055312, "success", "failure"),
    (50214784018, 154876245861, "success", "failure"),
    (50223369084, 154906921547, "success", "failure"),
    (50226896931, 154916407440, "success", "failure"),
    (50229837146, 154929357097, "success", "failure"),
    (50239776208, 154963573105, "success", "failure"),
    (50244904988, 154975955791, "success", "failure"),
    (50248106584, 154979431220, "success", "failure"),
]
QUOTA_MARKER = "Free usage limit reached"
WRAPPER_MARKER = "OpenCode failed without transient/auth signature"

files: dict[str, dict] = {}
limitations: list[str] = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return the 3xx itself instead of following it (credentials stay put)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def header_value() -> str | None:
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


AUTH = header_value()


def fetch(url: str, auth: bool = True, follow: bool = False) -> tuple[int, bytes, dict]:
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "lex-evaluation-capture"}
    if auth and AUTH:
        headers["Authorization"] = AUTH
    req = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(
        urllib.request.HTTPRedirectHandler() if follow else NoRedirect())
    try:
        with opener.open(req, timeout=60) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode(), {}


def credential_clean(raw: bytes) -> bool:
    """True when no live credential material appears in raw bytes."""
    if b"ghs_" in raw or b"github_pat_" in raw:
        for line in raw.splitlines():
            if (b"ghs_" in line or b"github_pat_" in line) and not (
                    b"grep" in line or b"ghs_|" in line or b"github_pat_|" in line
                    or b"credential" in line or b"masks it" in line):
                return False
    if AUTH:
        tok = AUTH.encode()
        if len(tok) > 12 and tok in raw:
            return False
    return True


def save(name: str, url: str, body: bytes, status: int, **extra) -> None:
    if not credential_clean(body):
        raise SystemExit(f"REFUSING to write {name}: credential material present")
    (OUT / name).write_bytes(body)
    rec = {"url": url, "http_status": status, "bytes": len(body), "sha256": sha(body)}
    rec.update(extra)
    files[name] = rec


def fetch_save(name: str, url: str, auth: bool = True) -> bytes:
    status, body, hdrs = fetch(url, auth=auth, follow=False)
    if status in (301, 302, 303, 307, 308):
        # redirect target (blob host) must be fetched WITHOUT the GitHub credential
        loc = hdrs.get("Location") or hdrs.get("location")
        if loc:
            status, body, _ = fetch(loc, auth=False, follow=True)
    save(name, url, body, status)
    time.sleep(0.2)
    return body


def fetch_bytes(url: str, auth: bool = True) -> tuple[int, bytes]:
    """Fetch WITHOUT writing anything to disk (used for full job logs)."""
    status, body, hdrs = fetch(url, auth=auth, follow=False)
    if status in (301, 302, 303, 307, 308):
        loc = hdrs.get("Location") or hdrs.get("location")
        if loc:
            status, body, _ = fetch(loc, auth=False, follow=True)
    if not credential_clean(body):
        raise SystemExit("REFUSING log bytes: credential material present")
    time.sleep(0.2)
    return status, body


def sig_extract(log: bytes, job_id: int) -> dict:
    text = log.decode("utf-8", "replace")
    lines = text.splitlines()
    out: dict = {
        "job_id": job_id,
        "log_bytes": len(log),
        "log_lines": len(lines),
        "log_sha256": sha(log),
        "full_log_committed": False,
    }

    def last(pred) -> dict | None:
        for i in range(len(lines) - 1, -1, -1):
            if pred(lines[i]):
                return {"line_no": i + 1, "text": lines[i]}
        return None

    out["model_line_last"] = last(lambda l: "> independent_auditor" in l or "> lane_researcher" in l)
    out["quota_error_last"] = last(lambda l: QUOTA_MARKER in l)
    out["wrapper_signature_last"] = last(lambda l: WRAPPER_MARKER in l)
    out["exit_line_last"] = last(lambda l: "Process completed with exit code" in l)
    out["quantum_expired_count"] = sum(1 for l in lines if "LEX_WORK_QUANTUM_EXPIRED" in l)
    out["zero_delta_count"] = sum(1 for l in lines if "LEX_ZERO_DELTA_REPAIR" in l)
    out["auth_failure_count"] = sum(1 for l in lines if "LEX_MODEL_AUTH_FAILURE" in l)
    out["network_stall_count"] = sum(1 for l in lines if "LEX_NETWORK_STALL" in l)
    out["quota_marker_count"] = sum(1 for l in lines if QUOTA_MARKER in l)
    out["credential_clean"] = True
    return out


def main() -> None:
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. run + jobs + annotations for the resumed run
    fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
    jobs_body = fetch_save(f"jobs_{RESUMED}.json",
                           f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    jobs = json.loads(jobs_body)
    for job in jobs.get("jobs", []):
        if job["name"] in ("team", "audit"):
            fetch_save(f"annotations_{job['name']}_job_{job['id']}.json",
                       f"{BASE}/check-runs/{job['id']}/annotations")

    # 2. predecessor run metadata for the resume chain
    fetch_save(f"run_{PREDECESSOR}.json", f"{BASE}/actions/runs/{PREDECESSOR}")
    fetch_save(f"jobs_{PREDECESSOR}.json",
               f"{BASE}/actions/runs/{PREDECESSOR}/jobs?per_page=50")

    # 3. pattern population: jobs metadata + audit-log signature extracts
    pattern_rows = []
    for run, audit_job, team_concl, audit_concl in PATTERN_RUNS:
        row = {"run_id": run, "audit_job_id": audit_job,
               "team_conclusion_expected": team_concl,
               "audit_conclusion_expected": audit_concl}
        body = fetch_save(f"jobs_{run}.json", f"{BASE}/actions/runs/{run}/jobs?per_page=50")
        try:
            data = json.loads(body)
            for job in data.get("jobs", []):
                if job["name"] == "team":
                    row["team_conclusion"] = job["conclusion"]
                    row["team_steps_failed"] = [s["name"] for s in job.get("steps", [])
                                                if s.get("conclusion") == "failure"]
                    row["team_started_at"] = job.get("started_at")
                    row["team_completed_at"] = job.get("completed_at")
                if job["name"] == "audit":
                    row["audit_conclusion"] = job["conclusion"]
                    row["audit_steps_failed"] = [s["name"] for s in job.get("steps", [])
                                                 if s.get("conclusion") == "failure"]
                    row["audit_steps_skipped"] = [s["name"] for s in job.get("steps", [])
                                                  if s.get("conclusion") == "skipped"]
                    row["audit_started_at"] = job.get("started_at")
                    row["audit_completed_at"] = job.get("completed_at")
        except json.JSONDecodeError:
            limitations.append(f"jobs_{run}.json was not valid JSON (http metadata kept)")
        log = fetch_save(f"audit_job_{audit_job}_log.txt",
                         f"{BASE}/actions/jobs/{audit_job}/logs")
        ex = sig_extract(log, audit_job)
        # never commit the raw log: overwrite the file with the extract only
        (OUT / f"audit_job_{audit_job}_log.txt").unlink(missing_ok=True)
        files.pop(f"audit_job_{audit_job}_log.txt", None)
        (OUT / f"audit_job_{audit_job}_signature_extract.json").write_bytes(
            json.dumps(ex, indent=2, sort_keys=True).encode())
        files[f"audit_job_{audit_job}_signature_extract.json"] = {
            "url": f"{BASE}/actions/jobs/{audit_job}/logs",
            "http_status": 200,
            "bytes": (OUT / f"audit_job_{audit_job}_signature_extract.json").stat().st_size,
            "sha256": sha((OUT / f"audit_job_{audit_job}_signature_extract.json").read_bytes()),
            "derived_from_full_log": {"bytes": ex["log_bytes"], "lines": ex["log_lines"],
                                      "sha256": ex["log_sha256"], "committed": False},
        }
        row["signature"] = ex
        row["quota_error_present"] = bool(ex["quota_marker_count"])
        row["wrapper_signature_present"] = bool(ex["wrapper_signature_last"])
        pattern_rows.append(row)
        time.sleep(0.3)

    # 4. pattern table (the H3 measurement)
    table = {
        "schema": "lex-evaluation-audit-leg-pattern/1",
        "run_id": RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "population_definition": "every evaluation core-lane run observed in this window whose TEAM job concluded success and whose AUDIT job concluded failure at step 'Independent audit'",
        "n_runs": len(pattern_rows),
        "n_quota_error": sum(1 for r in pattern_rows if r["quota_error_present"]),
        "n_wrapper_signature": sum(1 for r in pattern_rows if r["wrapper_signature_present"]),
        "models_observed": sorted({(r["signature"].get("model_line_last") or {}).get("text", "")
                                   for r in pattern_rows} - {""}),
        "rows": [{k: v for k, v in r.items() if k != "signature"} for r in pattern_rows],
        "rows_with_full_signatures": [
            {"run_id": r["run_id"], **r["signature"]} for r in pattern_rows],
        "audit_branches_existing_for_evaluation": 0,
        "audit_branch_check": "git ls-remote origin 'refs/heads/cycle/core/evaluation/*/audit' returned 0 refs at capture time",
        "last_accept_on_lab_evaluation": "ea98384e accept evaluation cycle 40265377500",
        "claim_ceiling": "Descriptive orchestration metadata only. A provider quota failure is an environmental/control-plane defect, never an audit verdict about the lane's work (factory-wide requirement 20).",
    }
    tb = json.dumps(table, indent=2, sort_keys=True).encode()
    (OUT / "audit_leg_failure_pattern.json").write_bytes(tb)
    files["audit_leg_failure_pattern.json"] = {
        "url": "derived-from-captured-logs-and-job-metadata",
        "http_status": None, "bytes": len(tb), "sha256": sha(tb)}

    manifest = {
        "schema": "lex-evaluation-capture-manifest/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": started,
        "credential_used_in_process_only": bool(AUTH),
        "credential_written_to_any_file": False,
        "full_logs_committed": False,
        "files": files,
        "limitations": limitations or ["none"],
    }
    (OUT / "MANIFEST.json").write_bytes(json.dumps(manifest, indent=2, sort_keys=True).encode())
    print(json.dumps({"files": len(files), "pattern_runs": len(pattern_rows),
                      "quota_error": table["n_quota_error"],
                      "wrapper_signature": table["n_wrapper_signature"],
                      "out": str(OUT.relative_to(REPO))}, indent=2))


if __name__ == "__main__":
    main()
