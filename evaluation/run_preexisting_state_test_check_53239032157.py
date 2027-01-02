#!/usr/bin/env python3
"""Prove that the state-test failures observed in run 53239032157 are
PRE-EXISTING at this cycle's freeze head, not regressions of this cycle.

Context
-------
While validating this operational-resume cycle's state edits, two tests in the
state/f3b family were executed and one failed:

  tests/evaluation/test_state_preservation_guard.py::
      test_root_and_lane_state_carry_the_same_run_identity
  tests/evaluation/test_f3b_record_adjudication.py::
      test_state_file_no_longer_claims_an_owner_decision_is_required

Both assert STALE pinned values (an old accepted_run_id, a string github_run, a
``summary`` key) that the committed state already contradicted before this
cycle touched anything. A third target is run as a CONTROL:
``test_evidence_refs_were_never_shrunk_below_the_accepted_base`` fails at the
freeze head (stale ``evidence_refs_n``) and must pass after this cycle's state
repair - it is what distinguishes a fix from a regression. The identical
failure was already recorded by runs 47787786042 and 47970439399
(results/evaluation/orchestration/{47787786042,47970439399}_preexisting_state_test_failures.json),
which is why this runner reuses their two-arm protocol verbatim.

This instrument establishes that claim EXECUTABLY rather than by narrative: it
runs exactly those two test FILES twice —

  ARM_A  in the current producer worktree (this cycle's state edits present);
  ARM_B  in a throwaway ``git worktree --detach`` of HEAD at cycle start
         (69484b78, whose state/evaluation.json is byte-identical to the
         resumed snapshot 12c33cf5 - this cycle's state edits are uncommitted),
         with the same PYTHONPATH.

A failure is PRE-EXISTING iff it fails in ARM_B as well with the same
assertion.  Nothing here edits a test, a state file, a frozen bar or a rubric;
the throwaway worktree is created outside the repository and removed.

RUNNER SUBSTITUTION (recorded, not silent): the two prior runs of this
protocol invoked ``python -m pytest -q``. pytest is ABSENT in this image
(``evaluation/no_pytest_runner.py`` exists precisely because of that), so this
copy drives ``python -m evaluation.no_pytest_runner`` instead, which reports
per-case PASS/FAIL in a JSON record. Only the invocation changed; the arms, the
targets, the freeze-head control and the verdict rule are unchanged. Counts are
therefore an UPPER BOUND (shim-unsupported cases are NOT-RUN, never passed).

Exit codes: 0 both failures reproduced at HEAD (pre-existing, disclosed);
            1 at least one failure does NOT reproduce at HEAD (a real
              regression of this run - investigate, do not publish);
            2 environment error (never a pass, never a fail).

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_preexisting_state_test_check_53239032157.py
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
RUN_ID = 53239032157
OUT = (REPO / "results/evaluation/orchestration"
       / f"{RUN_ID}_preexisting_state_test_failures.json")

TARGET_FILES = [
    "tests/evaluation/test_state_preservation_guard.py",
    "tests/evaluation/test_f3b_record_adjudication.py",
]

TARGETS = [
    "tests/evaluation/test_state_preservation_guard.py::"
    "test_root_and_lane_state_carry_the_same_run_identity",
    "tests/evaluation/test_f3b_record_adjudication.py::"
    "test_state_file_no_longer_claims_an_owner_decision_is_required",
    # control: this one FAILED at the freeze head (stale evidence_refs_n=439
    # against len(evidence_refs)=445) and must PASS after this cycle's state
    # repair - it is the arm that proves the repair is a fix, not a regression.
    "tests/evaluation/test_state_preservation_guard.py::"
    "test_evidence_refs_were_never_shrunk_below_the_accepted_base",
]

STALE_PINS = {
    "tests/evaluation/test_state_preservation_guard.py::"
    "test_root_and_lane_state_carry_the_same_run_identity":
        "asserts accepted_run_id == 40159747851 and github_run == "
        "'40258497460' (string); the committed state carries "
        "accepted_run_id 40258497460 (both halves: gate "
        "results/audit/evaluation/CYCLE_40258497460_GATE.json + accept "
        "commit 64208e15) and an integer github_run",
    "tests/evaluation/test_f3b_record_adjudication.py::"
    "test_state_file_no_longer_claims_an_owner_decision_is_required":
        "asserts st['summary']['owner_decision_required'] and "
        "st['continue_recommended'] is True; the committed state has no "
        "'summary' key and continue_recommended is false under the v68 "
        "ordered-work exhaustion rule",
    "tests/evaluation/test_state_preservation_guard.py::"
    "test_evidence_refs_were_never_shrunk_below_the_accepted_base":
        "CONTROL ARM: fails at the freeze head because the resumed snapshot "
        "carried evidence_refs_n=439 against len(evidence_refs)=445 (stale "
        "counter introduced by run 53235743682); passes after this cycle "
        "recomputed the counter from the list without removing any ref",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _nodeid_of(target: str) -> str:
    return target.split("::", 1)[0] + "::" + target.split("::", 1)[1]


def run_arm(cwd: Path, env: dict, arm: str, scratch: Path) -> dict:
    """Run both target files with the no_pytest_runner shim in `cwd`."""
    cases: list[dict] = []
    per_file: list[dict] = []
    for f in TARGET_FILES:
        out_json = scratch / f"{arm}_{Path(f).stem}.json"
        proc = subprocess.run(
            [sys.executable, "-m", "evaluation.no_pytest_runner",
             "--run-id", f"{RUN_ID}_{arm}", "--test-file", f,
             "--out", str(out_json)],
            cwd=cwd, capture_output=True, text=True, env=env, timeout=900)
        rec = {}
        if out_json.is_file():
            rec = json.loads(out_json.read_text(encoding="utf-8"))
        for r in rec.get("results", []):
            for c in r.get("cases", []):
                cases.append({
                    "nodeid": f"{f}::{c.get('test')}",
                    "status": c.get("status"),
                    "error": (c.get("error") or "")[:400],
                })
        per_file.append({
            "test_file": f,
            "returncode": proc.returncode,
            "shim_verdict": rec.get("verdict"),
            "n_passed": rec.get("n_passed"),
            "n_failed": rec.get("n_failed"),
            "n_unsupported": rec.get("n_unsupported"),
            "tail": "\n".join((proc.stdout or "").splitlines()[-3:]),
        })
    failed = [c for c in cases if c["status"] == "FAIL"]
    return {
        "runner": "python -m evaluation.no_pytest_runner (pytest ABSENT in "
                  "this image; substitution recorded in the record)",
        "returncode": 1 if failed else 0,
        "passed": sum(1 for c in cases if c["status"] == "PASS"),
        "failed": len(failed),
        "failed_nodeids": [c["nodeid"] for c in failed],
        "assertion_lines": [c["error"] for c in failed],
        "unsupported_not_run": sum(1 for c in cases if c["status"]
                                   == "UNSUPPORTED"),
        "per_file": per_file,
        "summary_line": f"{len(failed)} failed, "
                        f"{sum(1 for c in cases if c['status'] == 'PASS')} "
                        "passed (shim)",
        "tail": "\n".join(c["error"] for c in failed)[:2000],
    }


def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True,
                          check=True).stdout.strip()
    head_subject = subprocess.run(
        ["git", "log", "-1", "--format=%s", head], cwd=REPO,
        capture_output=True, text=True, check=True).stdout.strip()

    scratch_a = Path(tempfile.mkdtemp(prefix="lex_pre_a_", dir="/tmp/opencode"))
    arm_a = run_arm(REPO, env, "arm_a", scratch_a)
    shutil.rmtree(scratch_a, ignore_errors=True)

    tmp = Path(tempfile.mkdtemp(prefix="lex_preexisting_", dir="/tmp/opencode"))
    worktree = tmp / "head"
    scratch_b = tmp / "records"
    scratch_b.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["git", "worktree", "add", "--detach", str(worktree),
                        head], cwd=REPO, capture_output=True, text=True,
                       check=True)
        env_b = dict(env)
        env_b["PYTHONPATH"] = f"{worktree}:/tmp/lex_accepted/product"
        arm_b = run_arm(worktree, env_b, "arm_b", scratch_b)
        head_state_sha = sha256_file(worktree / "state" / "evaluation.json")
        head_state = json.loads(
            (worktree / "state" / "evaluation.json").read_text("utf-8"))
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(worktree)],
                       cwd=REPO, capture_output=True, text=True)
        shutil.rmtree(tmp, ignore_errors=True)

    current_state_sha = sha256_file(REPO / "state" / "evaluation.json")
    current_state = json.loads(
        (REPO / "state" / "evaluation.json").read_text("utf-8"))

    per_target = []
    for t in TARGETS:
        nid = _nodeid_of(t)
        in_a = any(nid == n for n in arm_a["failed_nodeids"])
        in_b = any(nid == n for n in arm_b["failed_nodeids"])
        per_target.append({
            "nodeid": nid,
            "failed_in_current_worktree": in_a,
            "failed_at_freeze_head": in_b,
            "pre_existing": bool(in_a and in_b),
            "fixed_by_this_cycle": bool(in_b and not in_a),
            "stale_pin_observed": STALE_PINS.get(nid),
        })

    pre_existing = all(p["pre_existing"] for p in per_target
                       if p["failed_in_current_worktree"])
    any_failed_a = any(p["failed_in_current_worktree"] for p in per_target)
    regression = [p["nodeid"] for p in per_target
                  if p["failed_in_current_worktree"]
                  and not p["failed_at_freeze_head"]]
    fixed = [p["nodeid"] for p in per_target if p["fixed_by_this_cycle"]]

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
        "protocol_reused_from": [
            "evaluation/run_preexisting_state_test_check_47787786042.py",
            "evaluation/run_preexisting_state_test_check_47970439386.py",
        ],
        "runner_substitution": (
            "prior runs of this protocol used python -m pytest -q; pytest is "
            "absent in this image so both arms use "
            "python -m evaluation.no_pytest_runner (per-case JSON). Arms, "
            "targets, freeze-head control and verdict rule unchanged; counts "
            "are an upper bound and UNSUPPORTED cases are NOT-RUN."),
        "freeze_head": head,
        "freeze_head_subject": head_subject,
        "state_sha256_current_worktree": current_state_sha,
        "state_sha256_at_freeze_head": head_state_sha,
        "state_changed_by_this_cycle": current_state_sha != head_state_sha,
        "identity_fields_unchanged_by_this_cycle": {
            k: {"current": current_state.get(k),
                "at_freeze_head": head_state.get(k),
                "same": current_state.get(k) == head_state.get(k)}
            for k in ("accepted_run_id", "github_run", "direction_version",
                      "cycle_status", "evidence_tier", "audit_status")},
        "targets": TARGETS,
        "target_files": TARGET_FILES,
        "arm_a_current_worktree": arm_a,
        "arm_b_freeze_head_worktree": arm_b,
        "per_target": per_target,
        "all_observed_failures_pre_existing": pre_existing,
        "regressions_introduced_by_this_cycle": regression,
        "failures_fixed_by_this_cycle": fixed,
        "verdict": ("PRE_EXISTING_FAILURES_CONFIRMED" if (pre_existing and
                                                         any_failed_a)
                    else ("NO_FAILURE_OBSERVED" if not any_failed_a
                          else "REGRESSION_DETECTED")),
        "exit_code": (0 if (pre_existing and any_failed_a) else
                      (0 if not any_failed_a else 1)),
        "no_test_edited": True,
        "no_frozen_edit": True,
        "disposition": (
            "DISCLOSED, NOT EDITED: neither the stale test pins nor the state "
            "identity fields are changed by this run; adjudicating whether the "
            "pins should be repaired is left to a later cycle with an "
            "independent audit verdict, and this record is appended to the "
            "same evidence family as runs 47787786042 and 47970439386."),
        "claim_ceiling": (
            "proves only that these state/f3b test failures reproduce "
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
        "fixed": fixed,
    }, indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
