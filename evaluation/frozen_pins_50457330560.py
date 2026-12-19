#!/usr/bin/env python3
"""Frozen-pin re-hash record for evaluation operational-resume run 50457330560.

Re-hashes every frozen/claim-bearing pin this chain tracks (frozen bars, frozen
instruments, the v68 item-(2) gate hypothesis/freeze pair, the item-(1)
correction report, the standing falsification records, the last completed
operational-resume battery 50448456158, the predecessor run 50451957263 freeze
pair and preserved battery artifacts, the snapshot artifacts added by run
50456253190, the F-3B restored canonical paths and the inherited
producer-authored audit-namespace path). Nothing is edited; read-only re-hash.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json": "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json": "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json": "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py": "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py": "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/v68_item2_precondition_gate_v2.py": "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json": "2df1311679196709c44fa9421af6480bce032e7692c8b446f53e816ae65362fb",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json": "775e7623bdbd54ea64dea79d16e96378d85830ba5fe915f5ade84dbd322431b6",
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json": "c82387766e4ab08c007fb4139f05639591b9b4bc036e2ecc47c7d599884eb668",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md": "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json": "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json": "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f",
    "results/evaluation/operational_resume_50446207151/verification_50448456158.json": "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10",
    "results/evaluation/operational_resume_50446207151/final_checks_50448456158.json": "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c",
    "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md": "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b",
    "evaluation/OPERATIONAL_RESUME_50448456158_HYPOTHESIS_V1.json": "10351c3c2097feebc43517ad8d24397afbe22d65250c872da69f62fb56e00b5e",
    "evaluation/OPERATIONAL_RESUME_50448456158_FREEZE_V1.json": "d443ff018f42e83d0c631de107e61e26933ed3ae23f7f19bfd8f7f930f0c9c28",
    "results/evaluation/v68_item2_precondition_gate/50448456158_recheck.json": "d9bb1d1fe05c63460ed4a95d4820f3fa449ccaec63460ea1b498e7064301d640",
    "evaluation/OPERATIONAL_RESUME_50451957263_HYPOTHESIS_V1.json": "f53e7877efb95d6d8ae08738353f96d3befbf13835cebc11e4243d064f7087b1",
    "evaluation/OPERATIONAL_RESUME_50451957263_FREEZE_V1.json": "516ecc3a79728df50a6bb26cb1ae2f6fb2d6d9e19f25c3aa11bf4221e4bb95a0",
    "results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json": "db409c6cf24f57507cb01fbbb60fec3587abd3b9bacf9ca7c7f0b7d124d9aa86",
    "results/evaluation/operational_resume_50451397349/frozen_pins_50451957263.json": "86fb4bd797c6c5adad82d25a3b956d94bdd964f9ddf52111e235be9b2bce9320",
    "results/evaluation/operational_resume_50451397349/preserved_snapshot_verification_50451957263.json": "be76325cf6a9b658e7cc00f47863a18dba778cc31ab7424fd25cd9dc0487ade2",
    "results/evaluation/operational_resume_50451397349/snapshot_report_claim_verification_50451957263.json": "8aed3b7aa73c4391ffb99c1fc9feeb8cc51ed56f5ee2262ddc6a11ef78b7a388",
    "results/evaluation/operational_resume_50451397349/item1_claim_reverification_50451957263.json": "ce6445a4fed0cd84b6d6d511cee5148a5c3a280c0096774fd18cedcc23be583e",
    "results/evaluation/operational_resume_50451397349/item2_gate_execution_50451957263.json": "0c0f79e98b5ed46846bd1b3b30da25e2e53f1f874df307da0f701e004f13b86c",
    "results/evaluation/operational_resume_50451397349/item3_record_check_50451957263.json": "339d5fe9260362d4a6b68111a7de42330c9a486af69f8bb9703bc18bc6cda532",
    "results/evaluation/operational_resume_50451397349/item4_report_only_50451957263.json": "dbeb0b7f652d8e04c0231a82d4fd8c7bb34ca66f50eaa08540d7e20b9bfe4faa",
    "results/evaluation/operational_resume_50451397349/item5_no_rederivation_50451957263.json": "8e23446585d468ab0603d1c00deb0bc166185b09c28def9dafbc5a063efb7bcf",
    "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json": "37811b104ded918096a185a1ff3a1113b3bd7d3838d3d528df3f326f3ecba505",
    "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json": "15df6daa8668fc7fb4db5e74afdc671f1cd9e9f9b2c7921db9479799511631ef",
    "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json": "018dc743d9c3735e13be9bf79dd71a496a577ee65b669dbc029b81ad45dbe895",
    "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json": "cdbd241db210866a97ac4a30bacd27145990a7536bdab48b8e59aa567e4a16e6",
    "results/evaluation/operational_resume_50451397349/test_shim_50451957263_post.json": "c364ac6354eb2f1286d96200c80524363270cd395a99662094311ab524079229",
    "results/evaluation/operational_resume_50451957263/verification_50456253190.json": "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911",
    "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md": "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc",
    "results/audit/evaluation/CYCLE_50450623167_GATE.json": "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json": "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json": "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json": "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md": "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
    "evaluation/OPERATIONAL_RESUME_50457330560_HYPOTHESIS_V1.json": "0c8f90b03c23ad4a6ceecfa4cb0057591bb3b63ae7b201a04409774c9932960b",
    "evaluation/OPERATIONAL_RESUME_50457330560_FREEZE_V1.json": "da57f0ad87be1adae5b4a6242423cb9fbac84d73f8f71df871e3b6c7aa56a679"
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
        "schema": "lex-evaluation-frozen-pins/3",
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
