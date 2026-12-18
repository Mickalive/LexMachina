#!/usr/bin/env python3
"""Population scan of the counter-evidence content/abstention invariant.

Why this exists
--------------
Direction v68's P0 is the *rejection/incumbent* leg: a defective incumbent
``counter_evidence_verified`` row must not survive on the shipped path -
neither when the span seam abstains nor when the content filter rejects the
candidate.  ``product/tests/test_counter_content_rejection_v68.py`` proves the
leg on the accepted falsifier population and by fixture-mode regeneration, but
it does not say what the *whole shipped bundle population* looks like today,
and the historical pre-fix bundles are claim-bearing bytes that must never be
rewritten.

This instrument answers the population question from committed bytes only,
reusing the product's own byte-aligned frozen predicates
(``product.query.counter_evidence_span.frozen_content_defects``) instead of
re-deriving them:

* ``POST_FILTER_VERIFIED_DEFECTIVE`` - a bundle regenerated on the fixed path
  (``provenance.counter_evidence_span.content_filter`` present) that still
  carries a verified row with a frozen D1-D4 defect.  Standing expectation 0;
  anything else is a live regression of the v68 leg.
* ``PRE_FILTER_RESIDUE`` - the same violation on a bundle predating the fixed
  path.  Historical artifacts: disclosed, never edited, never counted as a
  current-code defect.
* ``ABSTAINED_SOUND_RETAINED`` - a row the seam abstained on that stays
  verified because it is content-DEFECTIVE-FREE.  This is the accepted,
  pinned behaviour (``test_sound_row_stays_verified_and_sound``), published
  so the abstention dimension is never confused with the defect dimension.

Standing set rule (factory-wide requirement 16): the artifact publishes each
violating set, its pinned reference set, the INTERSECTION and BOTH
differences.  It never asserts "exactly" from two matching counts.

It never writes ``results/audit/**``, never edits a bundle, never touches a
frozen rubric/gate/bar and makes no serve or acceptance claim.

Usage
-----
    python3 product/abstention_invariant_scan.py \\
        --out results/product/abstention_invariant/CYCLE_<run_id>.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product.query import counter_evidence_span as ces  # noqa: E402

SCHEMA = "product-abstention-invariant-scan/2"

#: The two pre-fix bundles whose abstained, content-defective incumbent row
#: still claims verification.  Pinned as *expected historical residue*, not as
#: an acceptable current state: they predate ``content_filter`` provenance and
#: are never rewritten (claim-bearing outputs are never overwritten).
PINNED_PRE_FILTER_RESIDUE = [
    "results/product/offline_slice/20261024T130306Z/rent-default.bundle.json",
    "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json",
]

#: The accepted sound row that the seam abstains on but that must stay
#: verified (direction v68 ordered-work success rule, accepted test pins it).
PINNED_ABSTAINED_SOUND = (
    "results/product/offline_slice/40247189361-corporate-criminal-liability"
    "/corporate-criminal-liability.bundle.json",
    "bstger_SK.2023.49",
)

SCAN_ROOTS = ("results/product/offline_slice", "results/product/server_slice")


def _rows(bundle: dict) -> list[dict]:
    """Every decision/row object in the bundle that carries the flag."""
    out: list[dict] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "counter_evidence_verified" in node:
                out.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(bundle.get("decisions") or bundle.get("rows") or [])
    return out


def inspect_bundle(rel_path: str, bundle: dict) -> dict:
    provenance = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    has_filter = isinstance(provenance.get("content_filter"), dict)
    abstained = {str(x) for x in (provenance.get("abstained_ids") or [])}

    rows = _rows(bundle)
    verified_defective: list[dict] = []
    abstained_sound: list[str] = []
    abstained_verified_defective: list[str] = []
    defect_histogram: dict[str, int] = {}

    for row in rows:
        did = str(row.get("decision_id") or row.get("id") or "")
        defects = ces.frozen_content_defects(
            str(row.get("counter_evidence") or ""), row) if (
                row.get("counter_evidence_verified") is True) else []
        if defects:
            for name in defects:
                defect_histogram[name] = defect_histogram.get(name, 0) + 1
            verified_defective.append({"decision_id": did, "defects": defects})
            if did in abstained:
                abstained_verified_defective.append(did)
        elif did in abstained and row.get("counter_evidence_verified") is True:
            abstained_sound.append(did)

    return {
        "path": rel_path,
        "content_filter_provenance": has_filter,
        "era": "POST_FILTER" if has_filter else "PRE_FILTER",
        "span_applied": bool(provenance.get("applied")),
        "n_rows_with_flag": len(rows),
        "n_abstained": len(abstained),
        "abstained_ids": sorted(abstained),
        "abstained_sound_retained": sorted(abstained_sound),
        "abstained_verified_defective": sorted(abstained_verified_defective),
        "verified_defective_rows": verified_defective,
        "defect_histogram": defect_histogram,
        "violation": bool(verified_defective),
    }


def discover(root: Path) -> list[str]:
    paths: list[str] = []
    for scan_root in SCAN_ROOTS:
        base = root / scan_root
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*/*.bundle.json")):
            paths.append(str(path.relative_to(root)))
    return paths


def scan(root: Path = REPO_ROOT) -> dict:
    records = []
    for rel in discover(root):
        try:
            bundle = json.loads((root / rel).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:  # pragma: no cover
            records.append({"path": rel, "error": f"unreadable: {exc}",
                            "violation": False, "era": "UNREADABLE"})
            continue
        records.append(inspect_bundle(rel, bundle))

    readable = [r for r in records if r.get("era") != "UNREADABLE"]
    violations = [r for r in readable if r.get("violation")]
    post_filter = sorted(r["path"] for r in violations if r["era"] == "POST_FILTER")
    pre_filter = sorted(r["path"] for r in violations if r["era"] == "PRE_FILTER")

    # The v68 P0 invariant proper: abstained AND verified AND content-defective.
    abstained_violations = [r for r in readable
                            if r.get("abstained_verified_defective")]
    abst_post = sorted(r["path"] for r in abstained_violations
                       if r["era"] == "POST_FILTER")
    abst_pre = sorted(r["path"] for r in abstained_violations
                      if r["era"] == "PRE_FILTER")

    # Set relations, never cardinality matching (factory-wide requirement 16).
    violating = {r["path"] for r in violations}
    pinned = set(PINNED_PRE_FILTER_RESIDUE)
    abst_violating = {r["path"] for r in abstained_violations}

    abstained_sound = sorted(
        f"{r['path']}#{did}"
        for r in readable for did in r.get("abstained_sound_retained", []))
    pinned_sound = f"{PINNED_ABSTAINED_SOUND[0]}#{PINNED_ABSTAINED_SOUND[1]}"

    histogram: dict[str, int] = {}
    for record in readable:
        for name, count in (record.get("defect_histogram") or {}).items():
            histogram[name] = histogram.get(name, 0) + count

    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scan_roots": list(SCAN_ROOTS),
        "invariants": {
            "content": ("no row with counter_evidence_verified is True may "
                        "carry a frozen D1-D4 content defect"),
            "abstention": ("a row in provenance.counter_evidence_span."
                           "abstained_ids that carries a frozen content defect "
                           "must not remain counter_evidence_verified"),
            "retention": ("an abstained row that is content-DEFECT-FREE stays "
                          "verified - accepted, pinned behaviour"),
            "predicate_source": "product.query.counter_evidence_span."
                                "frozen_content_defects (byte-aligned copies "
                                "of the frozen D1-D4 predicates)",
            "predicate_source_sha256": ces.FROZEN_PREDICATE_SOURCE_SHA256,
        },
        "totals": {
            "n_bundles_scanned": len(records),
            "n_unreadable": len(records) - len(readable),
            "n_post_filter_bundles": sum(1 for r in readable
                                         if r["era"] == "POST_FILTER"),
            "n_pre_filter_bundles": sum(1 for r in readable
                                        if r["era"] == "PRE_FILTER"),
            "n_verified_defective_bundles": len(violations),
            "n_post_filter_verified_defective": len(post_filter),
            "n_pre_filter_verified_defective": len(pre_filter),
            "n_abstained_sound_retained": len(abstained_sound),
            "n_abstained_verified_defective_bundles": len(abstained_violations),
            "n_post_filter_abstained_verified_defective": len(abst_post),
            "n_pre_filter_abstained_verified_defective": len(abst_pre),
            "verified_defect_histogram_over_shipped_bundles": histogram,
        },
        "post_filter_verified_defective": post_filter,
        "pre_filter_residue": pre_filter,
        "post_filter_abstained_verified_defective": abst_post,
        "pre_filter_abstained_verified_defective": abst_pre,
        "abstained_sound_retained": abstained_sound,
        "set_relations": {
            # content-level population, no pinned expectation beyond "0 on the
            # regenerated path"; published as sets so no count is compared to
            # another count by narrative.
            "content_violating_set": sorted(violating),
            "content_violating_post_filter": post_filter,
            "content_violating_pre_filter": pre_filter,
            # the v68 P0 abstention invariant, against its pinned reference set
            "abstention_violating_set": sorted(abst_violating),
            "abstention_pinned_reference_set": sorted(pinned),
            "abstention_intersection": sorted(abst_violating & pinned),
            "abstention_violating_not_pinned": sorted(abst_violating - pinned),
            "abstention_pinned_not_violating": sorted(pinned - abst_violating),
            "abstained_sound_set": abstained_sound,
            "abstained_sound_pinned": [pinned_sound],
            "abstained_sound_intersection": sorted(
                set(abstained_sound) & {pinned_sound}),
            "abstained_sound_not_pinned": sorted(
                set(abstained_sound) - {pinned_sound}),
            "abstained_sound_pinned_not_found": sorted(
                {pinned_sound} - set(abstained_sound)),
        },
        "records": records,
        "claim_ceiling": (
            "This scan classifies shipped bundle bytes against mechanical "
            "predicates the product already ships. It asserts no legal, serve, "
            "acceptance or frozen-bar verdict, edits no artifact, and "
            "distinguishes current-code regressions (POST_FILTER) from "
            "disclosed historical residue (PRE_FILTER) by provenance, not by "
            "narrative."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    doc = scan()
    text = json.dumps(doc, indent=2, sort_keys=False)
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = REPO_ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {out}")
    print(json.dumps({"totals": doc["totals"],
                      "post_filter_verified_defective":
                          doc["post_filter_verified_defective"],
                      "pre_filter_residue": doc["pre_filter_residue"],
                      "abstention_violating_set":
                          doc["set_relations"]["abstention_violating_set"],
                      "abstained_sound_retained":
                          doc["abstained_sound_retained"]}, indent=1))
    # Fail closed on a live regression only; historical residue is disclosed.
    totals = doc["totals"]
    return 1 if (totals["n_post_filter_verified_defective"]
                 or totals["n_post_filter_abstained_verified_defective"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
