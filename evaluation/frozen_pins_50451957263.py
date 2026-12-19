#!/usr/bin/env python3
"""Frozen-pin re-hash record for evaluation operational-resume run 50451957263.

Re-hashes every frozen/claim-bearing pin this chain tracks (frozen bars, frozen
instruments, the v68 item-(2) gate hypothesis/freeze pair, the item-(1)
correction report, the standing falsification records and the last completed
operational-resume battery) and records match/mismatch honestly. Nothing is
edited; this is a read-only re-hash.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50451957263"
RESUMED = "50451397349"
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
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json":
        "c82387766e4ab08c007fb4139f05639591b9b4bc036e2ecc47c7d599884eb668",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json":
        "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f",
    "results/evaluation/operational_resume_50446207151/verification_50448456158.json":
        "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10",
    "results/evaluation/operational_resume_50446207151/final_checks_50448456158.json":
        "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c",
    "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md":
        "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b",
    "results/evaluation/v68_item2_precondition_gate/50448456158_recheck.json":
        "d9bb1d1fe05c63460ed4a95d4820f3fa449ccaec63460ea1b498e7064301d640",
    "evaluation/OPERATIONAL_RESUME_50451957263_HYPOTHESIS_V1.json":
        "f53e7877efb95d6d8ae08738353f96d3befbf13835cebc11e4243d064f7087b1",
    "evaluation/OPERATIONAL_RESUME_50451957263_FREEZE_V1.json":
        "516ecc3a79728df50a6bb26cb1ae2f6fb2d6d9e19f25c3aa11bf4221e4bb95a0",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    pins, mismatches, missing = {}, [], []
    for rel, exp in PINS.items():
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
    rec = {
        "schema": "lex-evaluation-frozen-pins/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": "read-only sha256 re-hash of every frozen/claim-bearing pin; "
                  "no file edited",
        "pins": pins,
        "n_pins": len(PINS),
        "all_present": not missing,
        "all_match": not mismatches and not missing,
        "mismatches": mismatches,
        "missing": missing,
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
                      "n_pins": len(PINS)}, indent=1))
    return 0 if rec["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
