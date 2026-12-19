#!/usr/bin/env python3
"""Recheck records for v68 ordered item (2) and frozen pins, run 50448456158.

Reads the wrapper output item2_gate_execution_50448456158.json and re-hashes
frozen pins to emit:
  * item2_claim_recheck_50448456158.json  - gate verdict/preconditions summary
  * frozen_pins_50448456158.json          - pin re-hash table
Read-only with respect to state, frozen artifacts and gates.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py":
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json":
        "2df1311679196709c44fa9421af6480bce032e7692c8b446f53e816ae65362fb",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json":
        "775e7623bdbd54ea64dea79d16e96378d85830ba5fe915f5ade84dbd322431b6",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json":
        "64b2ff502b5bacf2cd4f7047e9b51c457bf5e326875b81bdce35256a683093a8",
    "results/evaluation/operational_resume_50445431646/verification_50446207151.json":
        "4ad883ce06e8fb7718264e15cdc86149112813f4c84f0617d5983df9488317ae",
    "results/evaluation/operational_resume_50445431646/final_checks_50446207151.json":
        "685730e817bc4f94f4ae80659099ba87f0b437ae31a35eb89cb40f55e69c1699",
    "reports/evaluation/OPERATIONAL_RESUME_50445431646_AUDIT_READY.md":
        "15c04e82715446be542c477c46a523c17f29734f899458d9927bb91b72dada20",
    "evaluation/OPERATIONAL_RESUME_50446207151_HYPOTHESIS_V1.json":
        "3c417afef8bc6f22e942f20622501442035af1beffb2057afae18b2d44a6195f",
    "evaluation/OPERATIONAL_RESUME_50446207151_FREEZE_V1.json":
        "b921cff70bc85313e7cd77ab8ff30dcb77a86fc9cc7557b31b065ddb22d9f805",
    "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json":
        "fc16e069ee6392e6ccbba94be8835f2381c9ac59ccff05fea4f75008397e9b2e",
    "results/evaluation/operational_resume_50445431646/append_only_remediation_50446207151.json":
        "4a954b670690a375271394e679e78c90711146b97fcd3596b1d3ee18cb9df6d9",
    "reports/evaluation/APPEND_ONLY_FREEZE_VIOLATION_CORRECTION_50445431646_v68.md":
        "4fbc406de1a478173a71c3715988c9a201d4960fa529b88e6da0abad26a36c9f",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    w = json.loads((OUT / f"item2_gate_execution_{RUN}.json").read_text(encoding="utf-8"))
    out_rec = REPO / w["out"]
    regate = json.loads(out_rec.read_text(encoding="utf-8"))
    item2 = {
        "schema": "lex-evaluation-v68-item2-claim-recheck/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": "(2) conditional re-measure not executable yet",
        "verdict": w["verdict"],
        "preconditions": w["preconditions"],
        "failed_controls": w["failed_controls"],
        "matches_prior_50446207151_recheck": w["matches_prior_50446207151_recheck"],
        "matches_prior_50442435628_recheck": w["matches_prior_50442435628_recheck"],
        "matches_prior_50441026324_recheck": w["matches_prior_50441026324_recheck"],
        "identical_verdict_and_preconditions": w["identical_verdict_and_preconditions"],
        "recheck_path": w["out"],
        "recheck_sha256": sha(out_rec),
        "instrument_unmodified": w["instrument_unmodified"],
        "instrument_sha256": w["instrument_sha256"],
        "conditional_remeasure_executed": False,
        "falsifier_rerun": False,
        "synthetic_standin": False,
        "universal_174k_benchmark_rerun": False,
        "frozen_bar_moved": bool(regate.get("frozen_bar_moved")),
        "frozen_edit": bool(regate.get("frozen_edit")),
        "serve_verdict_issued": bool(regate.get("serve_verdict_issued")),
        "posture": regate.get("posture"),
        "decision_rule": regate.get("preconditions", {}).get("decision_rule"),
    }
    (OUT / f"item2_claim_recheck_{RUN}.json").write_text(
        json.dumps(item2, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    pins = {}
    for rel, exp in PINS.items():
        p = REPO / rel
        obs = sha(p) if p.is_file() else None
        pins[rel] = {"present": p.is_file(), "expected_sha256": exp,
                     "observed_sha256": obs, "match": obs == exp}
    fp = {
        "schema": "lex-evaluation-frozen-pins-recheck/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "all_present": all(v["present"] for v in pins.values()),
        "all_match": all(v["match"] for v in pins.values()),
        "mismatches": [r for r, v in pins.items() if not v["match"]],
        "pins": pins,
        "frozen_edit": False,
    }
    (OUT / f"frozen_pins_{RUN}.json").write_text(
        json.dumps(fp, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"item2_verdict": item2["verdict"],
                      "item2_identical_to_prior": item2["identical_verdict_and_preconditions"],
                      "pins_all_match": fp["all_match"],
                      "pins_mismatches": fp["mismatches"]}, indent=1))
    return 0 if (fp["all_match"] and item2["identical_verdict_and_preconditions"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
