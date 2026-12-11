#!/usr/bin/env python3
"""Run the accepted multilingual/provenance + state-gate suites for run
48782612654; write an additive artifact.

REUSE-FIRST: executes ALREADY-COMMITTED tests unchanged. No test, freeze, bar,
rubric or threshold is edited, and no benchmark is re-run. The one expected
failure (test_state_preservation_guard's stale accepted_run_id pin) is recorded,
not hidden.

Run: python3 evaluation/run_reused_multiling_prov_tests_48782612654.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "48782612654"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"

SUITES = [
    "tests/evaluation/test_multilingual_counter_population_audit.py",
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_fast_mvp_counter_reach_benchmark.py",
    "tests/evaluation/test_counter_channel_language_reach.py",
    "tests/evaluation/test_retrieval_gate.py",
    "tests/evaluation/test_state_integrity_gate.py",
    "tests/evaluation/test_state_preservation_guard.py",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_suite(rel: str) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", rel],
                          cwd=REPO, capture_output=True, text=True,
                          env=env, timeout=900)
    out = (proc.stdout or "") + (proc.stderr or "")
    passed = sum(int(m) for m in re.findall(r"(\d+) passed", out))
    failed = sum(int(m) for m in re.findall(r"(\d+) failed", out))
    skipped = sum(int(m) for m in re.findall(r"(\d+) skipped", out))
    errored = sum(int(m) for m in re.findall(r"(\d+) error", out))
    failed_ids = re.findall(r"^FAILED\s+(tests/\S+)", out, flags=re.M)
    return {
        "test_file": rel,
        "sha256": sha256_file(REPO / rel),
        "returncode": proc.returncode,
        "executed": passed + failed,
        "passed": passed,
        "failed": failed,
        "errored": errored,
        "skipped": skipped,
        "failed_nodeids": failed_ids,
        "summary_line": next((ln for ln in reversed(out.splitlines())
                              if "passed" in ln or "failed" in ln or
                              "error" in ln), ""),
    }


def main() -> int:
    rows = [run_suite(rel) for rel in SUITES]
    totals = {
        "executed": sum(r["executed"] for r in rows),
        "passed": sum(r["passed"] for r in rows),
        "failed": sum(r["failed"] for r in rows),
        "errored": sum(r["errored"] for r in rows),
        "skipped": sum(r["skipped"] for r in rows),
    }
    failed_ids = [nid for r in rows for nid in r["failed_nodeids"]]
    expected = {
        "tests/evaluation/test_state_preservation_guard.py::"
        "test_root_and_lane_state_carry_the_same_run_identity": {
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": "the guard pins accepted_run_id==40159747851 but the lane "
                   "state has carried the accepted run 40258497460 since the "
                   "post-repair family was accepted; this run touched no "
                   "accepted_run_id",
        },
    }
    artifact = {
        "schema": "lex-evaluation-reused-tests-multiling-prov-state/1",
        "lane": "evaluation",
        "run_id": int(RUN_ID),
        "claim_bearing_run": int(RUN_ID),
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "instrument": "evaluation/run_reused_multiling_prov_tests_48782612654.py",
        "what": "reuse-first execution of already-committed multilingual/"
                "counter-reach/retrieval-gate/state-gate suites plus the new "
                "multilingual counter-population audit contract; replaces "
                "nothing",
        "suites": rows,
        "totals": totals,
        "failures": [
            {"nodeid": nid, **expected.get(nid, {
                "expected_pre_existing": False,
                "is_regression_of_this_run": True,
            })}
            for nid in failed_ids
        ],
        "no_frozen_edit": True,
        "no_benchmark_rerun_by_reuse_runner": True,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    unexpected = [n for n in failed_ids if n not in expected]
    print(json.dumps({"out": str(OUT.relative_to(REPO)), "totals": totals,
                      "failed": failed_ids, "unexpected": unexpected},
                     indent=1))
    return 0 if not unexpected else 1


if __name__ == "__main__":
    raise SystemExit(main())
