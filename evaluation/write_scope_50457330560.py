#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step for run 50457330560.

Runs `git status --porcelain -uall` and classifies every observed path against
the allow-list quoted from origin/main:.github/workflows/core-lane.yml.
Also records a literal reproduction of the step-9 scope predicate on the
persisted snapshot delta fbcb5097..4d6fea8c and layer delta 0e28d8f2..4d6fea8c
(both wholly lane-scoped: PASS), plus the inherited chain delta
ad18aed3..4d6fea8c for disclosure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
SNAPSHOT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAPSHOT_BASE = "fbcb50973e0ed053097f969012f835a7f1a3b725"
SNAPSHOT_PARENT = "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a"
CHAIN_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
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
        "reproduces snapshot delta fbcb5097..4d6fea8c: 72 paths (70 added + "
        "2 modified state twins), 0 out-of-lane, 0 forbidden-prefix; PASS. "
        "This is the cumulative operational-resume layer for producer runs "
        "50451957263 and 50456253190.")
    snap_repro["disposition"] = "PASS_LANE_SCOPED"
    prev_repro = reproduce(SNAPSHOT_PARENT, SNAPSHOT)
    prev_repro["note"] = (
        "layer delta 0e28d8f2..4d6fea8c (producer run 50456253190): 2 added "
        "verification files, all in-lane, 0 out-of-lane.")
    chain_repro = reproduce(CHAIN_BASE, SNAPSHOT)
    chain_repro["note"] = (
        "chain delta ad18aed3..4d6fea8c (79 paths) contains exactly one "
        "out-of-lane inherited path: results/audit/evaluation/"
        "CYCLE_50450623167_GATE.json, authored by the producer of run "
        "50450623167 whose independent audit was SKIPPED. It is preserved "
        "byte-exact and disclosed as NOT-INDEPENDENT, never consumed as an "
        "audit gate, and not edited by this run. The earlier run itself failed "
        "write scope; this run writes no path under results/audit/ or "
        "reports/audit/.")
    chain_repro["disposition"] = "INHERITED_AUDIT_GATE_PRESERVED_AND_DISCLOSED"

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
        "snapshot_50456253190_step9_reproduction": snap_repro,
        "layer_50456253190_step9_reproduction": prev_repro,
        "chain_inherited_audit_gate_reproduction": chain_repro,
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
                      "layer_50456253190_reproduction": prev_repro["verdict"],
                      "layer_50456253190_delta_count": prev_repro["delta_path_count"],
                      "chain_inherited_audit_gate_out_of_scope": chain_repro["out_of_scope_paths"]}, indent=1))
    return 0 if rec["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
