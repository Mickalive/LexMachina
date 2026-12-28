#!/usr/bin/env python3
"""Capture a public GitHub Actions run/jobs snapshot for orchestration diagnosis.

Why this exists
---------------
Every operational resume in this lane has had to record
``RAW_SNAPSHOT_UNAVAILABLE`` / ``mechanism_unobserved`` for the run it resumed,
because the job *logs* endpoint needs admin rights (HTTP 403 for this producer)
and the lane assumed that meant the whole run record was unreachable.

It is not.  ``GET /repos/<owner>/<repo>/actions/runs/<id>`` and
``.../runs/<id>/jobs`` are PUBLIC for a public repository and carry the step
conclusions and step timestamps that :mod:`product.audit_step_diagnosis`
classifies on.  Only the *logs* and *annotations* endpoints need rights.  This
module fetches the public half and writes it in the exact shape the existing
diagnosis instruments already read (``github-actions-run-jobs-snapshot/1``), so
the mechanism question is answered from observed step facts instead of from
absence.

Public HTML fallback
--------------------
The unauthenticated REST budget is only 60 requests/hour and shared by the
producer runtime.  When the REST run/jobs endpoints return a non-200 status
(for example HTTP 403 rate-limit exhaustion on 2026-12-28), the public GitHub
Actions pages still render the same job list, step names, step conclusions,
step timestamps and the check-run annotation text (``Process completed with
exit code 1.``).  ``capture()`` therefore falls back to parsing those public
pages and records ``fetch_fallback`` so the provenance stays explicit.  It is
the SAME evidence surface as the REST step record plus the publicly rendered
step annotation; the job *logs* endpoint remains unread and no log-derived
mechanism is invented.

Annotation enrichment (REST-successful runs)
--------------------------------------------
When REST succeeds it returns no annotation text at all, and the dedicated
annotations endpoint answers HTTP 404 for this producer, so a healthy REST
capture used to ship with ``annotations_endpoint_status=404`` and nothing to
explain the failure.  Unless ``--no-html-annotations`` is passed, ``capture()``
then reads the *annotation list only* from each public job page that has none
yet, tags those jobs ``annotations_source=public_job_page_html`` and records
what it did under ``annotations_enrichment``.  Nothing else on the job record is
touched, so the REST step facts stay byte-identical.

What it does NOT do
-------------------
* it never downloads job logs or claims a log-derived mechanism when the logs
  endpoint refuses;
* it never writes ``results/audit/**``, never mints a gate, never labels a run
  accepted/rejected;
* it records ``logs_endpoint_status`` and ``annotations_endpoint_status``
  verbatim, so "not observable" stays visible in the artifact.

Usage
-----
    python3 product/run_jobs_snapshot.py --run-id 52206511268 \\
        --out results/product/orchestration/CYCLE_52206511268_run_jobs_raw.json

    # several runs in one chain file (a resume diagnosis chain):
    python3 product/run_jobs_snapshot.py --run-id 52200744387 --run-id ... \\
        --out results/product/orchestration/CYCLE_<run>_audit_chain_jobs_raw.json
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "github-actions-run-jobs-snapshot/1"
API_ROOT = "https://api.github.com/repos/Mickalive/LexMachina"
HTML_ROOT = "https://github.com/Mickalive/LexMachina/actions/runs"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "lexmachina-product-lane",
}
HTML_HEADERS = {
    "Accept": "text/html,application/xhtml+xml",
    "User-Agent": "lexmachina-product-lane",
}

_STEP_RE = re.compile(r"<check-step\b([^>]*)>", re.S)
_ATTR_RE = re.compile(r'data-([a-z0-9-]+)="([^"]*)"')
_GRAPH_JOB_RE = re.compile(
    r'<streaming-graph-job\b[^>]*data-url="[^"]*/graph/job/(?P<name>[^"]+)"'
    r'[^>]*>.*?</streaming-graph-job>',
    re.S,
)
_JOB_ID_RE = re.compile(r"/actions/runs/\d+/job/(\d+)")
_COMMIT_RE = re.compile(r"/commit/([0-9a-f]{7,40})/checks/")
_ANNOTATION_RE = re.compile(
    r'class="[^"]*annotation--contracted[^"]*"[^>]*>\s*<div>(.*?)</div>', re.S
)
_ICON_CONCLUSION = {
    "octicon-check-circle-fill": "success",
    "octicon-check-circle": "success",
    "octicon-x-circle-fill": "failure",
    "octicon-x-circle": "failure",
    "octicon-skip": "skipped",
    "octicon-stop": "cancelled",
    "octicon-circle-slash": "cancelled",
    "octicon-sync": "in_progress",
    "octicon-dot-fill": "in_progress",
}


def _get(url: str) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # 403/404 are recorded, not raised
        body = exc.read().decode("utf-8", "replace")[:300]
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, {"raw": body}
    except Exception as exc:  # network failure is recorded, never invented
        return 0, {"error": f"{type(exc).__name__}: {exc}"}


def _get_html(url: str) -> tuple[int, str]:
    """Fetch a public Actions HTML page (the fallback when REST is refused)."""
    req = urllib.request.Request(url, headers=HTML_HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")[:300]
    except Exception:
        return 0, ""


def _status_probe(url: str) -> int:
    """Status of an endpoint we deliberately do not consume (logs/annotations)."""
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:
        return 0


def _strip_tags(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html_lib.unescape(text)).strip()


def _step(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "status": s.get("status"),
        "conclusion": s.get("conclusion"),
        "number": s.get("number"),
        "started_at": s.get("started_at"),
        "completed_at": s.get("completed_at"),
    }


def _job(j: dict) -> dict:
    out = {
        "id": j.get("id"),
        "run_id": j.get("run_id"),
        "name": j.get("name"),
        "status": j.get("status"),
        "conclusion": j.get("conclusion"),
        "started_at": j.get("started_at"),
        "completed_at": j.get("completed_at"),
        "steps": [_step(s) for s in (j.get("steps") or [])],
    }
    if j.get("annotations"):
        out["annotations"] = j["annotations"]
    return out


def _conclusion_from_label(label: str | None) -> str | None:
    raw = (label or "").strip().lower().rstrip(":")
    mapping = {
        "failed": "failure",
        "failure": "failure",
        "success": "success",
        "successful": "success",
        "succeeded": "success",
        "cancelled": "cancelled",
        "canceled": "cancelled",
        "skipped": "skipped",
        "in progress": "in_progress",
        "queued": "queued",
        "pending": "pending",
    }
    return mapping.get(raw)


def parse_run_html(run_id: str, page: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse a public Actions run page into a run record and job summaries.

    Pure function so it can be tested offline against saved or inline HTML.
    The job status icon class and the job link are on the same
    ``streaming-graph-job`` card.  The per-job steps live on the job page and
    are filled by :func:`parse_job_html`.
    """
    title_m = re.search(r'<span class="markdown-title"[^>]*>(.*?)</span>',
                        page, re.S)
    display_title = _strip_tags(title_m.group(1)) if title_m else None
    if not display_title:
        t_m = re.search(r"<title>(.*?)</title>", page, re.S)
        display_title = (
            _strip_tags(t_m.group(1)).split(" · ")[0] if t_m else None
        )

    conclusion = None
    lead_at = page.find("PageHeader-leadingVisual")
    title_at = page.find("PageHeader-title", lead_at if lead_at >= 0 else 0)
    if lead_at >= 0 and title_at > lead_at:
        region = page[lead_at:title_at]
        label_m = re.search(r'aria-label="([^"]+):\s*"', region)
        if label_m:
            conclusion = _conclusion_from_label(label_m.group(1))
        if conclusion is None:
            icon_m = re.search(r"octicon-([a-z0-9-]+)", region)
            if icon_m:
                conclusion = _ICON_CONCLUSION.get(f"octicon-{icon_m.group(1)}")

    summaries: list[dict[str, Any]] = []
    for m in _GRAPH_JOB_RE.finditer(page):
        block = m.group(0)
        name = html_lib.unescape(m.group("name"))
        id_m = _JOB_ID_RE.search(block)
        icon_m = re.search(r"octicon-([a-z0-9-]+)", block)
        card_conclusion = (
            _ICON_CONCLUSION.get(f"octicon-{icon_m.group(1)}")
            if icon_m else None
        )
        text = _strip_tags(block)
        duration_text = None
        dur_m = re.search(r"\b(?:\d+h\s+)?(?:\d+m\s+)?\d+s\b", text)
        if dur_m:
            duration_text = dur_m.group(0).strip()
        else:
            dur_m = re.search(r"\b\d+m\b", text)
            if dur_m:
                duration_text = dur_m.group(0).strip()
        summaries.append({
            "name": name,
            "id": int(id_m.group(1)) if id_m else None,
            "conclusion": card_conclusion,
            "duration_text": duration_text,
            "concluded": 'data-concluded="true"' in block,
        })

    if conclusion is None and summaries:
        cs = {s["conclusion"] for s in summaries}
        if "failure" in cs:
            conclusion = "failure"
        elif cs and cs <= {"success"}:
            conclusion = "success"
        elif cs and cs <= {"skipped"}:
            conclusion = "skipped"
    all_concluded = bool(summaries) and all(s["concluded"] for s in summaries)
    run = {
        "id": int(run_id),
        "name": display_title,
        "display_title": display_title,
        "status": "completed" if all_concluded else "in_progress",
        "conclusion": conclusion,
        "head_sha": None,
        "created_at": None,
        "updated_at": None,
        "html_url": f"{HTML_ROOT}/{run_id}",
        "fetched_via": "public_github_actions_html_fallback",
    }
    return run, summaries


def parse_job_html(
    page: str,
    *,
    run_id: str,
    job_id: int | None,
    name: str,
    conclusion: str | None,
    duration_text: str | None = None,
) -> dict[str, Any]:
    """Parse one public job page: steps, step annotations and bounds."""
    steps: list[dict[str, Any]] = []
    for m in _STEP_RE.finditer(page):
        attrs = {
            k: html_lib.unescape(v)
            for k, v in _ATTR_RE.findall(m.group(1))
        }
        if not attrs.get("name"):
            continue
        number: int | None = None
        try:
            number = int(attrs.get("number") or "")
        except ValueError:
            number = None
        step_conclusion = attrs.get("conclusion")
        steps.append({
            "name": attrs.get("name"),
            "status": ("skipped" if step_conclusion == "skipped"
                       else "completed"),
            "conclusion": step_conclusion,
            "number": number,
            "started_at": attrs.get("started-at") or None,
            "completed_at": attrs.get("completed-at") or None,
        })
    steps.sort(key=lambda s: (s.get("number") is None, s.get("number") or 0))

    annotations: list[dict[str, str]] = []
    seen: set[str] = set()
    for m in _ANNOTATION_RE.finditer(page):
        message = _strip_tags(m.group(1))
        if message and message not in seen:
            seen.add(message)
            annotations.append({
                "message": message,
                "source": "public_job_page_html",
            })

    status_m = re.search(r'<check-steps\b[^>]*data-job-status="([^"]+)"',
                         page)
    if status_m:
        status = status_m.group(1)
    elif conclusion == "skipped":
        status = "skipped"
    elif conclusion in {"success", "failure"}:
        status = "completed"
    else:
        status = None

    started = [s["started_at"] for s in steps if s.get("started_at")]
    completed = [s["completed_at"] for s in steps if s.get("completed_at")]
    sha_m = _COMMIT_RE.search(page)
    job: dict[str, Any] = {
        "id": job_id,
        "run_id": int(run_id),
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": min(started) if started else None,
        "completed_at": max(completed) if completed else None,
        "timestamps_source": ("step_bounds" if started and completed
                              else "unavailable_on_public_job_page"),
        "steps": steps,
        "head_sha": sha_m.group(1) if sha_m else None,
        "duration_text": duration_text,
    }
    if annotations:
        job["annotations"] = annotations
    return job


def capture_html(run_id: str) -> tuple[dict[str, Any] | None,
                                       list[dict[str, Any]], int, int, dict]:
    """Capture one run via public GitHub Actions HTML pages."""
    code, page = _get_html(f"{HTML_ROOT}/{run_id}")
    if code != 200 or not page:
        return (None, [], 0, 0,
                {"html_run_page_status": code})
    run, summaries = parse_run_html(run_id, page)
    jobs: list[dict[str, Any]] = []
    for summary in summaries:
        job_id = summary.get("id")
        if job_id is None:
            continue
        jcode, jpage = _get_html(f"{HTML_ROOT}/{run_id}/job/{job_id}")
        if jcode == 200 and jpage:
            job = parse_job_html(
                jpage,
                run_id=run_id,
                job_id=job_id,
                name=summary["name"],
                conclusion=summary.get("conclusion"),
                duration_text=summary.get("duration_text"),
            )
        else:
            job = {
                "id": job_id,
                "run_id": int(run_id),
                "name": summary["name"],
                "status": None,
                "conclusion": summary.get("conclusion"),
                "started_at": None,
                "completed_at": None,
                "timestamps_source": "unavailable_on_public_job_page",
                "steps": [],
                "duration_text": summary.get("duration_text"),
                "html_job_page_status": jcode,
            }
        jobs.append(job)
    sha = next((j.get("head_sha") for j in jobs if j.get("head_sha")), None)
    if sha:
        run["head_sha"] = sha
    audit_job_id = next(
        (j.get("id") for j in jobs if j.get("name") == "audit"),
        (jobs[0].get("id") if jobs else None),
    )
    logs_status = (
        _status_probe(f"{API_ROOT}/actions/jobs/{audit_job_id}/logs")
        if audit_job_id else 0
    )
    ann_status = (
        _status_probe(f"{API_ROOT}/actions/jobs/{audit_job_id}/annotations")
        if audit_job_id else 0
    )
    meta = {
        "html_run_page_status": code,
        "job_pages_fetched": len(jobs),
        "annotation_messages": {
            str(j["id"]): [a.get("message") for a in j.get("annotations") or []]
            for j in jobs if j.get("annotations")
        },
    }
    return run, jobs, logs_status, ann_status, meta


def enrich_annotations_from_html(run_id: str, jobs: list[dict]) -> dict[str, Any]:
    """Attach public check-run annotations to REST-captured jobs that lack them.

    Why this exists
    ---------------
    The REST ``/actions/runs/<id>/jobs`` payload does NOT carry annotations and
    the ``/actions/jobs/<id>/annotations`` endpoint answers HTTP 404 for this
    producer, so a REST-successful capture used to record
    ``annotations_endpoint_status=404`` and the diagnosis instrument then had to
    report the mechanism as ``UNOBSERVED`` even though the *public job page*
    renders the very annotation text (``LEX_ZERO_DELTA_REPAIR``,
    ``Process completed with exit code 67.``) that explains the failure.

    The public job page is read with the same pure parser the HTML fallback
    already uses, only the annotation list is taken from it, and every enriched
    job is tagged ``annotations_source=public_job_page_html`` so the provenance
    of the message stays visible in the committed artifact.  Jobs that already
    carry annotations (including everything captured through the HTML fallback)
    are left byte-identical and no page is fetched for them.
    """
    meta: dict[str, Any] = {
        "run_id": str(run_id),
        "enriched_job_ids": [],
        "skipped_job_ids": [],
        "job_page_status": {},
        "pages_fetched": 0,
    }
    for job in jobs:
        jid = job.get("id")
        if job.get("annotations"):
            meta["skipped_job_ids"].append(jid)
            continue
        if jid is None:
            meta["skipped_job_ids"].append(None)
            continue
        code, page = _get_html(f"{HTML_ROOT}/{run_id}/job/{jid}")
        meta["job_page_status"][str(jid)] = code
        meta["pages_fetched"] += 1
        if code != 200 or not page:
            continue
        parsed = parse_job_html(
            page, run_id=run_id, job_id=jid,
            name=job.get("name"), conclusion=job.get("conclusion"),
        )
        annotations = parsed.get("annotations")
        if annotations:
            job["annotations"] = annotations
            job["annotations_source"] = "public_job_page_html"
            meta["enriched_job_ids"].append(jid)
    return meta


def capture(run_ids: list[str], *, html_annotations: bool = True) -> dict[str, Any]:
    runs: dict[str, Any] = {}
    jobs_by_run: dict[str, list[dict]] = {}
    logs_status: dict[str, int] = {}
    ann_status: dict[str, int] = {}
    fallback_meta: dict[str, Any] = {}
    enrich_meta: dict[str, Any] = {}
    for run_id in run_ids:
        code, run = _get(f"{API_ROOT}/actions/runs/{run_id}")
        rest_jobs_code: int | None = None
        rest_jobs: dict[str, Any] = {}
        if code == 200:
            rest_jobs_code, rest_jobs = _get(
                f"{API_ROOT}/actions/runs/{run_id}/jobs?per_page=50"
            )
            if rest_jobs_code == 200 and rest_jobs.get("jobs"):
                runs[run_id] = {
                    "id": run.get("id"),
                    "node_id": run.get("node_id"),
                    "head_sha": run.get("head_sha"),
                    "run_attempt": run.get("run_attempt"),
                    "event": run.get("event"),
                    "status": run.get("status"),
                    "conclusion": run.get("conclusion"),
                    "display_title": run.get("display_title"),
                    "created_at": run.get("created_at"),
                    "updated_at": run.get("updated_at"),
                }
                jobs_by_run[run_id] = [
                    _job(j) for j in (rest_jobs.get("jobs") or [])
                ]
                # product.audit_step_diagnosis treats logs_endpoint_status==200
                # as "the producer actually downloaded the job logs", so this
                # probe must hit the JOB LOGS endpoint (admin-only here, HTTP
                # 403), never the public jobs-list endpoint just read.
                audit_job_id = next(
                    (j.get("id") for j in (rest_jobs.get("jobs") or [])
                     if j.get("name") == "audit"),
                    ((rest_jobs.get("jobs") or [{}])[0].get("id")
                     if rest_jobs.get("jobs") else None),
                )
                logs_status[run_id] = (
                    _status_probe(f"{API_ROOT}/actions/jobs/{audit_job_id}/logs")
                    if audit_job_id else 0
                )
                ann_status[run_id] = (
                    _status_probe(
                        f"{API_ROOT}/actions/jobs/{audit_job_id}/annotations"
                    )
                    if audit_job_id else 0
                )
                # REST succeeded but carries no annotation text and the
                # annotations endpoint answers 404 for this producer, so the
                # public job pages are read for the annotation list only.
                if html_annotations:
                    enrich_meta[run_id] = enrich_annotations_from_html(
                        run_id, jobs_by_run[run_id]
                    )
                continue

        # REST refused or returned no jobs (e.g. unauthenticated rate limit):
        # use the public Actions pages, which render the same step facts and
        # check-run annotation text without a token.
        html_run, html_jobs, lstatus, astatus, meta = capture_html(run_id)
        meta = {
            **meta,
            "rest_run_endpoint_status": code,
            "rest_jobs_endpoint_status": rest_jobs_code,
        }
        fallback_meta[run_id] = meta
        if html_run is None:
            runs[run_id] = {
                "error": f"run endpoint HTTP {code} and HTML fallback HTTP "
                         f"{meta.get('html_run_page_status')}",
                "payload": run,
            }
            jobs_by_run[run_id] = []
            logs_status[run_id] = 0
            ann_status[run_id] = 0
            continue
        runs[run_id] = html_run
        jobs_by_run[run_id] = html_jobs
        logs_status[run_id] = lstatus
        ann_status[run_id] = astatus

    multi = len(run_ids) > 1
    snapshot: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_from": (
            f"{API_ROOT}/actions/runs/{{id}}"
            + (" ; " + f"{HTML_ROOT}/{{id}}" if fallback_meta else "")
        ),
        "fetched_via": (
            "GitHub REST actions API (public endpoints, unauthenticated)"
            + (" with public GitHub Actions HTML-page fallback where REST "
               "refused or was rate-limited" if fallback_meta else "")
            + (" and public job-page check-run annotation enrichment where "
               "the REST payload carried none" if enrich_meta else "")
        ),
        "artifact_note": (
            "Public run/jobs snapshot captured by the product lane's own "
            "instrument product/run_jobs_snapshot.py. Job logs require "
            "repository admin rights on this repository and are NOT part of "
            "this artifact; their endpoint status is recorded in "
            "logs_endpoint_status, so any log-derived mechanism stays "
            "unobserved rather than invented. Where fetch_fallback records a "
            "REST refusal, the same public job/step facts and the publicly "
            "rendered check-run annotation text were parsed from the public "
            "Actions HTML pages and cited as such in job annotations. Where "
            "annotations_enrichment records a run, the REST payload carried no "
            "annotation text (and the annotations endpoint answered 404), so "
            "the annotation list only was read from the public job page and "
            "every enriched job is tagged annotations_source="
            "public_job_page_html."
        ),
        "runs": runs,
        "jobs_by_run": jobs_by_run,
        "logs_endpoint_status": logs_status,
        "annotations_endpoint_status": ann_status,
    }
    if fallback_meta:
        snapshot["fetch_fallback"] = fallback_meta
    if enrich_meta:
        snapshot["annotations_enrichment"] = enrich_meta
    if not multi:
        # Single-run shape: exactly what product.audit_step_diagnosis reads.
        only = run_ids[0]
        snapshot["run"] = runs[only]
        snapshot["jobs"] = jobs_by_run[only]
        snapshot["logs_endpoint_status"] = logs_status[only]
        snapshot["annotations_endpoint_status"] = ann_status[only]
    return snapshot


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", action="append", required=True,
                    help="repeat for a chain of runs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-html-annotations", action="store_true",
                    help="do not read check-run annotation text from the "
                         "public job pages when the REST payload has none")
    args = ap.parse_args(argv)
    snap = capture(args.run_id,
                   html_annotations=not args.no_html_annotations)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "runs": args.run_id,
        "job_counts": {rid: len(snap["jobs_by_run"][rid]) for rid in args.run_id},
        "logs_endpoint_status": snap["logs_endpoint_status"],
        "fetch_fallback": snap.get("fetch_fallback", {}),
        "annotations_enrichment": {
            rid: {k: v for k, v in meta.items() if k != "job_page_status"}
            for rid, meta in snap.get("annotations_enrichment", {}).items()
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
