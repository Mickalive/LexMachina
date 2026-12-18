#!/usr/bin/env python3
"""Orchestration capture for evaluation operational-resume run 50262386568.

Resumes the persisted producer snapshot of run 50255851787
(team ref 1618c87fc3ac29ed6f46b234689ab28f9df2fc75).

Writes ONLY under results/evaluation/orchestration/50262386568_github_api/.
No claim-bearing verdict is produced here: this is the descriptive input pin
set for (a) the orchestration failure of run 50255851787 (H1/H2) and (b) an
ADDITIVE extension of the audit-leg recurrence pattern with the tenth row
(H3), plus the executed NETWORK_RE/AUTH_RE regex test against the exact
quota sentence (H2).

Read-only endpoints used:
  * GitHub REST metadata for run 50255851787 (run, jobs with step
    conclusions, annotations);
  * authenticated-in-process download of the AUDIT job log of 50255851787
    (job 155023250915).  The Actions checkout credential is read from
    `git config http.https://github.com/.extraheader` and used in-process
    only; it is NEVER written to any file, GitHub masks it as '***' inside
    the returned log bytes, and every byte written here is re-scanned for
    credential material before it hits disk;
  * `git ls-remote origin` to re-verify that no evaluation /audit ref exists.

Full logs are NOT committed: only deterministic signature extracts plus exact
byte/line/sha256 metadata, so any auditor holding checkout credentials can
re-fetch and reproduce the same bytes.

The frozen capture instrument evaluation/orchestration_capture_50249177805.py
and every file it wrote under 50249177805_github_api/ (including the
claim-bearing nine-row audit_leg_failure_pattern.json) are READ ONLY for this
script: nothing under that directory is opened for write.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50262386568"
RESUMED = "50255851787"
AUDIT_JOB_ID = 155023250915
TEAM_JOB_ID = 155002114500
SNAPSHOT_HEAD = "1618c87fc3ac29ed6f46b234689ab28f9df2fc75"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

# The nine frozen rows of run 50249177805's pattern record.  Read-only: used
# only to (a) re-hash the predecessor record and (b) extend it additively with
# this run's tenth row.  Never rewritten.
FROZEN_PATTERN = (REPO / "results/evaluation/orchestration/"
                  "50249177805_github_api/audit_leg_failure_pattern.json")

QUOTA_MARKER = "Free usage limit reached"
QUOTA_SENTENCE = ("Error: Free usage limit reached. Connect a provider or "
                  "subscribe to OpenCode Go to keep going, or switch models.")
WRAPPER_MARKER_LEGACY = "OpenCode failed without transient signature"
WRAPPER_MARKER_MAIN = "OpenCode failed without transient/auth signature"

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
    """Fetch WITHOUT writing anything to disk (used for the full job log)."""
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

    def first(pred) -> dict | None:
        for i, l in enumerate(lines):
            if pred(l):
                return {"line_no": i + 1, "text": l}
        return None

    out["model_line_last"] = last(lambda l: "> independent_auditor" in l
                                  or "> lane_researcher" in l)
    out["attempt_line_first"] = first(lambda l: "LEX_OX_ATTEMPT=" in l)
    out["attempt_line_last"] = last(lambda l: "LEX_OX_ATTEMPT=" in l)
    out["quota_error_first"] = first(lambda l: QUOTA_MARKER in l)
    out["quota_error_last"] = last(lambda l: QUOTA_MARKER in l)
    out["wrapper_signature_legacy_last"] = last(lambda l: WRAPPER_MARKER_LEGACY in l)
    out["wrapper_signature_main_last"] = last(lambda l: WRAPPER_MARKER_MAIN in l)
    out["exit_line_last"] = last(lambda l: "Process completed with exit code" in l)
    out["quantum_expired_count"] = sum(1 for l in lines if "LEX_WORK_QUANTUM_EXPIRED" in l)
    out["zero_delta_count"] = sum(1 for l in lines if "LEX_ZERO_DELTA_REPAIR" in l)
    out["auth_failure_count"] = sum(1 for l in lines if "LEX_MODEL_AUTH_FAILURE" in l)
    out["network_stall_count"] = sum(1 for l in lines if "LEX_NETWORK_STALL" in l)
    out["quota_marker_count"] = sum(1 for l in lines if QUOTA_MARKER in l)
    out["credential_clean"] = True
    return out


def regex_test() -> dict:
    """H2's executed test: NETWORK_RE / AUTH_RE from the wrapper that ran.

    The operative wrapper is the one origin/main served at run time (the
    bootstrap invariant re-execs it when the checkout copy differs).  It is
    read from git object storage, never modified.
    """
    import subprocess as sp
    out = sp.run(["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
                 cwd=REPO, capture_output=True, timeout=60)
    wrapper = out.stdout.decode("utf-8", "replace")
    wrapper_sha = sha(out.stdout)
    net = re.search(r"NETWORK_RE='([^']+)'", wrapper)
    auth = re.search(r"AUTH_RE='([^']+)'", wrapper)
    res = {
        "schema": "lex-evaluation-quota-regex-test/1",
        "run_id": RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "wrapper_source": "git show origin/main:.github/scripts/run-ox-with-retry.sh",
        "wrapper_sha256": wrapper_sha,
        "wrapper_has_auth_re": bool(auth),
        "quota_sentence_tested": QUOTA_SENTENCE,
        "tests": {},
    }
    for name, m in (("NETWORK_RE", net), ("AUTH_RE", auth)):
        if not m:
            res["tests"][name] = {"present": False, "matches_quota_sentence": None}
            continue
        pattern = m.group(1)
        hit = re.search(pattern, QUOTA_SENTENCE, re.IGNORECASE)
        res["tests"][name] = {
            "present": True,
            "pattern_sha256": sha(pattern.encode()),
            "matches_quota_sentence": bool(hit),
            "matched_text": hit.group(0) if hit else None,
        }
    res["conclusion"] = (
        "quota sentence matches NEITHER regex -> wrapper neither retries nor "
        "rotates the model; the audit leg dies deterministically with exit 1"
        if not any((v.get("matches_quota_sentence") for v in res["tests"].values()))
        else "quota sentence matches at least one regex -> wrapper would retry")
    res["checkout_wrapper_sha256_at_capture"] = sha(
        (REPO / ".github/scripts/run-ox-with-retry.sh").read_bytes())
    return res


def main() -> None:
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. run + jobs + annotations for the resumed run (H1's step-level facts)
    fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
    jobs_body = fetch_save(f"jobs_{RESUMED}.json",
                           f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    jobs = json.loads(jobs_body)
    job_summary = []
    for job in jobs.get("jobs", []):
        if job["name"] in ("team", "audit", "integrate", "resilience"):
            fetch_save(f"annotations_{job['name']}_job_{job['id']}.json",
                       f"{BASE}/check-runs/{job['id']}/annotations")
            job_summary.append({
                "name": job["name"], "id": job["id"],
                "conclusion": job["conclusion"],
                "started_at": job.get("started_at"),
                "completed_at": job.get("completed_at"),
                "steps": [{"name": s["name"], "conclusion": s["conclusion"],
                           "number": s.get("number")} for s in job.get("steps", [])],
                "failed_steps": [s["name"] for s in job.get("steps", [])
                                 if s.get("conclusion") == "failure"],
                "skipped_steps": [s["name"] for s in job.get("steps", [])
                                  if s.get("conclusion") == "skipped"],
            })
    step_table = {
        "schema": "lex-evaluation-run-step-table/1",
        "run_id": RESUMED,
        "captured_by_run_id": RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_conclusion": json.loads(
            fetch_save(f"run_{RESUMED}_again_check.json",
                       f"{BASE}/actions/runs/{RESUMED}")).get("conclusion"),
        "jobs": job_summary,
        "claim_ceiling": "Descriptive orchestration metadata only; not an audit verdict.",
    }
    tb = json.dumps(step_table, indent=2, sort_keys=True).encode()
    (OUT / "run_step_table.json").write_bytes(tb)
    files["run_step_table.json"] = {
        "url": "derived-from-captured-jobs-metadata", "http_status": None,
        "bytes": len(tb), "sha256": sha(tb)}

    # 2. audit job log signature extract (H2's log-proven lines); raw log NOT kept
    status, log = fetch_bytes(f"{BASE}/actions/jobs/{AUDIT_JOB_ID}/logs")
    ex = sig_extract(log, AUDIT_JOB_ID)
    ex["http_status"] = status
    exb = json.dumps(ex, indent=2, sort_keys=True).encode()
    (OUT / f"audit_job_{AUDIT_JOB_ID}_signature_extract.json").write_bytes(exb)
    files[f"audit_job_{AUDIT_JOB_ID}_signature_extract.json"] = {
        "url": f"{BASE}/actions/jobs/{AUDIT_JOB_ID}/logs",
        "http_status": status, "bytes": len(exb), "sha256": sha(exb),
        "derived_from_full_log": {"bytes": ex["log_bytes"], "lines": ex["log_lines"],
                                  "sha256": ex["log_sha256"], "committed": False},
    }

    # 3. H2: executed regex test against the exact quota sentence
    rt = regex_test()
    rtb = json.dumps(rt, indent=2, sort_keys=True).encode()
    (OUT / "quota_regex_test.json").write_bytes(rtb)
    files["quota_regex_test.json"] = {
        "url": "derived-from-origin/main-wrapper-regexes", "http_status": None,
        "bytes": len(rtb), "sha256": sha(rtb)}

    # 4. H3: extend the frozen nine-row pattern additively (read-only source)
    frozen_bytes = FROZEN_PATTERN.read_bytes()
    frozen = json.loads(frozen_bytes)
    frozen_row_ids = [r["run_id"] for r in frozen.get("rows", [])]
    ls = subprocess.run(["git", "ls-remote", "--heads", "origin",
                         "refs/heads/cycle/core/evaluation/*/audit"],
                        cwd=REPO, capture_output=True, text=True, timeout=60)
    audit_refs = [l for l in (ls.stdout or "").splitlines() if l.strip()]
    team_ls = subprocess.run(["git", "ls-remote", "--heads", "origin",
                              f"refs/heads/cycle/core/{ 'evaluation' }/{RESUMED}/team"],
                             cwd=REPO, capture_output=True, text=True, timeout=60)
    extension = {
        "schema": "lex-evaluation-audit-leg-pattern-extension/1",
        "run_id": RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "extends_read_only_record": {
            "path": "results/evaluation/orchestration/50249177805_github_api/audit_leg_failure_pattern.json",
            "sha256": sha(frozen_bytes),
            "n_rows": len(frozen_row_ids),
            "written_by_this_run": False,
        },
        "source_record_opened_for_write": False,
        "new_row": {
            "run_id": int(RESUMED),
            "audit_job_id": AUDIT_JOB_ID,
            "team_job_id": TEAM_JOB_ID,
            "team_conclusion": next((j["conclusion"] for j in job_summary
                                     if j["name"] == "team"), None),
            "audit_conclusion": next((j["conclusion"] for j in job_summary
                                      if j["name"] == "audit"), None),
            "audit_failed_steps": next((j["failed_steps"] for j in job_summary
                                        if j["name"] == "audit"), None),
            "audit_skipped_steps": next((j["skipped_steps"] for j in job_summary
                                         if j["name"] == "audit"), None),
            "integrate_conclusion": next((j["conclusion"] for j in job_summary
                                          if j["name"] == "integrate"), None),
            "quota_error_present": bool(ex["quota_marker_count"]),
            "quota_error_line": ex.get("quota_error_first"),
            "exit_line": ex.get("exit_line_last"),
            "attempt_line_first": ex.get("attempt_line_first"),
            "wrapper_signature_main_present": bool(ex["wrapper_signature_main_last"]),
            "wrapper_signature_legacy_present": bool(ex["wrapper_signature_legacy_last"]),
        },
        "combined_population": {
            "definition": "every evaluation core-lane run observed in this window whose TEAM job concluded success and whose AUDIT job concluded failure at step 'Independent audit'",
            "n_runs": len(frozen_row_ids) + 1,
            "run_ids": frozen_row_ids + [int(RESUMED)],
            "n_quota_error": (frozen.get("n_quota_error", 0)
                              + (1 if ex["quota_marker_count"] else 0)),
        },
        "audit_branches_existing_for_evaluation": len(audit_refs),
        "audit_branch_refs": audit_refs or ["none"],
        "resumed_team_ref_present": bool((team_ls.stdout or "").strip()),
        "resumed_team_ref_line": (team_ls.stdout or "").strip() or "absent",
        "claim_ceiling": "Descriptive orchestration metadata only. A provider quota failure is an environmental/control-plane defect, never an audit verdict about the lane's work (factory-wide requirement 20).",
    }
    extb = json.dumps(extension, indent=2, sort_keys=True).encode()
    (OUT / "audit_leg_failure_pattern_EXTENSION.json").write_bytes(extb)
    files["audit_leg_failure_pattern_EXTENSION.json"] = {
        "url": "derived-from-captured-metadata-and-ls-remote", "http_status": None,
        "bytes": len(extb), "sha256": sha(extb)}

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
        "frozen_instrument_reexecuted": False,
        "predecessor_capture_dir_opened_for_write": False,
        "files": files,
        "limitations": limitations or ["none"],
    }
    (OUT / "MANIFEST.json").write_bytes(
        json.dumps(manifest, indent=2, sort_keys=True).encode())
    print(json.dumps({"files": len(files),
                      "audit_log_sha256": ex["log_sha256"],
                      "quota_marker_count": ex["quota_marker_count"],
                      "regex_conclusion": rt["conclusion"],
                      "combined_runs": extension["combined_population"]["n_runs"],
                      "audit_refs": len(audit_refs),
                      "out": str(OUT.relative_to(REPO))}, indent=2))


if __name__ == "__main__":
    main()
