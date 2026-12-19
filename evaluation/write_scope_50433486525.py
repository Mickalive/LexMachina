#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step for run 50433486525.

Runs `git status --porcelain -uall` and classifies every observed path against
the allow-list quoted from origin/main:.github/workflows/core-lane.yml.
Also records a literal reproduction of the run 50432451181 step-9 failure by
applying the same allow-list to the snapshot delta b317f438..e643cf9b.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50433486525"
RESUMED = "50432451181"
SNAPSHOT = "e643cf9b52c90fbaf253242f374564521ba24e89"
SNAPSHOT_PARENT = "b317f438c6c602b6c1b14a1149565605cf297411"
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

    # Literal reproduction of the failed step-9 scope check on the persisted
    # snapshot delta (the snapshot was committed by step 10 after step 9 failed).
    delta_out = subprocess.check_output(
        ["git", "diff", "--name-status", SNAPSHOT_PARENT, SNAPSHOT],
        cwd=REPO, text=True)
    delta_paths = [ln.partition("\t")[2] for ln in delta_out.splitlines() if ln]
    snap_bad = [p for p in delta_paths if not in_scope(p)]
    snap_repro = {
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "command_equivalent": "classify git diff --name-only snapshot_parent snapshot against lane allow_list",
        "delta_path_count": len(delta_paths),
        "out_of_scope_paths": snap_bad,
        "verdict": "FAIL" if snap_bad else "PASS",
        "exit_code_if_failed": 3,
        "note": ("reproduces run 50432451181 step 9 'Enforce lane write scope' FAIL "
                 "exit 3: the snapshot delta contains one out-of-lane path, "
                 "resume_report.py (now relocated by this run into the lane namespace)"),
    }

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
        "snapshot_50432451181_step9_reproduction": snap_repro,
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
                      "snapshot_failure_reproduced": snap_bad}, indent=1))
    return 0 if rec["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
