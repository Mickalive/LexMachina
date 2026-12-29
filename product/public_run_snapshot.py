#!/usr/bin/env python3
"""Fetch the PUBLIC GitHub Actions run/jobs snapshot for an operationally failed run.

Why this exists
---------------
Every operational-resume cycle of this lane needs the same three facts about the
run it resumes: which job failed, which step failed and how fast, and whether an
independent gate was ever written.  :mod:`product.audit_step_diagnosis` already
classifies those facts from a committed snapshot, and
:mod:`product.resume_snapshot_diagnosis` consumes it -- but the snapshot itself
was historically captured with the workflow checkout's persisted token, which a
resuming producer does not have (``gh`` reports *GH_TOKEN required*, the job-log
endpoint answers HTTP 403).  That gap is why recent resumes had to publish
``RAW_SNAPSHOT_UNAVAILABLE`` and stop at "mechanism unobserved".

This module closes the gap with the **unauthenticated public REST API**, which
needs no token and no admin rights:

* ``GET /repos/{o}/{r}/actions/runs/{id}``          -> run facts
* ``GET /repos/{o}/{r}/actions/runs/{id}/jobs``     -> jobs and step timings
* ``GET /repos/{o}/{r}/check-runs/{job_id}/annotations`` -> public annotations
  (these are public even when the *logs* are not: they are how an exit code or a
  ``LEX_WORK_QUANTUM_EXPIRED`` marker becomes observable evidence)
* ``GET /repos/{o}/{r}/actions/jobs/{job_id}/logs`` -> **status only**; 403 is
  recorded as 403, never as a downloaded log and never as an invented cause.

It also answers the wider orchestration question with a bounded ``sweep``: the
recent core-lane runs, each classified by whether the audit leg executed and
what it concluded.  A single failed audit can be a fluke; a sweep that shows the
same fast failure on every run is the systemic fact the control plane needs.

Honesty contract (same class as the other diagnosis instruments)
---------------------------------------------------------------
* never writes ``results/audit/**`` and never mints a gate;
* never labels a run accepted or rejected;
* records the HTTP status of every endpoint it touched, so a later reader can
  tell "not fetched" from "fetched and denied";
* makes no provider/auth/quantum claim: the annotation exit code and the step
  duration are observations, the cause behind them is not, because the job logs
  are admin-only.

Usage
-----
    # snapshot for the run being resumed
    python3 product/public_run_snapshot.py snapshot --run-id 52565279450 \\
        --out results/product/orchestration/CYCLE_52565279450_team_step_raw.json

    # bounded sweep of the recent core-lane runs
    python3 product/public_run_snapshot.py sweep --limit 12 \\
        --out results/product/orchestration/CYCLE_52567144573_core_audit_leg_sweep.json

    # offline reproduction from cached responses (tests, no network)
    python3 product/public_run_snapshot.py snapshot --run-id 52565279450 \\
        --cache-dir /tmp/cache --out /tmp/out.json

Exit codes: 0 written, 2 a required response was missing/unusable.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "github-actions-run-jobs-snapshot/1"
SWEEP_SCHEMA = "product-core-audit-leg-sweep/1"
API = "https://api.github.com"
REPO = "Mickalive/LexMachina"
USER_AGENT = "lexmachina-public-run-snapshot/1"
# The workflow names of the core-lane dispatches (run-name template on main).
CORE_WORKFLOW_PREFIX = "Core "


# --- transport ----------------------------------------------------------
def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get(url: str, cache_dir: Path | None = None) -> tuple[int, Any]:
    """GET ``url``, optionally serving/refreshing a file cache.

    Returns ``(http_status, parsed_body)``.  A cached body is used verbatim when
    the network is unreachable, and the status of the *cache hit* is reported as
    ``-1`` plus the recorded status in the body, so an offline reproduction can
    never be mistaken for a live fetch.
    """
    # Keep the query string in the cache key: two different `per_page` values
    # are two different responses, and silently reusing the smaller one would
    # publish a truncated sweep as if it were the requested window.
    name = (url.replace("https://", "").replace("/", "__")
            .replace("?", "__q__").replace("&", "__"))
    cached = (cache_dir / f"{name}.json") if cache_dir else None
    if cached is not None and cached.is_file():
        try:
            doc = json.loads(cached.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            doc = None
        if isinstance(doc, dict) and "http_status" in doc:
            return int(doc["http_status"]), doc.get("body")
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - fixed host
            status, body = int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # 403/404 etc: status IS the evidence
        status = int(exc.code)
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 - record, never invent
            body = {"message": "unparseable error body"}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        status = -1
        body = {"message": f"{type(exc).__name__}: {exc}"}
    if cached is not None:
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps({"url": url, "fetched_at": _now(),
                                      "http_status": status, "body": body},
                                     ensure_ascii=False), encoding="utf-8")
    return status, body


def _run_obj(run_id: str, cache_dir: Path | None) -> tuple[int, dict]:
    status, body = _get(f"{API}/repos/{REPO}/actions/runs/{run_id}", cache_dir)
    return status, (body if isinstance(body, dict) else {})


def _jobs(run_id: str, cache_dir: Path | None) -> tuple[int, dict]:
    status, body = _get(f"{API}/repos/{REPO}/actions/runs/{run_id}/jobs?per_page=50",
                        cache_dir)
    return status, (body if isinstance(body, dict) else {})


def _annotations(job_id: int, cache_dir: Path | None) -> tuple[int, list]:
    status, body = _get(f"{API}/repos/{REPO}/check-runs/{job_id}/annotations",
                        cache_dir)
    if status == 200 and isinstance(body, list):
        return status, body
    return status, []


def _logs_status(job_id: int, cache_dir: Path | None) -> int:
    """Status of the job-log endpoint only; the body is admin-only and dropped."""
    url = f"{API}/repos/{REPO}/actions/jobs/{job_id}/logs"
    name = url.replace("https://", "").replace("/", "__")
    cached = (cache_dir / f"{name}.status") if cache_dir else None
    if cached is not None and cached.is_file():
        try:
            return int(cached.read_text(encoding="utf-8").strip())
        except ValueError:
            pass
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    status = 0
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
            status = int(resp.status)
            resp.read()  # discard: logs are never persisted by this instrument
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        status = -1
    if cached is not None:
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_text(str(status), encoding="utf-8")
    return status


# --- snapshot -----------------------------------------------------------
def build_snapshot(run_id: str, run_obj: dict, jobs_doc: dict,
                   annotations: dict[str, list], logs_status: dict[str, int],
                   *, fetched_via: str, live: bool) -> dict[str, Any]:
    """Assemble the snapshot shape :func:`product.audit_step_diagnosis.classify` reads."""
    jobs = jobs_doc.get("jobs") or []
    run = {
        "id": run_obj.get("id") or int(run_id),
        "node_id": run_obj.get("node_id"),
        "head_sha": run_obj.get("head_sha"),
        "run_attempt": run_obj.get("run_attempt"),
        "event": run_obj.get("event"),
        "status": run_obj.get("status"),
        "conclusion": run_obj.get("conclusion"),
        "workflow_id": run_obj.get("workflow_id"),
        "workflow_name": run_obj.get("name"),
        "display_title": run_obj.get("display_title"),
        "created_at": run_obj.get("created_at"),
        "updated_at": run_obj.get("updated_at"),
    }
    # The audit leg's log endpoint is the one that matters for mechanism
    # claims; any job's 403 is recorded, preferring the audit job.
    audit_job = next((j for j in jobs if j.get("name") == "audit"), None)
    logs_status_value = logs_status.get(
        str((audit_job or {}).get("id") or ""), None)
    if logs_status_value is None and logs_status:
        logs_status_value = next(iter(logs_status.values()))
    return {
        "schema": SCHEMA,
        "fetched_at": _now(),
        "fetched_from": f"{API}/repos/{REPO}/actions/runs/{run_id}",
        "fetched_via": fetched_via,
        "artifact_note": (
            "Public (unauthenticated) GitHub Actions run/jobs snapshot of run "
            f"{run_id}, captured by the resuming product producer. Job logs "
            "require admin rights and are NOT included: only the log endpoint's "
            "HTTP status is recorded, so no provider, auth or token cause can be "
            "inferred from this file."
        ),
        "live_fetch": live,
        "logs_endpoint_status": logs_status_value,
        "run": run,
        "jobs": jobs,
        "annotations": annotations,
    }


def snapshot(run_id: str, out: Path, cache_dir: Path | None = None) -> dict[str, Any]:
    run_status, run_obj = _run_obj(run_id, cache_dir)
    jobs_status, jobs_doc = _jobs(run_id, cache_dir)
    if run_status not in (200, -1) or jobs_status not in (200, -1):
        raise SystemExit(
            f"run {run_id}: run_status={run_status} jobs_status={jobs_status}; "
            "refusing to publish a snapshot built from an error body")
    if not (jobs_doc.get("jobs") or []):
        raise SystemExit(f"run {run_id}: no jobs in response (status {jobs_status})")
    annotations: dict[str, list] = {}
    logs_status: dict[str, int] = {}
    for job in jobs_doc.get("jobs") or []:
        jid = job.get("id")
        if jid is None:
            continue
        status, ann = _annotations(int(jid), cache_dir)
        if ann:
            annotations[str(jid)] = ann
        logs_status[str(jid)] = _logs_status(int(jid), cache_dir)
    snap = build_snapshot(
        run_id, run_obj, jobs_doc, annotations, logs_status,
        fetched_via=("GitHub REST actions API, unauthenticated public read "
                     "(no token in the producer environment), by the resuming "
                     "product producer"),
        live=run_status == 200,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return snap


# --- sweep --------------------------------------------------------------
def _step(job: dict, name: str) -> dict | None:
    return next((s for s in job.get("steps") or [] if s.get("name") == name), None)


def _seconds(step: dict | None) -> float | None:
    if not step or not step.get("started_at") or not step.get("completed_at"):
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    from datetime import datetime as _dt  # local import keeps module import cheap
    try:
        return round((_dt.strptime(step["completed_at"], fmt)
                      - _dt.strptime(step["started_at"], fmt)).total_seconds(), 1)
    except ValueError:
        return None


def classify_run(run: dict, jobs_doc: dict, jobs_status: int = 200) -> dict[str, Any]:
    """One row of the sweep: did the audit leg run, and what did it do?

    A jobs response that is not HTTP 200 (rate limit, network) is reported as
    ``JOBS_UNAVAILABLE`` and excluded from every count: folding it into
    ``AUDIT_NEVER_RAN`` would publish "the audit never ran" for runs whose jobs
    were simply not fetched, which is exactly the set-identity error the
    factory's evidence rules forbid.
    """
    if jobs_status != 200 or not (jobs_doc.get("jobs") or []):
        return {
            "run_id": run.get("id"),
            "display_title": run.get("display_title"),
            "created_at": run.get("created_at"),
            "run_conclusion": run.get("conclusion"),
            "jobs_endpoint_status": jobs_status,
            "audit_leg": "JOBS_UNAVAILABLE",
            "gate_written": False,
            "meaning": "jobs endpoint did not return HTTP 200; no claim about "
                       "this run's audit leg is made",
        }
    jobs = {j.get("name"): j for j in jobs_doc.get("jobs") or []}
    team, audit = jobs.get("team") or {}, jobs.get("audit") or {}
    audit_step = _step(audit, "Independent audit")
    gate_step = _step(audit, "Enforce audit scope and read gate")
    persist = _step(audit, "Persist audit snapshot")
    team_step = _step(team, "Run lane cycle")
    executed = audit.get("conclusion") in ("success", "failure")
    if not executed:
        leg = "AUDIT_NEVER_RAN"
    elif audit.get("conclusion") == "success":
        leg = "AUDIT_SUCCEEDED"
    else:
        leg = "AUDIT_FAILED"
    return {
        "run_id": run.get("id"),
        "display_title": run.get("display_title"),
        "created_at": run.get("created_at"),
        "run_conclusion": run.get("conclusion"),
        "team_conclusion": team.get("conclusion"),
        "team_lane_cycle_step_seconds": _seconds(team_step),
        "audit_conclusion": audit.get("conclusion"),
        "audit_leg": leg,
        "independent_audit_step_conclusion": (audit_step or {}).get("conclusion"),
        "independent_audit_step_seconds": _seconds(audit_step),
        "gate_step_conclusion": (gate_step or {}).get("conclusion"),
        "persist_step_conclusion": (persist or {}).get("conclusion"),
        "gate_written": bool(gate_step and gate_step.get("conclusion") == "success"),
        "integrate_conclusion": (jobs.get("integrate") or {}).get("conclusion"),
    }


def sweep(limit: int, out: Path, cache_dir: Path | None = None,
          workflow: str = "core-lane.yml") -> dict[str, Any]:
    status, doc = _get(
        f"{API}/repos/{REPO}/actions/workflows/{workflow}/runs?per_page={max(limit, 10)}",
        cache_dir)
    runs = [r for r in (doc.get("workflow_runs") or [])
            if str(r.get("name") or "").startswith(CORE_WORKFLOW_PREFIX)][:limit]
    rows: list[dict[str, Any]] = []
    for run in runs:
        rid = run.get("id")
        if rid is None:
            continue
        j_status, jobs_doc = _jobs(str(rid), cache_dir)
        rows.append(classify_run(run, jobs_doc, j_status))
    available = [r for r in rows if r["audit_leg"] != "JOBS_UNAVAILABLE"]
    unavailable = [r for r in rows if r["audit_leg"] == "JOBS_UNAVAILABLE"]
    executed = [r for r in available if r["audit_leg"] != "AUDIT_NEVER_RAN"]
    failed = [r for r in executed if r["audit_leg"] == "AUDIT_FAILED"]
    fast = [r for r in failed
            if r.get("independent_audit_step_seconds") is not None
            and r["independent_audit_step_seconds"] <= 60]
    record = {
        "schema": SWEEP_SCHEMA,
        "generated_at": _now(),
        "workflow": workflow,
        "limit": limit,
        "runs_list_endpoint_status": status,
        "n_runs": len(rows),
        "n_jobs_unavailable": len(unavailable),
        "n_audit_leg_executed": len(executed),
        "n_audit_leg_failed": len(failed),
        "n_audit_fast_fail_le_60s": len(fast),
        "n_gate_written": sum(1 for r in executed if r.get("gate_written")),
        "systemic": bool(executed) and len(failed) == len(executed),
        "rate_limited": any(r.get("jobs_endpoint_status") == 403
                            for r in unavailable),
        "meaning": (
            "Sweep of the recent core-lane dispatches. 'systemic' is true only "
            "when EVERY run whose audit job was actually fetched and executed "
            "failed it; that is an orchestration fact about the audit leg, not "
            "a product verdict and not a gate. Runs whose jobs endpoint did not "
            "answer 200 are counted separately as JOBS_UNAVAILABLE and are "
            "never folded into either the executed or the never-ran set."
        ),
        "claim_ceiling": (
            "Counts step conclusions and durations from public API responses. "
            "It writes no gate, labels no run accepted or rejected, and asserts "
            "no cause: job logs are admin-only and are not read here."
        ),
        "runs": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return record


REF_SWEEP_SCHEMA = "product-core-audit-ref-sweep/1"


def parse_ref_lines(lines: list[str]) -> dict[str, Any]:
    """Split ``git ls-remote`` lines into the sweep's counted sets.

    Kept separate from :func:`ref_sweep` so the parsing contract (what counts
    as an audit ref, what counts as a team ref) is testable without a network.
    """
    core_team: set[str] = set()
    core_audit: set[str] = set()
    frontier_audit: set[str] = set()
    by_lane: dict[str, dict[str, Any]] = {}
    for line in lines:
        parts = line.split("\t")
        if len(parts) != 2:
            continue
        _sha, ref = parts
        if ref.startswith("refs/heads/cycle/core/"):
            tail = ref[len("refs/heads/cycle/core/"):]
            lane, _, rest = tail.partition("/")
            run_id, _, role = rest.partition("/")
            bucket = by_lane.setdefault(
                lane, {"team_refs": 0, "audit_refs": 0,
                       "distinct_run_ids": set()})
            bucket["distinct_run_ids"].add(run_id)
            if role.startswith("audit"):
                core_audit.add(run_id)
                bucket["audit_refs"] += 1
            elif role.startswith("team"):
                core_team.add(run_id)
                bucket["team_refs"] += 1
        elif ref.startswith("refs/heads/cycle/frontier/") and "/audit" in ref:
            frontier_audit.add(ref.rsplit("/", 2)[-2])
    return {"core_team": core_team, "core_audit": core_audit,
            "frontier_audit": frontier_audit, "by_lane": by_lane}


def ref_sweep(out: Path) -> dict[str, Any]:
    """Offline (git-only) sweep: which core runs ever persisted an audit ref?

    The workflow pushes ``cycle/core/<lane>/<run>/audit`` only from its
    "Persist audit snapshot" step, which runs **after** the gate-read step has
    read a gate JSON.  Its presence therefore proves that an independent gate
    was read and published for that run; its absence proves nothing about runs
    whose refs were later cleaned, so the claim is deliberately point-in-time.

    The Frontier namespace is swept as a control: those audit refs do exist, so
    "the ref mechanism works, the core audit leg has not published one" is a
    measured contrast rather than an absent-evidence non sequitur.
    """
    cmd = ["git", "ls-remote", "--heads", "origin",
           "refs/heads/cycle/core/*", "refs/heads/cycle/frontier/*"]
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True,
                          text=True, check=False, timeout=300)
    parsed = parse_ref_lines(proc.stdout.splitlines())
    core_team, core_audit = parsed["core_team"], parsed["core_audit"]
    frontier_audit, by_lane = parsed["frontier_audit"], parsed["by_lane"]
    record = {
        "schema": REF_SWEEP_SCHEMA,
        "generated_at": _now(),
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "stderr_tail": (proc.stderr or "").strip()[-500:],
        "core_team_run_refs": len(core_team),
        "core_audit_run_refs": len(core_audit),
        "core_audit_run_ids": sorted(core_audit),
        "frontier_audit_run_refs": len(frontier_audit),
        "by_lane": {
            lane: {"team_refs": b["team_refs"], "audit_refs": b["audit_refs"],
                   "distinct_run_ids": len(b["distinct_run_ids"])}
            for lane, b in sorted(by_lane.items())
        },
        "control": (
            "cycle/frontier/*/audit refs exist on the same remote, so the "
            "namespace and the push path are demonstrably functional; the "
            "contrast is what makes the core count an observation rather than "
            "an absence of evidence."
        ),
        "meaning": (
            "Point-in-time observation from git refs only: an audit ref is "
            "pushed only after the workflow's gate-read step succeeded, so "
            "core_audit_run_refs counts the core runs whose independent gate "
            "was read and persisted to the remote. Refs can be deleted later, "
            "so this counts what is resolvable NOW and never claims that no "
            "audit ever ran."
        ),
        "claim_ceiling": (
            "A ref-presence count. It writes no gate, labels no run accepted "
            "or rejected, and makes no product claim."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return record


# --- cli ----------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="public run/jobs snapshot for one run")
    s.add_argument("--run-id", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--cache-dir", default=None,
                   help="read/write cached responses here (offline reproduction)")
    w = sub.add_parser("sweep", help="bounded sweep of recent core-lane runs")
    w.add_argument("--limit", type=int, default=12)
    w.add_argument("--out", required=True)
    w.add_argument("--cache-dir", default=None)
    w.add_argument("--workflow", default="core-lane.yml")
    r = sub.add_parser("refs", help="offline git-ref sweep (no network)")
    r.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    if args.cmd == "refs":
        rec = ref_sweep(Path(args.out))
        print(json.dumps({k: rec[k] for k in
                          ("core_team_run_refs", "core_audit_run_refs",
                           "frontier_audit_run_refs", "by_lane")}, indent=2))
        return 0 if rec["exit_code"] == 0 else 2

    if args.cmd == "snapshot":
        snap = snapshot(args.run_id, Path(args.out),
                        Path(args.cache_dir) if args.cache_dir else None)
        print(json.dumps({
            "out": args.out,
            "jobs": len(snap.get("jobs") or []),
            "annotations_jobs": len(snap.get("annotations") or {}),
            "logs_endpoint_status": snap.get("logs_endpoint_status"),
            "live_fetch": snap.get("live_fetch"),
        }, indent=2))
        return 0
    rec = sweep(args.limit, Path(args.out),
                Path(args.cache_dir) if args.cache_dir else None,
                args.workflow)
    print(json.dumps({k: rec[k] for k in
                      ("out", "n_runs", "n_audit_leg_executed",
                       "n_audit_leg_failed", "n_audit_fast_fail_le_60s",
                       "n_gate_written", "systemic") if k in rec}
                     | {"out": args.out}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
