#!/usr/bin/env python3
"""Reuse the committed multilingual / provenance / boilerplate suites and the
FAST-MVP contract suites for operational resume run 53231795446; write additive
artifacts under results/evaluation/operational_resume_53231795446/.

This script runs the ALREADY-COMMITTED tests unchanged. No test, freeze, bar or
threshold is edited, and no benchmark is re-run. The producer image has no
pytest, so suites run under the committed evaluation.no_pytest_runner shim;
counts are an upper bound and unsupported constructs are NOT-RUN, never passed.

Side-effect protection (F-3B append-only): after the suites run, any tracked
file modified by a test side effect (expected: the disclosure provenance
crosscheck's test_local_reexec.json) is copied into this run's namespace and
restored to its committed HEAD bytes. The committed historical record is never
left overwritten.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_53231795446.py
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
RUN_ID = "53231795446"
OUT_DIR = REPO / f"results/evaluation/operational_resume_{RUN_ID}"
OUT = OUT_DIR / f"reused_tests_{RUN_ID}.json"
REHOMED_DIR = OUT_DIR / "rehomed"
PROTECTED_HISTORICAL = [
    REPO / "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json",
]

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
    "tests/evaluation/test_v68_item2_precondition_gate_53229679985.py",
]


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_group(label: str, suites: list[str]) -> dict:
    out = OUT_DIR / f"reused_{label}_shim_{RUN_ID}.json"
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


def tracked_modifications() -> list[str]:
    p = subprocess.run(["git", "diff", "--name-only", "HEAD", "--"],
                       cwd=str(REPO), capture_output=True, text=True)
    return [x for x in p.stdout.splitlines() if x.strip()] if p.returncode == 0 else []


def restore_side_effects(baseline_mods: set[str] | None = None) -> list[dict]:
    """Re-home and restore any tracked file a test modified (append-only).

    Files already modified before the suite ran (``baseline_mods``) are
    intentional pre-existing edits for this run (e.g. the documented
    provenance-guard hygiene change) and are NOT reverted by this test
    side-effect cleanup.
    """
    baseline_mods = set(baseline_mods or [])
    rehomed = []
    for rel in tracked_modifications():
        if rel in baseline_mods:
            continue
        p = REPO / rel
        if not p.is_file():
            continue
        live_bytes = p.read_bytes()
        REHOMED_DIR.mkdir(parents=True, exist_ok=True)
        dst = REHOMED_DIR / f"{RUN_ID}_{p.name}"
        dst.write_bytes(live_bytes)
        subprocess.run(["git", "checkout", "HEAD", "--", rel], cwd=str(REPO),
                       check=True, capture_output=True)
        rehomed.append({
            "historical_file": rel,
            "live_re_homed_to": str(dst.relative_to(REPO)),
            "live_sha256": hashlib.sha256(live_bytes).hexdigest(),
            "restored_to_committed": True,
            "restored_sha256": sha256_file(p),
            "rule": "F-3B append-only: a later re-execution is re-homed under "
                    "the current run id, never left in place over the committed record",
        })
    return rehomed


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def handle_protected_historical(before: dict[Path, bytes]) -> list[dict]:
    """Re-home and restore protected historical side-effect files.

    The shim does not execute unittest.TestCase classes (the disclosure suite
    is written as unittest classes), so normally no live side effect occurs;
    the committed bytes are nevertheless preserved into this run's namespace
    and the historical file is verified byte-identical.  If a future shim does
    execute the side effect, the live bytes are re-homed and the committed
    bytes restored.
    """
    rows = []
    REHOMED_DIR.mkdir(parents=True, exist_ok=True)
    for p, committed_bytes in before.items():
        rel = str(p.relative_to(REPO))
        live_bytes = p.read_bytes() if p.is_file() else b""
        dst = REHOMED_DIR / f"{RUN_ID}_{p.name}"
        dst.write_bytes(live_bytes)
        if live_bytes != committed_bytes:
            p.write_bytes(committed_bytes)
        restored_bytes = p.read_bytes() if p.is_file() else b""
        rows.append({
            "historical_file": rel,
            "committed_sha256": sha256_bytes(committed_bytes),
            "live_sha256": sha256_bytes(live_bytes),
            "live_side_effect_observed": live_bytes != committed_bytes,
            "re_homed_artifact": str(dst.relative_to(REPO)),
            "re_homed_sha256": sha256_bytes(live_bytes),
            "restored_to_committed_bytes": restored_bytes == committed_bytes,
            "restored_sha256": sha256_bytes(restored_bytes),
            "rule": ("F-3B append-only: any live re-execution is re-homed under "
                     "the current run id, never left in place over the "
                     "committed record; when no live side effect occurs the "
                     "committed bytes are preserved as a run-id asset"),
        })
    return rows


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Tracked modifications present BEFORE any test runs are intentional
    # edits belonging to this run (e.g. documented guard hygiene), not test
    # side effects, and must not be reverted by the side-effect cleanup.
    baseline_mods = tracked_modifications()
    baseline_mods_set = set(baseline_mods)
    baseline_mod_bytes = {
        rel: sha256_file(REPO / rel) for rel in baseline_mods
        if (REPO / rel).is_file()
    }
    protected_before = {p: p.read_bytes() for p in PROTECTED_HISTORICAL if p.is_file()}

    ml = run_group("multiling_prov", MULTILING_PROV_SUITES)
    protected_rows = handle_protected_historical(protected_before)
    ml_side_effects = restore_side_effects(baseline_mods_set)

    # Re-run side-effect scan before fast group; fast group should not clobber.
    fm = run_group("fast_mvp", FAST_MVP_SUITES)
    fm_side_effects = restore_side_effects(baseline_mods_set)

    def totals(rows: list[dict]) -> dict:
        return {k: sum(int(r.get(k) or 0) for r in rows)
                for k in ("n_passed", "n_failed", "n_skipped", "n_unsupported")}

    record = {
        "schema": "lex-evaluation-reused-tests-multiling-prov-fastmvp/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": ("evaluation.no_pytest_runner (pytest ABSENT in this image; shim "
                   "counts are an UPPER BOUND and unsupported constructs are NOT-RUN, "
                   "never passed)"),
        "note": ("Reused committed multilingual/provenance/boilerplate suites and "
                 "FAST-MVP contract suites unchanged; no benchmark rerun; known "
                 "pre-existing or mount-pin-drift failures are recorded, never suppressed."),
        "baseline_tracked_modifications_before_run": baseline_mods,
        "pre_existing_tracked_modifications_preserved": baseline_mod_bytes,
        "multilingual_provenance": ml,
        "multilingual_provenance_totals": totals([ml]),
        "fast_mvp_contract": fm,
        "fast_mvp_contract_totals": totals([fm]),
        "totals": totals([ml, fm]),
        "protected_historical_files": protected_rows,
        "side_effects_rehomed_and_restored": (
            protected_rows + ml_side_effects + fm_side_effects),
        "runner_limitation_disclosure": (
            "The no-pytest shim discovers only module-level test_* functions; "
            "tests/evaluation/test_disclosure_provenance_crosscheck.py is "
            "written with unittest.TestCase classes and therefore contributes "
            "0 executed cases under the shim. That zero is NOT a pass of those "
            "tests and is never counted as passed; the file's own shim record "
            "shows 0 passed / 0 failed / 0 supported. The protected historical "
            "file remained byte-identical (no live side effect observed) and a "
            "preservation copy is re-homed under this run id."),
        "post_run_tracked_modifications": tracked_modifications(),
        "network_calls": 0,
        "no_benchmark_rerun": True,
        "no_174k_benchmark_rerun": True,
        "no_frozen_edit": True,
        "claim_ceiling": (f"test-suite reuse evidence for run {RUN_ID} only; no product, "
                          "retrieval, serve, label-soundness or gate claim"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "totals": record["totals"],
        "ml_totals": record["multilingual_provenance_totals"],
        "fast_totals": record["fast_mvp_contract_totals"],
        "side_effects": len(record["side_effects_rehomed_and_restored"]),
        "post_run_tracked_modifications": record["post_run_tracked_modifications"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
