#!/usr/bin/env python3
"""Reproduce the workflow's lane write-scope step (exit 3) for run 50407922485.

Executes `git status --porcelain -uall` and classifies every observed path
against the allow-list quoted from .github/workflows/core-lane.yml. Run before
and after the state update; writes only its own record. .github/** is read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50407922485"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
FORBIDDEN_PREFIXES = (".github/", "results/audit/", "reports/audit/")
WORKFLOW = REPO / ".github/workflows/core-lane.yml"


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

    def in_scope(p: str) -> bool:
        return any(p == a.rstrip("/") or p.startswith(a) for a in ALLOW)

    out_of_scope = [p["path"] for p in paths if not in_scope(p["path"])]
    forbidden = [p["path"] for p in paths if p["path"].startswith(FORBIDDEN_PREFIXES)]
    rec = {
        "schema": "lex-evaluation-write-scope/2",
        "run_id": RUN,
        "phase": args.phase,
        "step": "Enforce lane write scope",
        "command": "git status --porcelain -uall",
        "allow_list": list(ALLOW),
        "source": ".github/workflows/core-lane.yml (recorded, never edited)",
        "workflow_sha256": hashlib.sha256(WORKFLOW.read_bytes()).hexdigest(),
        "exit_code_if_failed": 3,
        "n_observed_paths": len(paths),
        "paths": sorted(p["path"] for p in paths),
        "pending_or_deleted_paths": [p for p in paths if p["status"] != "??"],
        "n_out_of_scope": len(out_of_scope),
        "out_of_scope_paths": out_of_scope,
        "forbidden_prefix_violations": forbidden,
        "verdict": "PASS" if not out_of_scope and not forbidden else "FAIL",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gate_file_authored": False,
        "github_state_written": False,
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"phase": args.phase, "verdict": rec["verdict"],
                      "n_observed": len(paths), "out_of_scope": out_of_scope,
                      "out": str(out.relative_to(REPO))}, indent=1))
    return 0 if rec["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
