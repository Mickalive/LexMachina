#!/usr/bin/env python3
"""Thin reuse wrapper: execute the lane's already-committed multilingual /
provenance / boilerplate suites and FAST-MVP contract suites for run
48891062356.

REUSE-FIRST: no test, bar, rubric or threshold is edited and no benchmark is
re-run. The selection logic, the no-pytest shim invocation and the F-3B
disclosure-clobber restore are taken UNCHANGED from the committed runner
``evaluation/run_reused_multiling_prov_tests_48875118218.py``; only the run id
and its derived output paths are rebound, so this is a run-id wrapper, not a
second implementation.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_48891062356.py
"""
from __future__ import annotations

import importlib

import evaluation.run_reused_multiling_prov_tests_48875118218 as base

RUN_ID = "48891062356"


def main() -> int:
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    base.RUN_ID = RUN_ID
    base.OUT = repo / (
        f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json")
    base.REHOMED = repo / (
        "results/evaluation/disclosure_provenance_crosscheck/"
        f"{RUN_ID}_local_reexec.json")
    return base.main()


if __name__ == "__main__":
    raise SystemExit(main())
