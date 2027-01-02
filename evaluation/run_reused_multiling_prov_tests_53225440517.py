#!/usr/bin/env python3
"""Reuse the accepted multilingual / provenance / boilerplate suites and the
FAST-MVP contract suites for operational-resume run 53225440517.

Adapted from evaluation/run_reused_multiling_prov_tests_50370939399.py under
the same append-only contract: executes already-committed tests unchanged,
writes only run-53225440517 artifacts, and restores the disclosure-crosscheck
side-effect file to its committed bytes before re-homing the re-exec output.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_53225440517.py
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
RUN_ID = "53225440517"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"

MULTILING_PROV_SUITES = [
    "tests/evaluation/test_stand_ready_multilingual_probe.py",
    "tests/evaluation/test_counter_channel_language_reach.py",
    "tests/evaluation/test_disclosure_provenance_crosscheck.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_boilerplate_resistance_real.py",
]
FAST_MVP_SUITES = [
    "tests/evaluation/test_minimal_retrieval_ca_benchmark.py",
    "tests/evaluation/test_counter_evidence_quality_benchmark.py",
    "tests/evaluation/test_post_repair_family_ca_falsifier.py",
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_v68_item2_precondition_gate.py",
    "tests/evaluation/test_v68_item2_precondition_gate_50370939399.py",
    "tests/evaluation/test_operational_resume_53225440517.py",
]

CLOBBERED = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
             "test_local_reexec.json")
REHOMED = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
           f"{RUN_ID}_local_reexec.json")


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_group(label: str, suites: list[str]) -> dict:
    out = REPO / f"results/evaluation/orchestration/{RUN_ID}_{label}_pytest_shim.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:/tmp/lex_accepted/product"
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner",
           "--run-id", RUN_ID]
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
    committed_sha = sha256_file(CLOBBERED)
    committed_bytes = CLOBBERED.read_bytes() if CLOBBERED.is_file() else b""

    ml = run_group("multiling_prov", MULTILING_PROV_SUITES)

    restore_note = None
    if CLOBBERED.is_file() and committed_bytes:
        REHOMED.write_bytes(CLOBBERED.read_bytes())
        CLOBBERED.write_bytes(committed_bytes)
        restored_sha = sha256_file(CLOBBERED)
        restore_note = {
            "historical_file": str(CLOBBERED.relative_to(REPO)),
            "committed_sha256": committed_sha,
            "restored_sha256": restored_sha,
            "restored_to_committed_bytes": restored_sha == committed_sha,
            "re_homed_artifact": str(REHOMED.relative_to(REPO)),
            "re_homed_artifact_sha256": sha256_file(REHOMED),
            "rule": ("F-3B append-only: a later re-execution is re-homed under "
                     "the current run id, never written in place over the "
                     "committed record"),
        }

    fm = run_group("fast_mvp", FAST_MVP_SUITES)

    def totals(rows: list[dict]) -> dict:
        return {k: sum(int(r.get(k) or 0) for r in rows)
                for k in ("n_passed", "n_failed", "n_skipped", "n_unsupported")}

    record = {
        "schema": "lex-evaluation-reused-tests-multiling-prov-fastmvp/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": ("evaluation.no_pytest_runner (pytest ABSENT in this image; "
                   "shim counts are an UPPER BOUND and unsupported constructs "
                   "are NOT-RUN, never passed)"),
        "note": ("Reuse the committed multilingual/provenance/FAST-MVP suites "
                 "UNCHANGED; includes the new operational-resume contract test. "
                 "Known pre-existing failures are preserved and disclosed."),
        "multilingual_provenance": ml,
        "multilingual_provenance_totals": totals([ml]),
        "fast_mvp_contract": fm,
        "fast_mvp_contract_totals": totals([fm]),
        "totals": totals([ml, fm]),
        "disclosure_clobber_restore": restore_note,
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
                      "restore": restore_note}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
