#!/usr/bin/env python3
"""Guard: the producer must not write the independent auditor's namespace.

Run 52596765504 retires the two auditor-namespace files that run 52592697409
minted for 52590052521, so this is the ratchet: it re-derives, from the live
tree and from git history, that

* no producer-minted file is left under ``results/audit/**`` or
  ``reports/audit/**`` outside the disclosed historical baseline;
* the retired bytes are still recoverable byte-exactly from the commit that
  minted them (retirement loses nothing);
* this run minted no gate and no report of its own;
* the workflow's own scope/ownership checks see no pending audit-namespace
  path - i.e. the tree a fresh checkout of this commit carries is the tree the
  scope guard accepts.

Assertions read the working tree and the index, not a cached artifact, so a
regression cannot hide behind a stale JSON file.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

RUN_ID = "52596765504"
MINTED_GATE_RUN = "52590052521"
SNAPSHOT_COMMIT = "d8978cf8b7c67f42ef4bd999346cbda02e18921b"

MINTED_PATHS = (
    f"results/audit/product/CYCLE_{MINTED_GATE_RUN}_GATE.json",
    f"reports/audit/product/CYCLE_{MINTED_GATE_RUN}.md",
)
#: Pre-existing producer-minted files already on the accepted branch.  They are
#: disclosed evidence and must survive every cycle untouched (AGENTS.md 5/6).
HISTORICAL_BASELINE = (
    "results/audit/product/CYCLE_40160899758_GATE.json",
    "reports/audit/product/CYCLE_40160899758.RETIRED.md",
)


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                         capture_output=True, text=True)
    assert out.returncode == 0, f"git {' '.join(args)}: {out.stderr[:300]}"
    return out.stdout


def _committed_bytes(commit: str, path: str) -> bytes | None:
    out = subprocess.run(["git", "show", f"{commit}:{path}"],
                         cwd=str(REPO_ROOT), capture_output=True, check=False)
    return out.stdout if out.returncode == 0 else None


def test_no_producer_minted_file_is_left_in_the_auditor_namespace() -> None:
    from product import resume_chain_diagnosis as rcd

    inventory = rcd.audit_namespace_inventory()
    assert inventory["producer_minted_unadjudicated_chain"] == [], (
        "a file minted by a producer snapshot is still sitting in the "
        "auditor's namespace and would be promoted by the next accept")
    baseline = inventory["producer_minted_accepted_baseline"]
    assert len(baseline) == 6, [e["path"] for e in baseline]
    for entry in baseline:
        assert (REPO_ROOT / entry["path"]).is_file(), entry["path"]


def test_the_retired_bytes_are_still_recoverable_from_the_minting_commit() -> None:
    for path in MINTED_PATHS:
        assert not (REPO_ROOT / path).exists(), f"still present: {path}"
        assert path not in _git("ls-files", "--", path).split(), (
            f"still indexed: {path}")
    manifest_path = (REPO_ROOT / "results" / "product" / "incidents"
                     / f"CYCLE_{RUN_ID}_self_minted_retirement.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["all_retired"] is True
    by_original = {e["original_path"]: e for e in manifest["entries"]}
    for path in MINTED_PATHS:
        entry = by_original[path]
        retired = REPO_ROOT / entry["retired_path"]
        assert retired.is_file(), entry["retired_path"]
        original_bytes = _committed_bytes(SNAPSHOT_COMMIT, path)
        assert original_bytes is not None, path
        assert retired.read_bytes() == original_bytes, (
            f"{entry['retired_path']} differs from the bytes producer commit "
            f"{SNAPSHOT_COMMIT[:8]} wrote for {path}")


def test_this_run_minted_no_gate_and_no_report() -> None:
    for path in (
        f"results/audit/product/CYCLE_{RUN_ID}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN_ID}.md",
    ):
        assert not (REPO_ROOT / path).exists(), (
            f"the producer minted {path}; only the independent auditor may "
            "write there")
    # Nothing under the auditor namespace may name this run in its adding
    # commit subject (``product cycle <run> repair <n>``).
    for prefix in ("results/audit/", "reports/audit/"):
        root = REPO_ROOT / prefix
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = str(path.relative_to(REPO_ROOT))
            adding = subprocess.run(
                ["git", "log", "--all", "--diff-filter=A", "-1",
                 "--format=%s", "--", rel],
                cwd=str(REPO_ROOT), capture_output=True, text=True,
                check=False).stdout.strip()
            assert RUN_ID not in adding, (rel, adding)


def test_the_scope_guard_and_ownership_check_see_no_pending_audit_path() -> None:
    from product import state_contract as sc

    pending = sc.git_status_paths()
    assert sc.audit_artifact_violations(pending) == [], (
        "git status still carries an auditor-namespace path, so the "
        "workflow's 'Enforce lane write scope' step would exit 3")
    assert sc.scope_violations(pending) == [], sc.scope_violations(pending)
    report = sc.check(68, state_path=REPO_ROOT / "state" / "product.json")
    assert report["audit_artifact_ownership"]["producer_wrote_audit_paths"] == []
    assert report["workflow_validation"]["ok"] is True
    assert report["write_scope"]["ok"] is True
