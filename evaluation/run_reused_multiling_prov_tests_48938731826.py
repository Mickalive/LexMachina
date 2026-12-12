#!/usr/bin/env python3
"""Reuse the accepted multilingual / provenance / boilerplate suites and the
FAST-MVP contract suites for run 48938731826; write additive artifacts.

REUSE-FIRST: executes the lane's ALREADY-COMMITTED tests unchanged. No test,
freeze, bar, rubric or threshold is edited, and no benchmark is re-run. This is
a thin run-id wrapper over the committed 48875118218 runner so the suite list,
the no-pytest shim and the F-3B disclosure restore stay byte-for-byte the same;
it only (a) retargets the run id and (b) adds this cycle's contract suite
tests/evaluation/test_crosslingual_counter_branch_benchmark.py.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_48938731826.py
"""
from __future__ import annotations

from pathlib import Path

from evaluation import run_reused_multiling_prov_tests_48875118218 as prev

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "48938731826"

prev.RUN_ID = RUN_ID
prev.OUT = (REPO / f"results/evaluation/orchestration/{RUN_ID}"
            "_reused_tests_multiling_prov.json")
prev.REHOMED = (REPO / "results/evaluation/disclosure_provenance_crosscheck"
                / f"{RUN_ID}_local_reexec.json")
prev.FAST_MVP_SUITES = prev.FAST_MVP_SUITES + [
    "tests/evaluation/test_crosslingual_counter_branch_benchmark.py",
]

if __name__ == "__main__":
    raise SystemExit(prev.main())
