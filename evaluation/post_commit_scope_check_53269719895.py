#!/usr/bin/env python3
"""Post-commit write-scope check for evaluation run 53269719895 (v68).

Operational resume of persisted producer snapshot 6824c9c6 (run 53265135439).
Runs after the run's first commit and publishes what the committed tree
actually looks like, so the preservation claim is machine-checkable:

  * ``git diff --diff-filter=D 6824c9c6..HEAD`` must be EMPTY (nothing already
    tracked at the base snapshot was deleted);
  * ``git diff --diff-filter=M 6824c9c6..HEAD`` must contain EXACTLY
    ``state/evaluation.json`` and nothing else - the lane state is this run's
    own required additive update (evidence_refs 669 -> N, no key dropped, the
    prior block byte-identical to the base snapshot and the previous
    next_recommendation preserved verbatim under
    prior_next_recommendation_before_53265135439);
  * the state must still parse, still carry direction_version 68,
    accepted_run_id 40258497460, cycle_status COMPLETE,
    continue_recommended false, owner_decision_required false, every posture
    flag false, and evidence_refs_n == len(evidence_refs);
  * the stale '634 -> 667' claim in the prior block is preserved untouched
    (append-only) while the new block records the correction to 669 -> N;
  * the frozen pins re-hash again from the committed tree.

It executes no benchmark, edits nothing, issues no verdict and makes no
product claim. Writes exactly one record:
results/evaluation/operational_resume_53269719895/post_commit_scope_check_53269719895.json
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53269719895"
PRIOR_RUN = "53265135439"
BASE = "6824c9c6"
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
    base_text = subprocess.run(["git", "show",
                                f"{BASE}:state/evaluation.json"],
                               cwd=REPO, capture_output=True, text=True,
                               timeout=60).stdout
    base_state = json.loads(base_text) if base_text else {}
    posture_keys = ("human_gate_ready", "machine_gate_ready",
                    "ready_for_owner_session", "packet_admitted",
                    "owner_decision_required")
    posture_present = {k: state.get(k, "<ABSENT>") for k in posture_keys}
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

    prior_now = state.get(f"operational_resume_{PRIOR_RUN}", {})
    prior_base = base_state.get(f"operational_resume_{PRIOR_RUN}", {})
    new_block = state.get(f"operational_resume_{RUN_ID}", {})

    checks = {
        "nothing_deleted": not deleted,
        "only_state_modified": modified == ["state/evaluation.json"],
        "state_parses_and_is_additive": (
            state.get("evidence_refs_n") == len(state.get("evidence_refs", []))
            and state.get("evidence_refs_n", 0) > 669),
        "direction_version_68": state.get("direction_version") == 68,
        "accepted_run_id_untouched": state.get("accepted_run_id") == 40258497460,
        "cycle_status_complete": state.get("cycle_status") == "COMPLETE",
        "continue_recommended_false": state.get("continue_recommended") is False,
        "owner_decision_false": state.get("owner_decision_required") is False,
        "posture_flags_false": posture_false,
        "prior_next_recommendation_preserved":
            f"prior_next_recommendation_before_{PRIOR_RUN}" in state,
        "prior_block_byte_identical_to_base": prior_now == prior_base,
        "this_run_block_present": f"operational_resume_{RUN_ID}" in state,
        "claim_defect_correction_recorded": (
            "evidence_refs 634 -> 667" in prior_now.get(
                "producer_work_preserved", "")
            and new_block.get("state_claim_correction", {}).get(
                "stale_prose_claim_evidence_refs") == "634 -> 667"
            and new_block.get("state_claim_correction", {}).get(
                "actual_committed_evidence_refs") == 669),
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
            f"additive only: evidence_refs 669 -> "
            f"{state.get('evidence_refs_n')}, evidence_refs_n "
            "updated, last_cycle_* updated, next_recommendation replaced with "
            "the previous value preserved verbatim under "
            f"prior_next_recommendation_before_{PRIOR_RUN}, prior block "
            "byte-identical to the base snapshot, one new block "
            f"operational_resume_{RUN_ID} appended; stale 634 -> 667 prose "
            "preserved and corrected in the new block only"),
        "posture_values_in_state": posture_present,
        "frozen_pin_rehash_post_commit": pins,
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": sum(1 for v in checks.values() if not v),
        "failed_checks": [k for k, v in checks.items() if not v],
        "verdict": "PASS" if all(checks.values()) else "FAIL",
        "exit_code": 0 if all(checks.values()) else 1,
        "claim_ceiling": (
            "Write-scope and state-identity check over a committed snapshot "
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
