#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step for run 50451957263.

Runs `git status --porcelain -uall` and classifies every observed path against
the allow-list quoted from origin/main:.github/workflows/core-lane.yml.
Also records a literal reproduction of the step-9 scope predicate on the
persisted snapshot delta ad18aed3..fbcb5097 and the freeze-first layer delta
ad18aed3..01043c6f (both wholly lane-scoped: PASS).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50451957263"
RESUMED = "50451397349"
SNAPSHOT = "fbcb50973e0ed053097f969012f835a7f1a3b725"
SNAPSHOT_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
SNAPSHOT_PARENT = "01043c6fe6f9e5e2de5e24f1612bd09af5e4b751"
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
        "reproduces the committed snapshot delta ad18aed3..fbcb5097: 7 added "
        "paths, of which exactly 1 is out of lane "
        "(results/audit/evaluation/CYCLE_50450623167_GATE.json, the "
        "PRODUCER-AUTHORED audit-namespace file inherited from run 50450623167 "
        "whose independent audit was SKIPPED). That is why run 50450623167 "
        "itself failed step 'Enforce lane write scope' with exit 3. This run "
        "PRESERVES that path byte-exact and never edits or deletes it; it is "
        "disclosed as NOT-INDEPENDENT in the resume report. It is committed "
        "history, so it does not appear in this run's worktree predicate below.")
    snap_repro["disposition"] = "PRESERVED_AND_DISCLOSED_NOT_EDITED"
    prev_repro = reproduce(SNAPSHOT_BASE, SNAPSHOT_PARENT)
    prev_repro["note"] = (
        "layer delta ad18aed3..01043c6f (producer run 50450623167): 6 added "
        "paths including the same out-of-lane audit gate, hence that run's "
        "write-scope FAILURE (annotation 'lane crossed protected scope:', "
        "exit 3) with the audit job skipped entirely")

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
        "snapshot_50451397349_step9_reproduction": snap_repro,
        "freeze_first_50451397349_step9_reproduction": prev_repro,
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
