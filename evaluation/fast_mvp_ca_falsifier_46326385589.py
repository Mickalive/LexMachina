#!/usr/bin/env python3
"""FAST-MVP current-head counter-authority falsifier (run 46326385589).

Smallest executable retrieval/counter-authority benchmark on NEW accepted
product bytes (40247189361 slice family at product head 7be4480e). Reuses
frozen D1-D4 predicates and mapping-free surface/validity/duplicate helpers
by value; no threshold/rubric/verdict contract is re-derived. No 174k rerun.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import counter_evidence_quality_benchmark as CQ  # noqa: E402
from evaluation import mapping_free_recall_falsifier as MF  # noqa: E402

SCHEMA = "lex-evaluation-fast-mvp-ca-falsifier/1"
HYPOTHESIS_RELPATH = "evaluation/FAST_MVP_CA_FALSIFIER_46326385589_HYPOTHESIS_V1.json"
FREEZE_RELPATH = "evaluation/FAST_MVP_CA_FALSIFIER_46326385589_FREEZE_V1.json"
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/fast_mvp_ca_falsifier"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_NOT_VACUOUS = 0
EXIT_FALSIFIED = 1
EXIT_VACUOUS = 2


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mount_head(mount: Path) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(mount), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30)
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
    env["thread_env"] = {k: os.environ.get(k) for k in
                         ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    return env


def load_frozen() -> tuple[dict, dict, list[str]]:
    hyp = json.loads((REPO_ROOT / HYPOTHESIS_RELPATH).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / FREEZE_RELPATH).read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])
    return hyp, freeze, scored


def verify_pins(hyp: dict, freeze: dict) -> dict:
    rows = []
    ok = True

    def check(label: str, path: Path, expected: str) -> None:
        nonlocal ok
        actual = sha256_file(path) if path.is_file() else None
        match = actual == expected
        ok = ok and match
        rows.append({"input": label, "path": str(path), "expected": expected,
                     "actual": actual, "match": match})

    for rel, expected in (freeze.get("expected_repo_pins_before_execution") or {}).items():
        check(f"repo:{rel}", REPO_ROOT / rel, expected)
    pop = hyp["population_FROZEN"]
    mount = Path(pop["product_mount"])
    head = mount_head(mount)
    head_ok = head == pop["expected_product_mount_head"]
    ok = ok and head_ok
    rows.append({"input": "mount_head", "path": str(mount),
                 "expected": pop["expected_product_mount_head"],
                 "actual": head, "match": head_ok})
    for b in pop["bundles"]:
        check(f"bundle:{b['label']}", mount / b["path"], b["sha256"])
    return {"all_match": ok, "checks": rows}


def controls(scored: list[str], classification_sha: str) -> dict:
    c1_expected = "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
    c1 = {"control": "C1_frozen_predicate_instrument_sha", "holds": classification_sha == c1_expected,
          "measured": {"expected": c1_expected, "actual": classification_sha}}
    clean_evidence = (
        "Considérant que la résiliation du bail et le recours du locataire "
        "supposent le respect de l'art. 257d CO ; la jurisprudence limite "
        "néanmoins cette règle lorsque le bailleur accepte un paiement tardif.")
    clean = CQ.classify_verified_row({
        "decision_id": "SYNTHETIC_CONTROL_CLEAN", "counter_evidence": clean_evidence,
        "full_text": ("x" * 1000) + clean_evidence, "language": "fr",
        "counter_evidence_verified": True})
    c2 = {"control": "C2_clean_synthetic_row_must_pass",
          "holds": clean["class"] == "COUNTER_REASONING" and not clean["defects"],
          "measured": {"class": clean["class"], "defects": clean["defects"],
                       "grounded_in": clean["detail"].get("grounded_in"),
                       "first_offset": clean["detail"].get("first_offset")}}
    blank = CQ.classify_verified_row({
        "decision_id": "SYNTHETIC_CONTROL_BLANK", "counter_evidence": "",
        "language": "de", "counter_evidence_verified": True})
    c3 = {"control": "C3_blanked_synthetic_row_must_fail",
          "holds": "D1_empty_evidence" in blank["defects"],
          "measured": {"class": blank["class"], "defects": blank["defects"]}}
    empty_surface = MF.counter_authority_surface({"decisions": []}, scored)
    c4 = {"control": "C4_empty_bundle_must_have_zero_issued",
          "holds": empty_surface["n_issued"] == 0, "measured": empty_surface}
    battery = [c1, c2, c3, c4]
    return {"all_hold": all(c["holds"] for c in battery), "battery": battery}


def score_bundle(mount: Path, entry: dict, scored: list[str]) -> dict:
    path = mount / entry["path"]
    doc = json.loads(path.read_text(encoding="utf-8"))
    decisions = doc.get("decisions") or []
    surface = MF.counter_authority_surface(doc, scored)
    src = MF.source_validity(doc)
    dup = MF.duplicate_suppression(doc)
    lang = MF.language_robustness(doc)
    scored_set = {str(s).strip().lower() for s in scored}
    scored_rows = [r for r in decisions if str(r.get("counter_status") or "").strip().lower() in scored_set]
    verified_scored = [r for r in scored_rows if r.get("counter_evidence_verified") is True]
    classified = []
    for r in verified_scored:
        cl = CQ.classify_verified_row(r)
        classified.append({
            "decision_id": r.get("decision_id"),
            "counter_status": r.get("counter_status"),
            "counter_uncertainty": r.get("counter_uncertainty"),
            "language": r.get("language"),
            "class": cl["class"],
            "defects": cl["defects"],
            "evidence_head": cl["evidence_head"],
            "grounded_in": cl["detail"].get("grounded_in"),
            "first_offset": cl["detail"].get("first_offset"),
        })
    n_defective = sum(1 for c in classified if c["defects"])
    n_sound = sum(1 for c in classified if not c["defects"])
    prov = (doc.get("provenance") or {}).get("counter_evidence_span") or {}
    return {
        "label": entry["label"], "path": entry["path"], "sha256": sha256_file(path),
        "family": entry["family"], "role": entry["role"], "enriched": bool(entry["enriched"]),
        "n_decisions": len(decisions), "n_scored_rows": len(scored_rows),
        "n_counter_evidence_verified_scored_rows": len(verified_scored),
        "n_defective_verified_scored_rows": n_defective,
        "n_sound_verified_scored_rows": n_sound,
        "frozen_surface_gate": {"n_issued": surface["n_issued"],
                                "n_with_empty_evidence": surface["n_with_empty_evidence"],
                                "statuses_seen": surface["statuses_seen"],
                                "would_pass": surface["n_issued"] > 0 and surface["n_with_empty_evidence"] == 0},
        "source_validity": {"n_rows": src["n_rows"], "n_rows_missing_id_or_url": src["n_rows_missing_id_or_url"], "examples": src["examples"]},
        "duplicate_suppression": {"n_rows": dup["n_rows"], "n_distinct_decision_ids": dup["n_distinct_decision_ids"], "duplicates": dup["duplicates"]},
        "language_robustness": {"n_rows": lang["n_rows"], "n_distinct_languages": lang["n_distinct_languages"], "language_distribution": lang["language_distribution"]},
        "counter_evidence_span_provenance": {
            "applied": prov.get("applied"), "n_candidates": prov.get("n_candidates"),
            "n_selected": prov.get("n_selected"), "n_abstained": prov.get("n_abstained"),
            "abstention_reasons": prov.get("abstention_reasons"), "n_downgraded": prov.get("n_downgraded"),
            "downgraded_ids": prov.get("downgraded_ids"),
        },
        "verified_scored_rows": classified,
    }


def aggregate(bundles: list[dict]) -> dict:
    enriched = [b for b in bundles if b["enriched"]]
    hist: dict[str, int] = {}
    defective_ids = []
    for b in enriched:
        for r in b["verified_scored_rows"]:
            for d in r.get("defects") or []:
                hist[d] = hist.get(d, 0) + 1
            if r.get("defects"):
                defective_ids.append(r.get("decision_id"))
    return {
        "n_bundles": len(bundles), "n_enriched": len(enriched),
        "n_enriched_with_verified_scored_row": sum(1 for b in enriched if b["n_counter_evidence_verified_scored_rows"] > 0),
        "n_enriched_with_sound_counter_row": sum(1 for b in enriched if b["n_sound_verified_scored_rows"] > 0),
        "n_verified_scored_rows_total": sum(b["n_counter_evidence_verified_scored_rows"] for b in enriched),
        "n_defective_verified_scored_rows_total": sum(b["n_defective_verified_scored_rows"] for b in enriched),
        "defect_histogram": dict(sorted(hist.items())),
        "distinct_defective_decision_ids": sorted(set(defective_ids)),
    }


def verdict_of(agg: dict, pins: dict, ctrl: dict) -> tuple[str, int]:
    if not pins["all_match"] or not ctrl["all_hold"]:
        return "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    enriched = agg["n_enriched"]
    if enriched == 0 or agg["n_verified_scored_rows_total"] == 0 and agg["n_enriched_with_sound_counter_row"] == 0:
        # If no scored row anywhere on enriched bundles, vacuous.
        # But enriched bundles can have scored rows with verified false - check.
        pass
    # vacuous if no enriched bundle carries any scored row at all
    # we need to know from bundles; easier: pass in n_scored. handled in run.
    return "PARTIAL_OR_UNEXPECTED", EXIT_NOT_VACUOUS


def run(run_id: str, out_dir: Path, report_dir: Path, mount_path: Path) -> tuple[int, dict]:
    hyp, freeze, scored = load_frozen()
    pins_before = verify_pins(hyp, freeze)
    classification_sha = sha256_file(REPO_ROOT / "evaluation/counter_evidence_quality_benchmark.py")
    ctrl = controls(scored, classification_sha)
    mount = Path(hyp["population_FROZEN"]["product_mount"])
    bundles = [score_bundle(mount, b, scored) for b in hyp["population_FROZEN"]["bundles"]]
    pins_after = verify_pins(hyp, freeze)
    agg = aggregate(bundles)

    # verdict
    any_scored_on_enriched = any(b["n_scored_rows"] > 0 for b in bundles if b["enriched"])
    if not pins_before["all_match"] or not pins_after["all_match"] or not ctrl["all_hold"] or not any_scored_on_enriched:
        verdict, exit_code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    elif agg["n_defective_verified_scored_rows_total"] > 0:
        verdict, exit_code = "CAPABILITY_FALSIFIED_CONTENT_DEFECTIVE", EXIT_FALSIFIED
    elif agg["n_enriched_with_sound_counter_row"] > 0:
        verdict, exit_code = "SOUND_COUNTER_ROW_PRESENT", EXIT_NOT_VACUOUS
    else:
        verdict, exit_code = "PARTIAL_OR_UNEXPECTED", EXIT_NOT_VACUOUS

    # C4 natural control check
    first_page = next((b for b in bundles if b["label"] == "server_first_page_40247189361"), None)
    if first_page and first_page["frozen_surface_gate"]["n_issued"] != 0:
        verdict, exit_code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
        ctrl["all_hold"] = False
        ctrl["battery"].append({"control": "C4_natural_first_page", "holds": False, "measured": first_page["frozen_surface_gate"]})

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": hyp["direction_version"],
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entry_point": hyp["entry_point"],
        "instrument": {"path": HYPOTHESIS_RELPATH.replace("HYPOTHESIS","INSTRUMENT").replace("_HYPOTHESIS_V1.json",".py"),
                       "sha256": sha256_file(Path(__file__)), "status": "commit-time digest, not a freeze proof"},
        "hypothesis": {"path": HYPOTHESIS_RELPATH, "sha256": sha256_file(REPO_ROOT / HYPOTHESIS_RELPATH)},
        "freeze_record": {"path": FREEZE_RELPATH, "sha256": sha256_file(REPO_ROOT / FREEZE_RELPATH)},
        "frozen_input_rehash": {"before": pins_before, "after": pins_after},
        "product_mount": str(mount),
        "product_mount_head": mount_head(mount),
        "numeric_environment": numeric_environment(),
        "scored_statuses_from_frozen_rubric": scored,
        "controls": ctrl,
        "verdict": verdict,
        "exit_code": exit_code,
        "aggregate": agg,
        "bundles": bundles,
        "benchmark_of_record_untouched": True,
        "packet_of_record_39319405429_untouched": True,
        "no_new_thresholds": True,
        "no_174k_benchmark_rerun": True,
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "claim_ceiling": hyp["claim_ceiling"],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{run_id}.json"
    out_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        f"# FAST-MVP CA falsifier — run {run_id}",
        "",
        f"- Verdict: **{verdict}** (exit {exit_code})",
        f"- Product mount head: `{record['product_mount_head']}`",
        f"- Direction: v{record['direction_version']}",
        f"- Population: 6 bundles (4 offline flagship + 2 server) from 40247189361 family, sha256-pinned",
        f"- Pins before/after: {pins_before['all_match']}/{pins_after['all_match']}; controls: {ctrl['all_hold']}",
        f"- Enriched bundles: {agg['n_enriched']}; verified scored rows: {agg['n_verified_scored_rows_total']}; defective: {agg['n_defective_verified_scored_rows_total']}; sound rows: {sum(b['n_sound_verified_scored_rows'] for b in bundles if b['enriched'])}",
        f"- Defect histogram: {agg['defect_histogram'] or '{}'}",
        f"- Distinct defective decision IDs: {agg['distinct_defective_decision_ids'] or '[]'}",
        "",
        "## Per-bundle",
        "",
    ]
    for b in bundles:
        lines.append(f"- `{b['label']}` enriched={b['enriched']} scored={b['n_scored_rows']} verified={b['n_counter_evidence_verified_scored_rows']} defective={b['n_defective_verified_scored_rows']} sound={b['n_sound_verified_scored_rows']} surface_n_issued={b['frozen_surface_gate']['n_issued']} src_missing={b['source_validity']['n_rows_missing_id_or_url']} dupes={b['duplicate_suppression']['duplicates']}")
        for r in b["verified_scored_rows"]:
            lines.append(f"  - {r['decision_id']} [{r['counter_status']}] {r['class']} defects={r['defects']}")
    lines += [
        "",
        "## Claim ceiling",
        "",
        record["claim_ceiling"],
        "",
        "Benchmark of record (packet-of-record 39319405429, PRODUCT_FALSIFIED) untouched. No bar/rubric/threshold changed. No 174k rerun. No serve verdict.",
    ]
    (report_dir / f"FAST_MVP_CA_FALSIFIER_{run_id}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return exit_code, record


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default="46326385589")
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    ap.add_argument("--product-mount", default=str(DEFAULT_MOUNT))
    args = ap.parse_args()
    code, rec = run(args.run_id, Path(args.out_dir), Path(args.report_dir), Path(args.product_mount))
    print(json.dumps({"run_id": args.run_id, "verdict": rec["verdict"], "exit_code": code,
                      "n_defective": rec["aggregate"]["n_defective_verified_scored_rows_total"],
                      "n_sound": rec["aggregate"]["n_enriched_with_sound_counter_row"]}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
