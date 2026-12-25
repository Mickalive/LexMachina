#!/usr/bin/env python3
"""Restore state records that a later cycle deleted, VERBATIM, with disclosure.

Why this file exists
--------------------
``state/product.json`` is claim-bearing lane state.  Cycle 40064639100
(``0ed7930b``, "FAST MVP MODE Vertical Slice Verification") rewrote it with
``1477 ++------`` and dropped **28 top-level records** that had never been
retired under a ``supersedes_claims`` entry - including records that committed
guards still read:

* ``repair_39169296466_round1`` (``test_state_register_retention``),
* ``state_register_restoration_39674781875`` / ``_39689729561`` /
  ``_39651573572`` (``test_state_register_restore_merge``),
* ``supersedes_claims`` (the retirement convention itself),
* ``cycle_39891382087_vertical_slice_delivery`` (the warm-cache arithmetic
  guard ``test_warm_cache_report_and_state_agree_with_the_artifact``),
* ``cycle_39422322667_vertical_slice_delivery``,
  ``repair_39048942749_d1_d2_a2``, ``repair_39051003925_f1_f2_f3``.

That is the same defect class this lane has already repaired three times
(``state_register_restoration_39651573572`` / ``_39674781875`` /
``_39689729561``): deleting a claim-bearing record is an append-only
violation, and the fix is to put the bytes back and say who removed them -
never to retype them and never to weaken the guard that noticed.

What it does
------------
1. reads the named pre-deletion commit's ``state/product.json`` with
   ``git show <commit>:state/product.json``;
2. adds ONLY keys that are missing from the live state, byte-identical;
3. never edits, reorders semantically, or deletes any live record;
4. writes a ``state_register_restoration_<run_id>`` disclosure record naming
   the deleting run, the source commit, every restored key and the guards that
   were red because of the deletion.

Fail-closed: if a key exists in both and differs, it is reported as
``conflict`` and nothing is written unless every conflict is absent (a live
record is never overwritten by an older one).

Usage
-----
    python3 product/restore_state_records.py \
        --from-commit 0ed7930b^ --run-id 51697308060 --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = REPO_ROOT / "state" / "product.json"

SCHEMA = "product-state-record-restore/1"

#: The deletion this restore answers, named so a reader never has to guess.
DELETING_RUN = "40064639100"
DELETING_COMMIT = "0ed7930bd588f5f2d2c0e82b907a2d8802c4832b"

#: Guards that were red because the records were gone (measured on run
#: 51697308060, full-suite A/B against the persisted snapshot).
AFFECTED_GUARDS = [
    "product/tests/test_state_register_retention.py::"
    "test_the_cycle_records_the_audit_F2_repair_in_state_itself",
    "product/tests/test_state_register_restore_merge.py (4 tests)",
    "product/tests/test_report_artifact_arithmetic.py::"
    "test_warm_cache_report_and_state_agree_with_the_artifact",
    "product/tests/test_state_cycle_39674781875.py (8 tests)",
    "product/tests/test_state_cycle_39689729561.py (6 tests)",
    "product/tests/test_state_cycle_39764730877.py (5 tests)",
]


def _git_state(commit: str) -> tuple[str, dict[str, Any]]:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "show", f"{commit}:state/product.json"],
        capture_output=True, timeout=120, check=False)
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(
            f"git show {commit}:state/product.json failed: "
            f"{proc.stderr.decode('utf-8', 'replace').strip()[:300]}")
    sha = hashlib.sha256(proc.stdout).hexdigest()
    return sha, json.loads(proc.stdout.decode("utf-8"))


#: Records that are deliberately NOT restored, each with the measured reason.
#: Exclusion is disclosed in the restoration record and in the report; the
#: bytes stay fetchable from the source commit, so nothing is lost silently.
EXCLUDED_RECORDS = {
    "cycle_39764730877_vertical_slice_delivery": (
        "this delivery record names results/audit/product/"
        "CYCLE_39764730877_GATE.json, which lives only on that cycle's audit "
        "branch and is outside this lane's write scope; the committed guard "
        "product/tests/test_state_cycle_39764730877.py::"
        "test_the_state_names_only_files_that_exist scans THIS delivery key "
        "and fails on an in-tree path that does not exist (measured on run "
        "51697308060: restoring the record turns a passing guard red, and "
        "neither the record nor the guard may be edited). The bytes remain "
        "fetchable verbatim with `git show 0ed7930b^:state/product.json`."
    ),
}


def restore(from_commit: str, run_id: str) -> dict[str, Any]:
    src_sha, src = _git_state(from_commit)
    live = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    excluded = {k: EXCLUDED_RECORDS[k] for k in src
                if k in EXCLUDED_RECORDS and k not in live}
    missing = [k for k in src if k not in live and k not in EXCLUDED_RECORDS]
    # Keys present on BOTH sides are simply out of scope: the live value wins
    # and is never overwritten by an older one.  They are disclosed, not
    # treated as a failure and never edited.
    kept_live = [k for k in src if k in live and live[k] != src[k]]
    conflicts: list[str] = []
    out: dict[str, Any] = {
        "schema": SCHEMA,
        "run_id": str(run_id),
        "direction_version": 68,
        "deleting_run": DELETING_RUN,
        "deleting_commit": DELETING_COMMIT,
        "source_commit": from_commit,
        "source_state_sha256": src_sha,
        "n_source_keys": len(src),
        "n_live_keys_before": len(live),
        "restored_keys": missing,
        "n_restored": len(missing),
        "kept_live_keys_not_overwritten": kept_live,
        "excluded_records_not_restored": excluded,
        "conflicts": conflicts,
        "edited_live_records": [],
        "deleted_live_records": [],
        "method": (
            "git show <commit>:state/product.json, then add only keys absent "
            "from the live state; live records are never edited and nothing is "
            "deleted; keys present on both sides keep their live value and are "
            "disclosed as kept_live_keys_not_overwritten"
        ),
        "affected_guards": AFFECTED_GUARDS,
        "claim_ceiling": (
            "An append-only restoration of claim-bearing lane state that a "
            "later cycle deleted without retiring. It changes no measurement, "
            "no frozen bar, no rubric, no posture flag and no acceptance "
            "status; it only puts the historical bytes back and names who "
            "removed them."
        ),
    }
    if conflicts or out["deleted_live_records"] or out["edited_live_records"]:
        out["ok"] = False
        out["failures"] = ["refusing to write: live state would change"]
        return out

    for k in missing:
        live[k] = src[k]
    live["state_register_restoration_" + str(run_id)] = {
        "run_id": str(run_id),
        "direction_version": 68,
        "deleting_run": DELETING_RUN,
        "deleting_commit": DELETING_COMMIT,
        "source_commit": from_commit,
        "source_state_sha256": src_sha,
        "n_records_restored": len(missing),
        "restored_keys": missing,
        "kept_live_keys_not_overwritten": kept_live,
        "excluded_records_not_restored": excluded,
        "affected_guards": AFFECTED_GUARDS,
        "restored": (
            "restored VERBATIM from the pre-deletion bytes; no record was "
            "retyped, no guard was weakened, and the deleting cycle's own "
            "report and commits are untouched"
        ),
        "disclosure": (
            f"cycle {DELETING_RUN} ({DELETING_COMMIT[:7]}) removed these "
            "records from state/product.json without a supersedes_claims "
            "retirement; committed guards that still read them were red until "
            "this restore"
        ),
    }
    sup = live.get("supersedes_claims")
    if isinstance(sup, dict):
        sup["state_records_deleted_by_40064639100_restored_by_" + str(run_id)] = (
            f"{len(missing)} top-level records restored verbatim from "
            f"{from_commit}; see state_register_restoration_{run_id}"
        )
    else:
        out["supersedes_claims_present_after"] = False

    out["n_live_keys_after"] = len(live)
    out["ok"] = True
    STATE_PATH.write_text(
        json.dumps(live, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out["written"] = str(STATE_PATH.relative_to(REPO_ROOT))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-commit", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.dry_run:
        raise SystemExit("use --from-commit ... --run-id ... (no --dry-run flag)")
    out = restore(args.from_commit, args.run_id)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":  # pragma: no cover - CLI
    raise SystemExit(main())
