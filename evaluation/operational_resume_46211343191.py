#!/usr/bin/env python3
"""Operational resume 46211343191: minimal executable CA falsifier + item-(2) gate.

WHAT THIS IS (FAST MVP MODE)
----------------------------
A compact, freeze-first producer instrument for the resumed evaluation cycle. It
does one executable thing: re-adjudicate the v68 ordered item-(2) precondition at
the CURRENT accepted product head and run the SMALLEST counter-authority
falsifier on the CURRENT frozen claims population using byte-pinned frozen
predicates, by hash-verified import. No predicate, threshold, bar, rubric or
verdict contract is defined here.

Reused by import, with digests checked before and after execution:
  * evaluation.counter_evidence_quality_benchmark  (frozen D1-D4 classifier)
  * evaluation.mapping_free_recall_falsifier       (surface/source/dup/language)
  * evaluation.fast_mvp_current_head_ca_falsifier  (C1-C4 controls, score_bundle)
  * evaluation.post_repair_family_ca_falsifier     (precondition gate, sweeps)

Exit codes: 0 informative verdict | 1 falsified | 2 NOT_MEASURED_VACUOUS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation import counter_evidence_quality_benchmark as CQ  # noqa: E402
from evaluation import mapping_free_recall_falsifier as MF  # noqa: E402
from evaluation import fast_mvp_current_head_ca_falsifier as FAS  # noqa: E402
from evaluation import post_repair_family_ca_falsifier as PRF  # noqa: E402

SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json"
PRIOR_HYP_REL = (
    "evaluation/POST_REPAIR_FAMILY_CA_FALSIFIER_40258497460_HYPOTHESIS_V1.json")
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")
DEFAULT_OUT = REPO_ROOT / "results/evaluation/operational_resume_46211343191"
EXIT_OK, EXIT_FALSIFIED, EXIT_VACUOUS = 0, 1, 2
SOUND_ROW_ID = "bstger_SK.2023.49"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str, cwd: Path = REPO_ROOT) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True,
                           text=True, timeout=30)
        return p.stdout.strip() or None
    except Exception:
        return None


def numeric_environment() -> dict:
    env = {"python": platform.python_version(), "platform": platform.platform()}
    for mod in ("numpy", "scipy", "sklearn"):
        try:
            m = __import__(mod)
            env[mod] = getattr(m, "__version__", "unknown")
        except Exception:
            env[mod] = "NOT_IMPORTABLE"
    return env


def verify_pins(freeze: dict, mount: Path) -> dict:
    checks: dict[str, bool] = {
        "hypothesis_sha_matches_freeze":
            sha256_file(REPO_ROOT / HYP_REL) == freeze["run_hypothesis_sha256_at_freeze"],
        "product_mount_head":
            git("rev-parse", "HEAD", cwd=mount) == freeze["product_mount_head_at_freeze"],
        "evaluation_snapshot_head":
            git("rev-parse", "HEAD") == freeze["evaluation_snapshot_head_at_freeze"],
    }
    for rel, expected in freeze["frozen_inputs_at_freeze"].items():
        checks[f"frozen_input:{rel}"] = sha256_file(REPO_ROOT / rel) == expected
    state_observed = sha256_file(REPO_ROOT / "state/evaluation.json")
    return {
        "all_match": all(checks.values()),
        "checks": checks,
        "product_state_json_observed": sha256_file(mount / "state/product.json"),
        "product_state_json_at_freeze": freeze["product_state_json_at_freeze"],
        "state_evaluation_json_observed_at_execution": state_observed,
        "state_evaluation_json_at_freeze": freeze["state_evaluation_json_at_freeze"],
        "note": "state/evaluation.json is deliberately expected to change AFTER this "
                "execution (additive state hygiene); it is disclosed, never a blocking pin.",
    }


def population_set_relations(mount: Path, population: list[dict]) -> dict:
    """Requirement 16: verify the frozen claims population as a SET RELATION."""
    frozen_paths = {b["path"] for b in population}
    matching, drifted, missing = [], [], []
    for entry in population:
        p = mount / entry["path"]
        if not p.is_file():
            missing.append(entry["path"])
        elif sha256_file(p) == entry["sha256"]:
            matching.append(entry["path"])
        else:
            drifted.append(entry["path"])
    observed = PRF.post_repair_inventory(mount)
    observed_paths = {b["path"] for b in observed}
    return {
        "frozen_population_n": len(frozen_paths),
        "byte_identical_n": len(matching),
        "byte_identical": sorted(matching),
        "drifted_n": len(drifted),
        "drifted": sorted(drifted),
        "missing_n": len(missing),
        "missing": sorted(missing),
        "current_content_filter_inventory_n": len(observed_paths),
        "current_inventory_only_n": len(observed_paths - frozen_paths),
        "current_inventory_only": sorted(observed_paths - frozen_paths),
        "frozen_population_not_in_current_inventory_n":
            len(frozen_paths - observed_paths),
        "frozen_population_not_in_current_inventory":
            sorted(frozen_paths - observed_paths),
        "interpretation": "The frozen claims population is kept intact under the "
                          "append-only rule; the current inventory is published as a "
                          "set relation and is never silently substituted.",
    }


def evaluate(run_id: str, mount: Path) -> dict:
    hyp = json.loads((REPO_ROOT / HYP_REL).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / FREEZE_REL).read_text(encoding="utf-8"))
    prior = json.loads((REPO_ROOT / PRIOR_HYP_REL).read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / "evaluation/frozen_bars/RULES_LABEL.json")
                       .read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])

    pins_before = verify_pins(freeze, mount)
    classification_sha = sha256_file(Path(CQ.__file__))
    controls = FAS.controls(scored, classification_sha)

    # Half 1: item-(2) precondition via the accepted adapter, unchanged.
    precondition = PRF.precondition_gate(prior, mount)

    # Half 2: smallest executable CA falsifier on the frozen claims population.
    population = prior["population_FROZEN"]["bundles"]
    population_relation = population_set_relations(mount, population)
    scorable = [b for b in population if b["path"] in population_relation["byte_identical"]]
    bundles = [FAS.score_bundle(mount, b, scored) for b in scorable]
    sweeps = PRF.downgraded_row_sweep(mount, scorable, scored)

    pins_after = verify_pins(freeze, mount)
    enriched = [b for b in bundles if b["enriched"]]
    not_enriched = [b for b in bundles if not b["enriched"]]

    n_with_scored = sum(1 for b in enriched
                        if b["n_counter_evidence_verified_scored_rows"] >= 1)
    n_with_sound = sum(1 for b in enriched if b["n_sound_verified_scored_rows"] >= 1)
    all_enriched_defective = bool(enriched) and all(
        b["n_counter_evidence_verified_scored_rows"] >= 1
        and b["n_defective_verified_scored_rows"]
        == b["n_counter_evidence_verified_scored_rows"] for b in enriched)

    vacuous: list[str] = []
    if not pins_before["all_match"]:
        vacuous.append("frozen input pin drift before execution")
    if not pins_after["all_match"]:
        vacuous.append("frozen input pin drift after execution")
    if not controls["all_hold"]:
        vacuous.append("control failure")
    if population_relation["drifted_n"] or population_relation["missing_n"]:
        vacuous.append("frozen claims population drift")
    if any(b["source_validity"]["n_rows_missing_id_or_url"] for b in enriched):
        vacuous.append("source validity failure")
    if any(b["duplicate_suppression"]["duplicates"] for b in enriched):
        vacuous.append("duplicate suppression failure")
    if any(b["language_robustness"]["language_distribution"].get("UNLABELLED", 0)
           for b in enriched):
        vacuous.append("language robustness failure")
    if any(b["frozen_surface_gate"]["n_issued"] != 0 for b in not_enriched):
        vacuous.append("NOT-ENRICHED control has n_issued != 0")
    if n_with_scored == 0:
        vacuous.append("no enriched bundle carries a verified scored counter row")

    if vacuous:
        verdict, exit_code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    elif all_enriched_defective:
        verdict, exit_code = "CAPABILITY_FALSIFIED_CONTENT_DEFECTIVE", EXIT_FALSIFIED
    elif n_with_sound >= 1:
        verdict, exit_code = "SOUND_COUNTER_ROW_PRESENT", EXIT_OK
    else:
        verdict, exit_code = "PARTIAL_OR_UNEXPECTED", EXIT_OK

    histogram = FAS._histogram(bundles)
    distinct_defective = sorted({
        r["decision_id"] for b in bundles for r in b["verified_scored_rows"]
        if r["defects"]})

    h2_ready = bool(precondition["H2_precondition_full_family_regenerated"])
    item2_status = (
        "DISCRIMINATING_AND_READY_BUT_NOT_EXECUTED_IN_THIS_FAST_RUN"
        if h2_ready else precondition["item_2_full_protocol_status"])

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": str(run_id),
        "direction_version": hyp["direction_version"],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "resumed_run_id": hyp["resumed_run_id"],
        "hypothesis": {"path": HYP_REL, "sha256": sha256_file(REPO_ROOT / HYP_REL)},
        "freeze_record": {"path": FREEZE_REL, "sha256": sha256_file(REPO_ROOT / FREEZE_REL)},
        "instrument": {"path": "evaluation/operational_resume_46211343191.py",
                       "sha256": sha256_file(Path(__file__))},
        "frozen_predicates_reused": {
            "evaluation/counter_evidence_quality_benchmark.py": classification_sha,
            "evaluation/mapping_free_recall_falsifier.py": sha256_file(Path(MF.__file__)),
            "evaluation/fast_mvp_current_head_ca_falsifier.py": sha256_file(Path(FAS.__file__)),
            "evaluation/post_repair_family_ca_falsifier.py": sha256_file(Path(PRF.__file__)),
        },
        "numeric_environment": numeric_environment(),
        "product_mount": str(mount),
        "product_mount_head": git("rev-parse", "HEAD", cwd=mount),
        "product_accepted_cycle": hyp["population_FROZEN"]["product_accepted_cycle"],
        "product_acceptance_both_halves": hyp["population_FROZEN"][
            "product_acceptance_both_halves_of_requirement_4"],
        "pins_before_execution": pins_before,
        "pins_after_execution": pins_after,
        "controls": controls,
        "frozen_scored_statuses": scored,
        "item_2_precondition": precondition,
        "frozen_claims_population_set_relations": population_relation,
        "bundle_results": bundles,
        "n_bundles_scored": len(bundles),
        "n_enriched": len(enriched),
        "n_not_enriched": len(not_enriched),
        "aggregate": {
            "n_enriched_with_verified_scored_row": n_with_scored,
            "n_enriched_with_sound_row": n_with_sound,
            "all_enriched_rows_defective": all_enriched_defective,
            "defect_histogram": histogram,
            "distinct_defective_decision_ids": distinct_defective,
            "n_verified_scored_rows": sum(
                b["n_counter_evidence_verified_scored_rows"] for b in bundles),
            "n_defective_verified_scored_rows": sum(
                b["n_defective_verified_scored_rows"] for b in bundles),
            "n_sound_verified_scored_rows": sum(
                b["n_sound_verified_scored_rows"] for b in bundles),
        },
        "sweeps": sweeps,
        "BEFORE_REPORT_ONLY": {
            "40105794124_FAST_MVP_falsifier": {
                "defect_histogram": {"D2_letterhead_zone": 2,
                                     "D3_markup_residue": 2,
                                     "D4_language_marker_mismatch": 1},
                "source": "state/evaluation.json fast_mvp_current_head_ca_falsifier_40105794124 (ACCEPTED)"},
            "40062917685_frozen_probe_baseline": {
                "defect_histogram": {"D2_letterhead_zone": 10,
                                     "D3_markup_residue": 4,
                                     "D4_language_marker_mismatch": 4},
                "source": "accepted H2 probe baseline in state/evaluation.json"},
            "note": "Copied verbatim from accepted artifacts; never recomputed or moved.",
        },
        "verdict": verdict,
        "exit_code": exit_code,
        "falsification_proven": exit_code == EXIT_FALSIFIED,
        "vacuous_reasons": vacuous,
        "ordered_work_status": {
            "item_1": "DISCHARGED_ELSEWHERE (BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md); not re-run",
            "item_2": item2_status,
            "item_3": "STANDING_FALSIFICATION_RECORD_KEPT; not re-run on packet-of-record 39319405429",
            "item_5": "APPLIED: this is the concrete deliverable that avoids a second zero-delta dispatch; recorded as OPERATIONAL verification at a new product head, not as a new accepted content finding",
        },
        "claim_ceiling": (
            "A verification re-execution of the frozen smallest CA falsifier on the "
            "FROZEN 50-member claims population at the current accepted product head. "
            "It confirms or contradicts the accepted 40258497460 content result on "
            "those bytes; it does NOT discharge v68 item (2), does NOT score the "
            "packet-of-record, does NOT re-run d2_path_scope_probe as the ordered "
            "re-measure, does NOT touch any frozen bar and issues NO serve verdict. "
            "No map-usefulness, live-latency or human-gate claim is made."),
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "no_universal_174k_rerun": True,
        "multilingual_provenance_reuse": {
            "record": "results/evaluation/test_retrieval_benchmark_40143419165.json",
            "sha256": sha256_file(REPO_ROOT / "results/evaluation/test_retrieval_benchmark_40143419165.json"),
            "status": "ACCEPTED 38/38 reused as evidence, NOT re-executed (numpy/scipy/sklearn/pytest unavailable in this fast producer image)",
        },
        "code_fix_after_freeze": [],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="46211343191")
    ap.add_argument("--product-mount", type=Path, default=DEFAULT_MOUNT)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)

    rec = evaluate(args.run_id, args.product_mount)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"run_{args.run_id}.json"
    out.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": rec["verdict"], "exit_code": rec["exit_code"],
        "vacuous_reasons": rec["vacuous_reasons"],
        "product_head": rec["product_mount_head"],
        "pins_all_match": rec["pins_before_execution"]["all_match"]
                          and rec["pins_after_execution"]["all_match"],
        "controls_all_hold": rec["controls"]["all_hold"],
        "precondition_leg": rec["item_2_precondition"]["item_2_leg_status"],
        "item_2": rec["ordered_work_status"]["item_2"],
        "defect_histogram": rec["aggregate"]["defect_histogram"],
        "false_rejects": rec["sweeps"]["false_rejects_n"],
        "path_scope_residual_cleared": rec["sweeps"]["path_scope_residual_cleared"],
        "sound_row_preserved": rec["sweeps"]["sound_row_preserved"],
        "record": str(out),
    }, indent=1))
    return rec["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
