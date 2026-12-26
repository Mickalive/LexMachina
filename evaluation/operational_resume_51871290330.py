#!/usr/bin/env python3
"""Operational-resume diagnosis for run 51871290330 (failed producer 51871153218).

Writes a deterministic diagnosis record under
results/evaluation/operational_resume/51871290330.json.  It verifies that the
current tree starts from accepted origin/lab/evaluation history (ad2568e6 is an
ancestor of HEAD), that the broken prior snapshot's out-of-scope audit artifacts
and fabricated synthetic test are absent, and that state/evaluation.json is
present and valid.  It records the prior snapshot's documented lineage and
artifact hashes; no network calls and no frozen edit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/operational_resume/51871290330.json"
ACCEPTED_TIP = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
BROKEN_SNAPSHOT = {
    "commit": "3ba4712d7813c9ded872090c59a6ab914ad6e194",
    "parent": "004b0aeb115f00b0ededa3ccfa8d852ce932d8bd",
    "parent_of_parent": "2a3f4f9770199272dec3e7a537375d6a66b36dbb",
    "tree_file_count": 55,
    "state_evaluation_json_present": False,
    "lineage_disclosure": (
        "004b0aeb -> 2a3f4f97 (main), NOT origin/lab/evaluation ad2568e6; "
        "the snapshot would have discarded accepted lab/evaluation history"),
    "out_of_scope_artifacts": {
        "reports/audit/evaluation/CYCLE_51851842877.md":
            "b199d91367e2ee26a80becef6c09a92fcc506941aedab85ef3279fffda9ad12a",
        "results/audit/evaluation/CYCLE_51851842877_GATE.json":
            "560546f01658616d6be1265e2c4fcc9b1a496073ea8ebbad82c410b3370a04c4",
        "tests/evaluation/test_smallest_ca_benchmark.py":
            "18e8a377d90017e4e44bf9e6b9104bfcf8df9c30fa178d625c31151ca69c20e2",
    },
    "fabricated_synthetic_test_disposition": (
        "quarantined and NOT carried forward as evidence: placeholder "
        "example.com decisions and fabricated defect/downgrade claims"),
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_is_ancestor(ancestor: str, head: str) -> bool:
    return subprocess.run(
        ["git", "-C", str(REPO), "merge-base", "--is-ancestor", ancestor, head],
        capture_output=True, text=True, timeout=30).returncode == 0


def git_head() -> str:
    return subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True,
        timeout=30).strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    head = git_head()
    quarantined_absent = {}
    for rel in BROKEN_SNAPSHOT["out_of_scope_artifacts"]:
        quarantined_absent[rel] = not (REPO / rel).exists()
    state_path = REPO / "state/evaluation.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    checks = {
        "accepted_tip_is_ancestor_of_current_head":
            git_is_ancestor(ACCEPTED_TIP, head),
        "quarantined_prior_paths_absent": all(quarantined_absent.values()),
        "state_evaluation_json_present": state_path.is_file(),
        "state_direction_version_68": state.get("direction_version") == 68,
        "state_cycle_status_not_initialized":
            state.get("cycle_status") not in (None, "INITIALIZED"),
        "state_evidence_refs_n_matches": (
            state.get("evidence_refs_n") == len(state.get("evidence_refs") or [])),
    }
    rec = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": "51871290330",
        "resumed_run_id": "51871153218",
        "generated_at_utc": "2026-12-26T00:42:00Z",
        "verdict": ("OPERATIONAL_RESUME_BASE_RESTORED_AND_QUARANTINE_CLEAN"
                    if all(checks.values()) else "OPERATIONAL_RESUME_CHECK_FAILED"),
        "checks": checks,
        "quarantined_prior_paths_absent": quarantined_absent,
        "accepted_base_commit": ACCEPTED_TIP,
        "prior_broken_snapshot": BROKEN_SNAPSHOT,
        "disposition": (
            "Operational resume started from accepted origin/lab/evaluation "
            "tip ad2568e6. Prior broken snapshot artifacts quarantined and not "
            "carried forward. Additive correction note published under "
            "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md; machine "
            "result results/evaluation/v68_correction_of_record/51871290330.json."),
        "network_calls": 0,
        "no_frozen_edit": True,
        "claim_ceiling": (
            "Operational-resume lineage/quarantine diagnosis only; no quality "
            "measurement, no bar movement, no serve verdict, no admission claim."),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"verdict": rec["verdict"], "checks": checks,
                      "out": str(out)}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
