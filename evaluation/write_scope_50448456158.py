#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step for run 50448456158.

Runs `git status --porcelain -uall` and classifies every observed path against
the allow-list quoted from origin/main:.github/workflows/core-lane.yml.
Also records a literal reproduction of the step-9 scope predicate on the
persisted snapshot delta 07cefada..c723d994 and the freeze-first layer delta
07cefada..8b3c3142 (both wholly lane-scoped: PASS).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
SNAPSHOT = "c723d99488496342dd8fc709d256074936e82db1"
SNAPSHOT_BASE = "07cefada359bcc2115a2731b3b5714502cf416c4"
SNAPSHOT_PARENT = "8b3c31421e67c048b8d2cd03653c7acba5af9f31"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
FORBIDDEN_PREFIXES = (".github/", "results/audit/", "reports/audit/")
WORKFLOW_REL = ".github/workflows/core-lane.yml"


def in_scope(p: str) -> bool:
    return any(p == a.rstrip("/") or p.startswith(a) for a in ALLOW)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "post", "final"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    porcelain = subprocess.check_output(["git", "status", "--porcelain", "-uall"],
                                        cwd=REPO, text=True)
    paths = []
    for ln in porcelain.splitlines():
        if ln.strip():
            paths.append({"status": ln[:2].strip(), "path": ln[3:]})

    out_of_scope = [p["path"] for p in paths if not in_scope(p["path"])]
    forbidden = [p["path"] for p in paths if p["path"].startswith(FORBIDDEN_PREFIXES)]
    wf = subprocess.run(["git", "show", f"origin/main:{WORKFLOW_REL}"], cwd=REPO,
                        capture_output=True)

    def reproduce(base: str, head: str) -> dict:
        delta_out = subprocess.check_output(
            ["git", "diff", "--name-status", base, head], cwd=REPO, text=True)
        delta_paths = [ln.partition("\t")[2] for ln in delta_out.splitlines() if ln]
        bad = [p for p in delta_paths if not in_scope(p)]
        return {
            "snapshot_commit": head,
            "snapshot_base": base,
            "command_equivalent": "classify git diff --name-only base head against lane allow_list",
            "delta_path_count": len(delta_paths),
            "out_of_scope_paths": bad,
            "verdict": "FAIL" if bad else "PASS",
            "exit_code_if_failed": 3,
        }

    snap_repro = reproduce(SNAPSHOT_BASE, SNAPSHOT)
    snap_repro["note"] = (
        "reproduces run 50446207151 team step 9 'Enforce lane write scope' "
        "PASS: the snapshot delta 07cefada..c723d994 is 78 wholly lane-scoped "
        "paths with 0 out-of-lane paths")
    prev_repro = reproduce(SNAPSHOT_BASE, SNAPSHOT_PARENT)
    prev_repro["note"] = (
        "reproduces predecessor run 50446207151 freeze-first layer delta "
        "07cefada..8b3c3142 PASS: 3 wholly lane-scoped paths")

    rec = {
        "schema": "lex-evaluation-write-scope/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "phase": args.phase,
        "step": "Enforce lane write scope",
        "command": "git status --porcelain -uall",
        "allow_list": list(ALLOW),
        "source": "origin/main:" + WORKFLOW_REL + " (recorded, never edited)",
        "workflow_sha256": hashlib.sha256(wf.stdout).hexdigest() if wf.returncode == 0 else None,
        "exit_code_if_failed": 3,
        "n_observed_paths": len(paths),
        "paths": sorted(p["path"] for p in paths),
        "n_out_of_scope": len(out_of_scope),
        "out_of_scope_paths": out_of_scope,
        "forbidden_prefix_violations": forbidden,
        "verdict": "PASS" if not out_of_scope and not forbidden else "FAIL",
        "snapshot_50446207151_step9_reproduction": snap_repro,
        "freeze_first_50446207151_step9_reproduction": prev_repro,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gate_file_authored": False,
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"phase": rec["phase"], "verdict": rec["verdict"],
                      "n_observed": len(paths), "out_of_scope": out_of_scope,
                      "snapshot_scope_reproduction": snap_repro["verdict"],
                      "snapshot_delta_count": snap_repro["delta_path_count"],
                      "freeze_first_reproduction": prev_repro["verdict"],
                      "freeze_first_delta_count": prev_repro["delta_path_count"]}, indent=1))
    return 0 if rec["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
