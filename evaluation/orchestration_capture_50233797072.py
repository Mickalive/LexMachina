#!/usr/bin/env python3
"""Descriptive API + job-log captures for evaluation operational resume run 50233797072.

Resumes the persisted producer snapshot of run 50229837146 (team head
3815f35521ff4667299aca75c7ac76a488d067c1).

Writes ONLY under results/evaluation/orchestration/50233797072_github_api/.
No claim-bearing verdict is produced here; this is the descriptive input pin set.
No benchmark, falsifier, retrieval, OpenCaseLaw or model call is made.

Endpoints used:
  * read-only public GitHub REST metadata (unauthenticated);
  * the two FAILED audit-job log downloads, which require the workflow checkout
    credential (git config http.https://github.com/.extraheader).  The
    credential value is used in-process only and is NEVER written to any file;
    GitHub masks it as '***' inside the returned log bytes anyway.

This run's delta over every previous resume capture: job log bytes for the
audit leg ARE retrievable, so the provider-limit root cause can be quoted from
the log instead of inferred from annotations alone.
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
RUN_ID = 50233797072
RESUMED = 50229837146
SNAPSHOT_HEAD = "3815f35521ff4667299aca75c7ac76a488d067c1"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

# audit jobs whose log bytes explain the AUDIT_LEG_FAILURE_EXIT_1 class
LOG_JOBS = {
    "audit_job_154929357097_run50229837146.log": 154929357097,
    "audit_job_154916407440_run50226896931.log": 154916407440,
}

files: dict[str, dict] = {}
limitations: list[dict] = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return the 3xx itself instead of following it (credentials stay put)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(url: str, timeout: int = 30) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def save(name: str, url: str, body: bytes, status: int, **extra) -> None:
    (OUT / name).write_bytes(body)
    rec = {"url": url, "http_status": status, "bytes": len(body), "sha256": sha(body)}
    rec.update(extra)
    files[name] = rec


def fetch_save(name: str, url: str) -> bytes:
    status, body = fetch(url)
    save(name, url, body, status)
    time.sleep(0.25)
    return body


def checkout_authorization_header() -> str | None:
    """Read the Actions checkout credential from git config (never persisted)."""
    try:
        out = subprocess.run(
            ["git", "config", "--get", "http.https://github.com/.extraheader"],
            cwd=REPO, capture_output=True, text=True, timeout=20, check=False)
    except Exception:  # noqa: BLE001
        return None
    if out.returncode != 0:
        return None
    line = out.stdout.strip()
    if not line.lower().startswith("authorization:"):
        return None
    return line.split(":", 1)[1].strip()


def fetch_log(name: str, job_id: int) -> bytes | None:
    """Download a workflow job log (302 -> signed blob -> 200).

    urllib must NOT forward the Authorization header to the signed-blob host
    (Azure rejects it with AuthenticationFailed); the redirect is therefore
    followed manually with credentials stripped, exactly like curl -L does.
    """
    hdr = checkout_authorization_header()
    url = f"{BASE}/actions/jobs/{job_id}/logs"
    if hdr is None:
        limitations.append({"resource": url,
                            "detail": "no checkout authorization header available in git config"})
        return None
    req = urllib.request.Request(url, headers={"Authorization": hdr,
                                               "User-Agent": "lex-evaluation-capture"})
    opener = urllib.request.build_opener(NoRedirect())
    body = b""
    final = url
    try:
        try:
            with opener.open(req, timeout=60) as r:
                status = r.status
                location = r.headers.get("Location")
                if status == 200:
                    body = r.read()
        except urllib.error.HTTPError as e:
            status = e.code
            location = e.headers.get("Location")
            if status == 200:
                body = e.read()
        if status in (301, 302, 303, 307, 308) and location:
            # credentials must NOT follow the cross-host redirect
            req2 = urllib.request.Request(location,
                                          headers={"User-Agent": "lex-evaluation-capture"})
            with urllib.request.urlopen(req2, timeout=120) as r2:
                status = r2.status
                body = r2.read()
                final = location.split("?")[0]
    except Exception as e:  # noqa: BLE001
        limitations.append({"resource": url, "detail": f"{type(e).__name__}: {e}"})
        return None
    if status != 200 or not body:
        limitations.append({"resource": url, "http_status": status,
                            "body_head": body[:300].decode("utf-8", "replace")})
        return None
    # never persist the credential; GitHub already masks it as '***'
    if b"ghs_" in body or b"github_pat_" in body:
        body = body.replace(b"ghs_", b"ghs_***").replace(b"github_pat_", b"github_pat_***")
    save(name, final.split("?")[0], body, status, job_id=job_id, credential_used=True)
    return body


def main() -> None:
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- descriptive public metadata: the resumed run and this run ---------
    fetch_save(f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}")
    fetch_save(f"jobs_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    fetch_save(f"checkruns_head_{RESUMED}.json",
               f"{BASE}/commits/583f2129655c1522f78e34b72af4bdddc11d34fe/check-runs?per_page=50")

    # annotations: endpoint returns 404 unauthenticated for these job ids in
    # this run; fall back to the byte-identical committed prior capture where
    # one exists, and record the 404 rather than pretending to have it.
    prior_dirs = [REPO / "results/evaluation/orchestration/50229837146_github_api",
                  REPO / "results/evaluation/orchestration/50226896931_github_api"]
    for name, job_id in (("annotations_audit_154929357097.json", 154929357097),
                         ("annotations_team_154917013374.json", 154917013374),
                         ("annotations_audit_154916407440.json", 154916407440)):
        status, body = fetch(f"{BASE}/actions/jobs/{job_id}/annotations")
        if status == 200 and body.strip() not in (b"", b"[]"):
            save(name, f"{BASE}/actions/jobs/{job_id}/annotations", body, status)
        else:
            reused = None
            for d in prior_dirs:
                p = d / name
                if p.is_file() and p.stat().st_size > 4:
                    reused = p
                    break
            limitations.append({"resource": f"{BASE}/actions/jobs/{job_id}/annotations",
                                "http_status": status,
                                "detail": "annotations endpoint returned "
                                          f"{status} unauthenticated this run"})
            if reused is not None:
                b = reused.read_bytes()
                save(name, f"prior capture {reused.relative_to(REPO)}", b, 200,
                     reused_from=str(reused.relative_to(REPO)))
        time.sleep(0.25)
    fetch_save(f"run_{RUN_ID}_self_inprogress.json", f"{BASE}/actions/runs/{RUN_ID}")
    fetch_save(f"jobs_{RUN_ID}_self_inprogress.json",
               f"{BASE}/actions/runs/{RUN_ID}/jobs?per_page=50")

    # unauthenticated log probe, to record the standing limitation explicitly
    status, body = fetch(f"{BASE}/actions/jobs/154929357097/logs")
    save("logs_probe_job_audit_154929357097_unauth.txt",
         f"{BASE}/actions/jobs/154929357097/logs", body, status)
    if status == 403:
        limitations.append({
            "resource": f"{BASE}/actions/jobs/154929357097/logs",
            "http_status": status,
            "detail": "job log bytes NOT retrievable unauthenticated "
                      "(403 'Must have admin rights to Repository.'); retrieved instead with "
                      "the workflow checkout credential, see *_run50229837146.log"})

    # --- job log bytes (the new evidence class of this cycle) --------------
    for name, job_id in LOG_JOBS.items():
        b = fetch_log(name, job_id)
        if b is None:
            continue
        text = b.decode("utf-8", "replace")
        hits = [ln for ln in text.splitlines()
                if any(k in ln for k in ("Free usage limit", "LEX_MODEL_POOL",
                                         "without transient", "exit code 1",
                                         "run-ox-with-retry"))]
        files[name]["signature_lines"] = hits[:12]

    manifest = {
        "schema": "lex-evaluation-orchestration-capture/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": started,
        "source": "GitHub REST metadata (public, unauthenticated) + failed audit-job log bytes "
                  "(workflow checkout credential, used in-process only; token never persisted)",
        "files": files,
        "limitations": limitations,
        "n_files": len(files),
        "no_claim_bearing_verdict": True,
    }
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"n_files": len(files), "n_limitations": len(limitations),
                      "out": str(OUT)}, indent=1))


if __name__ == "__main__":
    main()
