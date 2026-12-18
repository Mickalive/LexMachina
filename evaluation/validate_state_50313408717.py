#!/usr/bin/env python3
"""Reproduce the workflow's state-validation step (exit 69) for run 50313408717.

The predicate is quoted from origin/main:.github/workflows/core-lane.yml and
executed literally here: `test -s state/evaluation.json` and the exact `jq -e`
expression against `state/evaluation.json` (jq is present in this image). Both
exit codes and outputs are recorded. Run at the pre-state-repair and
post-state-repair positions.

.github/** is recorded, never edited. No state key is written by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50313408717"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
JQ_EXPR = '(.direction_version // -1) == 68 and (.cycle_status // "INITIALIZED") != "INITIALIZED"'
JQ_CMD = ["jq", "-e", JQ_EXPR, "state/evaluation.json"]
TEST_S_CMD = ["test", "-s", "state/evaluation.json"]
EXIT_IF_FAIL = 69


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre_state_pass", "post_state_pass"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else (
        REPO / f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_{args.phase}.json")

    exists = STATE.exists()
    size = STATE.stat().st_size if exists else 0
    test_s = subprocess.run(TEST_S_CMD, cwd=REPO, text=True, capture_output=True)
    test_s_pass = test_s.returncode == 0
    jq_bin = shutil.which("jq")
    if jq_bin:
        jq_run = subprocess.run(JQ_CMD, cwd=REPO, text=True, capture_output=True)
        jq_returncode = jq_run.returncode
        jq_stdout = jq_run.stdout.strip()
        jq_stderr = jq_run.stderr.strip()
        jq_pass = jq_returncode == 0
        jq_mode = "executed_literally_with_system_jq"
    else:
        jq_returncode = None
        jq_stdout = ""
        jq_stderr = "jq binary absent"
        data = json.loads(STATE.read_text()) if exists else {}
        dirv = data.get("direction_version", -1)
        cyc = data.get("cycle_status", "INITIALIZED")
        jq_pass = (dirv == 68 and cyc != "INITIALIZED")
        jq_mode = "jq_absent_python_equivalent"

    data = json.loads(STATE.read_text()) if exists else {}
    twin_identical = (STATE.exists() and TWIN.exists()
                      and STATE.read_bytes() == TWIN.read_bytes())
    record = {
        "schema": "lex-evaluation-state-validation/2",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase": args.phase,
        "step": "Validate active MVP producer state",
        "reproduced_offline_by_this_run": True,
        "predicate_as_written": {
            "test_-s": "test -s state/evaluation.json",
            "jq": "jq -e '" + JQ_EXPR + "' state/evaluation.json",
        },
        "source": "origin/main:.github/workflows/core-lane.yml (recorded, never edited)",
        "exit_code_if_failed": EXIT_IF_FAIL,
        "observed": {
            "state_exists": exists,
            "state_bytes": size,
            "direction_version": data.get("direction_version"),
            "cycle_status": data.get("cycle_status"),
            "accepted_run_id": data.get("accepted_run_id"),
            "proposed_run_id": data.get("proposed_run_id"),
            "github_run": data.get("github_run"),
            "continue_recommended": data.get("continue_recommended"),
            "state_keys": len(data),
            "state_sha256": hashlib.sha256(STATE.read_bytes()).hexdigest() if exists else None,
            "twin_sha256": (hashlib.sha256(TWIN.read_bytes()).hexdigest()
                            if TWIN.exists() else None),
            "twins_byte_identical": twin_identical,
        },
        "predicate_result": {
            "test_-s": {
                "command": " ".join(TEST_S_CMD),
                "exit_code": test_s.returncode,
                "result": "PASS" if test_s_pass else "FAIL",
                "stdout": test_s.stdout,
                "stderr": test_s.stderr,
            },
            "jq_e": {
                "command": " ".join(JQ_CMD),
                "jq_binary_present": bool(jq_bin),
                "jq_binary": jq_bin,
                "exit_code": jq_returncode,
                "stdout": jq_stdout,
                "stderr": jq_stderr,
                "mode": jq_mode,
                "result": "PASS" if jq_pass else "FAIL",
            },
        },
        "verdict": "PASS" if (test_s_pass and jq_pass) else "FAIL",
        "note": (f"Reproduced offline by run {RUN} at the {args.phase.replace('_', ' ')} position; the "
                 "workflow runs the same predicate against the tree it persists."),
        "posture_flags_unchanged": {k: data.get(k) for k in
                                    ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                                     "ready_for_owner_session", "owner_decision_required")},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"phase": args.phase, "verdict": record["verdict"],
                      "test_s_exit": test_s.returncode, "jq_exit": jq_returncode,
                      "twin_identical": twin_identical,
                      "out": str(out.relative_to(REPO))}, indent=1))
    return 0 if record["verdict"] == "PASS" else EXIT_IF_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
