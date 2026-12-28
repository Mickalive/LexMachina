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


# ---------------------------------------------------------------------------
# REST-success annotation enrichment (run 52221539440: REST answers, the
# annotations endpoint answers 404, so the annotation text is read from the
# public job page for the failing job only).
# ---------------------------------------------------------------------------

GUARD_JOB_HTML = """
<a href="/Mickalive/LexMachina/commit/4b31179203819fbabfe41bc547351101da859516/checks/161488400045/logs/1">commit</a>
<check-steps data-job-status="completed">
  <check-step data-name="Run lane cycle" data-number="6" data-conclusion="failure"
    data-started-at="2026-12-28T03:52:10Z" data-completed-at="2026-12-28T03:58:41Z"></check-step>
  <check-step data-name="Validate active MVP producer state" data-number="7" data-conclusion="skipped"></check-step>
  <check-step data-name="Persist team snapshot" data-number="10" data-conclusion="success"></check-step>
</check-steps>
<div class="annotation annotation--contracted js-annotate">
  <div>Process completed with exit code 67.</div>
</div>
<div class="annotation annotation--contracted js-annotate">
  <div>LEX_ZERO_DELTA_REPAIR</div>
</div>
"""


def test_enrichment_reads_only_the_jobs_that_lack_annotations(monkeypatch):
    jobs = [
        {"id": 111, "name": "team", "conclusion": "failure", "steps": []},
        {"id": 222, "name": "audit", "conclusion": "skipped", "steps": [],
         "annotations": [{"message": "already captured", "source": "rest"}]},
        {"id": None, "name": "resilience", "conclusion": "success",
         "steps": []},
    ]
    fetched: list[str] = []
    monkeypatch.setattr(
        rjs, "_get_html",
        lambda url: fetched.append(url) or (200, GUARD_JOB_HTML))

    meta = rjs.enrich_annotations_from_html("52221539440", jobs)

    # the failing job gains the public annotation text, tagged with provenance
    assert [a["message"] for a in jobs[0]["annotations"]] == [
        "Process completed with exit code 67.", "LEX_ZERO_DELTA_REPAIR"]
    assert jobs[0]["annotations_source"] == "public_job_page_html"
    # an annotated job is left byte-identical and never re-fetched
    assert jobs[1]["annotations"] == [
        {"message": "already captured", "source": "rest"}]
    assert "annotations_source" not in jobs[1]
    assert meta["skipped_job_ids"] == [222, None]
    assert meta["enriched_job_ids"] == [111]
    assert meta["pages_fetched"] == 1
    assert fetched == [f"{rjs.HTML_ROOT}/52221539440/job/111"]


def test_capture_rest_success_enriches_and_records_provenance(monkeypatch):
    rest_run = {
        "id": 52221539440, "node_id": "RD_kw", "run_attempt": 1,
        "head_sha": "4b31179203819fbabfe41bc547351101da859516",
        "event": "workflow_dispatch", "status": "completed",
        "conclusion": "failure", "display_title": "Core product dirV68 repair0",
        "created_at": "2026-12-28T03:51:00Z",
        "updated_at": "2026-12-28T04:00:00Z",
    }
    rest_jobs = {"jobs": [
        {"id": 111, "run_id": 52221539440, "name": "team",
         "status": "completed", "conclusion": "failure",
         "started_at": "2026-12-28T03:52:10Z",
         "completed_at": "2026-12-28T03:58:41Z",
         "steps": [
             {"name": "Run lane cycle", "status": "completed",
              "conclusion": "failure", "number": 6,
              "started_at": "2026-12-28T03:52:10Z",
              "completed_at": "2026-12-28T03:58:41Z"},
             {"name": "Persist team snapshot", "status": "completed",
              "conclusion": "success", "number": 10}]},
        {"id": 222, "run_id": 52221539440, "name": "audit",
         "status": "completed", "conclusion": "skipped", "steps": []},
    ]}
    monkeypatch.setattr(
        rjs, "_get",
        lambda url: (200, rest_jobs) if url.endswith("/jobs?per_page=50")
        else (200, rest_run))
    monkeypatch.setattr(
        rjs, "_status_probe",
        lambda url: 404 if url.endswith("/annotations") else 403)
    monkeypatch.setattr(
        rjs, "_get_html",
        lambda url: (200, GUARD_JOB_HTML) if "/job/111" in url else (404, ""))

    snap = rjs.capture(["52221539440"])

    assert "public GitHub Actions HTML-page fallback" not in snap["fetched_via"]
    assert "annotation enrichment" in snap["fetched_via"]
    jobs = {j["name"]: j for j in snap["jobs"]}
    assert jobs["team"]["annotations"][1]["message"] == "LEX_ZERO_DELTA_REPAIR"
    assert jobs["team"]["annotations_source"] == "public_job_page_html"
    # a job whose page refuses stays untouched: no annotation is invented
    assert "annotations" not in jobs["audit"]
    assert snap["logs_endpoint_status"] == 403
    assert snap["annotations_endpoint_status"] == 404
    enrich = snap["annotations_enrichment"]["52221539440"]
    assert enrich["enriched_job_ids"] == [111]
    assert enrich["job_page_status"] == {"111": 200, "222": 404}
    assert enrich["pages_fetched"] == 2

    # the CLI switch keeps the old behaviour: no page fetch, no enrichment key
    monkeypatch.setattr(rjs, "_get_html",
                        lambda url: (_ for _ in ()).throw(
                            AssertionError("page fetched despite the flag")))
    lean = rjs.capture(["52221539440"], html_annotations=False)
    assert "annotations_enrichment" not in lean
    assert "annotations" not in {j["name"]: j for j in lean["jobs"]}["team"]
