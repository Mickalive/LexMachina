#!/usr/bin/env python3
"""Literal workflow state predicate + twin parity validation for resume 50407922485.

Reproduces the workflow's state-validation predicate as a literal `jq -e`
invocation over state/evaluation.json, records exit code/stdout/stderr, the
state sha256, and that both state twins are byte-identical. Writes only its
own record. Read-only over state.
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
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
WORKFLOW = REPO / ".github/workflows/core-lane.yml"
JQ = ("jq -e --argjson dirv 68 '(.direction_version // -1) == $dirv and "
      "(.cycle_status // \"INITIALIZED\") != \"INITIALIZED\"' state/evaluation.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "post"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    proc = subprocess.run(
        ["jq", "-e", "--argjson", "dirv", "68",
         '(.direction_version // -1) == $dirv and (.cycle_status // "INITIALIZED") != "INITIALIZED"',
         "state/evaluation.json"],
        cwd=REPO, capture_output=True, text=True, timeout=60)
    rec = {
        "schema": "lex-evaluation-workflow-validation/1",
        "run_id": RUN,
        "phase": args.phase,
        "command": JQ,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "passed": proc.returncode == 0 and proc.stdout.strip() == "true",
        "state_sha256": sha(STATE),
        "twin_sha256": sha(TWIN),
        "state_twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "workflow_sha256": sha(WORKFLOW),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"phase": args.phase, "passed": rec["passed"],
                      "exit_code": rec["exit_code"], "state_sha256": rec["state_sha256"],
                      "twins_identical": rec["state_twins_byte_identical"],
                      "out": str(out.relative_to(REPO))}, indent=1))
    return 0 if rec["passed"] and rec["state_twins_byte_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
