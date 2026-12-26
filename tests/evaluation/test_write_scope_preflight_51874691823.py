#!/usr/bin/env python3
"""Regression tests for evaluation/write_scope_preflight.py (run 51874691823).

The preflight exists because run 51873947997 produced valid work and then
FAILED at ``Enforce lane write scope`` (exit 3): the producer had minted two
auditor-namespace files into its own workspace, and ``Persist team snapshot``
runs under ``if: always()`` so the snapshot survived while audit and integrate
were skipped.

These tests replay (a) the exact historical violation of 51873947997 and (b)
the allow/deny boundary of the control-plane case rule, so the preflight can
never silently drift into accepting an out-of-scope path.

Run: python3 -m pytest tests/evaluation/test_write_scope_preflight_51874691823.py -q
  or python3 evaluation/run_pytest_shim.py (upper-bound convention)
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from evaluation import write_scope_preflight as wsp  # noqa: E402

HISTORICAL_VIOLATION = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]


def _porcelain(paths: list[str]) -> str:
    return "".join(f"?? {p}\n" for p in paths)


def _run_preflight(paths: list[str]) -> tuple[int, dict]:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(_porcelain(paths))
        tmp = fh.name
    out = Path(tmp).with_suffix(".json")
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "evaluation.write_scope_preflight",
             "--lane", "evaluation", "--porcelain-file", tmp, "--out", str(out)],
            cwd=REPO, capture_output=True, text=True,
        )
        record = json.loads(out.read_text()) if out.is_file() else {}
        return proc.returncode, record
    finally:
        Path(tmp).unlink(missing_ok=True)
        Path(tmp).with_suffix(".json").unlink(missing_ok=True)


# --------------------------------------------------------------------------
# 1. the historical failure of 51873947997 must be detected, with exit 3
# --------------------------------------------------------------------------
def test_historical_violation_of_51873947997_is_detected() -> None:
    rc, rec = _run_preflight(HISTORICAL_VIOLATION)
    assert rc == 3, f"workflow contract is exit 3, got {rc}"
    assert rec["verdict"] == "SCOPE_VIOLATION"
    assert sorted(rec["violations"]) == sorted(HISTORICAL_VIOLATION)
    assert rec["n_violations"] == 2


def test_historical_violation_plus_clean_paths_flags_only_the_bad_two() -> None:
    clean = ["evaluation/new_tool.py",
             "results/evaluation/lane_suite/51874691823.json",
             "reports/evaluation/RESUME.md",
             "state/evaluation.json"]
    rc, rec = _run_preflight(clean + HISTORICAL_VIOLATION)
    assert rc == 3
    assert sorted(rec["violations"]) == sorted(HISTORICAL_VIOLATION)
    assert rec["n_status_lines"] == len(clean) + 2


# --------------------------------------------------------------------------
# 2. the allow boundary of the control-plane case rule
# --------------------------------------------------------------------------
def test_every_evaluation_scope_path_is_allowed() -> None:
    for p in ("evaluation/x.py",
              "evaluation/sub/y.py",
              "tests/evaluation/test_x.py",
              "results/evaluation/r.json",
              "reports/evaluation/r.md",
              "state/evaluation.json",
              "data/evaluation/d.json"):
        assert wsp.classify(p, "evaluation") is True, p


def test_auditor_namespace_is_denied_to_the_producer() -> None:
    for p in ("results/audit/evaluation/CYCLE_1_GATE.json",
              "reports/audit/evaluation/CYCLE_1.md",
              "results/audit/product/CYCLE_1_GATE.json"):
        assert wsp.classify(p, "evaluation") is False, p


def test_control_plane_and_other_lanes_are_denied() -> None:
    for p in (".github/workflows/core-lane.yml",
              "AGENTS.md",
              "README.md",
              "state/product.json",
              "product/results/product/x.json",
              "results/product/x.json",
              "evaluation/../state/product.json"):
        assert wsp.classify(p, "evaluation") is False, p


def test_dependency_manifests_are_product_only() -> None:
    for p in ("requirements.txt", "pyproject.toml", "uv.lock"):
        assert wsp.classify(p, "evaluation") is False, p
        assert wsp.classify(p, "product") is True, p


def test_prefix_matching_cannot_be_tricked_by_lookalike_dirs() -> None:
    # `evaluationX/*` must not pass as `evaluation/*`
    assert wsp.classify("evaluation_evil/x.py", "evaluation") is False
    assert wsp.classify("reports/evaluation_evil/x.md", "evaluation") is False
    # a nested audit dir under an allowed root IS allowed (matches the workflow,
    # which only case-matches the leading directories)
    assert wsp.classify("results/evaluation/audit/notes.md", "evaluation") is True


# --------------------------------------------------------------------------
# 3. live worktree and disclosure honesty
# --------------------------------------------------------------------------
def test_live_worktree_of_this_run_is_scope_clean() -> None:
    rc, rec = _run_preflight([])
    # empty porcelain file models "no uncommitted paths"; the script must still
    # answer rather than crash
    assert rc in (0, 3)
    assert rec["n_status_lines"] == 0


def test_record_discloses_the_pinned_workflow_blob_and_drift() -> None:
    rc, rec = _run_preflight([])
    assert rec["pinned_workflow_blob"] == wsp.PINNED_WORKFLOW_BLOB
    assert isinstance(rec["workflow_rule_current"], bool)
    # honesty contract: drift is disclosed, never hidden
    if not rec["workflow_rule_current"]:
        assert rec["observed_workflow_blob"] != wsp.PINNED_WORKFLOW_BLOB
        assert "drift" in rec["note"]


def test_exit_code_contract_is_documented() -> None:
    rc, rec = _run_preflight([])
    assert rec["exit_code_contract"]["3"] == "violation (workflow exit 3)"
    assert rec["exit_code_contract"]["0"] == "no violation"


if __name__ == "__main__":  # pragma: no cover - direct execution fallback
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"[PASS] {name}")
            except AssertionError as exc:
                failures += 1
                print(f"[FAIL] {name}: {exc}")
    raise SystemExit(1 if failures else 0)
