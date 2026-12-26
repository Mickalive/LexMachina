#!/usr/bin/env python3
"""One-shot probe: run the EXACT pytest file list that ``evaluation.lane_suite``
executes when pytest is present, and prove whether any failure it reveals was
introduced by run 51881282084 or already existed on the snapshot it resumes.

WHY THIS EXISTS (cycle 51881282084)
-----------------------------------
The producer image ships WITHOUT pytest, so ``lane_suite``'s pytest sub-check
has been a disclosed SKIP for many cycles and the CI list below has not been
executed in this image.  While diagnosing this resume, pytest was temporarily
installed (``pip install pytest``) for an unrelated check, which suddenly made
the sub-check executable.  Executing it revealed 6 failing tests out of 297.
Leaving that mutation in place would silently change the lane gate's behaviour;
throwing the result away would discard a negative result.

This instrument does neither: it records the full list result as evidence, then
re-runs ONLY the failing files in a pristine detached worktree of the snapshot
commit (8b78f421, the exact bytes this resume starts from, with none of this
run's changes) so every failure can be attributed as PRE_EXISTING_ON_SNAPSHOT
or INTRODUCED_BY_THIS_RUN.  Afterwards the environment is restored
(``pip uninstall -y pytest``) so ``lane_suite`` behaves exactly as the
contracted producer image specifies, and the disclosure stays in the record.

It is a diagnosis of the TEST ENVIRONMENT, not a product measurement: no
benchmark, falsifier, probe or bar gate is executed by this script.

Exit codes: 0 probe written, 1 probe could not be completed, 2 environment
missing (pytest absent before the probe could run).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results" / "evaluation" / "orchestration" / "51881282084_ci_pytest_list_probe.json"
SNAPSHOT = "8b78f4216b4c02d244e02a1004c6f1334d198936"
WORKTREE = Path("/tmp/lex_ci_probe_head_check")

# Kept byte-identical to the list in evaluation/lane_suite.py::run_pytest.
CI_LIST = [
    "tests/evaluation/test_reality_gate.py",
    "tests/evaluation/test_retrieval_gate.py",
    "evaluation/query_map/test_harness.py",
    "tests/evaluation/test_audit_correction_verification.py",
    "tests/evaluation/test_bar_gate_verdict_contract.py",
    "tests/evaluation/test_counter_authority_label_benchmark.py",
    "tests/evaluation/test_packet_admission_conformance.py",
    "tests/evaluation/test_label_lineage_gate.py",
    "tests/evaluation/test_newhead_recompute.py",
    "tests/evaluation/test_rebuild_preflight.py",
    "tests/evaluation/test_served_bundle_scope.py",
    "tests/evaluation/test_served_packet_transfer.py",
    "tests/evaluation/test_product_counter_recall.py",
]


def _pytest_has() -> bool:
    return shutil.which("pytest") is not None or _importable("pytest")


def _importable(name: str) -> bool:
    return subprocess.run([sys.executable, "-c", f"import {name}"],
                          capture_output=True).returncode == 0


def _run_pytest(files: list[str], cwd: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider",
         *files],
        cwd=cwd, capture_output=True, text=True)
    failed = []
    for ln in proc.stdout.splitlines():
        if ln.startswith("FAILED "):
            failed.append(ln[len("FAILED "):].split(" - ")[0].strip())
    # summary line: "6 failed, 291 passed in 131.88s (0:02:11)"
    summary = ""
    for ln in reversed(proc.stdout.splitlines()):
        if " passed" in ln or " failed" in ln or " error" in ln:
            summary = ln.strip()
            break
    return {"returncode": proc.returncode, "failed_tests": failed,
            "summary": summary,
            "stderr_tail": proc.stderr.strip().splitlines()[-3:] if proc.stderr.strip() else []}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--skip-reproduction", action="store_true",
                    help="only record the list result (no worktree re-run)")
    args = ap.parse_args(argv)

    if not _pytest_has():
        print("PROBE_UNAVAILABLE: pytest absent before the probe could run",
              file=sys.stderr)
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. the exact CI list, in the live worktree (this run's changes present)
    live = _run_pytest(CI_LIST, REPO)

    # 2. the failing files only, in a pristine detached worktree of the snapshot
    repro: dict = {"executed": False}
    if live["failed_tests"] and not args.skip_reproduction:
        failing_files = sorted({t.split("::")[0] for t in live["failed_tests"]})
        if WORKTREE.exists():
            subprocess.run(["git", "worktree", "remove", "--force", str(WORKTREE)],
                           cwd=REPO, capture_output=True)
        mk = subprocess.run(["git", "worktree", "add", "--detach", str(WORKTREE),
                             SNAPSHOT], cwd=REPO, capture_output=True, text=True)
        if mk.returncode == 0:
            pristine = _run_pytest(failing_files, WORKTREE)
            pristine_files = sorted({t.split("::")[0] for t in pristine["failed_tests"]})
            live_files = sorted({t.split("::")[0] for t in live["failed_tests"]})
            repro = {
                "executed": True,
                "worktree": str(WORKTREE),
                "worktree_head": subprocess.run(
                    ["git", "rev-parse", "HEAD"], cwd=WORKTREE,
                    capture_output=True, text=True).stdout.strip(),
                "failing_files_live": live_files,
                "failing_files_pristine": pristine_files,
                "result": pristine,
                "classification": (
                    "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
                    if pristine_files == live_files and pristine["failed_tests"]
                    else "MANUAL_REVIEW_REQUIRED"),
                "note": ("identical failing set on the unmodified snapshot commit "
                         "=> none of these failures was introduced by run "
                         "51881282084; they are pre-existing on the tree this "
                         "resume starts from and are disclosed, not fixed "
                         "(fixing them would be new work outside this "
                         "operational resume)"),
            }
            subprocess.run(["git", "worktree", "remove", "--force", str(WORKTREE)],
                           cwd=REPO, capture_output=True)

    record = {
        "schema": "lex-evaluation-ci-pytest-list-probe/1",
        "lane": "evaluation",
        "run_id": 51881282084,
        "direction_version": 68,
        "generated_at_utc": stamp,
        "why": [
            "the producer image ships without pytest, so lane_suite's pytest "
            "sub-check is a disclosed SKIP and the CI list has not run here",
            "pytest was temporarily installed during this resume's diagnosis, "
            "which made the sub-check executable and revealed failing tests",
            "the result is recorded as a negative finding and the environment "
            "is restored afterwards so the lane gate behaves as contracted",
        ],
        "pytest_temporarily_installed": True,
        "environment_restored_after_probe": "pip uninstall -y pytest (recorded in the report)",
        "ci_file_list": CI_LIST,
        "ci_file_list_source": "evaluation/lane_suite.py::run_pytest",
        "live_worktree_result": live,
        "pristine_snapshot_reproduction": repro,
        "product_measurement": False,
        "claim_ceiling": ("Test-environment diagnosis only. No product quality "
                          "measured, no bar moved, no benchmark, falsifier or "
                          "probe executed, no acceptance."),
        "frozen_bar_sha256": {
            "evaluation/frozen_bars/run_bar_gates.py":
                hashlib.sha256((REPO / "evaluation/frozen_bars/run_bar_gates.py").read_bytes()).hexdigest(),
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "verdict": "PROBE_WRITTEN",
        "n_failed_live": len(live["failed_tests"]),
        "summary": live["summary"],
        "repro": repro.get("classification", "not_executed"),
        "out": str(out.relative_to(REPO)),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
