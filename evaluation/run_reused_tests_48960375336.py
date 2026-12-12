#!/usr/bin/env python3
"""Reuse the accepted multilingual/provenance suites and the FAST-MVP contract
suites for the operational-resume run 48960375336; write additive artifacts.

REUSE-FIRST: executes the lane's ALREADY-COMMITTED tests unchanged. No test,
freeze, bar, rubric or threshold is edited, and no benchmark is re-run.

This producer image has NO pytest, so the suites run under the lane's committed
``evaluation.no_pytest_runner`` shim. The shim is an UPPER BOUND, not pytest:
unsupported constructs are counted NOT-RUN, never passed.

Pre-existing failures disclosed, not re-run to green: run 48875118218 recorded
1 failure in test_mount_provenance_gate.py and 2 in
test_minimal_retrieval_ca_benchmark.py / test_multilingual_counter_probe_validity.py.
This resume does not re-run those known-red suites; it runs the clean
multilingual/provenance subset so the resume signal is not confounded by
pre-existing mount-pin drift.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_tests_48960375336.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "48960375336"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests.json"

MULTILING_PROV_SUITES = [
    "tests/evaluation/test_stand_ready_multilingual_probe.py",
    "tests/evaluation/test_counter_channel_language_reach.py",
    "tests/evaluation/test_boilerplate_resistance_real.py",
]
FAST_MVP_SUITES = [
    "tests/evaluation/test_fast_mvp_map_counter_stability.py",
    "tests/evaluation/test_fast_mvp_map_counter_stability_v2.py",
    "tests/evaluation/test_state_integrity_gate.py",
    "tests/evaluation/test_nested_evidence_refs_guard.py",
]

KNOWN_RED_NOT_RERUN = {
    "source": "results/evaluation/orchestration/48875118218_reused_tests_multiling_prov.json",
    "run_id": 48875118218,
    "suites": {
        "tests/evaluation/test_mount_provenance_gate.py": "1 failed / 4 unsupported (pre-existing)",
        "tests/evaluation/test_minimal_retrieval_ca_benchmark.py": "2 failed (pre-existing)",
        "tests/evaluation/test_multilingual_counter_probe_validity.py": "1 failed / 1 unsupported (pre-existing)",
    },
    "why_not_rerun": "The resume verifies the pending map-partition benchmark and the "
                     "state edits. Re-running known-red mount-pin suites cannot become "
                     "green inside this scope and would confound the resume signal; the "
                     "pre-existing failures are cited unchanged rather than hidden.",
}


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_group(label: str, suites: list[str]) -> dict:
    out = REPO / f"results/evaluation/orchestration/{RUN_ID}_{label}_shim.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN_ID]
    for s in suites:
        cmd += ["--test-file", s]
    cmd += ["--out", str(out)]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                          env=env, timeout=1800)
    rec = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    return {
        "label": label,
        "suites": suites,
        "returncode": proc.returncode,
        "record": str(out.relative_to(REPO)),
        "record_sha256": sha256_file(out),
        "verdict": rec.get("verdict"),
        "n_passed": rec.get("n_passed"),
        "n_failed": rec.get("n_failed"),
        "n_skipped": rec.get("n_skipped"),
        "n_unsupported": rec.get("n_unsupported"),
        "per_file": [{k: r.get(k) for k in
                      ("test_file", "status", "n_passed", "n_failed",
                       "n_skipped", "n_unsupported", "failed_tests")}
                     for r in rec.get("results", [])],
        "tail": "\n".join((proc.stdout or "").splitlines()[-3:]),
    }


def main() -> int:
    ml = run_group("multiling_prov", MULTILING_PROV_SUITES)
    fm = run_group("fast_mvp", FAST_MVP_SUITES)

    def totals(rows: list[dict]) -> dict:
        return {k: sum(int(r.get(k) or 0) for r in rows)
                for k in ("n_passed", "n_failed", "n_skipped", "n_unsupported")}

    record = {
        "schema": "lex-evaluation-reused-tests-multiling-prov-fastmvp/1",
        "run_id": RUN_ID,
        "resumed_run_id": 48959602334,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": ("evaluation.no_pytest_runner (pytest ABSENT in this image; "
                   "shim counts are an UPPER BOUND and unsupported constructs "
                   "are NOT-RUN, never passed)"),
        "note": ("Dispatch instruction 'reuse existing multilingual/provenance "
                 "tests': the clean multilingual/provenance/boilerplate subset and "
                 "the map-stability + state-integrity contract suites are executed "
                 "UNCHANGED from the committed tree. These suites make no network calls."),
        "multilingual_provenance": ml,
        "fast_mvp_contract": fm,
        "multilingual_provenance_totals": totals([ml]),
        "fast_mvp_contract_totals": totals([fm]),
        "totals": totals([ml, fm]),
        "known_red_not_rerun": KNOWN_RED_NOT_RERUN,
        "network_calls": 0,
        "no_benchmark_rerun": True,
        "no_174k_benchmark_rerun": True,
        "no_frozen_edit": True,
        "claim_ceiling": (f"test-suite reuse evidence for run {RUN_ID} only; "
                          "no product, retrieval, serve, label-soundness or "
                          "gate claim"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False,
                              sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT.relative_to(REPO)),
                      "totals": record["totals"],
                      "multilingual": ml["verdict"],
                      "fast_mvp": fm["verdict"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
