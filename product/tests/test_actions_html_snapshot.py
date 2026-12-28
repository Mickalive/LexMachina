"""Unit tests for the public Actions HTML fallback capture instrument.

``product/run_jobs_snapshot.py`` normally reads the public REST run/jobs
endpoints.  On 2026-12-28 the unauthenticated REST budget was exhausted (HTTP
403), so the instrument falls back to the public GitHub Actions HTML pages.
These tests pin the pure parsers and the fallback glue against inline HTML
fixtures, so the parser can never silently regress into inventing steps or
dropping the observed check-run annotation.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import run_jobs_snapshot as rjs  # noqa: E402


RUN_HTML = """
<title>Core product dirV68 repair0 · Run #1 · Mickalive/LexMachina</title>
<div class="PageHeader-leadingVisual">
  <span class="octicon octicon-x-circle-fill" aria-label="failed: "></span>
</div>
<h1 class="PageHeader-title">Core product dirV68 repair0</h1>
<streaming-graph-job data-url="/Mickalive/LexMachina/actions/runs/123/graph/job/team" data-concluded="true">
  <a href="/Mickalive/LexMachina/actions/runs/123/job/456">team</a>
  <svg class="octicon octicon-check-circle-fill"></svg>
  <span>success in 19m 10s</span>
</streaming-graph-job>
<streaming-graph-job data-url="/Mickalive/LexMachina/actions/runs/123/graph/job/audit" data-concluded="true">
  <a href="/Mickalive/LexMachina/actions/runs/123/job/789">audit</a>
  <svg class="octicon octicon-x-circle-fill"></svg>
  <span>failed in 1m 47s</span>
</streaming-graph-job>
<streaming-graph-job data-url="/Mickalive/LexMachina/actions/runs/123/graph/job/integrate" data-concluded="true">
  <a href="/Mickalive/LexMachina/actions/runs/123/job/999">integrate</a>
  <svg class="octicon octicon-skip"></svg>
  <span>skipped</span>
</streaming-graph-job>
"""

AUDIT_JOB_HTML = """
<a href="/Mickalive/LexMachina/commit/b3311f199ae1cd637fbec86ef96d2b6ca99eb7c2/checks/789/logs/1">commit</a>
<check-steps data-job-status="completed">
  <check-step data-name="Run lane cycle" data-number="1" data-conclusion="success"
    data-started-at="2026-12-28T03:44:20Z" data-completed-at="2026-12-28T03:45:35Z"></check-step>
  <check-step data-name="Independent audit" data-number="5" data-conclusion="failure"
    data-started-at="2026-12-28T03:45:43Z" data-completed-at="2026-12-28T03:45:59Z"></check-step>
  <check-step data-name="Enforce audit scope and read gate" data-number="6" data-conclusion="skipped"></check-step>
</check-steps>
<div class="annotation annotation--contracted js-annotate">
  <div>Process completed with exit code 1.</div>
</div>
"""


def test_parse_run_html_reads_job_cards_and_conclusions():
    run, summaries = rjs.parse_run_html("123", RUN_HTML)
    assert run["id"] == 123
    assert run["display_title"] == "Core product dirV68 repair0"
    assert run["conclusion"] == "failure"
    assert run["status"] == "completed"
    assert run["fetched_via"] == "public_github_actions_html_fallback"
    assert [(s["name"], s["id"], s["conclusion"], s["duration_text"])
            for s in summaries] == [
        ("team", 456, "success", "19m 10s"),
        ("audit", 789, "failure", "1m 47s"),
        ("integrate", 999, "skipped", None),
    ]
    assert all(s["concluded"] for s in summaries)


def test_parse_job_html_reads_steps_timestamps_and_annotation():
    job = rjs.parse_job_html(
        AUDIT_JOB_HTML, run_id="123", job_id=789, name="audit",
        conclusion="failure", duration_text="1m 47s")
    assert job["status"] == "completed"
    assert job["conclusion"] == "failure"
    assert job["started_at"] == "2026-12-28T03:44:20Z"
    assert job["completed_at"] == "2026-12-28T03:45:59Z"
    assert job["timestamps_source"] == "step_bounds"
    assert job["head_sha"] == "b3311f199ae1cd637fbec86ef96d2b6ca99eb7c2"
    steps = {s["name"]: s for s in job["steps"]}
    assert steps["Independent audit"]["conclusion"] == "failure"
    assert steps["Independent audit"]["number"] == 5
    assert steps["Enforce audit scope and read gate"]["status"] == "skipped"
    assert job["annotations"] == [{
        "message": "Process completed with exit code 1.",
        "source": "public_job_page_html",
    }]


def test_capture_falls_back_to_public_html_when_rest_is_rate_limited(
        monkeypatch):
    pages = {
        "https://github.com/Mickalive/LexMachina/actions/runs/123": RUN_HTML,
        "https://github.com/Mickalive/LexMachina/actions/runs/123/job/456":
            AUDIT_JOB_HTML,
        "https://github.com/Mickalive/LexMachina/actions/runs/123/job/789":
            AUDIT_JOB_HTML,
        "https://github.com/Mickalive/LexMachina/actions/runs/123/job/999":
            AUDIT_JOB_HTML,
    }
    probes = []
    monkeypatch.setattr(
        rjs, "_get",
        lambda url: (403, {"message": "API rate limit exceeded"}))
    monkeypatch.setattr(
        rjs, "_get_html",
        lambda url: (200, pages[url]) if url in pages else (404, ""))
    monkeypatch.setattr(
        rjs, "_status_probe",
        lambda url: probes.append(url) or 403)

    snap = rjs.capture(["123"])
    assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
    assert snap["run"]["id"] == 123
    assert snap["run"]["conclusion"] == "failure"
    assert snap["run"]["head_sha"].startswith("b3311f19")
    assert [j["name"] for j in snap["jobs"]] == ["team", "audit", "integrate"]
    audit = next(j for j in snap["jobs"] if j["name"] == "audit")
    assert audit["annotations"][0]["message"] == (
        "Process completed with exit code 1.")
    assert snap["logs_endpoint_status"] == 403
    assert snap["annotations_endpoint_status"] == 403
    assert len(probes) == 2
    assert probes[0].endswith("/actions/jobs/789/logs")
    meta = snap["fetch_fallback"]["123"]
    assert meta["rest_run_endpoint_status"] == 403
    assert meta["html_run_page_status"] == 200
    assert meta["job_pages_fetched"] == 3
    assert meta["annotation_messages"]["789"] == [
        "Process completed with exit code 1."]


def test_capture_keeps_html_fallback_in_multi_run_shape(monkeypatch):
    monkeypatch.setattr(rjs, "_get", lambda url: (403, {"message": "limit"}))
    monkeypatch.setattr(rjs, "_get_html", lambda url: (403, ""))
    monkeypatch.setattr(rjs, "_status_probe", lambda url: 403)
    snap = rjs.capture(["123", "124"])
    assert set(snap["runs"]) == {"123", "124"}
    assert set(snap["jobs_by_run"]) == {"123", "124"}
    assert snap["jobs_by_run"]["123"] == []
    assert "error" in snap["runs"]["123"]
    assert snap["logs_endpoint_status"]["123"] == 0
    assert snap["logs_endpoint_status"]["124"] == 0
    assert set(snap["fetch_fallback"]) == {"123", "124"}
