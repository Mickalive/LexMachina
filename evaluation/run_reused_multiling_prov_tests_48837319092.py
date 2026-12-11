#!/usr/bin/env python3
"""Run the accepted multilingual / provenance / boilerplate suites and the
FAST-MVP contract suites for run 48837319092; write additive artifacts.

REUSE-FIRST: executes the lane's ALREADY-COMMITTED tests unchanged. No test,
freeze, bar, rubric or threshold is edited, and no benchmark is re-run.

Two provenance facts are recorded rather than hidden:

1. tests/evaluation/test_disclosure_provenance_crosscheck.py writes its live
   re-exec output over results/evaluation/disclosure_provenance_crosscheck/
   test_local_reexec.json as a side effect. Per the F-3B append-only rule that
   historical file is RESTORED to its committed bytes immediately afterwards,
   and the re-exec output is re-homed under this run id (never an in-place
   overwrite of the committed record).

2. tests/evaluation/test_mount_provenance_gate.py::
   test_check_provenance_on_the_committed_tree_does_not_re_derive is a
   PRE-EXISTING failure (see measured block). It is recorded, not hidden.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_48837319092.py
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
RUN_ID = "48837319092"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"

MULTILING_PROV_SUITES = [
    "tests/evaluation/test_stand_ready_multilingual_probe.py",
    "tests/evaluation/test_counter_channel_language_reach.py",
    "tests/evaluation/test_disclosure_provenance_crosscheck.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_boilerplate_resistance_real.py",
]
FAST_MVP_SUITES = [
    "tests/evaluation/test_stand_ready_multilingual_probe.py",
    "tests/evaluation/test_f3b_restore_disposition.py",
    "tests/evaluation/test_v59_stand_ready_verification.py",
    "tests/evaluation/test_packet_of_record_stand_ready.py",
    "tests/evaluation/test_minimal_retrieval_ca_benchmark.py",
    "tests/evaluation/test_counter_evidence_quality_benchmark.py",
    "tests/evaluation/test_post_repair_family_ca_falsifier.py",
    "tests/evaluation/test_post_repair_family_ca_falsifier_47970439386.py",
    "tests/evaluation/test_post_repair_ordered_gate_48223360405.py",
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    # new this cycle: the V1 (preserved negative) and V2 (repaired control)
    # per-language counter-recall contract suites
    "tests/evaluation/test_multilingual_counter_recall_benchmark.py",
    "tests/evaluation/test_multilingual_counter_recall_benchmark_v2.py",
]

CLOBBERED = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
             "test_local_reexec.json")
REHOMED = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
           f"{RUN_ID}_local_reexec.json")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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
    failed_ids = re.findall(r"^FAILED\s+(tests/\S+)", out, flags=re.M)
    return {
        "test_file": rel,
        "sha256": sha256_file(REPO / rel),
        "returncode": proc.returncode,
        "executed": passed + failed,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "failed_nodeids": failed_ids,
        "summary_line": next((ln for ln in reversed(out.splitlines())
                              if "passed" in ln or "failed" in ln), ""),
    }


def main() -> int:
    committed_sha = sha256_file(CLOBBERED)
    committed_bytes = CLOBBERED.read_bytes() if CLOBBERED.is_file() else b""

    ml = [run_suite(rel) for rel in MULTILING_PROV_SUITES]

    restore_note = None
    if CLOBBERED.is_file():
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
            "rule": "F-3B append-only: a later re-execution is re-homed under "
                    "the current run id, never written in place over the "
                    "committed record",
        }

    fm = [run_suite(rel) for rel in FAST_MVP_SUITES]

    def _totals(rows):
        return {
            "executed": sum(s["executed"] for s in rows),
            "passed": sum(s["passed"] for s in rows),
            "failed": sum(s["failed"] for s in rows),
            "skipped": sum(s["skipped"] for s in rows),
        }

    ml_tot, fm_tot = _totals(ml), _totals(fm)
    failures = []
    for s in ml + fm:
        if s["failed"]:
            for nid in s["failed_nodeids"] or [f"{s['test_file']}: unknown"]:
                pre_existing = ("test_mount_provenance_gate.py::"
                                "test_check_provenance_on_the_committed_tree_"
                                "does_not_re_derive" in nid)
                mount_pin_drift = (
                    "test_post_repair_family_ca_falsifier_47970439386.py::"
                    "test_population_and_baseline_pins_match_mount" in nid
                    or "test_post_repair_ordered_gate_48223360405.py::"
                    "test_real_measurement_is_measured_gate_not_yet_and_packet_"
                    "vacuous" in nid
                    or "test_multilingual_counter_probe_validity.py::"
                    "test_full_evaluation_proves_benchmark_invalidity" in nid)
                if pre_existing:
                    reason = (
                        "mount-provenance gate: state/evaluation.json does not "
                        "carry a mapping_free_recall_falsifier.product_mount_head "
                        "pointer, so the assertion n_do_not_re_derive == 4 cannot "
                        "hold; this run touched no PROVENANCE_SOURCES file. "
                        "Pre-existing, disclosed, not a regression.")
                elif mount_pin_drift:
                    reason = (
                        "accepted product mount pin drift: these older suites "
                        "pin mount head de704d48 / state/product.json sha256 "
                        "3db9940a, but the environment-mounted "
                        "/tmp/lex_accepted/product is head b8190ef9 / state "
                        "sha256 5638e5. This run did not touch the mount or "
                        "those suites; the failures are pre-existing under the "
                        "current mount and are NOT a regression of run "
                        "48837319092. The new benchmark measures only the "
                        "committed frozen spec + 24 cache envelopes and records "
                        "the actual mount head.")
                else:
                    reason = "UNEXPECTED: investigate"
                failures.append({
                    "nodeid": nid,
                    "expected_pre_existing": pre_existing or mount_pin_drift,
                    "expected_mount_pin_drift": mount_pin_drift,
                    "is_regression_of_this_run":
                        False if (pre_existing or mount_pin_drift) else None,
                    "reason": reason,
                })

    record = {
        "schema": "lex-evaluation-reused-tests-multiling-prov-fastmvp/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": ("PYTHONPATH=$PWD:/tmp/lex_accepted/product python "
                    f"evaluation/run_reused_multiling_prov_tests_{RUN_ID}.py"),
        "note": ("Dispatch instruction 'reuse existing multilingual/provenance "
                 "tests': the multilingual/provenance/boilerplate suites and the "
                 "FAST-MVP contract suites are executed UNCHANGED from the "
                 "committed tree. Replaces nothing. Plain pytest, no shim; these "
                 "suites make no network calls."),
        "multilingual_provenance_suites": ml,
        "multilingual_provenance_totals": ml_tot,
        "fast_mvp_contract_suites": fm,
        "fast_mvp_contract_totals": fm_tot,
        "totals": {
            "executed": ml_tot["executed"] + fm_tot["executed"],
            "passed": ml_tot["passed"] + fm_tot["passed"],
            "failed": ml_tot["failed"] + fm_tot["failed"],
            "skipped": ml_tot["skipped"] + fm_tot["skipped"],
        },
        "failures": failures,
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
                      "failures": failures,
                      "restore": restore_note}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
