"""Snapshot cycle 53107716711: audit-readiness instruments and drift disclosure.

The running producer for snapshot cycle 53107716711 was stopped by the
workflow work quantum after committing 7 files over run 53106669795; this test
locks the snapshot's own completed artifacts (the read-only accepted-branch
drift instrument, the observed-exit audit-readiness profile, and the
predecessor orchestration evidence) so the next auditor does not re-derive them.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from product import accepted_branch_drift as drift
from product import audit_readiness as ar

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
SNAPSHOT = "53107716711"
PREDECESSOR = "53106669795"


def _load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True,
        check=True,
    ).stdout.strip()


def _synthetic_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "bootstrap")
    _git(repo, "branch", "lab/product")
    _git(repo, "checkout", "-q", "lab/product")
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    _git(repo, "add", "b.txt")
    _git(repo, "commit", "-q", "-m", "accept product cycle 111")
    accept_sha = _git(repo, "rev-parse", "HEAD")
    (repo / "c.txt").write_text("c\n", encoding="utf-8")
    _git(repo, "add", "c.txt")
    _git(repo, "commit", "-q", "-m", "product cycle 222 tail")
    (repo / "state").mkdir()
    (repo / "state" / "product.json").write_text(json.dumps({
        "accepted_run_id": "CYCLE_111",
        "accepted_commit": accept_sha,
    }), encoding="utf-8")
    return repo


def test_drift_measure_synthetic_unadjudicated_tail(tmp_path, monkeypatch):
    repo = _synthetic_repo(tmp_path)
    monkeypatch.setattr(drift, "ROOT", repo)
    out = drift.measure(Path("state/product.json"), "lab/product")
    assert out["verdict"] == "ACCEPTED_BRANCH_CARRIES_UNADJUDICATED_COMMITS"
    assert out["drift"] is True
    assert out["head_is_accept_commit"] is False
    assert out["post_accept_commit_count"] == 1
    assert out["post_accept_unadjudicated_count"] == 1
    assert out["state_pointer_names_last_accept"] is True
    assert out["state_pointer_names_head"] is False
    assert out["last_accept"]["subject"] == "accept product cycle 111"


def test_drift_instrument_is_read_only(tmp_path, monkeypatch):
    repo = _synthetic_repo(tmp_path)
    monkeypatch.setattr(drift, "ROOT", repo)
    before = _git(repo, "status", "--porcelain")
    drift.measure(Path("state/product.json"), "lab/product")
    assert _git(repo, "status", "--porcelain") == before


def test_committed_drift_artifact_matches_schema():
    art = _load(ORCH / f"CYCLE_{SNAPSHOT}_accepted_branch_drift.json")
    assert art["schema"] == "product-accepted-branch-drift/1"
    assert art["ref"] == "origin/lab/product"
    assert art["verdict"] in {
        "ACCEPTED_BRANCH_CARRIES_UNADJUDICATED_COMMITS",
        "ACCEPTED_BRANCH_HEAD_NOT_AN_ACCEPT_COMMIT",
        "ACCEPTED_BRANCH_HEAD_IS_ACCEPT_COMMIT",
    }
    assert art["requirement_4_half_b_present_for_head"] is art["head_is_accept_commit"]
    assert art["state_pointer"]["accepted_run_id"] == "CYCLE_40284658455"


def test_snapshot_profile_alias_resolves_to_observed_exit():
    prof = ar.select_profile(SNAPSHOT)
    assert ar.select_profile(PREDECESSOR)["resumed_run_id"] == PREDECESSOR
    assert prof["resumed_run_id"] == PREDECESSOR
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed_exit"
    assert prof["exit_code"] == 1
    assert prof["logs_endpoint_status"] == 403
    assert prof["changed_files"] == 7
    assert prof["state_block"] == "cycle_53107716711_operational_resume"
    assert (ROOT / prof["cycle_test"]).is_file()
    assert (ROOT / prof["current_report"]).is_file()


def test_predecessor_orchestration_evidence_consistent():
    orch = _load(ORCH / f"CYCLE_{PREDECESSOR}_orchestration.json")
    assert orch["classification"]["class"] == "AUDIT_STEP_FAILED_NO_GATE"
    assert orch["diagnosis"]["annotations"][0]["message"] == (
        "Process completed with exit code 1.")
    diag = _load(ORCH / f"CYCLE_{PREDECESSOR}_resume_diagnosis.json")
    assert diag["run_id"] == PREDECESSOR
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 7
    assert diag["adjudication"]["status"] == "UNADJUDICATED"


def test_snapshot_state_block_and_report_present():
    state = _load(ROOT / "state" / "product.json")
    block = state["cycle_53107716711_operational_resume"]
    assert block["run_id"] == 53107716711
    assert block["adjudication"].startswith("UNADJUDICATED")
    assert block["report"] == "reports/product/CYCLE_53107716711.md"
    assert (ROOT / block["report"]).is_file()
    assert block["cycle_test"] == "product/tests/test_cycle_53107716711.py"
    assert (ROOT / block["cycle_test"]).is_file()


@pytest.mark.parametrize("path", [
    "reports/product/CYCLE_53107716711.md",
    "product/accepted_branch_drift.py",
    "results/product/orchestration/CYCLE_53106669795_run_jobs_raw.json",
])
def test_snapshot_deliverable_paths_exist(path):
    assert (ROOT / path).is_file()
