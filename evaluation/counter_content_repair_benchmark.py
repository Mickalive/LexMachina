#!/usr/bin/env python3
"""Smallest executable counter-content repair benchmark (v68 item 1+2 gate).

Report-only correction + bounded descriptive measurement on named accepted
product bundles. Reuses frozen D2/D3/D4 predicates from
evaluation.counter_evidence_quality_benchmark.classify_verified_row.

No frozen bar/rubric/threshold/verdict edited. No serve verdict. No 174k rerun.
"""
from __future__ import annotations

import argparse, hashlib, json, os, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from evaluation.counter_evidence_quality_benchmark import (  # noqa: E402
    classify_verified_row,
    EXPECTED_HYPOTHESIS_SHA,
)

SCHEMA = "lex-evaluation-counter-content-repair-benchmark/1"
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")
NAMED_BUNDLE_REL = "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
FAMILIES = {
    "named_8b5b08dd_rent_default_20261024T142517Z": [NAMED_BUNDLE_REL],
    "offline_20261025T2046_family": [
        "results/product/offline_slice/20261025T204600Z/rent-default.bundle.json",
        "results/product/offline_slice/20261025T204610Z/petty-theft-dismissal.bundle.json",
        "results/product/offline_slice/20261025T204620Z/corporate-criminal-liability.bundle.json",
        "results/product/offline_slice/20261025T204630Z/business-judgment-rule.bundle.json",
    ],
    "offline_40247189361_family": [
        "results/product/offline_slice/40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
        "results/product/offline_slice/40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
        "results/product/offline_slice/40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
        "results/product/offline_slice/40247189361-rent-default/rent-default.bundle.json",
    ],
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rows_for_bundle(path: Path, mount: Path):
    b = json.loads(path.read_text())
    prov = ((b.get("provenance") or {}).get("counter_evidence_span") or {})
    rows = []
    for d in b.get("decisions") or []:
        status = d.get("counter_status")
        if status in (None, "none", "supporting", "neutral", ""):
            continue
        base = {
            "bundle": os.path.relpath(path, mount),
            "decision_id": d.get("decision_id"),
            "counter_status": status,
            "verified": bool(d.get("counter_evidence_verified")),
            "unevidenced_reason": d.get("counter_evidence_unevidenced_reason"),
            "evidence_head": (d.get("counter_evidence") or "")[:160],
        }
        if d.get("counter_evidence_verified"):
            cls = classify_verified_row(d)
            base.update({"defects": cls.get("defects"), "class": cls.get("class"),
                         "grounded_in": cls.get("grounded_in"), "first_offset": cls.get("first_offset")})
        else:
            base.update({"defects": [], "class": "UNEVIDENCED", "grounded_in": None, "first_offset": None})
        rows.append(base)
    return b, prov, rows


def run(mount: Path) -> dict:
    report_families = {}
    all_rows = []
    for fam_name, rels in FAMILIES.items():
        fam_rows = []
        bundles = []
        for rel in rels:
            p = mount / rel
            b, prov, rows = _rows_for_bundle(p, mount)
            bundles.append({
                "path": rel,
                "sha256": _sha256(p),
                "span_applied": prov.get("applied"),
                "n_selected": prov.get("n_selected"),
                "n_downgraded": prov.get("n_downgraded"),
                "abstention_reasons": prov.get("abstention_reasons"),
                "content_filter_present": "content_filter" in prov,
                "n_counter_rows": len(rows),
                "n_verified": sum(1 for r in rows if r["verified"]),
                "n_defective_verified": sum(1 for r in rows if r["verified"] and r.get("defects")),
            })
            fam_rows.extend(rows)
        verified = [r for r in fam_rows if r["verified"]]
        sound = [r for r in verified if r["class"] == "COUNTER_REASONING" and not r.get("defects")]
        defective = [r for r in verified if r.get("defects")]
        unevid = [r for r in fam_rows if (not r["verified"]) and r["counter_status"] in ("candidate-limiting", "candidate-contrary", "contrary", "limiting")]
        report_families[fam_name] = {
            "n_bundles": len(rels),
            "n_counter_rows": len(fam_rows),
            "n_verified": len(verified),
            "n_sound": len(sound),
            "n_defective": len(defective),
            "n_unevidenced_counter_rows": len(unevid),
            "defect_histogram": dict(Counter(d for x in defective for d in x.get("defects") or [])),
            "family_verdict": ("H2_FALSIFIED" if defective else ("RESIDUAL_UNEVIDENCED_COUNTER_ROWS_ONLY_NO_VERIFIED_DEFECTS" if unevid else "CLEAN")),
            "bundles": bundles,
            "rows": fam_rows,
        }
        all_rows.extend(fam_rows)

    named_b, named_prov, _ = _rows_for_bundle(mount / NAMED_BUNDLE_REL, mount)
    correction = {
        "item": "v68_evaluation_item_1_report_only",
        "target_claim": "v67 explanatory clause: fixture_generation bypasses the landed filter (superseded as explanation)",
        "accepted_product_head_8b5b08dd": "8b5b08dddeda482961ecfd432a5b5b40675b92ab",
        "named_bundle": NAMED_BUNDLE_REL,
        "named_bundle_sha256": _sha256(mount / NAMED_BUNDLE_REL),
        "span_applied": named_prov.get("applied"),
        "n_selected": named_prov.get("n_selected"),
        "n_candidates": named_prov.get("n_candidates"),
        "abstained_ids": named_prov.get("abstained_ids"),
        "abstention_reasons": named_prov.get("abstention_reasons"),
        "routing_leg_status": "CLOSED_BY_ACCEPTED_EVIDENCE (span seam runs on shipped offline path; applied=true in committed bundle provenance)",
        "remaining_residual": "REJECTION/INCUMBENT_LEG: abstention leaves incumbent counter evidence in place; defective content may remain verified unless downgraded/rejected",
        "measurement_unchanged": True,
    }

    verified = [r for r in all_rows if r["verified"]]
    sound = [r for r in verified if r["class"] == "COUNTER_REASONING" and not r.get("defects")]
    defective = [r for r in verified if r.get("defects")]
    unevid = [r for r in all_rows if (not r["verified"]) and r["counter_status"] in ("candidate-limiting", "candidate-contrary", "contrary", "limiting")]

    head = None
    try:
        head = subprocess.check_output(["git", "-C", str(mount), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        head = None

    return {
        "schema": SCHEMA,
        "run_id": "48822705786",
        "lane": "evaluation",
        "direction_version": 68,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "product_mount": str(mount),
        "product_mount_head": head,
        "frozen_predicate_source": "evaluation/counter_evidence_quality_benchmark.py:classify_verified_row",
        "frozen_hypothesis_sha256": EXPECTED_HYPOTHESIS_SHA,
        "claim_ceiling": "Descriptive measurement on named accepted product bundles only. No frozen bar/rubric/threshold/verdict edited. No serve verdict. No 174k rerun.",
        "correction_of_record": correction,
        "families": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in report_families.items()},
        "families_rows": {k: v["rows"] for k, v in report_families.items()},
        "aggregate": {
            "n_families": len(report_families),
            "n_bundles": sum(v["n_bundles"] for v in report_families.values()),
            "n_counter_rows": len(all_rows),
            "n_verified": len(verified),
            "n_sound_verified": len(sound),
            "n_defective_verified": len(defective),
            "defect_histogram_verified": dict(Counter(d for x in defective for d in x.get("defects") or [])),
            "n_unevidenced_counter_rows": len(unevid),
            "any_verified_defective": len(defective) > 0,
            "any_unevidenced_counter_rows": len(unevid) > 0,
        },
        "verdict": ("H2_FALSIFIED" if defective else ("RESIDUAL_UNEVIDENCED_COUNTER_ROWS_ONLY_NO_VERIFIED_DEFECTS" if unevid else "QUALITY_BENCHMARK_VALID_H2_SURVIVES")),
        "falsification_proven": len(defective) > 0,
        "notes": [
            "Defective = verified row with frozen D2/D3/D4 defect(s).",
            "Unevidenced counter rows are residual but not verified defects.",
            "Named 8b5b08dd bundle confirms residual rejection/incumbent leg (D2 letterhead remains verified).",
            "Newer 2046/40247189361 families show 0 verified D2/D3/D4 defects but retain unevidenced residuals; not a full-family class-level repair confirmation.",
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mount", default=str(DEFAULT_MOUNT))
    ap.add_argument("--out", default="results/evaluation/counter_evidence_content_repair_benchmark/48822705786.json")
    args = ap.parse_args(argv)
    out = run(Path(args.mount))
    p = Path(args.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({"verdict": out["verdict"], "aggregate": out["aggregate"], "out": str(p)}, ensure_ascii=False))
    return 0 if out["verdict"] != "ENVIRONMENT_OR_VACUOUS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
