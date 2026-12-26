"""Job-log evidence: the innermost failure signature must be nameable.

Why this exists
---------------
Operational resume of run 51892089881 found the audit job dead in 16.9 s with
no gate, no audit branch and no accept commit, while the *public* job-log
endpoint answered HTTP 200 with the runner's own persisted git-credentials
token and carried the literal line::

    Error: Free usage limit reached. Connect a provider or subscribe ...

The lane's older instruments (``audit_step_diagnosis``, ``orchestration_evidence``)
therefore published "mechanism unobserved" for a cause that was observable.
These tests pin the instrument that closes that gap, and pin the three things
that must never regress:

1. the observed signatures of the two runs of record classify as measured;
2. an absent signature stays absent (``innermost_cause`` is ``None``) instead of
   defaulting to some cause;
3. no artifact this module writes carries a gate or a posture flag.

Everything here is offline and deterministic: the log excerpts are the real
lines captured from runs 51892089881 and 51887008168, the HTTP layer is
injected, and no token is read or written.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import pytest

from product import job_log_evidence as jle
from product.orchestration_evidence import read_wrapper_quantum

REPO_ROOT = Path(__file__).resolve().parents[2]

# Real excerpt, audit job of run 51892089881 (job 160439922830), 2026-12-26.
AUDIT_LOG_EXCERPT = """\
2026-12-26T03:59:01.7791792Z LEX_MODEL_POOL size=4 slot=51892089881 requested=opencode/x-preview-f-free selected=opencode/deepseek-v4.1-flash-free index=3
2026-12-26T03:59:04.7740221Z drwxr-xr-x  3 runner runner 4096 Dec 26 03:58 .opencode
2026-12-26T03:59:04.7740221Z Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.
2026-12-26T03:59:16.7946746Z OpenCode failed without transient/auth signature (rc=1)
2026-12-26T03:59:16.8190283Z ##[error]Process completed with exit code 1.
"""

# Real excerpt, team job of run 51887008168 (job 160419430688), 2026-12-26.
TEAM_LOG_EXCERPT = """\
2026-12-26T02:58:09.8634069Z LEX_MODEL_POOL size=4 slot=core:product:v68:51887008168 requested=opencode/x-preview-f-free selected=opencode/mimo-v2.6-flash-free index=0
2026-12-26T03:41:23.1078741Z (no output, exit code 0)
2026-12-26T03:43:11.8741974Z ##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2546
2026-12-26T03:43:13.9156326Z ##[error]Process completed with exit code 78.
"""


# --------------------------------------------------------------------------
# the two observed signatures of record
# --------------------------------------------------------------------------

def test_audit_death_of_record_classifies_as_free_usage_quota() -> None:
    verdict = jle.classify_log(AUDIT_LOG_EXCERPT)
    assert verdict["matched_any"] is True
    assert verdict["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert verdict["innermost_kind"] == "provider_quota"
    assert verdict["innermost_depth"] == 0
    assert "Free usage limit reached" in verdict["innermost_evidence"]
    # the wrapper layer is published too, not swallowed by the innermost pick
    names = [m["name"] for m in verdict["signatures"]]
    assert "OPENCODE_PASSTHROUGH_FAILURE" in names
    assert "EXIT_CODE_ANNOTATION" not in names  # context, not a cause


def test_audit_death_context_records_which_model_the_pool_selected() -> None:
    verdict = jle.classify_log(AUDIT_LOG_EXCERPT)
    pool = {c["name"]: c["groups"] for c in verdict["context"]}
    assert pool["MODEL_POOL_SELECTION"]["selected"] == "opencode/deepseek-v4.1-flash-free"
    assert pool["EXIT_CODE_ANNOTATION"]["rc"] == "1"


def test_team_quantum_death_of_record_is_named_with_its_seconds() -> None:
    verdict = jle.classify_log(TEAM_LOG_EXCERPT)
    assert verdict["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    assert verdict["innermost_kind"] == "wrapper_exit"
    match = next(m for m in verdict["signatures"]
                 if m["name"] == "WORK_QUANTUM_EXPIRED")
    assert match["groups"]["seconds"] == "2700"
    # The team step ran 02:58:09 -> 03:43:13 = 2704 s, i.e. at/after the
    # wrapper's own work quantum, so this exit is arithmetically consistent with
    # the step duration recorded in the run/jobs snapshot.
    quantum = read_wrapper_quantum(REPO_ROOT)
    assert quantum <= 2704
    assert int(match["groups"]["seconds"]) == quantum


def test_zero_delta_guard_is_classified_as_a_wrapper_exit_not_a_defect() -> None:
    verdict = jle.classify_log("::error::LEX_ZERO_DELTA_REPAIR\n")
    assert verdict["innermost_cause"] == "ZERO_DELTA_REPAIR"
    assert verdict["innermost_kind"] == "wrapper_exit"
    assert "nothing to do" in verdict["innermost_meaning"]


def test_history_quoted_in_agent_prose_is_not_a_wrapper_exit() -> None:
    """Regression: run 51892089881's team log QUOTED the zero-delta sentence.

    The producer's own stdout contains the prose
    "(``LEX_ZERO_DELTA_REPAIR``, exit 67; ``quantum_expired=false``; ...)",
    which is the agent reading history, not the wrapper rejecting the run.  A
    bare substring match classified that SUCCESSFUL team job as a rejected one;
    the marker prefix is what keeps the classification honest.
    """
    prose = (
        "2026-12-26T03:08:22.7375769Z (``LEX_ZERO_DELTA_REPAIR``, exit 67; "
        "``quantum_expired=false``; no work-quantum\n"
    )
    assert jle.classify_log(prose)["matched_any"] is False
    assert jle.classify_log("##[error]LEX_ZERO_DELTA_REPAIR\n")[
        "innermost_cause"] == "ZERO_DELTA_REPAIR"
    assert jle.classify_log("::warning::LEX_WORK_QUANTUM_EXPIRED seconds=2700\n")[
        "innermost_cause"] == "WORK_QUANTUM_EXPIRED"


# --------------------------------------------------------------------------
# absence of a signature must stay absent
# --------------------------------------------------------------------------

def test_empty_log_names_no_cause_instead_of_defaulting() -> None:
    verdict = jle.classify_log("")
    assert verdict == {
        "signatures": [],
        "context": [],
        "innermost_cause": None,
        "innermost_kind": None,
        "innermost_depth": None,
        "innermost_meaning": None,
        "innermost_evidence": None,
        "matched_any": False,
    }


def test_log_without_any_signature_names_no_cause() -> None:
    verdict = jle.classify_log("2026-12-26T00:00:00Z all green\n")
    assert verdict["matched_any"] is False
    assert verdict["innermost_cause"] is None


def test_depth_order_prefers_the_innermost_layer_and_publishes_both() -> None:
    text = (
        "Error: Free usage limit reached. try again\n"
        "OpenCode failed without transient/auth signature (rc=1)\n"
    )
    verdict = jle.classify_log(text)
    assert verdict["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert [m["name"] for m in verdict["signatures"]] == [
        "FREE_USAGE_LIMIT_REACHED", "OPENCODE_PASSTHROUGH_FAILURE",
    ]


# --------------------------------------------------------------------------
# quoted history / wrapper source echoed by the agent (resume 51898676904)
# --------------------------------------------------------------------------

# Real lines from the team log of run 51893700230 (job 160440853692):
# the agent was building this classifier and printed (a) the failed prior
# audit log of run 51892089881 through the GitHub API, (b) the wrapper source
# with its marker echoes, and (c) the previous team's terminal annotation.
# None of those is this job's failure; the last two lines ARE its own.
QUOTED_HISTORY_EXCERPT = """\
2026-12-26T04:08:17.9942393Z 271:2026-12-26T03:59:04.7740221Z Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.
2026-12-26T04:08:17.9943027Z 272:2026-12-26T03:59:16.7946746Z OpenCode failed without transient/auth signature (rc=1)
2026-12-26T04:13:21.0681407Z 216:      if [[ "$cur" == "$START_HEAD" && -z "$delta" ]]; then echo "::error::LEX_ZERO_DELTA_REPAIR"; exit 67; fi
2026-12-26T04:13:21.0683018Z 228:    echo "::warning::LEX_MODEL_AUTH_FAILURE model=${failed_model:-unknown}; quarantining for this run" >&2
2026-12-26T04:13:40.7636233Z ##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2546
2026-12-26T04:46:16.0323237Z ##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397
2026-12-26T04:46:18.0740269Z ##[error]Process completed with exit code 78.
"""


def test_quoted_prior_log_and_wrapper_source_never_classify_the_job() -> None:
    """Regression: run 51893700230's own team log was misread as quota death.

    The producer printed the audit log of 51892089881 (which really did die on
    ``Free usage limit reached``) and the wrapper source.  A substring/line
    scan named FREE_USAGE_LIMIT_REACHED as the innermost cause of a job that
    actually ended on ``LEX_WORK_QUANTUM_EXPIRED``.  Quoted evidence carries a
    ``<line-number>:`` prefix or an embedded timestamp and must be ignored.
    """
    quoted_only = QUOTED_HISTORY_EXCERPT.splitlines()[:4]
    verdict = jle.classify_log("\n".join(quoted_only) + "\n")
    assert verdict["matched_any"] is False
    assert verdict["innermost_cause"] is None


def test_diff_fragment_quoting_a_marker_literal_is_not_a_cause() -> None:
    # Real line 5269 of run 51893700230's team log: the agent's diff of its own
    # test file was wrapped so the assert string with an escaped newline began
    # with the marker text.  It is source code, not a wrapper exit.
    text = (
        '2026-12-26T04:26:59.4805564Z ##[error]LEX_ZERO_DELTA_REPAIR\\n")[\n'
        '2026-12-26T04:46:16.0323237Z ##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397\n'
        '2026-12-26T04:46:18.0740269Z ##[error]Process completed with exit code 78.\n'
    )
    verdict = jle.classify_log(text)
    assert [m["name"] for m in verdict["signatures"]] == ["WORK_QUANTUM_EXPIRED"]
    assert verdict["innermost_cause"] == "WORK_QUANTUM_EXPIRED"


def test_quoted_evidence_does_not_mask_the_real_terminal_quantum_marker() -> None:
    verdict = jle.classify_log(QUOTED_HISTORY_EXCERPT)
    assert [m["name"] for m in verdict["signatures"]] == ["WORK_QUANTUM_EXPIRED"]
    assert verdict["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    # The quoted prior team marker (pid 2546) appears earlier; the terminal
    # marker for THIS job is pid 2397 and is the one that must be published.
    assert "pid=2397" in verdict["innermost_evidence"]
    assert "pid=2546" not in verdict["innermost_evidence"]
    quantum = next(m for m in verdict["signatures"]
                   if m["name"] == "WORK_QUANTUM_EXPIRED")
    assert quantum["groups"]["seconds"] == "2700"
    contexts = {c["name"]: c["groups"] for c in verdict["context"]}
    assert contexts["EXIT_CODE_ANNOTATION"]["rc"] == "78"


def test_json_quoted_evidence_with_embedded_timestamp_is_not_a_cause() -> None:
    text = (
        '2026-12-26T04:25:30.3981923Z  "evidence": "2026-12-26T03:59:04.7740221Z '
        'Error: Free usage limit reached. Connect a provider or subscribe",\n'
    )
    assert jle.classify_log(text)["matched_any"] is False


def test_real_provider_quota_line_still_classifies_after_the_quote_guard() -> None:
    text = (
        "2026-12-26T03:59:04.7740221Z Error: Free usage limit reached. "
        "Connect a provider or subscribe to OpenCode Go to keep going, "
        "or switch models.\n"
    )
    verdict = jle.classify_log(text)
    assert verdict["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert verdict["innermost_kind"] == "provider_quota"


# --------------------------------------------------------------------------
# HTTP status handling: an unavailable log is a gap, never a cause
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("status", "expected"),
    [(200, "LOG_FETCHED"), (401, "LOG_UNAVAILABLE_AUTH"),
     (403, "LOG_UNAVAILABLE_AUTH"), (404, "LOG_UNAVAILABLE_NOT_FOUND"),
     (0, "LOG_UNAVAILABLE_NETWORK"), (500, "LOG_UNAVAILABLE_HTTP")],
)
def test_log_status_names_an_observation_gap_for_every_non_200(
        status: int, expected: str) -> None:
    assert jle.classify_status(status) == expected


# --------------------------------------------------------------------------
# collection with injected transports (no network anywhere in this file)
# --------------------------------------------------------------------------

def _fake_jobs(run_id, repo, header):  # noqa: ANN001 - matches list_jobs
    return {"status": 200, "jobs": [
        {"id": 111, "name": "team", "conclusion": "success",
         "started_at": None, "completed_at": None},
        {"id": 222, "name": "audit", "conclusion": "failure",
         "started_at": None, "completed_at": None},
    ]}


def _fake_text_factory(mapping):
    def _fetch(url, header, timeout=30.0):  # noqa: ANN001
        for key, value in mapping.items():
            if key in url:
                return value
        return 404, ""
    return _fetch


def test_collect_reads_both_jobs_and_classifies_each_without_network() -> None:
    got = jle.collect(
        "51892089881",
        fetch_text=_fake_text_factory({"/jobs/111/": (200, TEAM_LOG_EXCERPT),
                                       "/jobs/222/": (200, AUDIT_LOG_EXCERPT)}),
        fetch_jobs=_fake_jobs,
    )
    assert got["n_jobs"] == 2
    by_job = {row["job"]: row for row in got["jobs"]}
    # The fixture pair is deliberate: job 111 concluded SUCCESS while its log
    # text is a real quantum-expired team log.  A green job never publishes an
    # attributed cause (run 51903862402 measured exactly this), so the matches
    # are retained but unattributed; the failing job 222 still attributes.
    team_cls = by_job["team"]["classification"]
    assert team_cls["innermost_cause"] is None
    assert team_cls["matched_any"] is True
    assert [m["name"] for m in team_cls["signatures"]] == ["WORK_QUANTUM_EXPIRED"]
    assert team_cls["attribution_suppressed"]["reason"] == "job_conclusion_success"
    assert by_job["audit"]["classification"]["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert "attribution_suppressed" not in by_job["audit"]["classification"]
    assert by_job["audit"]["log_status"] == "LOG_FETCHED"
    assert by_job["audit"]["log_sha256"] == hashlib.sha256(
        AUDIT_LOG_EXCERPT.encode("utf-8")).hexdigest()
    overall = jle.innermost_overall(got)
    assert overall["job"] == "audit"
    assert overall["name"] == "FREE_USAGE_LIMIT_REACHED"
    assert overall["depth"] == 0


def test_success_job_never_publishes_an_attributed_cause() -> None:
    """The measured defect of run 51903862402: echoes in a GREEN team log.

    Real lines from that run's successful team job (job 160473356928, every
    step green, 812 s inside a 2700 s quantum): the agent was diagnosing prior
    runs and printed their evidence, and the runner rendered its
    ``::warning::``/``::error::`` text as real log lines.  Before the
    conclusion-aware guard the artifact attributed
    ``OPENCODE_PASSTHROUGH_FAILURE`` to that successful job, which the
    audit-readiness check ``job_logs_team_cause`` rejects.
    """
    echo = (
        "2026-12-26T05:42:55.7061148Z 212 'OpenCode failed without "
        "transient/auth signature (rc=1)'\n"
        "2026-12-26T05:43:35.3860732Z ##[warning]LEX_WORK_QUANTUM_EXPIRED "
        "seconds=2700 pid=2397\n"
    )
    green = jle.classify_log(echo, job_conclusion="success")
    assert green["innermost_cause"] is None
    assert green["innermost_evidence"] is None
    assert green["matched_any"] is True
    # the numbered repr echo is filtered outright; the interleaved marker line
    # is retained as an unattributed match a reader can still inspect
    assert [m["name"] for m in green["signatures"]] == ["WORK_QUANTUM_EXPIRED"]
    assert green["attribution_suppressed"] == {
        "suppressed": True,
        "reason": "job_conclusion_success",
        "job_conclusion": "success",
        "n_matches": 1,
        "matched_names": ["WORK_QUANTUM_EXPIRED"],
        "detail": green["attribution_suppressed"]["detail"],
    }

    # Same bytes, a job that really failed: attribution is unchanged.
    failing = jle.classify_log(echo, job_conclusion="failure")
    assert failing["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    assert failing["innermost_depth"] == 1
    assert "attribution_suppressed" not in failing

    # An unknown conclusion stays conservative: attribute what matched.
    unknown = jle.classify_log(echo)
    assert unknown["innermost_cause"] == "WORK_QUANTUM_EXPIRED"


def test_numbered_repr_echo_of_a_fetched_log_line_never_classifies() -> None:
    line = ("2026-12-26T05:42:55.7061148Z 212 'OpenCode failed without "
            "transient/auth signature (rc=1)'\n")
    verdict = jle.classify_log(line, job_conclusion="failure")
    assert verdict["matched_any"] is False
    assert verdict["innermost_cause"] is None
    # the un-numbered, genuinely runner-emitted form still classifies
    real = "2026-12-26T05:42:55.7061148Z OpenCode failed without transient/auth signature (rc=1)\n"
    assert jle.classify_log(real)["innermost_cause"] == "OPENCODE_PASSTHROUGH_FAILURE"


def test_innermost_overall_never_names_a_successful_job() -> None:
    collection = {"jobs": [
        {"job": "team", "job_conclusion": "success",
         "classification": jle.classify_log(
             "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397\n",
             job_conclusion="success")},
        {"job": "audit", "job_conclusion": "failure",
         "classification": jle.classify_log(
             "Error: Free usage limit reached. try again\n",
             job_conclusion="failure")},
    ]}
    overall = jle.innermost_overall(collection)
    assert overall["job"] == "audit"
    assert overall["name"] == "FREE_USAGE_LIMIT_REACHED"

    only_green = {"jobs": [collection["jobs"][0]]}
    assert jle.innermost_overall(only_green) is None


def test_collect_passes_the_conclusion_into_the_classifier() -> None:
    """collect() must hand the job conclusion to classify_log, or the guard
    above is unreachable from the artifact the auditor actually reads."""
    def jobs(run_id, repo, header, conclusions=("failure", "failure")):  # noqa: ANN001
        return {"status": 200, "jobs": [
            {"id": 111, "name": "team", "conclusion": conclusions[0],
             "started_at": None, "completed_at": None},
            {"id": 222, "name": "audit", "conclusion": conclusions[1],
             "started_at": None, "completed_at": None},
        ]}

    text = "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397\n"
    factory = _fake_text_factory({"/jobs/111/": (200, text),
                                  "/jobs/222/": (200, text)})

    failed = jle.collect("1", fetch_text=factory,
                         fetch_jobs=lambda r, rp, h: jobs(r, rp, h, ("failure", "failure")))
    assert {row["job"]: row["classification"]["innermost_cause"]
            for row in failed["jobs"]} == {
                "team": "WORK_QUANTUM_EXPIRED",
                "audit": "WORK_QUANTUM_EXPIRED"}

    green = jle.collect("1", fetch_text=factory,
                        fetch_jobs=lambda r, rp, h: jobs(r, rp, h, ("success", "failure")))
    by_job = {row["job"]: row["classification"] for row in green["jobs"]}
    assert by_job["team"]["innermost_cause"] is None
    assert by_job["team"]["attribution_suppressed"]["reason"] == (
        "job_conclusion_success")
    assert by_job["audit"]["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    assert jle.innermost_overall(green)["job"] == "audit"


def test_collect_records_an_unavailable_log_as_a_gap_not_a_cause() -> None:
    got = jle.collect(
        "51892089881",
        fetch_text=_fake_text_factory({"/jobs/111/": (403, "resource not accessible")}),
        fetch_jobs=_fake_jobs,
    )
    row = got["jobs"][0]
    assert row["log_status"] == "LOG_UNAVAILABLE_AUTH"
    assert row["classification"] is None
    assert row["log_sha256"] is None
    assert "observation gap" in row["unavailable_meaning"]
    # job 222 has no matching transport either -> 404, still a gap
    assert got["jobs"][1]["log_status"] == "LOG_UNAVAILABLE_NOT_FOUND"
    assert jle.innermost_overall(got) is None


# --------------------------------------------------------------------------
# artifact contract: no gate, no posture flag, ever
# --------------------------------------------------------------------------

def test_report_carries_no_gate_or_posture_key(monkeypatch) -> None:
    fake = {"jobs_listing_status": 200, "n_jobs": 0, "jobs": []}
    monkeypatch.setattr(jle, "collect", lambda *a, **k: fake)
    report = jle.build_report(
        "51892089881", auth={"header": None, "source": "test", "present": False})
    assert jle.forbidden_verdict_keys(report) == []
    assert report["schema"] == jle.SCHEMA
    assert "claim_ceiling" in report
    assert report["innermost_cause"] is None  # no log -> no cause
    json.dumps(report)  # must be serialisable as committed


def test_forbidden_keys_detector_actually_detects() -> None:
    assert jle.forbidden_verdict_keys({"gate": "PASS", "safe_to_integrate": True}) == [
        "gate", "safe_to_integrate"]
    assert jle.forbidden_verdict_keys({"lane": "product"}) == []


# --------------------------------------------------------------------------
# authentication resolution never exposes a secret
# --------------------------------------------------------------------------

def test_auth_header_is_resolved_from_a_runner_includeif_config(
        tmp_path, monkeypatch) -> None:
    cred = tmp_path / "git-credentials-fake.config"
    cred.write_text(
        "http.https://github.com/.extraheader="
        "AUTHORIZATION: basic c2VjcmV0LXRva2VuLW5ldmVyLXByaW50\n",
        encoding="utf-8",
    )
    cfg = tmp_path / "gitconfig"
    cfg.write_text(
        f"[includeIf \"gitdir:{tmp_path}/\"]\n\tpath = {cred}\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr(
        jle, "_git_config_text",
        lambda repo_root=None: f"path={cred}\n",
    )
    auth = jle.resolve_auth_header()
    assert auth["present"] is True
    assert auth["header"] == "basic c2VjcmV0LXRva2VuLW5ldmVyLXByaW50"
    # the secret must never travel in the source description a report quotes
    assert "c2VjcmV0" not in auth["source"]
    assert str(cred.name) in auth["source"]


def test_auth_header_is_absent_when_nothing_is_configured(monkeypatch) -> None:
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr(jle, "_git_config_text", lambda repo_root=None: "")
    auth = jle.resolve_auth_header()
    assert auth == {"header": None,
                    "source": "no environment token and no runner "
                              "extraheader found",
                    "present": False}


def test_environment_token_is_preferred_and_described_by_name_only(
        monkeypatch) -> None:
    monkeypatch.setenv("GH_TOKEN", "ghp_never_print_me")
    auth = jle.resolve_auth_header()
    assert auth["header"] == "Bearer ghp_never_print_me"
    assert auth["source"] == "environment:GH_TOKEN"
    assert "ghp_never_print_me" not in auth["source"]


# --------------------------------------------------------------------------
# the log endpoint redirects to a signed blob URL: the runner's credential must
# not travel with it, or the blob store rejects it with HTTP 403
# --------------------------------------------------------------------------

def _redirect(handler, source: str, target: str):
    req = urllib.request.Request(source,
                                 headers={"Authorization": "basic Zm9v"})
    return handler.redirect_request(req, None, 302, "Found", {}, target)


def test_cross_host_redirect_drops_the_authorization_header() -> None:
    new = _redirect(
        jle.CrossHostAuthStrip(),
        "https://api.github.com/repos/o/r/actions/jobs/1/logs",
        "https://blob.core.windows.net/gha-logs/1.txt?sig=abc",
    )
    assert new is not None
    assert "Authorization" not in new.headers


def test_same_host_redirect_keeps_the_authorization_header() -> None:
    new = _redirect(
        jle.CrossHostAuthStrip(),
        "https://api.github.com/repos/o/r/actions/jobs/1/logs",
        "https://api.github.com/repos/o/r/actions/jobs/1/logs/redirected",
    )
    assert new is not None
    assert new.headers.get("Authorization") == "basic Zm9v"


# --------------------------------------------------------------------------
# raw snapshot shape (what resume_snapshot_diagnosis --raw consumes)
# --------------------------------------------------------------------------

def test_raw_snapshot_carries_run_and_jobs_blocks_in_the_accepted_shape(
        monkeypatch) -> None:
    run_payload = {"id": 51892089881, "name": "Core product dirV68 repair0",
                   "status": "completed", "conclusion": "failure",
                   "created_at": "2026-12-26T03:43:44Z",
                   "updated_at": "2026-12-26T03:59:38Z",
                   "run_attempt": 1, "run_number": 42405,
                   "head_branch": "main", "head_sha": "abc123",
                   "event": "workflow_dispatch"}
    jobs_payload = {"jobs": [{
        "id": 160439922830, "name": "audit", "status": "completed",
        "conclusion": "failure", "started_at": "2026-12-26T03:57:03Z",
        "completed_at": "2026-12-26T03:59:19Z",
        "html_url": "https://example.invalid/job",
        "steps": [{"number": 5, "name": "Independent audit",
                   "status": "completed", "conclusion": "failure",
                   "started_at": "2026-12-26T03:58:59Z",
                   "completed_at": "2026-12-26T03:59:16Z"}],
    }]}

    def fake_fetch(url, header=None, timeout=30.0):  # noqa: ANN001
        if "/jobs" in url:
            return 200, jobs_payload
        return 200, run_payload

    monkeypatch.setattr(jle, "resolve_auth_header",
                        lambda repo_root=None: {"header": None,
                                                "source": "test",
                                                "present": False})
    raw = jle.build_raw_snapshot(
        "51892089881", fetch_json=fake_fetch,
        fetch_any=lambda url, header=None, timeout=30.0: (200, []))
    assert raw["schema"] == jle.RAW_SCHEMA
    assert raw["run"]["conclusion"] == "failure"
    assert raw["jobs"][0]["steps"][0]["name"] == "Independent audit"
    assert jle.forbidden_verdict_keys(raw) == []


def test_annotations_endpoint_keeps_its_top_level_array() -> None:
    """Regression: ``/annotations`` answers a bare JSON list.

    Routing it through the dict-only fetcher flattened it to ``{}``, so the
    snapshot recorded ``annotations_available: false`` for a run whose exit code
    was public all along.  An empty list and an unparseable body must differ.
    """
    def fake_any(url, header=None, timeout=30.0):  # noqa: ANN001
        return 200, [{"annotation_level": "error",
                      "message": "Process completed with exit code 78."}]

    assert jle.fetch_annotations(1, fetch=fake_any) == [
        {"annotation_level": "error",
         "message": "Process completed with exit code 78."}]
    assert jle.fetch_annotations(1, fetch=lambda *a, **k: (200, {})) == []
    assert jle.fetch_annotations(1, fetch=lambda *a, **k: (403, [])) == []


def test_audit_step_diagnosis_reads_the_raw_snapshot_this_module_writes(
        monkeypatch) -> None:
    """The raw snapshot must be consumable by the existing resume instrument."""
    from product import audit_step_diagnosis as asd

    raw = {
        "schema": jle.RAW_SCHEMA,
        "run": {"id": 51892089881, "conclusion": "failure",
                "status": "completed"},
        "jobs": [
            {"name": "team", "conclusion": "success", "steps": [
                {"name": "Persist team snapshot", "conclusion": "success",
                 "started_at": "2026-12-26T03:56:34Z",
                 "completed_at": "2026-12-26T03:56:39Z"},
            ]},
            {"name": "audit", "conclusion": "failure", "steps": [
                {"name": "Independent audit", "conclusion": "failure",
                 "started_at": "2026-12-26T03:58:59Z",
                 "completed_at": "2026-12-26T03:59:16Z"},
                {"name": "Enforce audit scope and read gate",
                 "conclusion": "skipped", "started_at": None,
                 "completed_at": None},
            ]},
            {"name": "integrate", "conclusion": "skipped", "steps": []},
        ],
        "logs_endpoint_status": 200,
    }
    result = asd.classify(raw)
    assert result["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert result["team"]["team_snapshot_persisted"] is True
    assert result["run_conclusion"] == "failure"
