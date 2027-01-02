"""Offline tests for the committed public run/jobs snapshot fetcher.

`product/fetch_run_jobs_snapshot.py` exists so a resume diagnosis consumes a
reproducible capture instead of a hand-pasted blob, and so the job-logs probe
cannot silently record a meaningless status (the first draft hit the nested
`/runs/{id}/jobs/{job_id}/logs` path and recorded 404 instead of the observed
403). Everything here runs against a fake fetch: no network, no token.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import fetch_run_jobs_snapshot as frjs  # noqa: E402

RUN_ID = 53261357998
JOB_ID = 164940936278

RUN_PAYLOAD = {
    "id": RUN_ID, "name": "Core product dirV68 repair0",
    "display_title": "Core product dirV68 repair0", "event": "workflow_dispatch",
    "status": "completed", "conclusion": "failure",
    "run_started_at": "2027-01-02T06:39:37Z",
    "updated_at": "2027-01-02T06:46:13Z",
    "head_sha": "be8af1f5c6857c4da7c0351afe06c2702b699779",
    "head_branch": "main", "run_attempt": 1,
    "html_url": f"https://github.com/Mickalive/LexMachina/actions/runs/{RUN_ID}",
    "junk_field": "must not leak into the committed snapshot",
}

JOBS_PAYLOAD = {
    "total_count": 4,
    "jobs": [
        {
            "id": JOB_ID, "run_id": RUN_ID, "name": "team",
            "status": "completed", "conclusion": "failure",
            "started_at": "2027-01-02T06:39:43Z",
            "completed_at": "2027-01-02T06:46:00Z",
            "steps": [
                {"name": "Set up job", "status": "completed",
                 "conclusion": "success", "number": 1,
                 "started_at": "2027-01-02T06:39:43Z",
                 "completed_at": "2027-01-02T06:39:44Z"},
                {"name": "Run lane cycle", "status": "completed",
                 "conclusion": "failure", "number": 6,
                 "started_at": "2027-01-02T06:41:15Z",
                 "completed_at": "2027-01-02T06:45:46Z"},
                {"name": "Validate active MVP producer state",
                 "status": "completed", "conclusion": "skipped", "number": 7,
                 "started_at": "2027-01-02T06:45:46Z",
                 "completed_at": "2027-01-02T06:45:46Z"},
                {"name": "Persist team snapshot", "status": "completed",
                 "conclusion": "success", "number": 10,
                 "started_at": "2027-01-02T06:45:46Z",
                 "completed_at": "2027-01-02T06:45:58Z"},
            ],
            "annotations_url": None,
        },
        {"id": 164942990077, "run_id": RUN_ID, "name": "audit",
         "status": "completed", "conclusion": "skipped",
         "started_at": "2027-01-02T06:46:00Z",
         "completed_at": "2027-01-02T06:46:00Z", "steps": []},
    ],
}

ANNOTATIONS = [
    {"path": ".github", "annotation_level": "failure", "title": "",
     "message": "LEX_ZERO_DELTA_REPAIR", "raw_details": ""},
    {"path": ".github", "annotation_level": "failure", "title": "",
     "message": "Process completed with exit code 67.", "raw_details": ""},
]


def _fetch_factory(logs_status=403):
    seen: list[str] = []

    def fetch(url: str, timeout: float = 20.0):
        seen.append(url)
        if url.endswith("/jobs?per_page=100"):
            return 200, JOBS_PAYLOAD
        if "/check-runs/" in url and url.endswith("/annotations?per_page=100"):
            if url.endswith(f"/check-runs/{JOB_ID}/annotations?per_page=100"):
                return 200, ANNOTATIONS
            return 200, []
        if url.endswith("/logs"):
            return logs_status, {}
        return 200, RUN_PAYLOAD

    return fetch, seen


def test_capture_builds_the_diagnosis_shape_without_network():
    fetch, seen = _fetch_factory()
    snap = frjs.capture(RUN_ID, fetch=fetch)

    assert snap["schema"] == frjs.SCHEMA == "lex-github-run-jobs-snapshot/1"
    assert snap["run"]["id"] == RUN_ID
    assert snap["run"]["conclusion"] == "failure"
    # Only whitelisted run fields are recorded: no verbatim payload passthrough.
    assert "junk_field" not in snap["run"]

    jobs = {j["name"]: j for j in snap["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    assert snap["annotations"][str(JOB_ID)] == ANNOTATIONS

    # The logs probe must use /actions/jobs/{id}/logs (the endpoint that
    # answers 403 unauthenticated), never the nested run path that 404s.
    assert snap["logs_endpoint_status"] == 403
    assert snap["http_status"]["logs_endpoint_status"] == 403
    log_urls = [u for u in seen if u.endswith("/logs")]
    assert log_urls == [
        f"https://api.github.com/repos/{frjs.DEFAULT_REPO}/actions/jobs/"
        f"{JOB_ID}/logs"
    ], log_urls


def test_capture_records_an_unreadable_run_as_unreadable():
    def fetch(url: str, timeout: float = 20.0):
        if url.endswith("/jobs?per_page=100"):
            return 404, {}
        if url.endswith("/logs"):
            return 403, {}
        return 404, {}

    snap = frjs.capture(RUN_ID, fetch=fetch)
    assert snap["run"] is None
    assert snap["jobs"] == []
    assert snap["http_status"]["run"] == 404
    # Never invents a conclusion for a run it could not read.
    assert "conclusion" not in snap


def test_capture_output_is_json_serializable_and_shape_stable():
    fetch, _ = _fetch_factory(logs_status=403)
    snap = frjs.capture(RUN_ID, fetch=fetch)
    text = json.dumps(snap, indent=2, ensure_ascii=False)
    assert json.loads(text)["schema"] == snap["schema"]
    for key in ("schema", "fetched_at", "source", "fetched_via",
                "logs_endpoint_status", "run", "jobs", "annotations",
                "claim_ceiling"):
        assert key in snap, key
    # The capture classifies nothing: that stays the diagnosis instruments'
    # job, so no verdict keys may appear here.
    for forbidden in ("gate", "safe_to_integrate", "classification"):
        assert forbidden not in snap, forbidden
