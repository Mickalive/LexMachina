#!/usr/bin/env python3
"""Re-execute the v68 ordered-item-(2) PRECONDITION GATE (v2 instrument) for
operational-resume run 50448456158 (resuming snapshot of run 50446207151).

The instrument evaluation/v68_item2_precondition_gate_v2.py and its frozen
hypothesis/freeze pair (run 50239776208) are used UNMODIFIED and re-hashed
before and after execution. The gate decides ONLY whether the conditional
re-measure is executable now; it never re-runs the re-measure or the standing
falsification. Output goes to a NEW run-scoped path; no prior artifact is
overwritten.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
OUT_DIR = REPO / "results/evaluation/v68_item2_precondition_gate"
OUT = OUT_DIR / f"{RUN}_recheck.json"
PRIOR = OUT_DIR / "50446207151_recheck.json"
PRIOR2 = OUT_DIR / "50442435628_recheck.json"
PRIOR3 = OUT_DIR / "50441026324_recheck.json"
INSTRUMENT = REPO / "evaluation/v68_item2_precondition_gate_v2.py"
HYP = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json"
FRZ = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json"
WRAP = (REPO / f"results/evaluation/operational_resume_{RESUMED}"
        / f"item2_gate_execution_{RUN}.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compare(new: dict, prior: dict) -> dict:
    same = {"verdict": new.get("verdict") == prior.get("verdict"),
            "exit_code": new.get("exit_code") == prior.get("exit_code")}
    for k in ["P1_rejection_incumbent_leg_landed",
              "P2_full_flagship_family_regenerated",
              "P3_packet_of_record_non_vacuous"]:
        same[k] = (new.get("preconditions") or {}).get(k) == \
                  (prior.get("preconditions") or {}).get(k)
    same["failed_controls"] = new.get("failed_controls") == prior.get("failed_controls")
    return same


def main() -> int:
    pins_before = {str(p.relative_to(REPO)): sha(p)
                   for p in (INSTRUMENT, HYP, FRZ, PRIOR, PRIOR2, PRIOR3)}
    t0 = time.time()
    proc = subprocess.run([sys.executable, "-m",
                           "evaluation.v68_item2_precondition_gate_v2",
                           "--out", str(OUT)],
                          cwd=REPO, capture_output=True, text=True, timeout=900)
    elapsed = round(time.time() - t0, 3)
    pins_after = {str(p.relative_to(REPO)): sha(p)
                  for p in (INSTRUMENT, HYP, FRZ, OUT)}
    try:
        new = json.loads(OUT.read_text(encoding="utf-8"))
        err = None
    except Exception as e:
        new = {}
        err = repr(e)
    prior = json.loads(PRIOR.read_text(encoding="utf-8"))
    prior2 = json.loads(PRIOR2.read_text(encoding="utf-8"))
    prior3 = json.loads(PRIOR3.read_text(encoding="utf-8"))
    same = compare(new, prior)
    same2 = compare(new, prior2)
    same3 = compare(new, prior3)
    rec = {
        "schema": "lex-evaluation-v68-item2-reexecution-wrapper/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "freeze_run_id": "50239776208",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "instrument": "evaluation/v68_item2_precondition_gate_v2.py",
        "instrument_sha256": pins_before[str(INSTRUMENT.relative_to(REPO))],
        "instrument_unmodified": pins_before[str(INSTRUMENT.relative_to(REPO))]
                                 == pins_after[str(INSTRUMENT.relative_to(REPO))],
        "hypothesis_sha256": pins_before[str(HYP.relative_to(REPO))],
        "hypothesis_unmodified": pins_before[str(HYP.relative_to(REPO))]
                                 == pins_after[str(HYP.relative_to(REPO))],
        "freeze_sha256": pins_before[str(FRZ.relative_to(REPO))],
        "freeze_unmodified": pins_before[str(FRZ.relative_to(REPO))]
                             == pins_after[str(FRZ.relative_to(REPO))],
        "prior_recheck_sha256_50446207151": pins_before[str(PRIOR.relative_to(REPO))],
        "prior_recheck_sha256_50442435628": pins_before[str(PRIOR2.relative_to(REPO))],
        "prior_recheck_sha256_50441026324": pins_before[str(PRIOR3.relative_to(REPO))],
        "instrument_subprocess_exit_code": proc.returncode,
        "elapsed_s": elapsed,
        "instrument_run_id_field": new.get("run_id"),
        "instrument_run_id_field_note": (
            "run_id=50239776208 is the frozen hypothesis/freeze run id constant "
            "RUN_ID in the v2 instrument, not the producing run id; "
            "produced_by_run_id is recorded here."),
        "out": str(OUT.relative_to(REPO)),
        "out_sha256": sha(OUT),
        "verdict": new.get("verdict"),
        "preconditions": new.get("preconditions"),
        "failed_controls": new.get("failed_controls"),
        "matches_prior_50446207151_recheck": same,
        "matches_prior_50442435628_recheck": same2,
        "matches_prior_50441026324_recheck": same3,
        "identical_verdict_and_preconditions": (
            all(same.values()) and all(same2.values()) and all(same3.values())),
        "conditional_remeasure_executed": False,
        "falsifier_rerun": False,
        "synthetic_standin": False,
        "universal_174k_benchmark_rerun": False,
        "frozen_bar_moved": bool(new.get("frozen_bar_moved")),
        "frozen_edit": bool(new.get("frozen_edit")),
        "serve_verdict_issued": bool(new.get("serve_verdict_issued")),
        "posture": new.get("posture"),
        "load_error": err,
        "stderr_tail": proc.stderr[-500:],
    }
    WRAP.parent.mkdir(parents=True, exist_ok=True)
    WRAP.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({k: rec[k] for k in [
        "verdict", "preconditions", "instrument_unmodified",
        "hypothesis_unmodified", "freeze_unmodified",
        "identical_verdict_and_preconditions", "out_sha256",
        "instrument_subprocess_exit_code"]}, indent=1))
    return 0 if (proc.returncode == 0 and rec["instrument_unmodified"]
                 and rec["hypothesis_unmodified"] and rec["freeze_unmodified"]
                 and rec["identical_verdict_and_preconditions"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
