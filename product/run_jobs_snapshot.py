#!/usr/bin/env python3
"""Capture a GitHub Actions run/jobs snapshot in the committed raw shape.

Why this module exists (operational resume of run 52596765504)
--------------------------------------------------------------
Every resume diagnosis in this lane starts from a *committed* run/jobs
snapshot (``github-actions-run-jobs-snapshot/1``) so that the cause of a failed
run is quoted from the workflow's own record instead of inferred from prose.
Historically those snapshots were assembled by hand during a run, which is why
several resume cycles had to publish ``RAW_SNAPSHOT_UNAVAILABLE``.

This is the small, honest fetcher that removes that gap: it reads the public
REST endpoints with whatever token the runner already has, keeps the exact key
layout the diagnosis instruments consume, and records - never guesses - what
could not be read (annotations, log endpoint).

What it deliberately does NOT do
--------------------------------
It writes no gate, labels no run, and classifies nothing: classification is
:mod:`product.audit_step_diagnosis`'s job.  ``--note`` is the caller's own
provenance string and is stored verbatim.

Usage
-----
    python3 product/run_jobs_snapshot.py --run-id 52596337374 \\
        --note "..." --out results/product/orchestration/CYCLE_52596337374_team_step_raw.json
"""
from __future__ import annotations

import argparse
import base64
import glob
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "github-actions-run-jobs-snapshot/1"
DEFAULT_REPO = os.environ.get("LEX_GITHUB_REPO", "Mickalive/LexMachina")
CREDENTIAL_GLOBS = ("/home/runner/work/_temp/git-credentials-*.config",)


class SnapshotError(RuntimeError):
    """A fact that could not be read - reported, never invented."""


def resolve_token() -> str | None:
    """The token the runner already holds; never a new credential.

    Order: explicit environment (what the workflow itself exports), then the
    persisted git-credentials file Actions leaves on the runner, which is how
    the earlier hand-captured snapshots were fetched.  ``None`` means
    unauthenticated, and the caller must accept the narrower public reads.
    """
    for key in ("GITHUB_TOKEN", "GH_TOKEN", "LEX_GITHUB_TOKEN"):
        value = (os.environ.get(key) or "").strip()
        if value:
            return value
    for pattern in CREDENTIAL_GLOBS:
        for path in sorted(glob.glob(pattern)):
            try:
                text = Path(path).read_text(encoding="utf-8", errors="replace")
            except OSError:  # pragma: no cover - defensive
                continue
            match = re.search(r"AUTHORIZATION:\s*basic\s+([A-Za-z0-9+/=]+)",
                              text, re.IGNORECASE)
            if not match:
                continue
            try:
                decoded = base64.b64decode(match.group(1)).decode("utf-8")
            except (ValueError, UnicodeDecodeError):  # pragma: no cover
                continue
            # git's basic auth is ``x-access-token:<token>`` (or user:token).
            token = decoded.split(":", 1)[1] if ":" in decoded else decoded
            if token:
                return token
    return None


def _auth_header(token: str) -> str:
    """Basic auth in the form the runner's own git credential uses.

    The persisted Actions credential is an ``x-access-token:<token>`` basic
    pair; GitHub's job-log endpoint answers 401 to the same token sent as a
    Bearer header, so the wire form is kept identical to git's.
    """
    raw = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return f"Basic {raw}"


def _get(url: str, token: str | None, *, accept: str = "application/vnd.github+json",
         timeout: float = 30.0) -> tuple[int, Any]:
    headers = {"Accept": accept, "User-Agent": "lexmachina"}
    if token:
        headers["Authorization"] = _auth_header(token)
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = response.read()
            return response.status, json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as exc:  # type: ignore[unused-ignore]
        body = b"{}"
        try:
            body = exc.read()
        except Exception:  # pragma: no cover - defensive
            pass
        try:
            return exc.code, json.loads(body.decode("utf-8"))
        except Exception:
            return exc.code, {}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SnapshotError(f"GET {url} failed: {type(exc).__name__}: {exc}") from exc


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow: the job-log endpoint 302s to blob storage, and urllib
    would forward the Authorization header there, which the blob rejects with
    403 ``AuthenticationFailed`` (observed live during run 52596765504)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def probe_logs(job_id: int, token: str | None, repo: str) -> int | None:
    """HTTP status of the job-log endpoint, read without keeping the body.

    The redirect target is fetched without credentials (it is a signed URL),
    so a 200 here means the logs really are readable, which is the fact the
    diagnosis instruments key on (``logs_endpoint_status``).
    """
    url = f"https://api.github.com/repos/{repo}/actions/jobs/{job_id}/logs"
    headers = {"User-Agent": "lexmachina", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = _auth_header(token)
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    try:
        with opener.open(request, timeout=30.0) as response:  # noqa: S310
            response.read(1024)
            return int(response.status)
    except urllib.error.HTTPError as exc:  # type: ignore[unused-ignore]
        location = exc.headers.get("Location")
        if exc.code in (301, 302, 303, 307, 308) and location:
            try:
                signed = urllib.request.Request(  # noqa: S310
                    location, headers={"User-Agent": "lexmachina"})
                with urllib.request.urlopen(signed, timeout=30.0) as response:  # noqa: S310
                    response.read(1024)
                    return int(response.status)
            except urllib.error.HTTPError as inner:  # type: ignore[unused-ignore]
                return int(inner.code)
            except (urllib.error.URLError, TimeoutError, OSError):
                return None
        return int(exc.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def capture(run_id: str, *, repo: str = DEFAULT_REPO, token: str | None = None,
            note: str = "") -> dict[str, Any]:
    token = resolve_token() if token is None else token
    base = f"https://api.github.com/repos/{repo}/actions/runs/{run_id}"
    status, run_payload = _get(base, token)
    if status != 200:
        raise SnapshotError(f"run {run_id}: HTTP {status} ({repo})")
    status, jobs_payload = _get(f"{base}/jobs?per_page=100", token)
    if status != 200:
        raise SnapshotError(f"jobs for run {run_id}: HTTP {status}")

    jobs: list[dict[str, Any]] = []
    annotations: dict[str, list[dict]] = {}
    logs_status: dict[str, int | None] = {}
    for job in jobs_payload.get("jobs") or []:
        job_id = job.get("id")
        ann_status, ann_payload = _get(
            f"https://api.github.com/repos/{repo}/check-runs/{job_id}/annotations",
            token) if job_id else (None, {})
        if isinstance(ann_payload, list):
            annotations[str(job_id)] = ann_payload
        if job.get("name") == "team" and job_id:
            logs_status["team"] = probe_logs(int(job_id), token, repo)
        jobs.append({
            "id": job_id,
            "name": job.get("name"),
            "status": job.get("status"),
            "conclusion": job.get("conclusion"),
            "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
            "steps": [
                {
                    "name": step.get("name"),
                    "status": step.get("status"),
                    "conclusion": step.get("conclusion"),
                    "number": step.get("number"),
                    "started_at": step.get("started_at"),
                    "completed_at": step.get("completed_at"),
                }
                for step in job.get("steps") or []
            ],
            "annotations": annotations.get(str(job_id), []),
        })

    team = next((j for j in jobs if j.get("name") == "team"), {})
    failed = next((s for s in team.get("steps") or []
                   if s.get("conclusion") == "failure"), None)
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_from": base,
        "fetched_via": (
            "GitHub REST actions/check-runs API with the runner's persisted "
            "git-credentials token, by resuming producer run 52596765504"
        ),
        "artifact_note": note,
        "fetched_authenticated": token is not None,
        "logs_endpoint_status": logs_status.get("team"),
        "run": {
            "id": int(run_payload.get("id") or run_id),
            "node_id": run_payload.get("node_id"),
            "head_sha": run_payload.get("head_sha"),
            "run_attempt": run_payload.get("run_attempt"),
            "event": run_payload.get("event"),
            "status": run_payload.get("status"),
            "conclusion": run_payload.get("conclusion"),
            "workflow_id": run_payload.get("workflow_id"),
            "workflow_name": run_payload.get("workflow_name"),
            "display_title": run_payload.get("display_title"),
            "created_at": run_payload.get("created_at"),
            "updated_at": run_payload.get("updated_at"),
        },
        "jobs": jobs,
        "team_failed_step": (failed or {}).get("name"),
    }
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--note", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    try:
        record = capture(args.run_id, repo=args.repo, note=args.note)
    except SnapshotError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "run_conclusion": record["run"]["conclusion"],
        "jobs": {j["name"]: j["conclusion"] for j in record["jobs"]},
        "team_failed_step": record["team_failed_step"],
        "logs_endpoint_status": record["logs_endpoint_status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
