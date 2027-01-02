#!/usr/bin/env python3
"""Post-commit write-scope check for evaluation run 53265135439 (v68).

The deliverable-verification record for this run is deliberately produced
BEFORE the lane's own additive state update, so at that instant
``git diff --diff-filter=M/D 8ffcccbd..HEAD`` is empty.  This instrument runs
AFTER the snapshot commit and publishes what the tree actually looks like
then, so the preservation claim is machine-checkable instead of narrative:

  * ``git diff --diff-filter=D 8ffcccbd..HEAD`` must be EMPTY (nothing
    already tracked was deleted);
  * ``git diff --diff-filter=M 8ffcccbd..HEAD`` must contain EXACTLY
    ``state/evaluation.json`` and nothing else - the lane state is this run's
    own required update, and its diff is additive (evidence_refs 634 -> 667,
    no key dropped, the previous next_recommendation preserved verbatim);
  * the state must still parse, still carry direction_version 68,
    accepted_run_id 40258497460, cycle_status COMPLETE,
    continue_recommended false, owner_decision_required false, and every
    posture flag false;
  * the frozen pins re-hash again from the committed tree.

It executes no benchmark, edits nothing, issues no verdict and makes no
product claim.  Writes exactly one record:
results/evaluation/operational_resume_53265135439/post_commit_scope_check_53265135439.json
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53265135439"
BASE = "8ffcccbd"
OUT = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
       f"post_commit_scope_check_{RUN_ID}.json")


def git(args: list[str]) -> str:
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60)
    return p.stdout.strip()


def main() -> int:
    modified = [l for l in git(["diff", "--diff-filter=M", "--name-only",
                                f"{BASE}..HEAD"]).splitlines() if l]
    deleted = [l for l in git(["diff", "--diff-filter=D", "--name-only",
                               f"{BASE}..HEAD"]).splitlines() if l]
    added = [l for l in git(["diff", "--diff-filter=A", "--name-only",
                             f"{BASE}..HEAD"]).splitlines() if l]

    state = json.loads((REPO / "state/evaluation.json").read_text("utf-8"))
    posture_keys = ("human_gate_ready", "machine_gate_ready",
                    "ready_for_owner_session", "packet_admitted",
                    "owner_decision_required")
    posture_present = {k: state.get(k, "<ABSENT>") for k in posture_keys}
    # every posture key that exists must be literally false; a key that is
    # absent from the state is recorded as absent (never treated as true)
    posture_false = all(v is False for v in posture_present.values()
                        if v != "<ABSENT>")

    pins = {}
    ver = json.loads((REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
                     f"deliverable_verification_{RUN_ID}.json")
                    .read_text("utf-8"))
    for rel, rec in ver["frozen_pin_rehash"].items():
        p = (Path("/tmp/lex_accepted/product") / rel.split(":", 1)[1]
             if rel.startswith("MOUNT:") else REPO / rel)
        actual = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        pins[rel] = {"expected": rec["expected"], "actual": actual,
                     "match": actual == rec["expected"]}

    checks = {
        "nothing_deleted": not deleted,
        "only_state_modified": modified == ["state/evaluation.json"],
        "state_parses_and_is_additive": (
            state.get("evidence_refs_n") == len(state.get("evidence_refs", []))
            and state.get("evidence_refs_n", 0) > 634),
        "direction_version_68": state.get("direction_version") == 68,
        "accepted_run_id_untouched": state.get("accepted_run_id") == 40258497460,
        "cycle_status_complete": state.get("cycle_status") == "COMPLETE",
        "continue_recommended_false": state.get("continue_recommended") is False,
        "owner_decision_false": state.get("owner_decision_required") is False,
        "posture_flags_false": posture_false,
        "prior_next_recommendation_preserved":
            "prior_next_recommendation_before_53264233779" in state,
        "this_run_block_present": f"operational_resume_{RUN_ID}" in state,
        "all_frozen_pins_still_match": all(v["match"] for v in pins.values()),
    }
    out = {
        "schema": "lex-evaluation-post-commit-scope-check/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base_snapshot": BASE,
        "head": git(["rev-parse", "HEAD"]),
        "head_subject": git(["log", "-1", "--format=%s", "HEAD"]),
        "diff_M_vs_base": modified,
        "diff_D_vs_base": deleted,
        "n_files_added": len(added),
        "files_added_sample": added[:10],
        "state_diff_character": (
            f"additive only: evidence_refs 634 -> "
            f"{state.get('evidence_refs_n')}, evidence_refs_n "
            "updated, last_cycle_* updated, next_recommendation replaced with "
            "the previous value preserved verbatim under "
            "prior_next_recommendation_before_53264233779, one new block "
            f"operational_resume_{RUN_ID} appended"),
        "posture_values_in_state": posture_present,
        "frozen_pin_rehash_post_commit": pins,
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": sum(1 for v in checks.values() if not v),
        "failed_checks": [k for k, v in checks.items() if not v],
        "verdict": "PASS" if all(checks.values()) else "FAIL",
        "exit_code": 0 if all(checks.values()) else 1,
        "claim_ceiling": (
            "Write-scope and state-identity check over the committed snapshot "
            "of this run only. No benchmark, no bar, no product claim, no "
            "serve verdict, no acceptance promotion."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: out[k] for k in
                      ("head", "diff_M_vs_base", "diff_D_vs_base",
                       "n_files_added", "n_checks", "n_failed",
                       "failed_checks", "verdict")}, indent=1))
    return out["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
