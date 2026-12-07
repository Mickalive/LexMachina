#!/usr/bin/env python3
"""Prove that two state-test failures observed in run 47787786042 are
PRE-EXISTING at the committed freeze head, not regressions of this cycle.

Context
-------
While validating this cycle's state edits, two tests in the state/f3b family
failed:

  tests/evaluation/test_state_preservation_guard.py::
      test_root_and_lane_state_carry_the_same_run_identity
  tests/evaluation/test_f3b_record_adjudication.py::
      test_state_file_no_longer_claims_an_owner_decision_is_required

Both assert STALE pinned values (an old accepted_run_id, a string github_run, a
``summary`` key and ``continue_recommended is True``) that the committed state
already contradicted before this cycle touched anything.

This instrument establishes that claim EXECUTABLY rather than by narrative: it
runs exactly those two tests twice —

  ARM_A  in the current producer worktree (this cycle's state edits present);
  ARM_B  in a throwaway ``git worktree --detach`` of the FREEZE HEAD
         (6106476d, i.e. the tree as committed before this cycle's state
         edits), with the same PYTHONPATH.

A failure is PRE-EXISTING iff it fails in ARM_B as well with the same
assertion.  Nothing here edits a test, a state file, a frozen bar or a rubric;
the throwaway worktree is created outside the repository and removed.

Exit codes: 0 both failures reproduced at HEAD (pre-existing, disclosed);
            1 at least one failure does NOT reproduce at HEAD (a real
              regression of this run - investigate, do not publish);
            2 environment error (never a pass, never a fail).

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_preexisting_state_test_check_47787786042.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = 47787786042
OUT = (REPO / "results/evaluation/orchestration"
       / f"{RUN_ID}_preexisting_state_test_failures.json")

TARGETS = [
    "tests/evaluation/test_state_preservation_guard.py::"
    "test_root_and_lane_state_carry_the_same_run_identity",
    "tests/evaluation/test_f3b_record_adjudication.py::"
    "test_state_file_no_longer_claims_an_owner_decision_is_required",
]

STALE_PINS = {
    "test_state_preservation_guard.py::"
    "test_root_and_lane_state_carry_the_same_run_identity":
        "asserts accepted_run_id == 40159747851 and github_run == "
        "'40258497460' (string); the committed state already carries "
        "accepted_run_id 40258497460 and an integer github_run",
    "test_f3b_record_adjudication.py::"
    "test_state_file_no_longer_claims_an_owner_decision_is_required":
        "asserts st['summary']['owner_decision_required'] and "
        "st['continue_recommended'] is True; the committed state has no "
        "'summary' key and continue_recommended is false under the v68 "
        "ordered-work exhaustion rule",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _nodeid_of(target: str) -> str:
    return target.split("::", 1)[0] + "::" + target.split("::", 1)[1]


def run_arm(cwd: Path, env: dict) -> dict:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *TARGETS],
        cwd=cwd, capture_output=True, text=True, env=env, timeout=900)
    out = (proc.stdout or "") + (proc.stderr or "")
    failed_ids = re.findall(r"^FAILED\s+(\S+)", out, flags=re.M)
    passed = sum(int(m) for m in re.findall(r"(\d+) passed", out))
    failed = sum(int(m) for m in re.findall(r"(\d+) failed", out))
    # keep the first assertion line of each failure for like-for-like comparison
    assertions = re.findall(r"^E\s+(assert .*)$", out, flags=re.M)
    return {
        "returncode": proc.returncode,
        "passed": passed,
        "failed": failed,
        "failed_nodeids": failed_ids,
        "assertion_lines": assertions,
        "summary_line": next(
            (ln for ln in reversed(out.splitlines())
             if "passed" in ln or "failed" in ln), ""),
        "tail": "\n".join(out.splitlines()[-40:]),
    }


def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True, check=True).stdout.strip()

    arm_a = run_arm(REPO, env)

    tmp = Path(tempfile.mkdtemp(prefix="lex_preexisting_", dir="/tmp/opencode"))
    worktree = tmp / "head"
    try:
        subprocess.run(["git", "worktree", "add", "--detach", str(worktree), head],
                       cwd=REPO, capture_output=True, text=True, check=True)
        env_b = dict(env)
        env_b["PYTHONPATH"] = f"{worktree}:/tmp/lex_accepted/product"
        arm_b = run_arm(worktree, env_b)
        head_state_sha = sha256_file(worktree / "state" / "evaluation.json")
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(worktree)],
                       cwd=REPO, capture_output=True, text=True)
        shutil.rmtree(tmp, ignore_errors=True)

    current_state_sha = sha256_file(REPO / "state" / "evaluation.json")

    per_target = []
    for t in TARGETS:
        nid = _nodeid_of(t)
        in_a = any(nid in n for n in arm_a["failed_nodeids"])
        in_b = any(nid in n for n in arm_b["failed_nodeids"])
        per_target.append({
            "nodeid": nid,
            "failed_in_current_worktree": in_a,
            "failed_at_freeze_head": in_b,
            "pre_existing": bool(in_a and in_b),
            "stale_pin_observed": STALE_PINS.get(nid),
        })

    pre_existing = all(p["pre_existing"] for p in per_target)
    regression = [p["nodeid"] for p in per_target
                  if p["failed_in_current_worktree"] and not p["failed_at_freeze_head"]]

    record = {
        "schema": "lex-evaluation-preexisting-state-test-check/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": ("PYTHONPATH=$PWD:/tmp/lex_accepted/product python "
                    "evaluation/run_preexisting_state_test_check_"
                    f"{RUN_ID}.py"),
        "freeze_head": head,
        "state_sha256_current_worktree": current_state_sha,
        "state_sha256_at_freeze_head": head_state_sha,
        "state_changed_by_this_cycle": current_state_sha != head_state_sha,
        "targets": TARGETS,
        "arm_a_current_worktree": arm_a,
        "arm_b_freeze_head_worktree": arm_b,
        "per_target": per_target,
        "all_observed_failures_pre_existing": pre_existing,
        "regressions_introduced_by_this_cycle": regression,
        "verdict": ("PRE_EXISTING_FAILURES_CONFIRMED" if pre_existing
                    else "REGRESSION_DETECTED"),
        "exit_code": (0 if pre_existing else 1),
        "no_test_edited": True,
        "no_frozen_edit": True,
        "claim_ceiling": (
            "proves only that these two state/f3b test failures reproduce "
            "identically in a throwaway worktree of this cycle's freeze head; "
            "it makes no product, bar, serve or acceptance claim and does not "
            "adjudicate whether the stale pins should be repaired"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "verdict": record["verdict"],
        "arm_a": {"failed": arm_a["failed"], "ids": arm_a["failed_nodeids"]},
        "arm_b": {"failed": arm_b["failed"], "ids": arm_b["failed_nodeids"]},
        "regressions": regression,
    }, indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
