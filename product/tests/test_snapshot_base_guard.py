"""Operational-resume snapshot base guard (cycle 51781103631).

Why this suite exists
---------------------
Run 51780985719's persisted producer snapshot (team ref head ``8cbf3576``) was
committed on top of a main control-plane commit (``a399f228``) instead of on
top of the accepted ``origin/lab/product`` head (``fe3e1030``).  Its tree had
no canonical ``state/product.json`` (workflow validation would exit 68), no
accepted product package, an off-base minimal reimplementation, and it
modified the out-of-scope ``results/accepted-state/product.json``.  If such a
snapshot ever reached the integrate job with a PASS gate, the promote step
would replace the accepted product tree with that main-based tree.

``product/snapshot_base_guard.py`` makes that failure class mechanically
detectable from git refs and tree bytes alone.  These tests pin the guard's
classifications on synthetic repositories (no network, no dependency on
historical refs being fetched into the audit worktree) and check that the
committed guard report for this resume agrees with the recorded facts.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import snapshot_base_guard as sbg  # noqa: E402

GUARD_REPORT = (ROOT / "results" / "product" / "orchestration"
                / "CYCLE_51781103631_snapshot_base_guard.json")


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(repo), capture_output=True, text=True,
        check=True,
        env={
            "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "PATH": "/usr/bin:/bin:/usr/local/bin",
        },
    )
    return proc.stdout.strip()


def _write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "accepted")
    _write(repo, "README.md", "base\n")
    _write(repo, "product/query/pipeline.py", "# accepted pipeline\n")
    _write(repo, "product/query/bundle.py", "# accepted bundle\n")
    _write(repo, "product/query/counter_evidence_span.py", "# accepted span\n")
    _write(repo, "product/offline_slice.py", "# accepted slice\n")
    _write(repo, "product/static/query.html", "<canvas id='cv'></canvas>\n")
    _write(repo, "state/product.json", json.dumps({
        "direction_version": 68, "cycle_status": "COMPLETE",
        "lane": "product", "continue_recommended": True,
    }))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "accept product cycle 1")
    # main control lineage without the product lane tree
    _git(repo, "checkout", "-q", "--orphan", "main")
    _git(repo, "rm", "-rq", "--cached", "--ignore-unmatch", ".")
    for path in list(repo.iterdir()):
        if path.name == ".git":
            continue
        if path.is_dir():
            import shutil
            shutil.rmtree(path)
        else:
            path.unlink()
    _write(repo, "README.md", "main control tree\n")
    _write(repo, "state/factory_direction.json", '{"version": 68}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "control: refresh free model health 1")
    return repo


def _offbase_snapshot(repo: Path) -> None:
    _git(repo, "checkout", "-q", "-b", "snapshot", "main")
    # off-base minimal stub + out-of-scope accepted-state rewrite
    _write(repo, "product/query/pipeline.py", "# off-base stub pipeline\n")
    _write(repo, "product/static/query.html", "<canvas id='cv'></canvas>\n")
    _write(repo, "results/accepted-state/product.json", '{"offbase": true}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "product cycle 9 repair 0")


def test_offbase_main_snapshot_is_detected_with_exit68_and_scope_violation(tmp_path):
    repo = _init_repo(tmp_path)
    _offbase_snapshot(repo)
    rec = sbg.inspect_snapshot(repo, "snapshot", "accepted", "main", 68)
    assert rec["classification"] == "OFF_BASE_MAIN_SNAPSHOT"
    assert rec["base_ancestry_ok"] is False
    assert rec["would_overwrite_accepted_tree"] is True
    assert rec["integrable"] is False
    assert rec["snapshot_parent_on_main"] is True
    assert rec["canonical_state"]["present"] is False
    assert rec["canonical_state"]["workflow_exit_code"] == 68
    assert "state/product.json" in rec["missing_required_paths"]
    assert "product/query/counter_evidence_span.py" in rec["missing_required_paths"]
    assert "product/offline_slice.py" in rec["missing_required_paths"]
    delta = sbg.delta_manifest(repo, rec["snapshot_head"], rec["accepted_head"])
    assert delta["n_paths"] > 0
    assert "results/accepted-state/product.json" in delta["lane_scope_violations"]
    assert delta["all_paths_inside_lane_scope"] is False
    assert delta["status_counts"].get("D", 0) >= 4
    commit_delta = sbg.delta_manifest(repo, rec["snapshot_head"],
                                      rec["snapshot_parent"])
    assert commit_delta["lane_scope_violations"] == [
        "results/accepted-state/product.json"
    ]


def test_on_base_snapshot_with_valid_state_is_integrable(tmp_path):
    repo = _init_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "fix", "accepted")
    _write(repo, "product/snapshot_base_guard.py", "# new product code\n")
    _write(repo, "results/product/orchestration/x.json", '{"ok": true}\n')
    _write(repo, "state/product.json", json.dumps({
        "direction_version": 68, "cycle_status": "COMPLETE",
        "lane": "product", "continue_recommended": True,
        "current_cycle_run_id": 10,
    }))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "cycle delta on accepted base")
    rec = sbg.inspect_snapshot(repo, "fix", "accepted", "main", 68)
    assert rec["classification"] == "ON_ACCEPTED_BASE"
    assert rec["base_ancestry_ok"] is True
    assert rec["integrable"] is True
    assert rec["canonical_state"]["workflow_step_passes"] is True
    assert rec["canonical_state"]["workflow_exit_code"] == 0
    assert rec["missing_required_paths"] == []
    delta = sbg.delta_manifest(repo, rec["snapshot_head"], rec["accepted_head"])
    assert delta["lane_scope_violations"] == []
    assert delta["all_paths_inside_lane_scope"] is True
    assert set(delta["written_paths"]) >= {
        "product/snapshot_base_guard.py",
        "results/product/orchestration/x.json",
        "state/product.json",
    }


def test_on_base_snapshot_with_initialized_state_fails_validation(tmp_path):
    repo = _init_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "fix", "accepted")
    _write(repo, "state/product.json", json.dumps({
        "direction_version": 68, "cycle_status": "INITIALIZED",
        "lane": "product", "continue_recommended": True,
    }))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "cycle delta with stale state")
    rec = sbg.inspect_snapshot(repo, "fix", "accepted", "main", 68)
    assert rec["classification"] == "ON_BASE_INVALID_CANONICAL_STATE"
    assert rec["canonical_state"]["workflow_step_passes"] is False
    assert rec["canonical_state"]["workflow_exit_code"] == 69
    assert rec["integrable"] is False


def test_absent_snapshot_ref_is_classified_without_inventing_ancestry(tmp_path):
    repo = _init_repo(tmp_path)
    rec = sbg.inspect_snapshot(repo, "does-not-exist", "accepted", "main", 68)
    assert rec["classification"] == "SNAPSHOT_REF_ABSENT"
    assert rec["snapshot_head"] is None
    assert rec["base_ancestry_ok"] is None
    assert rec["integrable"] is None


def test_build_report_never_carries_verdict_keys(tmp_path):
    repo = _init_repo(tmp_path)
    _offbase_snapshot(repo)
    report = sbg.build_report(
        repo_root=repo, snapshot_ref="snapshot", accepted_ref="accepted",
        main_ref="main", direction_version=68,
        resumed_run_id="9", executing_run_id="10",
    )
    assert report["inspection"]["classification"] == "OFF_BASE_MAIN_SNAPSHOT"
    for key in ("gate", "safe_to_integrate", "human_gate_ready",
                "ready_for_owner_session", "packet_admitted"):
        assert key not in report
    assert "diagnosis only" in report["claim_ceiling"].lower()


def test_committed_resume_guard_report_records_the_offbase_snapshot():
    assert GUARD_REPORT.is_file(), "resume guard report must be committed"
    rec = json.loads(GUARD_REPORT.read_text(encoding="utf-8"))
    assert rec["schema"] == sbg.SCHEMA
    ins = rec["inspection"]
    assert ins["snapshot_head"].startswith("8cbf35769b2320b7")
    assert ins["snapshot_parent"].startswith("a399f228bbed6379")
    assert ins["snapshot_parent_subject"].startswith("control: refresh")
    assert ins["base_ancestry_ok"] is False
    assert ins["would_overwrite_accepted_tree"] is True
    assert ins["integrable"] is False
    assert ins["classification"] in ("OFF_BASE_MAIN_SNAPSHOT", "OFF_BASE_SNAPSHOT")
    cs = ins["canonical_state"]
    assert cs["present"] is False
    assert cs["workflow_exit_code"] == 68
    assert "state/product.json" in ins["missing_required_paths"]
    delta = rec["offbase_delta"]
    assert delta["n_paths"] > 1000
    commit_delta = rec["commit_delta"]
    assert commit_delta["n_paths"] == 26
    assert commit_delta["status_counts"] == {"A": 25, "M": 1}
    assert commit_delta["lane_scope_violations"] == [
        "results/accepted-state/product.json"
    ]
    assert commit_delta["all_paths_inside_lane_scope"] is False
    written = set(commit_delta["written_paths"])
    assert "product/query/counter_evidence_span.py" not in written
    assert "state/product.json" not in written
    assert rec.get("resumed_run_id") == "51780985719"
    assert rec.get("executing_run_id") == "51781103631"
    for key in ("gate", "safe_to_integrate", "human_gate_ready",
                "ready_for_owner_session", "packet_admitted"):
        assert key not in rec


def test_current_head_descends_from_accepted_base_when_ref_is_available():
    rev = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "origin/lab/product"],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    )
    if rev.returncode != 0:
        import pytest
        pytest.skip("origin/lab/product is not available in this checkout")
    rec = sbg.inspect_snapshot(ROOT, "HEAD", "origin/lab/product",
                               "origin/main", 68)
    # The resuming cycle commits on top of the accepted head; it must be
    # ON_ACCEPTED_BASE, never an off-base snapshot that could overwrite it.
    assert rec["base_ancestry_ok"] is True, rec
    assert rec["classification"] == "ON_ACCEPTED_BASE", rec
    assert rec["integrable"] is True, rec
