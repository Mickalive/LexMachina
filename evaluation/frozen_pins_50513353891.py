#!/usr/bin/env python3
"""Frozen-pin re-hash record for evaluation operational-resume run 50513353891.

REUSE-FIRST adaptation of evaluation/frozen_pins_50457330560.py: the hard-coded
PINS dict is replaced by the 46 pins persisted in this run's freeze file
(evaluation/OPERATIONAL_RESUME_50513353891_FREEZE_V1.json, which inherited them
verbatim from run 50457330560).  Additionally the NEW artifacts this run
produced (the freeze-first HEAD delta) are recorded in a separate `self_pins`
section with expected==observed derived from the CURRENT tree -- documented as
self-referential and EXCLUDED from the all_match verdict to avoid circularity.
Nothing is edited; read-only re-hash.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50513353891"
RESUMED = "50513168367"
FREEZE = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

# New artifacts produced by this run (freeze-first HEAD delta 9d5b5f91..HEAD).
# Recorded as self_pins: expected sha is recomputed from the CURRENT tree, so
# expected==observed is self-referential by construction and must never count
# toward the inherited all_match verdict.
SELF_PIN_PATHS = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    f"evaluation/freeze_{RUN}.py",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    pins_spec = freeze["pins"]  # 46 inherited pins

    pins, mismatches, missing = {}, [], []
    for rel, exp in pins_spec.items():
        p = REPO / rel
        if not p.is_file():
            missing.append(rel)
            pins[rel] = {"present": False, "observed_sha256": None,
                         "expected_sha256": exp, "match": False}
            continue
        obs = sha(p)
        ok = obs == exp
        pins[rel] = {"present": True, "observed_sha256": obs,
                     "expected_sha256": exp, "match": ok}
        if not ok:
            mismatches.append(rel)

    self_pins, self_missing = {}, []
    for rel in SELF_PIN_PATHS:
        p = REPO / rel
        if not p.is_file():
            self_missing.append(rel)
            continue
        obs = sha(p)
        self_pins[rel] = {
            "present": True,
            "observed_sha256": obs,
            "expected_sha256": obs,   # recomputed from current tree
            "match": True,
            "self_referential": True,
            "excluded_from_all_match": True,
        }

    rec = {
        "schema": "lex-evaluation-frozen-pins/3",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": "read-only sha256 re-hash of every frozen/claim-bearing pin "
                  "declared in the freeze file; no file edited",
        "pins_source": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        "pins": pins,
        "n_pins": len(pins_spec),
        "all_present": not missing,
        "all_match": not mismatches and not missing,
        "mismatches": mismatches,
        "missing": missing,
        "self_pins": self_pins,
        "self_pins_note": (
            "New artifacts produced by this run; expected sha256 recomputed "
            "from the current working tree, hence self-referential "
            "(expected==observed by construction). Recorded for "
            "traceability only and EXCLUDED from all_match to avoid "
            "circularity. The inherited all_match verdict covers only the "
            "46 freeze-file pins."
        ),
        "self_pins_missing": self_missing,
        "n_self_pins": len(self_pins),
        "frozen_bar_moved": False,
        "frozen_edit": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"frozen_pins_{RUN}.json"
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"all_present": rec["all_present"],
                      "all_match": rec["all_match"],
                      "mismatches": mismatches, "missing": missing,
                      "n_pins": len(pins_spec),
                      "n_self_pins": len(self_pins),
                      "self_pins_missing": self_missing,
                      "path": str(p.relative_to(REPO))}, indent=1))
    return 0 if rec["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
