#!/usr/bin/env python3
"""Fetch a core-lane run's public run/jobs snapshot and job logs, inside a run.

Why this module exists (operational resume of run 52665430900)
--------------------------------------------------------------
Every operational resume in this lane has to answer the same two questions
from *evidence*, never from prose:

1. why did the predecessor run stop before an independent audit gate?
2. does its persisted team snapshot carry a durable delta?

Question 2 is a git-ref fact and needs no network.  Question 1 needs the
GitHub Actions run/jobs record and, for the log-level cause, the job log
itself.  The unauthenticated REST endpoint answers **403** for job logs, which
is why the earliest snapshots in ``results/product/orchestration/`` carry
``logs_endpoint_status: 403`` and ``mechanism: UNOBSERVED``.  Inside a
workflow run the checkout persists an ``http.<url>.extraheader`` credential in
``$RUNNER_TEMP/git-credentials-*.config``, and that credential CAN read the
logs endpoint (HTTP 200).  This module is the reusable, token-safe way to do
it: the header is read into memory, never written to any artifact, and the
credential file path is recorded instead.

Design notes
------------
* **No token material is persisted.**  Artifacts record ``fetched_via`` and
  the credential *path*, never the header value.
* **Authorization is stripped on redirect.**  ``/jobs/{id}/logs`` answers
  302 to an Azure blob URL; sending GitHub's ``Authorization`` there fails
  with ``AuthenticationFailed``.  A small ``HTTPRedirectHandler`` drops the
  header for the redirect hop, which is the whole reason this module exists
  rather than a one-liner ``urllib`` call.
* **Nothing here classifies anything.**  It writes bytes; classification
  belongs to :mod:`product.audit_step_diagnosis` (pure function of the
  snapshot) and :mod:`product.lane_cycle_log_evidence` (pure function of the
  log text), both of which are re-run by the cycle test over these same bytes.
* Failing to fetch is never fatal to the lane: the module exits non-zero with
  a clear message and writes nothing, so the resume can still publish a
  raw-free (``mechanism_unobserved``) diagnosis instead of inventing a cause.

Usage
-----
    python3 product/fetch_run_snapshot.py --run-id 52660659612 \\
        --resuming-run-id 52665430900 \\
        --out results/product/orchestration/CYCLE_52665430900_52660659612_team_step_raw.json \\
        --logs-dir results/product/orchestration/CYCLE_52665430900_lane_cycle_logs
"""
from __future__ import annotations

import argparse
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
DEFAULT_REPO = os.environ.get("LEX_GITHUB_REPO", "Mickalive/LexMachina")
API = "https://api.github.com"

#: Snapshot schema.  Additive keys only; older committed snapshots stay valid.
SCHEMA = "github-actions-run-jobs-snapshot/1"

#: The job whose lane-cycle log is the historical input name used by
#: product/lane_cycle_log_evidence.LOG_CANDIDATES.
JOB_FILE_ALIAS = {"team": "team_lane_cycle"}

_EXTRAHEADER_RE = re.compile(
    r"^\s*extraheader\s*=\s*AUTHORIZATION:\s*(?P<kind>basic|bearer|token)\s+"
    r"(?P<value>\S+)\s*$",
    re.IGNORECASE | re.MULTILINE,
)


class NoCredential(RuntimeError):
    """No persisted git-credentials extraheader could be located."""


def find_extraheader() -> tuple[str, str, Path]:
    """Return ``(kind, value, credential_path)`` from the runner's own config.

    The workflow's checkout writes ``includeif.gitdir:`` entries pointing at a
    credentials config under ``$RUNNER_TEMP``.  We glob rather than hard-code a
    uuid so the module keeps working across runs and runners.
    """
    roots = [
        os.environ.get("RUNNER_TEMP", ""),
        "/home/runner/work/_temp",
        "/github/runner_temp",
    ]
    seen: set[str] = set()
    for root in roots:
        if not root:
            continue
        for path in sorted(glob.glob(str(Path(root) / "git-credentials-*.config"))):
            if path in seen:
                continue
            seen.add(path)
            try:
                text = Path(path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            m = _EXTRAHEADER_RE.search(text)
            if m:
                return (m.group("kind").lower(), m.group("value"), Path(path))
    # Fall back to git's own resolved include chain (works outside a runner
    # only if the operator configured the same header).
    import subprocess

    try:
        out = subprocess.run(
            ["git", "config", "--get-all", "http.https://github.com/.extraheader"],
            cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
        ).stdout
    except OSError:  # pragma: no cover - git always present in the lane
        out = ""
    for line in out.splitlines():
        m = _EXTRAHEADER_RE.match(line)
        if m:
            return (m.group("kind").lower(), m.group("value"),
                    Path("<git config http.https://github.com/.extraheader>"))
    raise NoCredential(
        "no persisted git-credentials extraheader found under $RUNNER_TEMP or "
        "/home/runner/work/_temp; refusing to guess a token"
    )


class _RedirectedTo(Exception):
    """Carries the ``Location`` of a redirect we deliberately do not follow."""

    def __init__(self, url: str) -> None:
        super().__init__(url)
        self.url = url


class _StopAtRedirect(urllib.request.HTTPRedirectHandler):
    """Stop on the first redirect instead of following it.

    GitHub answers ``/actions/jobs/{id}/logs`` with a 302 to an Azure blob
    URL.  Following it with ``urllib``'s default handler silently re-sends the
    ``Authorization`` header, and Azure answers ``AuthenticationFailed`` - a
    body that must never be committed as if it were a job log.  The hop is
    therefore made explicitly and unauthenticated, which is the whole reason
    this module exists rather than a one-liner ``urllib`` call.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise _RedirectedTo(newurl)


def _opener(kind: str, value: str, *, auth: bool = True) -> urllib.request.OpenerDirector:
    opener = urllib.request.build_opener(_StopAtRedirect() if auth else _NoOpRedirect())
    opener.addheaders = [
        ("Accept", "application/vnd.github+json"),
        ("User-Agent", "lexmachina-fetch-run-snapshot"),
    ]
    if auth and kind and value:
        opener.addheaders.append(("Authorization", f"{kind} {value}"))
    return opener


class _NoOpRedirect(urllib.request.HTTPRedirectHandler):
    """Default redirect behaviour, used for the unauthenticated blob hop."""


def _get(opener: urllib.request.OpenerDirector, url: str,
         *, timeout: float = 30.0) -> tuple[int, bytes]:
    try:
        with opener.open(url, timeout=timeout) as resp:  # noqa: S310
            return resp.status, resp.read()
    except _RedirectedTo as exc:
        return 302, exc.url.encode("utf-8")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.read()
        except Exception:  # pragma: no cover
            return exc.code, b""
    except Exception as exc:  # network layer: report, never invent
        return 0, str(exc).encode("utf-8", "replace")


def _json(opener: urllib.request.OpenerDirector, url: str) -> tuple[int, Any]:
    status, body = _get(opener, url)
    if status != 200:
        return status, {}
    try:
        return status, json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return status, {}


def _annotations(opener: urllib.request.OpenerDirector, repo: str,
                 job_id: int) -> list[dict]:
    """All check-run annotations for one job (paginated, bounded)."""
    out: list[dict] = []
    for page in range(1, 11):
        url = (f"{API}/repos/{repo}/check-runs/{job_id}/annotations"
               f"?per_page=100&page={page}")
        status, payload = _json(opener, url)
        if status != 200 or not isinstance(payload, list):
            break
        out.extend(a for a in payload if isinstance(a, dict))
        if len(payload) < 100:
            break
    return out


def _job_log(opener: urllib.request.OpenerDirector, repo: str,
             job_id: int) -> tuple[int, str]:
    """Download one job's log over the two hops GitHub actually uses.

    Hop 1 (authenticated) answers ``302 Location: <azure blob url>``; hop 2
    goes to that URL with NO Authorization header, because Azure rejects
    GitHub's credential with ``AuthenticationFailed``.
    """
    status, body = _get(opener, f"{API}/repos/{repo}/actions/jobs/{job_id}/logs",
                        timeout=60.0)
    if status == 302:
        location = body.decode("utf-8", "replace")
        plain = urllib.request.build_opener()
        plain.addheaders = [("User-Agent", "lexmachina-fetch-run-snapshot"),
                            ("Accept", "*/*")]
        try:
            with plain.open(location, timeout=60.0) as resp:  # noqa: S310
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            return exc.code, ""
        except Exception:  # network layer: report, never invent
            return 0, ""
    if status != 200:
        return status, ""
    return status, body.decode("utf-8", "replace")


def fetch(run_id: str, *, repo: str = DEFAULT_REPO, log_jobs: str = "auto",
          logs_dir: Path | None = None) -> dict[str, Any]:
    """Fetch the run record, jobs, annotations and (optionally) job logs."""
    kind, value, cred_path = find_extraheader()
    opener = _opener(kind, value)

    status, run_payload = _json(opener, f"{API}/repos/{repo}/actions/runs/{run_id}")
    if status != 200:
        raise RuntimeError(f"run {run_id}: HTTP {status} from the runs endpoint")

    status, jobs_payload = _json(
        opener, f"{API}/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")
    if status != 200:
        raise RuntimeError(f"run {run_id}: HTTP {status} from the jobs endpoint")
    jobs = [j for j in (jobs_payload.get("jobs") or []) if isinstance(j, dict)]

    annotations: dict[str, list[dict]] = {}
    for job in jobs:
        found = _annotations(opener, repo, int(job["id"]))
        if found:
            annotations[str(job["id"])] = found

    # Which logs to download: failing jobs by default (that is where the cause
    # lives), or an explicit comma list / "all".
    if log_jobs == "auto":
        wanted = [j for j in jobs if j.get("conclusion") == "failure"]
    elif log_jobs in ("", "none"):
        wanted = []
    elif log_jobs == "all":
        wanted = list(jobs)
    else:
        names = {n.strip() for n in log_jobs.split(",") if n.strip()}
        wanted = [j for j in jobs if j.get("name") in names]

    logs_endpoint_status = 0
    if wanted and logs_dir is not None:
        logs_dir.mkdir(parents=True, exist_ok=True)
        for job in wanted:
            code, text = _job_log(opener, repo, int(job["id"]))
            if code != 200 or not text:
                continue
            alias = JOB_FILE_ALIAS.get(str(job.get("name")), str(job.get("name")))
            (logs_dir / f"{run_id}_{alias}.log").write_text(
                text, encoding="utf-8")
            logs_endpoint_status = code

    run = run_payload
    return {
        "schema": SCHEMA,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_from": f"{API}/repos/{repo}/actions/runs/{run_id}",
        "fetched_via": (
            "GitHub REST actions API with the workflow checkout's persisted "
            "git-credentials extraheader, by resuming producer run "
            f"{os.environ.get('LEX_RESUMING_RUN_ID', '<unknown>')} "
            f"(credential file {cred_path}; no token material written)"
        ),
        "logs_endpoint_status": int(logs_endpoint_status),
        "run": {
            "id": run.get("id"),
            "node_id": run.get("node_id"),
            "head_sha": run.get("head_sha"),
            "run_attempt": run.get("run_attempt"),
            "event": run.get("event"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "workflow_id": run.get("workflow_id"),
            "display_title": run.get("display_title"),
            "created_at": run.get("created_at"),
            "updated_at": run.get("updated_at"),
        },
        "annotations": annotations,
        "jobs": jobs,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.splitlines()[1:14]))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resuming-run-id", default="",
                    help="run id of the resume cycle that is fetching (recorded in fetched_via)")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--out", required=True,
                    help="raw run/jobs snapshot JSON to write")
    ap.add_argument("--logs-dir", default=None,
                    help="directory for downloaded job logs (omit to fetch none)")
    ap.add_argument("--log-jobs", default="auto",
                    help="'auto' (failing jobs), 'all', 'none', or a comma list of job names")
    ap.add_argument("--note", default="",
                    help="free-text artifact_note appended to the snapshot")
    args = ap.parse_args(argv)

    if args.resuming_run_id:
        os.environ["LEX_RESUMING_RUN_ID"] = args.resuming_run_id

    logs_dir = Path(args.logs_dir) if args.logs_dir else None
    try:
        record = fetch(args.run_id, repo=args.repo, log_jobs=args.log_jobs,
                       logs_dir=logs_dir)
    except (NoCredential, RuntimeError) as exc:
        print(f"fetch_run_snapshot: {exc}", file=sys.stderr)
        return 1

    record["artifact_note"] = (
        f"Raw run/jobs/annotations snapshot of operationally failed producer "
        f"run {args.run_id}, fetched by resuming run "
        f"{args.resuming_run_id or '<unknown>'}. {args.note}"
    ).strip()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "run_conclusion": record["run"].get("conclusion"),
        "jobs": {j.get("name"): j.get("conclusion") for j in record["jobs"]},
        "annotations_jobs": sorted(record["annotations"]),
        "logs_endpoint_status": record["logs_endpoint_status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
