#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step (exit 3) for run 50313408717.

Executes `git status --porcelain -uall` and classifies every observed path
against the allow-list quoted from the workflow on origin/main. Run at the
pre phase (early working-tree snapshot) and the final phase (the tree this run
persists).

.github/** is recorded, never edited. This script writes only its own record.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50313408717"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
FORBIDDEN_PREFIXES = (".github/", "results/audit/", "reports/audit/",
                      "evaluation/frozen_bars/")
EXIT_IF_FAIL = 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "final"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else (
        REPO / f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_{args.phase}.json")

    porcelain = subprocess.check_output(["git", "status", "--porcelain", "-uall"],
                                       cwd=REPO, text=True)
    paths = []
    for ln in porcelain.splitlines():
        if not ln.strip():
            continue
        paths.append({"status": ln[:2].strip(), "path": ln[3:]})

    def in_scope(p: str) -> bool:
        return any(p == a.rstrip("/") or p.startswith(a) for a in ALLOW)

    out_of_scope = [p for p in paths if not in_scope(p["path"])]
    forbidden = [p for p in paths if p["path"].startswith(FORBIDDEN_PREFIXES)]

    record = {
        "schema": "lex-evaluation-write-scope/2",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase": args.phase,
        "step": "Enforce lane write scope",
        "reproduced_offline_by_this_run": True,
        "command": "git status --porcelain -uall",
        "allow_list": list(ALLOW),
        "source": "origin/main:.github/workflows/core-lane.yml write-scope step (recorded, never edited)",
        "exit_code_if_failed": EXIT_IF_FAIL,
        "n_observed_paths": len(paths),
        "n_out_of_scope": len(out_of_scope),
        "out_of_scope_paths": [p["path"] for p in out_of_scope],
        "forbidden_prefix_violations": [p["path"] for p in forbidden],
        "observed_paths": [p["path"] for p in paths],
        "verdict": "PASS" if not out_of_scope and not forbidden else "FAIL",
        "note": (f"Observed at the {args.phase} phase by run {RUN}. The workflow runs the same command "
                 "against the tree it persists; a non-empty out-of-scope set exits 3. The two "
                 "out-of-lane audit artifacts already committed in the resumed snapshot are not "
                 "working-tree changes and are preserved untouched/quarantined (see diagnosis)."),
        "gate_file_authored": False,
        "github_state_written": False,
        "frozen_bar_touched": any(p["path"].startswith("evaluation/frozen_bars/") for p in paths),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"phase": args.phase, "verdict": record["verdict"],
                      "n_observed": len(paths),
                      "out_of_scope": record["out_of_scope_paths"],
                      "out": str(out.relative_to(REPO))}, indent=1))
    return 0 if record["verdict"] == "PASS" else EXIT_IF_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
