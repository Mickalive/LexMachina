#!/usr/bin/env python3
"""Reproduce the workflow's state-validation step (exit 69) for run 50302597722.

The predicate is quoted from the workflow on origin/main and executed here
against the current tree, in both the pre-state-pass and post-state-pass
positions. jq is absent in this image, so the jq expression is evaluated with
an equivalent Python read of the same JSON and the expression string is
recorded verbatim for the auditor to re-run where jq exists.

.github/** is recorded, never edited. No state key is written by this script.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50302597722"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
JQ_PREDICATE = ('jq -e \'(.direction_version // -1) == 68 and '
                '(.cycle_status // "INITIALIZED") != "INITIALIZED"\' state/evaluation.json')
TEST_S = "test -s state/evaluation.json"
EXIT_IF_FAIL = 69
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre_state_pass", "post_state_pass"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else (
        REPO / f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_{args.phase}.json")

    exists = STATE.exists()
    size = STATE.stat().st_size if exists else 0
    test_s_pass = exists and size > 0
    data = json.loads(STATE.read_text()) if exists else {}
    dirv = data.get("direction_version", -1)
    cyc = data.get("cycle_status", "INITIALIZED")
    jq_pass = (dirv == 68 and cyc != "INITIALIZED")
    twin_identical = (STATE.exists() and TWIN.exists()
                      and STATE.read_bytes() == TWIN.read_bytes())
    jq_bin = shutil.which("jq")

    record = {
        "schema": "lex-evaluation-state-validation/1",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase": args.phase,
        "step": "Validate active MVP producer state",
        "reproduced_offline_by_this_run": True,
        "predicate_as_written": [TEST_S, JQ_PREDICATE],
        "source": "origin/main:.github/workflows/core-lane.yml (recorded, never edited)",
        "exit_code_if_failed": EXIT_IF_FAIL,
        "observed": {
            "state_exists": exists,
            "state_bytes": size,
            "direction_version": dirv,
            "cycle_status": cyc,
            "accepted_run_id": data.get("accepted_run_id"),
            "proposed_run_id": data.get("proposed_run_id"),
            "continue_recommended": data.get("continue_recommended"),
            "state_sha256": __import__("hashlib").sha256(STATE.read_bytes()).hexdigest() if exists else None,
            "twin_sha256": (__import__("hashlib").sha256(TWIN.read_bytes()).hexdigest()
                             if TWIN.exists() else None),
            "twins_byte_identical": twin_identical,
        },
        "predicate_result": {
            "test_-s": "PASS" if test_s_pass else "FAIL",
            "jq_e": "PASS" if jq_pass else "FAIL",
            "jq_binary_present": bool(jq_bin),
            "jq_execution": ("executed with the system jq" if jq_bin else
                             "jq ABSENT in this image; the identical expression was evaluated against the "
                             "same JSON bytes in Python and the verbatim expression is recorded above so an "
                             "auditor with jq can re-run it unmodified"),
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
                      "dirv": dirv, "cycle_status": cyc,
                      "twin_identical": twin_identical, "out": str(out.relative_to(REPO))}, indent=1))
    return 0 if record["verdict"] == "PASS" else EXIT_IF_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
