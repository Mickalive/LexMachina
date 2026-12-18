#!/usr/bin/env python3
"""Reuse the accepted multilingual / provenance suites for run 50239776208;
write additive artifacts only.

REUSE-FIRST: executes the lane's ALREADY-COMMITTED tests unchanged. No test,
freeze, bar, rubric or threshold is edited, and no benchmark is re-run.

This producer image has NO pytest (`import pytest` fails), so the suites run
under the lane's committed ``evaluation.no_pytest_runner`` shim.  The shim is an
UPPER BOUND, not pytest: unsupported constructs are counted NOT-RUN, never
passed, and the standing disclosure is kept.

Provenance fact recorded rather than hidden: tests/evaluation/
test_disclosure_provenance_crosscheck.py writes its live re-exec output over
results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json as a
side effect.  Per the F-3B append-only rule that historical file is RESTORED to
its committed bytes immediately afterwards and the re-exec output is re-homed
under this run id (never an in-place overwrite).

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/run_reused_multiling_prov_tests_50239776208.py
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
RUN_ID = "50239776208"
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"
PRIOR = REPO / "results/evaluation/orchestration/50233797072_reused_tests_multiling_prov.json"

MULTILING_PROV_SUITES = [
    "tests/evaluation/test_stand_ready_multilingual_probe.py",
    "tests/evaluation/test_counter_channel_language_reach.py",
    "tests/evaluation/test_disclosure_provenance_crosscheck.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_boilerplate_resistance_real.py",
]
# the SAME seven resume-contract suites the predecessor run reused (the
# repaired suite tests/evaluation/test_operational_resume_50233797072.py is
# included unchanged as it now stands at snapshot head; its repair is recorded
# separately in results/evaluation/orchestration/
# 50239776208_contract_repair_record.json).
RESUME_CONTRACT_SUITES = [
    "tests/evaluation/test_operational_resume_50233797072.py",
    "tests/evaluation/test_operational_resume_50229837146.py",
    "tests/evaluation/test_operational_resume_50223369084.py",
    "tests/evaluation/test_operational_resume_50217553813.py",
    "tests/evaluation/test_operational_resume_50214784018.py",
    "tests/evaluation/test_operational_resume_50206893193.py",
    "tests/evaluation/test_state_preservation_guard.py",
]

CLOBBERED = (REPO / "results/evaluation/disclosure_provenance_crosscheck/"
             "test_local_reexec.json")
CLOBBERED_COMMITTED_SHA = "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0"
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
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN_ID]
    for s in suites:
        cmd += ["--test-file", s]
    cmd += ["--out", str(out)]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                          env=env, timeout=1800)
    rec = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    return {
        "label": label, "suites": suites, "returncode": proc.returncode,
        "record": str(out.relative_to(REPO)), "record_sha256": sha256_file(out),
        "verdict": rec.get("verdict"),
        "n_passed": rec.get("n_passed"), "n_failed": rec.get("n_failed"),
        "n_skipped": rec.get("n_skipped"), "n_unsupported": rec.get("n_unsupported"),
        "per_file": [{k: r.get(k) for k in
                      ("test_file", "status", "n_passed", "n_failed",
                       "n_skipped", "n_unsupported", "failed_tests")}
                     for r in rec.get("results", [])],
        "failed_cases": [
            {"test_file": r.get("test_file"), "test": c.get("test"),
             "error": str(c.get("error") or "")[:300]}
            for r in rec.get("results", [])
            for c in r.get("cases", []) if c.get("status") == "FAIL"
        ],
        "tail": "\n".join((proc.stdout or "").splitlines()[-3:]),
    }


def main() -> int:
    committed_sha_before = sha256_file(CLOBBERED)
    committed_sha_git = subprocess.run(
        ["git", "show", f"HEAD:results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json"],
        cwd=REPO, capture_output=True).stdout
    committed_git_sha = hashlib.sha256(committed_sha_git).hexdigest() if committed_sha_git else None
    committed_bytes = CLOBBERED.read_bytes() if CLOBBERED.is_file() else b""

    ml = run_group("multiling_prov", MULTILING_PROV_SUITES)

    restore_note = None
    if CLOBBERED.is_file() and committed_bytes:
        rehomed_bytes = CLOBBERED.read_bytes()
        REHOMED.write_bytes(rehomed_bytes)
        CLOBBERED.write_bytes(committed_bytes)
        restored_sha = sha256_file(CLOBBERED)
        restore_note = {
            "historical_file": str(CLOBBERED.relative_to(REPO)),
            "committed_sha256_before_run": committed_sha_before,
            "git_head_committed_sha256": committed_git_sha,
            "restored_sha256": restored_sha,
            "expected_committed_sha256": CLOBBERED_COMMITTED_SHA,
            "restored_to_committed_bytes": (
                restored_sha == committed_sha_before == committed_git_sha
                == CLOBBERED_COMMITTED_SHA),
            "re_homed_artifact": str(REHOMED.relative_to(REPO)),
            "re_homed_artifact_sha256": sha256_file(REHOMED),
            "rule": "F-3B append-only: a later re-execution is re-homed under "
                    "the current run id, never written in place over the "
                    "committed record",
        }

    rc = run_group("resume_contract", RESUME_CONTRACT_SUITES)

    def totals(rows: list[dict]) -> dict:
        return {k: sum(int(r.get(k) or 0) for r in rows)
                for k in ("n_passed", "n_failed", "n_skipped", "n_unsupported")}

    prior_cmp: dict[str, dict] = {}
    prior_rc_cmp: dict[str, dict] = {}
    if PRIOR.is_file():
        prior = json.loads(PRIOR.read_text(encoding="utf-8"))
        prior_ml_files = {f["test_file"]: f for f in
                          (prior.get("multilingual_provenance") or {}).get("per_file", [])}
        now_ml_files = {f["test_file"]: f for f in ml["per_file"]}
        keys = ("n_passed", "n_failed", "n_unsupported")
        for suite in MULTILING_PROV_SUITES:
            pf, nf = prior_ml_files.get(suite) or {}, now_ml_files.get(suite) or {}
            prior_t = tuple(pf.get(k) for k in keys)
            now_t = tuple(nf.get(k) for k in keys)
            prior_cmp[suite] = {"prior": prior_t, "now": now_t,
                                "match": prior_t == now_t}

        prior_rc_files = {f["test_file"]: f for f in
                          (prior.get("resume_contract") or {}).get("per_file", [])}
        now_rc_files = {f["test_file"]: f for f in rc["per_file"]}
        for suite in RESUME_CONTRACT_SUITES:
            pf, nf = prior_rc_files.get(suite) or {}, now_rc_files.get(suite) or {}
            prior_t = tuple(pf.get(k) for k in keys)
            now_t = tuple(nf.get(k) for k in keys)
            prior_rc_cmp[suite] = {"prior": prior_t, "now": now_t,
                                   "match": prior_t == now_t,
                                   "delta": None if prior_t == now_t
                                   else {"passed": now_t[0] - prior_t[0],
                                         "failed": now_t[1] - prior_t[1],
                                         "unsupported": now_t[2] - prior_t[2]}}

    record = {
        "schema": "lex-evaluation-reused-tests-multiling-prov/1",
        "run_id": RUN_ID, "lane": "evaluation", "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": ("evaluation.no_pytest_runner (pytest ABSENT in this image; "
                   "shim counts are an UPPER BOUND and unsupported constructs "
                   "are NOT-RUN, never passed)"),
        "note": ("Reuse the accepted multilingual/provenance suites unchanged. "
                 "tests/evaluation/test_operational_resume_50233797072.py is the "
                 "repaired test-only contract suite (see "
                 "results/evaluation/orchestration/50239776208_contract_repair_record.json); "
                 "it is executed unchanged from the working tree and is expected "
                 "to move from its predecessor-run tuple (6,6,0) to (12,0,0). "
                 "Every other per-file tuple must match the predecessor run "
                 "50233797072 record; pre-existing failures stay labelled."),
        "multilingual_provenance": ml,
        "multilingual_provenance_totals": totals([ml]),
        "resume_contract": rc,
        "resume_contract_totals": totals([rc]),
        "totals": totals([ml, rc]),
        "prior_50233797072_per_file_comparison": prior_cmp,
        "prior_50233797072_per_file_all_match":
            bool(prior_cmp) and all(v["match"] for v in prior_cmp.values()),
        "resume_contract_prior_50233797072_comparison": prior_rc_cmp,
        "resume_contract_prior_50233797072_deltas":
            {k: v for k, v in prior_rc_cmp.items() if not v["match"]},
        "resume_contract_prior_50233797072_unchanged_match":
            all(v["match"] for k, v in prior_rc_cmp.items()
                if k != "tests/evaluation/test_operational_resume_50233797072.py"),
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
                      "ml_totals": record["multilingual_provenance_totals"],
                      "resume_totals": record["resume_contract_totals"],
                      "prior_all_match": record["prior_50233797072_per_file_all_match"],
                      "resume_prior_deltas": record["resume_contract_prior_50233797072_deltas"],
                      "ml_per_file": ml["per_file"],
                      "rc_per_file": rc["per_file"],
                      "failed_cases": rc["failed_cases"],
                      "restore": restore_note}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
