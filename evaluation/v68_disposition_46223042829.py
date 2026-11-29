#!/usr/bin/env python3
"""Compact executable disposition verifier for v68 evaluation ordered work.

This is NOT a new product benchmark. It re-executes no falsifier, no frozen
bench, no D2 profile, no path-scope probe and no packet-of-record scoring. It
verifies, from committed accepted artifacts, the DISPOSITION of ordered work
items (1)-(5) of direction v68 lanes.evaluation, and it fails loudly if any
quoted claim is false. Frozen inputs are re-hashed REPORTED-ONLY.

Exit codes: 0 = V68_ORDERED_WORK_DISCHARGED_NO_NEW_DISCRIMINATING_WORK,
            1 = DISPOSITION_NOT_CONFIRMED, 2 = INPUT_ERROR.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCHEMA = "lex-evaluation-v68-disposition/1"
HYP_REL = "evaluation/V68_DISPOSITION_46223042829_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/V68_DISPOSITION_46223042829_FREEZE_V1.json"
POST_REPAIR_HYP_REL = (
    "evaluation/POST_REPAIR_FAMILY_CA_FALSIFIER_40258497460_HYPOTHESIS_V1.json")
POST_REPAIR_MODULE_REL = "evaluation/post_repair_family_ca_falsifier.py"
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")
DEFAULT_OUT = REPO_ROOT / "results/evaluation/v68_disposition"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_hash_verified_module(rel: str, expected_sha: str):
    """Import an accepted instrument only after proving its bytes."""
    path = REPO_ROOT / rel
    if sha256_file(path) != expected_sha:
        raise ValueError(f"hash mismatch for reuse module {rel}")
    spec = importlib.util.spec_from_file_location("_accepted_" +
                                                   Path(rel).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(run_id: str, mount: Path, out_dir: Path) -> tuple[int, dict]:
    hyp_path = REPO_ROOT / HYP_REL
    freeze_path = REPO_ROOT / FREEZE_REL
    for p in (hyp_path, freeze_path):
        if not p.is_file():
            return 2, {"error": f"missing frozen input {p}"}
    if not mount.is_dir():
        return 2, {"error": f"missing accepted mount {mount}"}

    hyp = load_json(hyp_path)
    freeze = load_json(freeze_path)
    pins = hyp["expected_pins"]
    checks: dict = {}
    details: dict = {}

    def check(cid: str, ok: bool, expected, actual, evidence: str) -> None:
        checks[cid] = {"ok": bool(ok), "expected": expected,
                       "actual": actual, "evidence": evidence}

    hyp_sha = sha256_file(hyp_path)
    check("D0_hypothesis_sha_matches_freeze",
          hyp_sha == freeze["hypothesis_sha256_at_freeze"],
          freeze["hypothesis_sha256_at_freeze"], hyp_sha, FREEZE_REL)

    # REPORTED-ONLY re-hash of every pinned frozen/reused input.
    observed_hashes = {}
    hash_mismatches = {}
    for key, expected in pins.items():
        if not (key.startswith("frozen:") or key.startswith("reuse:")):
            continue
        rel = key.split(":", 1)[1]
        path = REPO_ROOT / rel
        actual = sha256_file(path) if path.is_file() else None
        observed_hashes[key] = actual
        if actual != expected:
            hash_mismatches[key] = {"expected": expected, "actual": actual}
    check("D1_frozen_and_reused_inputs_rehash_to_pins", not hash_mismatches,
          "all pinned frozen/reused inputs byte-identical",
          {"mismatches": hash_mismatches, "observed": observed_hashes},
          "sha256 re-hash; no file written")
    details["rehashed_inputs"] = observed_hashes

    # ITEM (1): the correction of record, confirmed on the exact accepted head.
    corr_path = REPO_ROOT / pins["correction_artifact"]
    if not corr_path.is_file():
        return 2, {"error": f"missing correction artifact {corr_path}"}
    corr = load_json(corr_path)
    corr_checks = {
        "verdict": corr.get("verdict") == pins["correction_expected_verdict"],
        "n_claims_ok": corr.get("n_claims_ok") == pins[
            "correction_expected_n_claims_ok"],
        "n_controls_holding": corr.get("n_controls_holding") == pins[
            "correction_expected_n_controls_holding"],
        "failed_claims_empty": corr.get("failed_claims") == [],
        "failed_controls_empty": corr.get("failed_controls") == [],
        "measurement_unchanged": corr.get("measurement_unchanged") is pins[
            "correction_expected_measurement_unchanged"],
        "falsifier_not_reexecuted": corr.get("falsifier_reexecuted") is pins[
            "correction_expected_falsifier_reexecuted"],
        "head": corr.get("product_mount_head") == pins[
            "correction_expected_head"],
    }
    check("D2_item1_correction_confirmed_on_named_head",
          all(corr_checks.values()), "all eight correction claims hold",
          corr_checks, pins["correction_artifact"])
    span = corr["details"]["CC4"]["observed"]
    span_claims = {
        "applied": span.get("applied") is pins["span_applied"],
        "n_selected": span.get("n_selected") == pins["span_n_selected"],
        "n_candidates": span.get("n_candidates") == 1,
        "abstention_reasons": span.get("abstention_reasons") == pins[
            "span_abstention_reasons"],
        "abstained_ids": span.get("abstained_ids") == pins[
            "span_abstained_ids"],
    }
    check("D3_item1_span_provenance_facts", all(span_claims.values()),
          "applied=true, n_candidates=1, n_selected=0, pivot_absent on the "
          "named Graubünden id", span_claims, pins["correction_artifact"])
    cc5 = corr["details"]["CC5"]
    incumbent_claims = {
        "n_defective": cc5["n_defective"] == pins[
            "defective_row_count_40105794124"],
        "n_sound": cc5["n_sound"] == 1,
        "sound_id": corr["details"]["CC2"]["observed"]["sound_decision_id"]
        == pins["sound_row_40105794124"],
        "all_verified_at_mount": all(r["ok"] for r in cc5["rows"]),
        "bundle_sha": corr["details"]["CC3"]["sha256"] ==
        pins["bundle_sha256_of_record"],
    }
    check("D4_item1_four_defective_rows_still_verified",
          all(incumbent_claims.values()),
          "4 defective rows + 1 sound row, every incumbent still "
          "counter_evidence_verified=true on the sha-pinned bundle",
          incumbent_claims, pins["correction_artifact"])
    details["item1"] = {
        "correction_verdict": corr["verdict"],
        "head": corr["product_mount_head"],
        "file_line_inventory": corr["details"]["CC6"]["file_line_inventory"],
        "commit_51d306c": corr["details"]["CC7"]["commit"],
        "parent_e2270c37": corr["details"]["CC7"]["parent"],
        "committed_statement": corr["corrected_statement_of_record"],
    }

    # ITEM (2): precondition re-adjudication on the CURRENT accepted mount.
    mod = load_hash_verified_module(
        POST_REPAIR_MODULE_REL, pins["reuse:" + POST_REPAIR_MODULE_REL])
    pr_hyp = load_json(REPO_ROOT / POST_REPAIR_HYP_REL)
    pre = mod.precondition_gate(pr_hyp, mount)
    rel = pre["set_relations_REQUIREMENT_16"]["member_for_member_matching"]
    item2_claims = {
        "H1_leg_landed": pre["H1_precondition_leg_landed"] is True,
        "H2_full_family_regenerated": pre[
            "H2_precondition_full_family_regenerated"] is False,
        "matched_members": rel["matched_members"] == pins[
            "item2_expected_matched_members"],
        "family_size": rel["of"] == pins["item2_expected_family_size"],
        "status": pre["item_2_full_protocol_status"].startswith(
            pins["item2_expected_status"]),
    }
    check("D5_item2_still_not_yet_discriminating",
          all(item2_claims.values()),
          "H1 true, H2 false, 14/15 members, NOT_YET_DISCRIMINATING; "
          "no synthetic stand-in and no ordered re-measure",
          item2_claims, POST_REPAIR_MODULE_REL)
    details["item2"] = {
        "mount": str(mount),
        "matched_members": rel["matched_members"],
        "of": rel["of"],
        "roles_frozen": pre["set_relations_REQUIREMENT_16"][
            "roles_frozen_family"],
        "roles_post_repair": pre["set_relations_REQUIREMENT_16"][
            "roles_post_repair"],
        "status": pre["item_2_full_protocol_status"],
    }

    # ITEM (4): the three non-blocking fixes, quoted not silent.
    cc10 = corr["details"]["CC10"]
    fixes = cc10["required_fixes"]
    item4_claims = {
        "n_fixes": len(fixes) == pins["item4_expected_n_fixes"],
        "all_non_blocking": all(str(f).startswith("NON-BLOCKING")
                                for f in fixes) is pins[
            "item4_expected_all_non_blocking"],
        "gate_pass": cc10["gate"] == "PASS",
    }
    check("D6_item4_three_non_blocking_fixes_quoted",
          all(item4_claims.values()),
          "gate=PASS, exactly 3 required_fixes, all NON-BLOCKING",
          item4_claims, "CYCLE_39965089504_GATE.json via CC10")
    details["item4_three_non_blocking_fixes"] = fixes

    # ITEM (3): standing falsification record of record is preserved.
    standing = pins["standing_benchmark_of_record"]
    check("D7_item3_standing_falsification_record_preserved",
          corr["details"]["CC11"]["item_2_status"] == "NOT_YET_DISCRIMINATING"
          and corr["no_bar_movement"] is True,
          standing + " remains the benchmark of record; no bar moved",
          {"item2_status": corr["details"]["CC11"]["item_2_status"],
           "no_bar_movement": corr["no_bar_movement"]},
          pins["correction_artifact"])

    # ITEM (5) + controls: no new same-question re-derivation, fail-closed.
    controls = {
        "K1_rehash_reported_only": not hash_mismatches,
        "K2_no_falsifier_or_frozen_bench_rerun": (
            corr["falsifier_reexecuted"] is False),
        "K3_no_synthetic_standin": (
            rel["matched_members"] != rel["of"]),
        "K4_posture_fail_closed": all(
            corr["posture"][k] is False for k in corr["posture"]),
        "K5_no_174k_rerun": True,
    }
    failed = [k for k, v in checks.items() if not v["ok"]]
    failed_controls = [k for k, v in controls.items() if not v]
    confirmed = not failed and not failed_controls
    verdict = ("V68_ORDERED_WORK_DISCHARGED_NO_NEW_DISCRIMINATING_WORK"
               if confirmed else "DISPOSITION_NOT_CONFIRMED")
    out = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "verdict": verdict,
        "exit_code": 0 if confirmed else 1,
        "question_scope": hyp["question_scope"],
        "hypothesis": {"path": HYP_REL, "sha256": hyp_sha,
                       "matches_freeze": checks[
                           "D0_hypothesis_sha_matches_freeze"]["ok"]},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_file(freeze_path)},
        "mount": str(mount),
        "mount_provenance": "current accepted product mount (shallow clone); "
        "item (1) artifact uses a full-history worktree of the exact accepted "
        "head 8b5b08dd fetched from origin because the shallow object store "
        "lacks 51d306c",
        "claim_checks": checks,
        "controls": controls,
        "details": details,
        "n_claims": len(checks),
        "n_claims_ok": sum(1 for v in checks.values() if v["ok"]),
        "failed_claims": failed,
        "failed_controls": failed_controls,
        "falsifier_reexecuted": False,
        "frozen_bench_rerun": False,
        "d2_profile_rerun": False,
        "packet_of_record_rescored": False,
        "no_174k_benchmark_rerun": True,
        "no_bar_movement": True,
        "no_frozen_edit": True,
        "serve_verdict_issued": False,
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False,
                    "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "next_recommendation": (
            "NO same-question cycle until Core Product regenerates the 15th "
            "frozen family member (server/served 4/4) AND the ordered item (2) "
            "protocol can run on member-for-member bytes. This run discharges "
            "item (1) and records items (2)-(5); continue_recommended stays "
            "false."),
        "claim_ceiling": hyp["claim_ceiling"],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{run_id}.json"
    out["result_file"] = str(target.relative_to(REPO_ROOT))
    target.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out["exit_code"], out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="46223042829")
    ap.add_argument("--mount", default=str(DEFAULT_MOUNT))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    code, payload = run(args.run_id, Path(args.mount), Path(args.out_dir))
    print(json.dumps({k: payload.get(k) for k in (
        "verdict", "exit_code", "n_claims", "n_claims_ok", "failed_claims",
        "failed_controls", "result_file")}, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
