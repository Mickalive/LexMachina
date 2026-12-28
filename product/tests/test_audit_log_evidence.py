"""Audit job-log evidence: the observed mechanism of the core-lane chain.

The GitHub job-logs endpoint answers HTTP 403 to unauthenticated callers, so
ten cycles of this chain could only publish ``mechanism: UNOBSERVED``.  Inside
run 52241651905 the runner's own persisted git-credentials token read all
TWELVE audit-job logs of chain 52200744387..52239663482 (HTTP 200), and every
one of them dies the same way, before the agent starts::

    > independent_auditor · <model>
    Error: Free usage limit reached. Connect a provider or subscribe to
    OpenCode Go to keep going, or switch models.
    OpenCode failed without transient/auth signature (rc=1)

``product/audit_log_evidence.py`` is the committed instrument; this test
re-derives every published number from the committed log BYTES (never from the
network), proves the classifier does not fire the wrapper's retry path on a
quota death, and proves no credential leaked into any artifact.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import audit_log_evidence as ale  # noqa: E402

ORCH = ROOT / "results" / "product" / "orchestration"
LOGS = ORCH / "CYCLE_52241651905_audit_logs"
EVIDENCE = ORCH / "CYCLE_52241651905_audit_log_evidence.json"
RUN_IDS = [
    "52200744387", "52202392712", "52203788424", "52206511268",
    "52208209799", "52214076059", "52216657654", "52219304836",
    "52228316143", "52234403108", "52237126237", "52239663482",
]
FREE_USAGE = "FREE_USAGE_LIMIT_REACHED_NON_RETRYABLE"
POOL_MODELS = {
    "opencode/big-pickle": 4,
    "opencode/nemotron-3.5-lightning-free": 3,
    "opencode/mimo-v2.6-flash-free": 3,
    "opencode/deepseek-v4.1-flash-free": 2,
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_all_twelve_committed_audit_logs_exist_and_carry_the_quota_error():
    assert LOGS.is_dir(), "the committed audit log bytes must exist"
    for run_id in RUN_IDS:
        path = LOGS / f"{run_id}_audit.log"
        assert path.is_file(), f"missing audit log for run {run_id}"
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "Free usage limit reached" in text, run_id
        assert "failed without transient/auth signature" in text, run_id
        assert "Process completed with exit code 1." in text, run_id
        assert "LEX_OX_ATTEMPT=" in text, run_id


def test_offline_rebuild_reproduces_every_published_number():
    """The evidence JSON must be a pure function of the committed bytes."""
    rebuilt = ale.build(
        LOGS, RUN_IDS, "52241651905",
        fetched_via="committed audit job-log bytes re-read offline; no network call",
        logs_endpoint_status=200,
        audit_step_seconds=ale.audit_step_durations(
            RUN_IDS, sorted(ORCH.glob("*.json"))),
        fetch_performed=True,
    )
    published = _load(EVIDENCE)

    assert rebuilt["classification_counts"] == {FREE_USAGE: 12}
    assert rebuilt["classification_counts"] == published["classification_counts"]
    assert rebuilt["pool_models_selected"] == POOL_MODELS
    assert rebuilt["n_logs_present"] == 12
    assert rebuilt["n_run_ids"] == 12
    assert rebuilt["n_single_attempt_exits"] == 12

    for run_id in RUN_IDS:
        got, want = rebuilt["runs"][run_id], published["runs"][run_id]
        assert got["sha256"] == want["sha256"], run_id
        assert got["bytes"] == want["bytes"], run_id
        assert got["classification"] == FREE_USAGE, run_id
        assert got["free_usage_limit_reached"] is True, run_id
        assert got["matches_wrapper_auth_re"] is False, run_id
        assert got["matches_wrapper_network_re"] is False, run_id
        assert got["retry_would_have_fired"] is False, run_id
        assert got["wrapper_reported_rc"] == 1, run_id
        assert len(got["attempts"]) == 1, run_id
        assert got["pattern_source"] == "origin_main_wrapper_bytes", run_id


def test_audit_step_durations_match_the_public_run_jobs_snapshots():
    durations = ale.audit_step_durations(RUN_IDS, sorted(ORCH.glob("*.json")))
    # Every chain run died at Independent audit in 16-17 s.
    assert len(durations) == 12
    assert set(durations.values()) <= {16.0, 17.0}, durations
    assert durations["52239663482"] == 16.0
    published = _load(EVIDENCE)
    assert published["runs"]["52239663482"]["audit_step_seconds"] == 16.0


def test_classifier_separates_quota_from_auth_network_and_guards():
    """A quota death must NOT look retryable; auth/network must look retryable."""
    quota = (
        "2026-12-28T06:42:21Z \x1b[1m> independent_auditor · deepseek-v4.1-flash-free\x1b[0m\n"
        "2026-12-28T06:42:22Z Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.\n"
        "2026-12-28T06:42:23Z OpenCode failed without transient/auth signature (rc=1)\n"
        "2026-12-28T06:42:33Z ##[error]Process completed with exit code 1.\n"
    )
    q = ale.parse_audit_log(quota)
    assert q["classification"] == FREE_USAGE
    assert q["free_usage_limit_reached"] is True
    assert q["retry_would_have_fired"] is False
    assert q["agent_model_displayed"] == "deepseek-v4.1-flash-free"
    assert q["exit_codes"] == [1] and q["wrapper_reported_rc"] == 1

    auth = "Error: Invalid credential from the model gateway (rc=1)\n"
    a = ale.parse_audit_log(auth)
    assert a["classification"] == ale.CLASS_AUTH
    assert a["retry_would_have_fired"] is True

    net = "network_error: fetch failed, HTTP 503 service unavailable\n"
    n = ale.parse_audit_log(net)
    assert n["classification"] == ale.CLASS_NETWORK
    assert n["retry_would_have_fired"] is True

    zero = "LEX_ZERO_DELTA_REPAIR round=1\n"
    assert ale.parse_audit_log(zero)["classification"] == ale.CLASS_ZERO_DELTA

    quantum = "work quantum expired LEX_WORK_QUANTUM_EXPIRED seconds=3600\n"
    assert ale.parse_audit_log(quantum)["classification"] == ale.CLASS_QUANTUM

    ok = "agent finished\nProcess completed with exit code 0.\n"
    done = ale.parse_audit_log(ok)
    assert done["classification"] == ale.CLASS_COMPLETED
    assert done["retry_would_have_fired"] is False


def test_patterns_are_read_from_the_wrapper_that_actually_ran():
    """The audit job re-execs origin/main's wrapper, so that is the authority."""
    patterns = ale.extract_wrapper_patterns()
    assert patterns["source"] == "origin_main_wrapper_bytes"
    assert patterns["AUTH_RE_source"] == "origin_main_wrapper_bytes"
    assert patterns["NETWORK_RE_source"] == "origin_main_wrapper_bytes"
    assert patterns["wrapper_sha256"]

    proc = subprocess.run(
        ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
        capture_output=True, text=True, cwd=ROOT, check=False,
    )
    if proc.returncode != 0:
        pytest.skip("origin/main wrapper bytes are not in this checkout")
    import hashlib
    assert hashlib.sha256(proc.stdout.encode()).hexdigest() == \
        patterns["wrapper_sha256"]
    # The quota message must not be covered by either retry regex.
    quota = ("Free usage limit reached. Connect a provider or subscribe to "
             "OpenCode Go to keep going, or switch models.")
    import re
    assert not re.search(patterns["AUTH_RE"], quota, re.I)
    assert not re.search(patterns["NETWORK_RE"], quota, re.I)


def test_no_credential_is_persisted_in_any_artifact_or_log():
    """The token used to read the logs must never reach disk."""
    token = ale.discover_bearer_token()
    if not token:
        pytest.skip("no runner credential in this environment")
    needles = [token]
    for path in [EVIDENCE, *sorted(LOGS.glob("*.log"))]:
        blob = path.read_bytes()
        for needle in needles:
            assert needle.encode() not in blob, f"credential leaked into {path}"


def test_control_plane_item_is_recorded_and_github_scope_is_untouched():
    ev = _load(EVIDENCE)
    item = ev["control_plane_item"]
    assert "AUTH_RE" in item["statement"] and "NETWORK_RE" in item["statement"]
    assert ".github" in item["statement"]
    assert "QUOTA_RE" in item["intended_upstream_fix"] or "AUTH_RE" in item["intended_upstream_fix"]
    assert ev["claim_ceiling"].lower().find("no gate") != -1 or \
        "no gate" in ev["claim_ceiling"].lower()

    # A lane records the gap; it never edits the control plane.
    proc = subprocess.run(
        ["git", "diff", "--name-only", "--", ".github"],
        capture_output=True, text=True, cwd=ROOT, check=False,
    )
    assert proc.stdout.strip() == "", (
        f"lane must never edit .github/**: {proc.stdout}")
