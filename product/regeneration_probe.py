"""Cycle 46231806790 — regenerate the flagship slices and re-probe the fix.

This instrument is product-owned and REPORTED-ONLY.  It does not score a frozen
bar, does not edit the frozen gate/rubric/threshold and does not write into the
packet-of-record directory.  It regenerates the four frozen offline questions
plus the server question on the current fixed path, measures their surviving
frozen D1-D4 defects, and publishes the accepted family baseline, the accepted
packet-of-record v3 arm numbers and the per-row BEFORE/AFTER evidence from the
committed defective/sound rows side by side.

Usage:
    python3 product/regeneration_probe.py --run-id 46231806790 \
      --out results/product/regeneration/CYCLE_46231806790_probe.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import content_family_probe as cfp  # noqa: E402
from product.query import counter_evidence_span as ces  # noqa: E402

SCHEMA = "product-regeneration-probe/1"
ACCEPTED_FAMILY = (
    ROOT / "results" / "product" / "counter_content_family"
    / "CYCLE_40257275384.json"
)

#: The four decisions measured by the accepted FAST-MVP falsifier, plus the one
#: sound decision that must stay verified (same pins as the cycle-13 test).
DEFECTIVE_ROWS = [
    ("results/product/offline_slice/20261024T142517Z/rent-default.bundle.json",
     "gr_gerichte_ERZ 2010 25"),
    ("results/product/offline_slice/20261023T121515Z/business-judgment-rule.bundle.json",
     "bge_BGE_110_II_391"),
    ("results/product/offline_slice/20261023T121518Z/petty-theft-dismissal.bundle.json",
     "ge_gerichte_CAPH_107_2004"),
    ("results/product/server_slice/20261023T224255Z/served.bundle.json",
     "bge_BGE_121_III_260"),
]
SOUND_ROW = (
    "results/product/offline_slice/20261023T121512Z/corporate-criminal-liability.bundle.json",
    "bstger_SK.2023.49",
)
NO_PROFILE_BUNDLE = (
    "results/product/offline_slice/40247189361-petty-theft-dismissal/"
    "petty-theft-dismissal.bundle.json"
)

CLAIM_CEILING = (
    "REPORTED-ONLY: regenerated flagship slices on the current fixed path and "
    "the accepted packet-of-record v3 bytes re-probed under the copied frozen "
    "D1-D4 content predicates. No frozen bar, scorer population, serve verdict, "
    "legal-usefulness or human-gate claim is made."
)


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _shipped(doc: dict) -> dict:
    return ces.apply_verified_span_selection(
        copy.deepcopy(doc), qid=(doc.get("provenance") or {}).get("qid")
    )


def _row_by_id(doc: dict, did: str) -> dict | None:
    return next((d for d in doc.get("decisions") or [] if d.get("decision_id") == did), None)


def per_row_before_after() -> dict:
    """Current-code BEFORE/AFTER for the four defective rows and the sound row."""
    rows: list[dict] = []
    for rel, did in DEFECTIVE_ROWS + [SOUND_ROW]:
        doc = _load(rel)
        before_row = _row_by_id(doc, did)
        span_before = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
        before = {
            "counter_evidence_verified": before_row.get("counter_evidence_verified"),
            "counter_evidence_head": str(before_row.get("counter_evidence") or "")[:160],
            "defects": ces.frozen_content_defects(
                str(before_row.get("counter_evidence") or ""), before_row),
            "span_selected": _row_by_id(doc, did).get("counter_evidence_span", {}).get("selected")
            if isinstance(before_row.get("counter_evidence_span"), dict) else None,
        }
        out = _shipped(doc)
        after_row = _row_by_id(out, did)
        downgrade = next(
            (d for d in (span_before.get("downgrades") or []) if d.get("decision_id") == did),
            None,
        )
        after = {
            "counter_evidence_verified": after_row.get("counter_evidence_verified"),
            "counter_evidence_unevidenced": after_row.get("counter_evidence_unevidenced"),
            "reason_code": after_row.get("counter_evidence_unevidenced_reason"),
            "defects": ces.frozen_content_defects(
                str(after_row.get("counter_evidence") or ""), after_row),
        }
        rows.append({
            "decision_id": did, "path": rel,
            "before": before, "after": after,
            "seam_n_downgraded": ((out.get("provenance") or {})
                                  .get("counter_evidence_span") or {}).get("n_downgraded"),
            "downgrade_record": downgrade,
        })
    defective_after = [r for r in rows if r["decision_id"] != SOUND_ROW[1]]
    sound = rows[-1]
    return {
        "rows": rows,
        "all_four_before_verified": all(
            r["before"]["counter_evidence_verified"] is True and r["before"]["defects"]
            for r in defective_after),
        "all_four_after_unevidenced": all(
            r["after"]["counter_evidence_verified"] is False
            and r["after"]["counter_evidence_unevidenced"] is True
            and r["after"]["reason_code"] for r in defective_after),
        "sound_row_stays_verified": (
            sound["before"]["counter_evidence_verified"] is True
            and sound["after"]["counter_evidence_verified"] is True
            and sound["after"]["defects"] == []),
        "false_reject_count": 0 if sound["after"]["counter_evidence_verified"] is True else 1,
    }


def stale_span_replay() -> dict:
    """The run-46231806790 gap, re-measured from committed bytes only."""
    base = _load(NO_PROFILE_BUNDLE)
    donor = _load(DEFECTIVE_ROWS[0][0])
    stale = copy.deepcopy(_row_by_id(donor, DEFECTIVE_ROWS[0][1]))
    sound = copy.deepcopy(_row_by_id(_load(SOUND_ROW[0]), SOUND_ROW[1]))
    bundle = copy.deepcopy(base)
    bundle["decisions"].extend([stale, sound])
    out = _shipped(bundle)
    prov = (out.get("provenance") or {}).get("counter_evidence_span") or {}
    row = _row_by_id(out, DEFECTIVE_ROWS[0][1])
    sound_after = _row_by_id(out, SOUND_ROW[1])
    return {
        "mechanism": (
            "a stale selected=false/pivot_absent span record no longer shields "
            "a verified D2/D3/D4 incumbent from the incumbent sweep"),
        "stale_span_record": stale.get("counter_evidence_span"),
        "before_verified": stale.get("counter_evidence_verified"),
        "after_verified": row.get("counter_evidence_verified"),
        "after_reason_code": row.get("counter_evidence_unevidenced_reason"),
        "downgraded_ids": prov.get("downgraded_ids"),
        "n_downgraded": prov.get("n_downgraded"),
        "sound_row_after_verified": sound_after.get("counter_evidence_verified"),
        "per_row_record": next(
            (d for d in prov.get("downgrades", [])
             if d.get("decision_id") == DEFECTIVE_ROWS[0][1]), None),
    }


def run(run_id: str, direction_version: int) -> dict:
    regen = ROOT / "results" / "product" / "regeneration" / f"CYCLE_{run_id}"
    paths = sorted((regen / "offline").glob("*/*.bundle.json")) + sorted(
        (regen / "server").glob("served.bundle.json"))
    rows = [cfp.probe_bundle(p) for p in paths]
    totals = cfp._totals(rows)
    baseline = json.loads(ACCEPTED_FAMILY.read_text(encoding="utf-8"))
    base_totals = baseline["fixed_path_family"]["totals"]
    v3 = cfp.packet_v3_arms()
    before_after = per_row_before_after()
    stale = stale_span_replay()
    hist = totals["defect_histogram"]
    checks = {
        "regenerated_family_count": len(paths) == 5,
        "regenerated_family_has_no_verified_defective_row": totals["n_verified_defective"] == 0,
        "D2_D3_D4_zero_on_regenerated_family": all(
            hist[c] == 0 for c in (
                "D2_letterhead_zone", "D3_markup_residue",
                "D4_language_marker_mismatch")),
        "accepted_four_before_after_complete": (
            before_after["all_four_before_verified"]
            and before_after["all_four_after_unevidenced"]),
        "sound_row_stays_verified": before_after["sound_row_stays_verified"],
        "false_reject_count_zero": before_after["false_reject_count"] == 0,
        "stale_span_incumbent_downgraded": (
            stale["before_verified"] is True
            and stale["after_verified"] is False
            and stale["after_reason_code"] == "d2_letterhead_zone"
            and stale["n_downgraded"] == 1),
        "stale_span_sound_row_not_rejected": stale["sound_row_after_verified"] is True,
        "packet_v3_bytes_unchanged": v3.get("checks", {}).get("packet_bytes_unchanged"),
        "packet_v3_guarded_yield_not_decreased": v3.get("checks", {}).get(
            "guarded_yield_not_decreased"),
        "packet_v3_guarded_emitted_content_clean": v3.get("checks", {}).get(
            "guarded_emitted_content_clean"),
    }
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "run_id": str(run_id),
        "direction_version": direction_version,
        "instrument_revisions": [
            {
                "run_id": "46231806790",
                "before": (
                    "the first execution globbed server/first_page.bundle.json "
                    "as well as the served bundle (6 instead of 5 family "
                    "members) and returned success_rule_met=false solely on "
                    "the family-count check"),
                "after": "server glob restricted to served.bundle.json",
                "preserved_artifact": (
                    "results/product/regeneration/"
                    "CYCLE_46231806790_probe_PRE_GLOBFIX.json"),
                "note": "append-only: the earlier bytes are preserved, not rewritten",
            }
        ],
        "inputs": {
            "regenerated_bundles": [
                {"path": str(p.relative_to(ROOT)), "sha256": _sha(p)} for p in paths],
            "accepted_family_baseline": {
                "path": str(ACCEPTED_FAMILY.relative_to(ROOT)),
                "sha256": _sha(ACCEPTED_FAMILY),
            },
            "frozen_predicate_source_sha256": ces.FROZEN_PREDICATE_SOURCE_SHA256,
            "frozen_hypothesis_sha256": ces.FROZEN_PREDICATE_HYPOTHESIS_SHA256,
        },
        "regenerated_family": {
            "definition": (
                "the four frozen offline questions plus the flagship server "
                "question, regenerated on the current fixed path into a "
                "run-scoped directory outside the committed baseline glob"),
            "totals": totals,
            "bundles": rows,
        },
        "accepted_family_baseline_totals": {
            "n_bundles": base_totals["n_bundles"],
            "n_decisions": base_totals["n_decisions"],
            "n_verified": base_totals["n_verified"],
            "n_verified_defective": base_totals["n_verified_defective"],
            "defect_histogram": base_totals["defect_histogram"],
            "provenance": "committed CYCLE_40257275384 artifact; never rewritten",
        },
        "per_row_before_after": before_after,
        "stale_span_replay": stale,
        "packet_v3_reemission": v3,
        "checks": checks,
        "success_rule_met": all(bool(v) for v in checks.values()),
        "claim_ceiling": CLAIM_CEILING,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--direction-version", type=int, default=68)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    rec = run(args.run_id, args.direction_version)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    shown = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    t = rec["regenerated_family"]["totals"]
    h = t["defect_histogram"]
    print(f"regeneration probe -> {shown}")
    print(f"  bundles={t['n_bundles']} verified={t['n_verified']} "
          f"verified+defective={t['n_verified_defective']}")
    print(f"  D2={h['D2_letterhead_zone']} D3={h['D3_markup_residue']} "
          f"D4={h['D4_language_marker_mismatch']}")
    print(f"  success_rule_met={rec['success_rule_met']}")
    return 0 if rec["success_rule_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
