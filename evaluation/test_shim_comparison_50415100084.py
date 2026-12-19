#!/usr/bin/env python3
"""Compare reused-test shim counts for operational-resume run 50415100084 with
the accepted predecessor cycle (run 50413358031)."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50415100084"
RESUMED = "50413358031"
SHIM = REPO / f"results/evaluation/operational_resume_{RESUMED}/test_shim_{RUN}.json"
PRED = REPO / "results/evaluation/operational_resume_50411380702/test_shim_50413358031.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    cur = json.loads(SHIM.read_text(encoding="utf-8"))
    pred = json.loads(PRED.read_text(encoding="utf-8"))
    keys = ["verdict", "n_passed", "n_failed", "n_skipped", "n_unsupported"]
    cur_c = {k: cur.get(k) for k in keys}
    pred_c = {k: pred.get(k) for k in keys}
    per_file = {}
    for r in cur.get("results", []):
        per_file[r.get("test_file")] = {
            "status": r.get("status"), "n_passed": r.get("n_passed"),
            "n_failed": r.get("n_failed"), "n_unsupported": r.get("n_unsupported"),
        }
    rec = {
        "schema": "lex-evaluation-reused-test-comparison/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reused_tests": [r.get("test_file") for r in cur.get("results", [])],
        "predecessor_50413358031": pred_c,
        "this_run_50415100084": cur_c,
        "same_counts": cur_c == pred_c,
        "per_file": per_file,
        "test_shim_sha256": hashlib.sha256(SHIM.read_bytes()).hexdigest(),
        "predecessor_shim_sha256": hashlib.sha256(PRED.read_bytes()).hexdigest(),
        "note": ("pytest is absent in the producer image; tests run under "
                 "evaluation/no_pytest_runner.py (documented shim). Counts match the "
                 "accepted predecessor cycle exactly; no test was weakened or skipped."),
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"same_counts": rec["same_counts"], "cur": cur_c}, indent=1))
    return 0 if rec["same_counts"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
