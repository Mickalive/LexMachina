#!/usr/bin/env python3
"""Re-execute the v68 ordered-item-(2) PRECONDITION GATE (v2 instrument) for
operational-resume run 50463982111 (resuming the persisted producer snapshot
of run 50463571905).

The instrument evaluation/v68_item2_precondition_gate_v2.py and its frozen
hypothesis/freeze pair (run 50239776208) are used UNMODIFIED and re-hashed
before and after execution. The gate decides ONLY whether the conditional
re-measure is executable now; it never re-runs the re-measure, the standing
falsification or any benchmark. Output goes to a NEW run-scoped path
(results/evaluation/v68_item2_precondition_gate/50463982111_recheck.json);
no prior artifact is overwritten. No falsifier, no D2 probe, no 174k benchmark,
no synthetic stand-in is run. Adapted from
evaluation/reexec_v68_item2_gate_50457330560.py (REUSE-FIRST): run-id/chain
constants and paths changed only; check logic kept.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50463982111"
RESUMED = "50463571905"
OUT_DIR = REPO / "results/evaluation/v68_item2_precondition_gate"
OUT = OUT_DIR / f"{RUN}_recheck.json"
INSTRUMENT = REPO / "evaluation/v68_item2_precondition_gate_v2.py"
HYP = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json"
FRZ = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json"
EXEC = REPO / (f"results/evaluation/operational_resume_{RESUMED}/"
               f"item2_gate_execution_{RUN}.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if OUT.is_file():
        print(json.dumps({"error": "refusing to overwrite existing file",
                          "path": str(OUT.relative_to(REPO))}))
        return 2
    before = {str(p.relative_to(REPO)): sha(p) for p in (INSTRUMENT, HYP, FRZ)}
    started = time.time()
    proc = subprocess.run(["python3", str(INSTRUMENT), "--out", str(OUT)],
                          cwd=REPO, capture_output=True, text=True)
    elapsed = round(time.time() - started, 3)
    after = {str(p.relative_to(REPO)): sha(p) for p in (INSTRUMENT, HYP, FRZ)}
    rec = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {}
    unmodified = before == after
    ok = (proc.returncode == 0 and unmodified and OUT.is_file()
          and rec.get("verdict") == "NOT_YET_DISCRIMINATING"
          and rec.get("preconditions", {}).get(
              "P1_rejection_incumbent_leg_landed") is True
          and rec.get("preconditions", {}).get(
              "P2_full_flagship_family_regenerated") is False
          and rec.get("preconditions", {}).get(
              "P3_packet_of_record_non_vacuous") is False
          and rec.get("failed_controls") == []
          and rec.get("falsifier_reexecuted") is False
          and rec.get("frozen_bar_moved") is False)
    exec_rec = {
        "schema": "lex-evaluation-item2-gate-execution/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "ordered_work_item": ("v68 ordered item (2): CONDITIONAL RE-MEASURE, "
                              "executed only if P1 AND P2 AND P3"),
        "instrument": "evaluation/v68_item2_precondition_gate_v2.py",
        "instrument_used_unmodified": unmodified,
        "hashes_before": before,
        "hashes_after": after,
        "hashes_identical_before_after": unmodified,
        "command": f"python3 {INSTRUMENT.relative_to(REPO)} --out "
                   f"{OUT.relative_to(REPO)}",
        "returncode": proc.returncode,
        "elapsed_s": elapsed,
        "stdout": proc.stdout.strip()[:4000],
        "stderr": proc.stderr.strip()[:4000],
        "output_path": str(OUT.relative_to(REPO)),
        "output_sha256": sha(OUT) if OUT.is_file() else None,
        "verdict": rec.get("verdict"),
        "preconditions": rec.get("preconditions"),
        "failed_controls": rec.get("failed_controls"),
        "server_served_relation": (rec.get("set_relation_REQUIREMENT_16") or
                                   {}).get("per_role", {}).get("server/served"),
        "packet_candidates": (rec.get("packet_of_record") or {}).get(
            "n_scored_counter_candidates_total"),
        "falsifier_reexecuted": rec.get("falsifier_reexecuted"),
        "d2_path_scope_probe_reexecuted": rec.get("d2_path_scope_probe_reexecuted"),
        "frozen_bar_moved": rec.get("frozen_bar_moved"),
        "serve_verdict_issued": rec.get("serve_verdict_issued"),
        "disclosures": {
            "no_falsifier_rerun": True,
            "no_d2_probe_rerun": True,
            "no_174k_benchmark_rerun": True,
            "no_synthetic_stand_in": True,
            "instrument_output_written_only_to_new_path": True,
        },
        "all_ok": ok,
        "claim_ceiling": ("Precondition-gate re-execution with the unmodified "
                          "frozen instrument. Decides ONLY whether the "
                          "conditional re-measure is executable; never runs it."),
    }
    EXEC.parent.mkdir(parents=True, exist_ok=True)
    if EXEC.is_file():
        print(json.dumps({"error": "refusing to overwrite existing file",
                          "path": str(EXEC.relative_to(REPO))}))
        return 2
    EXEC.write_text(json.dumps(exec_rec, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({"all_ok": ok, "verdict": rec.get("verdict"),
                      "preconditions": rec.get("preconditions"),
                      "failed_controls": rec.get("failed_controls"),
                      "instrument_unmodified": unmodified,
                      "hashes_before": before, "hashes_after": after,
                      "output": str(OUT.relative_to(REPO)),
                      "execution_record": str(EXEC.relative_to(REPO))},
                     indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
