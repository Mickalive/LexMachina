#!/usr/bin/env python3
"""Prove that contract-test failures observed in run 50229837146 are
PRE-EXISTING at the persisted snapshot head of run 50226896931, not regressions
of this cycle.

REUSE-FIRST: adapted from the committed
``evaluation/run_preexisting_state_test_check_50226896931.py`` (same arm-A /
arm-B design, same verdict vocabulary, same exit-code contract). Adaptations:
(a) run ids / snapshot head, (b) the target list (adds the predecessor's own
contract file, which is now a historical fixture at snapshot head), (c) ARM_B
is detached at the RESUMED SNAPSHOT head 7a20fb1e.

Context
-------
The following historical-fixture tests are expected to fail both before and
after this run's additive state update:

  tests/evaluation/test_state_preservation_guard.py::
      test_root_and_lane_state_carry_the_same_run_identity
  tests/evaluation/test_operational_resume_50206893193.py::
      test_state_is_stamped_for_this_run_and_refs_resolve
  tests/evaluation/test_operational_resume_50214784018.py::
      test_no_snapshot_claim_artifact_mutated_in_tracked_tree
  tests/evaluation/test_operational_resume_50217553813.py::
      test_no_snapshot_claim_artifact_mutated_in_tracked_tree
  tests/evaluation/test_operational_resume_50223369084.py::
      test_no_snapshot_claim_artifact_mutated_in_tracked_tree
  tests/evaluation/test_operational_resume_50226896931.py::
      test_no_snapshot_claim_artifact_mutated_in_tracked_tree

All six assert values already contradicted by the committed snapshot of run
50226896931 BEFORE this cycle touched anything.

This instrument establishes that claim EXECUTABLY: it runs these test files
twice -

  ARM_A  in the current producer worktree (this cycle's additive state update
         present);
  ARM_B  in a throwaway ``git worktree --detach`` of the SNAPSHOT HEAD
         7a20fb1e3d44ff771122056fc06b789d537c8a91, same PYTHONPATH.

A failure is PRE-EXISTING iff it fails in ARM_B as well. A failure appearing
only in ARM_A is a REGRESSION of this run and must not be published as
pre-existing. Nothing here edits a test, a state file, a frozen bar or rubric;
the throwaway worktree is created outside the repository and removed.

Exit codes: 0 all observed failures reproduced at snapshot head; 1 regression
detected; 2 environment error.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_preexisting_state_test_check_50229837146.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50229837146"
RESUMED = "50226896931"
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"
OUT = (REPO / "results/evaluation/operational_resume_50226896931"
       / f"preexisting_state_test_failures_{RUN_ID}.json")

TARGETS = [
    "tests/evaluation/test_state_preservation_guard.py",
    "tests/evaluation/test_operational_resume_50206893193.py",
    "tests/evaluation/test_operational_resume_50214784018.py",
    "tests/evaluation/test_operational_resume_50217553813.py",
    "tests/evaluation/test_operational_resume_50223369084.py",
    "tests/evaluation/test_operational_resume_50226896931.py",
]

STALE_PINS = {
    "test_state_preservation_guard.py::"
    "test_root_and_lane_state_carry_the_same_run_identity":
        "asserts github_run == 50206893193 (and fixed proposed/resumed ids). The "
        "committed snapshot 7a20fb1e already carried github_run == 50226896931 "
        "because run 50226896931 advanced the run stamps WITHOUT advancing this "
        "guard's hardcoded identity block - the same stale-pin gap earlier packs "
        "disclosed. Run 50229837146 does NOT edit the guard: editing a tracked, "
        "already-committed test would violate this run's frozen H3 scope rule "
        "(only the two state twins may differ from the snapshot head). Recorded "
        "as a control-plane/fixture gap.",
    "test_operational_resume_50206893193.py::"
    "test_state_is_stamped_for_this_run_and_refs_resolve":
        "a run-bound stamp assertion hardcoding github_run == 50206893193 for that "
        "historical run's own pack; it cannot hold after any later sanctioned "
        "additive run-stamp advance (50206893193 -> ... -> 50229837146). "
        "Deliberately NOT edited (AGENTS.md #6).",
    "test_operational_resume_50214784018.py::"
    "test_no_snapshot_claim_artifact_mutated_in_tracked_tree":
        "asserts that `git diff --name-only 6f3c922d` contains only the two state "
        "twins. At snapshot 7a20fb1e that diff already contains run 50214784018's, "
        "50217553813's, 50223369084's and 50226896931's committed packs. Historical-fixture "
        "staleness introduced by later cycles' own commits, not by this run.",
    "test_operational_resume_50217553813.py::"
    "test_no_snapshot_claim_artifact_mutated_in_tracked_tree":
        "asserts that `git diff --name-only 13ba6735` contains only the two state "
        "twins. At snapshot 7a20fb1e that diff already contains run 50217553813's, "
        "50223369084's and 50226896931's committed packs. Historical-fixture staleness "
        "introduced by later cycles' own commits, not by this run.",
    "test_operational_resume_50223369084.py::"
    "test_no_snapshot_claim_artifact_mutated_in_tracked_tree":
        "asserts that `git diff --name-only 2dd60162` contains only the two state "
        "twins. At snapshot 7a20fb1e that diff already contains run 50223369084's own "
        "committed pack plus run 50226896931's. The assertion "
        "could only hold while that pack was untracked, which is exactly the state "
        "in which run 50223369084 executed it pre-commit. Historical-fixture "
        "staleness introduced by that cycle's own commit, not by this run.",
    "test_operational_resume_50226896931.py::"
    "test_no_snapshot_claim_artifact_mutated_in_tracked_tree":
        "asserts that `git diff --name-only 3876d167` contains only the two state "
        "twins. At snapshot 7a20fb1e (which IS run 50226896931's commit) that diff "
        "already contains run 50226896931's own committed pack (and the historical "
        "pack it resumed). The assertion could only hold while that pack was "
        "untracked, which is exactly the state in which run 50226896931 executed it "
        "pre-commit. Historical-fixture staleness introduced by that cycle's own "
        "commit, not by this run.",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def run_arm(cwd: Path, env: dict, tag: str) -> dict:
    arm_out = Path("/tmp/opencode") / f"lex50229837146_arm_{tag}.json"
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner",
           "--run-id", f"{RUN_ID}-{tag}"]
    for t in TARGETS:
        cmd += ["--test-file", t]
    cmd += ["--out", str(arm_out)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          env=env, timeout=1800)
    rec = json.loads(arm_out.read_text(encoding="utf-8")) if arm_out.is_file() else {}
    failed_nodeids, assertions, passed, failed = [], [], 0, 0
    per_file = []
    for r in rec.get("results", []):
        passed += int(r.get("n_passed") or 0)
        failed += int(r.get("n_failed") or 0)
        for c in r.get("cases", []):
            if c.get("status") == "FAIL":
                nid = f"{r.get('test_file')}::{c.get('test')}"
                failed_nodeids.append(nid)
                assertions.append(str(c.get("detail") or c.get("error") or "")[:500])
        per_file.append({k: r.get(k) for k in
                         ("test_file", "status", "n_passed", "n_failed",
                          "n_unsupported", "failed_tests")})
    return {
        "returncode": proc.returncode,
        "runner": "evaluation.no_pytest_runner (pytest ABSENT in this image)",
        "record_sha256": sha256_file(arm_out),
        "record_ephemeral_path": str(arm_out),
        "passed": passed,
        "failed": failed,
        "failed_nodeids": failed_nodeids,
        "assertion_lines": assertions,
        "summary_line": f"passed={passed} failed={failed}",
        "per_file": per_file,
        "tail": "\n".join((proc.stdout or "").splitlines()[-40:]),
        "stderr_tail": "\n".join((proc.stderr or "").splitlines()[-10:]),
    }


def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True, check=True).stdout.strip()

    arm_a = run_arm(REPO, env, "a_current_worktree")

    tmp = Path(tempfile.mkdtemp(prefix="lex_preexisting_", dir="/tmp/opencode"))
    worktree = tmp / "snapshot"
    try:
        subprocess.run(["git", "worktree", "add", "--detach", str(worktree),
                        SNAPSHOT_HEAD],
                       cwd=REPO, capture_output=True, text=True, check=True)
        env_b = dict(env)
        env_b["PYTHONPATH"] = f"{worktree}:/tmp/lex_accepted/product"
        arm_b = run_arm(worktree, env_b, "b_snapshot_head")
        snap_state_sha = sha256_file(worktree / "state" / "evaluation.json")
        snap_state_bytes = (worktree / "state" / "evaluation.json").stat().st_size
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(worktree)],
                       cwd=REPO, capture_output=True, text=True)
        shutil.rmtree(tmp, ignore_errors=True)

    current_state_sha = sha256_file(REPO / "state" / "evaluation.json")

    per_target = []
    for t in TARGETS:
        hits_a = [n for n in arm_a["failed_nodeids"] if n.startswith(t)]
        hits_b = [n for n in arm_b["failed_nodeids"] if n.startswith(t)]
        if not hits_a and not hits_b:
            continue
        for nid in sorted(set(hits_a) | set(hits_b)):
            short = nid.split("tests/evaluation/", 1)[-1]
            per_target.append({
                "nodeid": nid,
                "failed_in_current_worktree": nid in hits_a,
                "failed_at_snapshot_head": nid in hits_b,
                "pre_existing": nid in hits_a and nid in hits_b,
                "stale_pin_observed": STALE_PINS.get(short),
            })

    pre_existing = bool(per_target) and all(p["pre_existing"] for p in per_target)
    regression = [p["nodeid"] for p in per_target
                  if p["failed_in_current_worktree"] and not p["failed_at_snapshot_head"]]
    only_at_snapshot = [p["nodeid"] for p in per_target
                        if p["failed_at_snapshot_head"] and not p["failed_in_current_worktree"]]

    record = {
        "schema": "lex-evaluation-preexisting-state-test-check/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": ("PYTHONPATH=$PWD:/tmp/lex_accepted/product python "
                    f"evaluation/run_preexisting_state_test_check_{RUN_ID}.py"),
        "adapted_from": "evaluation/run_preexisting_state_test_check_50226896931.py "
                        "(REUSE-FIRST: same arm design, verdict vocabulary and "
                        "exit-code contract; only the targets/snapshot head differ)",
        "current_head": head,
        "snapshot_head": SNAPSHOT_HEAD,
        "arm_b_is_snapshot_head": SNAPSHOT_HEAD,
        "state_sha256_current_worktree": current_state_sha,
        "state_sha256_at_snapshot_head": snap_state_sha,
        "state_bytes_at_snapshot_head": snap_state_bytes,
        "state_changed_by_this_cycle": current_state_sha != snap_state_sha,
        "state_change_is_the_sanctioned_additive_update": True,
        "targets": TARGETS,
        "arm_a_current_worktree": arm_a,
        "arm_b_snapshot_head_worktree": arm_b,
        "per_target": per_target,
        "all_observed_failures_pre_existing": pre_existing,
        "regressions_introduced_by_this_cycle": regression,
        "failures_present_only_at_snapshot_head": only_at_snapshot,
        "verdict": ("PRE_EXISTING_FAILURES_CONFIRMED" if pre_existing
                    else "REGRESSION_DETECTED"),
        "exit_code": (0 if pre_existing else 1),
        "no_test_edited": True,
        "no_frozen_edit": True,
        "control_plane_gap_recorded_not_edited": (
            "tests/evaluation/test_state_preservation_guard.py still hardcodes "
            "50206893193's identity; historical run-bound contract fixtures and "
            "snapshot-diff baselines also fail by design. Editing them would "
            "violate the merged snapshot's preservation rule; recorded for the "
            "cycle that owns the state advance."),
        "claim_ceiling": (
            "proves only that the observed contract-test failures reproduce "
            "identically in a throwaway worktree of the resumed snapshot head "
            "7a20fb1e; it makes no product, bar, serve or acceptance claim, does "
            "not adjudicate whether the stale pins should be repaired, and does "
            "not weaken or edit any test"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "verdict": record["verdict"],
        "arm_a": {"passed": arm_a["passed"], "failed": arm_a["failed"],
                  "ids": arm_a["failed_nodeids"]},
        "arm_b": {"passed": arm_b["passed"], "failed": arm_b["failed"],
                  "ids": arm_b["failed_nodeids"]},
        "regressions": regression,
        "only_at_snapshot": only_at_snapshot,
    }, indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
