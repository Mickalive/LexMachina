#!/usr/bin/env python3
"""Executable v68 ordered-work (2) precondition check over committed bytes.

Why this exists
---------------
Direction v68 ordered work (2) is a *conditional* full-family regeneration: the
regenerated flagship offline/server slice family must cover the same 15-member
family the accepted evaluation probe (``evaluation/counter_evidence_quality_
benchmark.py``, sha256 ``aac86527...``) baselines on - 11
``offline/rent-default`` members plus 4 ``server/served`` members - with the
fixed path active (``provenance.counter_evidence_span.content_filter`` present
on each bundle).

The evaluation lane's latest precondition gate (run 50370939399) adjudicated
that precondition as a per-role **multiset superset** on the mounted product
bytes and reported ``server/served = 3 < 4`` (deficit 1), so ordered work (2)
stayed ``NOT_YET_DISCRIMINATING``.  This module is the product-side, executable
answer to exactly that question over *this* tree's committed bytes: it
recomputes the fixed-path bundle inventory, maps each bundle to its evaluation
role, and reports the per-role relation against the FROZEN role minimums.  It
ships as a runnable instrument so the auditor does not have to re-derive the
role arithmetic by hand and so a future cycle cannot regress the coverage
silently.

What it checks
--------------
* **P1** — the rejection/incumbent leg is present in the shipped module
  (``product/query/counter_evidence_span.py`` carries ``_content_rejection_
  sweep`` / ``n_incumbent_downgraded`` / the REJECTION/INCUMBENT comments) and
  ``state/product.json`` records ``v68_delivery.status == "LANDED"``.
* **P2** — for every role in the frozen 15-member family, the number of
  committed shipped-slice bundles carrying the fixed-path content filter is
  >= the frozen role count (a multiset superset relation, never a matched
  cardinality).  The shipped-slice roots scanned are the two roots the
  evaluation gate scans: ``results/product/offline_slice/`` and
  ``results/product/server_slice/``.
* **Provenance cross-check** — every fixed-path bundle's
  ``content_filter.predicate_source_sha256`` must equal the accepted probe's
  frozen digest ``aac86527...`` (the same digest the product content filter
  records as its predicate source).  A bundle that claims a different source is
  not counted.

What it deliberately does NOT do
---------------------------------
It does not import, re-derive or edit any frozen rubric, threshold, bar or
scorer; it runs no evaluation scorer, calls no network, writes no audit gate,
writes no packet byte and asserts nothing about packet-of-record 39319405429
(whose P3 status is VACUOUS by the accepted evaluation gate and stays reported
there).  Its output is a REPORTED-ONLY precondition status, not a frozen-bar
verdict and not a serve/admission claim.

Usage
-----
    python3 product/v68_item2_precondition.py --run-id 50383070599
    python3 product/v68_item2_precondition.py --json
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = "product-v68-item2-precondition/1"

#: Accepted frozen probe digest (``evaluation/counter_evidence_quality_
#: benchmark.py``).  The product content filter records this same digest as its
#: ``content_filter.predicate_source_sha256`` in bundle provenance.
FROZEN_PREDICATE_SOURCE_SHA256 = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
)

#: The frozen 15-member family the accepted probe baselines on, as adjudicated
#: by the evaluation lane's precondition gate run 50370939399
#: (``V68_ITEM2_PRECONDITION_GATE_50370939399_HYPOTHESIS_V1.json``: "14 probe
#: bundles + 1 prior-cycle control = 15 members", roles offline/rent-default 11
#: + server/served 4).  These two role minimums are COPIED, never re-derived.
FROZEN_FAMILY_ROLE_MINIMUMS = {
    "offline/rent-default": 11,
    "server/served": 4,
}
FROZEN_FAMILY_TOTAL = 15
EVALUATION_PRECONDITION_RUN = "50370939399"

#: Shipped-slice roots the evaluation gate scans for fixed-path bundles.
SHIPPED_ROOT_GLOBS = (
    "results/product/offline_slice/*/*.bundle.json",
    "results/product/server_slice/*/*.bundle.json",
)

#: Shipped module under test for the P1 marker check.
SPAN_MODULE = ROOT / "product" / "query" / "counter_evidence_span.py"
STATE = ROOT / "state" / "product.json"

P1_MARKERS = (
    "def _content_rejection_sweep",
    "n_incumbent_downgraded",
    "REJECTION/INCUMBENT",
)

CLAIM_CEILING = (
    "REPORTED-ONLY operational precondition status over committed product "
    "bundle bytes: (P1) the landed rejection/incumbent leg markers are present "
    "and (P2) the fixed-path shipped-slice inventory is a per-role multiset "
    "superset of the frozen 15-member flagship family that the accepted "
    "evaluation probe baselines on. It imports no evaluation scorer, scores no "
    "frozen bar, re-derives no frozen rubric, writes no audit gate and makes "
    "no serve, admission, legal-usefulness or human-gate claim."
)


def role_of(rel_path: str) -> str:
    """Role key matching the evaluation gate's ``role_of``.

    Any bundle under ``server_slice`` is ``server/served``; every other shipped
    bundle is ``offline/<query-slug>`` (the file stem before ``.bundle.json``).
    """
    parts = str(rel_path).replace("\\", "/").split("/")
    if "server_slice" in parts:
        return "server/served"
    name = parts[-1]
    return "offline/" + name.split(".bundle.json")[0]


def multiset_superset(
    frozen_minimums: dict[str, int],
    post_counts: dict[str, int],
) -> dict:
    """Per-role multiset superset relation, never a matched cardinality.

    A role is satisfied when ``post_counts[role] >= frozen_minimums[role]``.
    Total counts are reported for context only and never decide the relation:
    a tree can exceed the frozen total and still be short one member of a role.
    """
    roles: dict[str, dict] = {}
    for role in sorted(set(frozen_minimums) | set(post_counts)):
        required = int(frozen_minimums.get(role, 0))
        have = int(post_counts.get(role, 0))
        roles[role] = {
            "required": required,
            "have": have,
            "delta": have - required,
            "satisfied": have >= required,
        }
    all_satisfied = all(r["satisfied"] for r in roles.values())
    return {
        "roles": roles,
        "all_satisfied": all_satisfied,
        "total_required": sum(int(v) for v in frozen_minimums.values()),
        "total_have": sum(int(v) for v in post_counts.values()),
        "relation": (
            "per-role multiset superset: count(post-repair bundles of role r "
            "carrying provenance.counter_evidence_span.content_filter) >= "
            "count(frozen family members of role r); totals never decide it"
        ),
    }


def fixed_path_inventory(root: Path | None = None) -> dict:
    """Inventory every committed shipped-slice bundle carrying the fixed path.

    The fixed-path marker is the bundle's own provenance
    (``provenance.counter_evidence_span.content_filter``), identified from the
    bytes, never hard-coded.  A bundle whose ``content_filter`` names a
    different predicate source than the accepted frozen digest is excluded and
    reported separately so it cannot silently count toward coverage.
    """
    base = Path(root) if root is not None else ROOT
    paths: list[Path] = []
    for pattern in SHIPPED_ROOT_GLOBS:
        paths.extend(Path(p) for p in glob.glob(str(base / pattern)))
    paths = sorted(set(paths))

    counted: list[dict] = []
    foreign_predicate_source: list[dict] = []
    post_counts: dict[str, int] = {}
    for path in paths:
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        span = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
        cf = span.get("content_filter")
        if not isinstance(cf, dict) or not cf:
            continue
        try:
            rel = str(path.resolve().relative_to(base.resolve()))
        except ValueError:
            rel = str(path)
        source_sha = cf.get("predicate_source_sha256")
        if source_sha != FROZEN_PREDICATE_SOURCE_SHA256:
            foreign_predicate_source.append({
                "path": rel,
                "predicate_source_sha256": source_sha,
            })
            continue
        role = role_of(rel)
        post_counts[role] = post_counts.get(role, 0) + 1
        counted.append({
            "path": rel,
            "role": role,
            "applied": span.get("applied"),
            "n_downgraded": len(span.get("downgraded_ids") or []),
            "downgraded_ids": list(span.get("downgraded_ids") or []),
        })
    return {
        "bundles": counted,
        "post_counts": post_counts,
        "foreign_predicate_source": foreign_predicate_source,
        "scanned_globs": list(SHIPPED_ROOT_GLOBS),
    }


def p1_status(root: Path | None = None) -> dict:
    """The landed rejection/incumbent leg: source markers + state delivery."""
    base = Path(root) if root is not None else ROOT
    source_path = base / "product" / "query" / "counter_evidence_span.py"
    markers: dict[str, bool] = {}
    if source_path.is_file():
        text = source_path.read_text(encoding="utf-8", errors="replace")
        markers = {marker: (marker in text) for marker in P1_MARKERS}
    state_path = base / "state" / "product.json"
    state_status = None
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state_status = ((state.get("v68_delivery") or {}).get("status"))
        except (OSError, json.JSONDecodeError):
            state_status = None
    return {
        "markers": markers,
        "markers_present": bool(markers) and all(markers.values()),
        "state_v68_delivery_status": state_status,
        "state_delivery_landed": state_status == "LANDED",
        "landed": (
            bool(markers)
            and all(markers.values())
            and state_status == "LANDED"
        ),
    }


def run(
    run_id: str | None = None,
    direction_version: int | None = None,
    root: Path | None = None,
) -> dict:
    base = Path(root) if root is not None else ROOT
    inv = fixed_path_inventory(base)
    relation = multiset_superset(FROZEN_FAMILY_ROLE_MINIMUMS, inv["post_counts"])
    p1 = p1_status(base)
    p2 = (
        relation["all_satisfied"]
        and not inv["foreign_predicate_source"]
        and len(inv["bundles"]) > 0
    )
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "run_id": run_id,
        "direction_version": direction_version,
        "claim_ceiling": CLAIM_CEILING,
        "frozen_family": {
            "definition": (
                "the 15-member flagship offline/server slice family the "
                "accepted evaluation probe baselines on: offline/rent-default "
                "11 + server/served 4"
            ),
            "evaluation_precondition_run": EVALUATION_PRECONDITION_RUN,
            "frozen_predicate_source_sha256": FROZEN_PREDICATE_SOURCE_SHA256,
            "role_minimums_copied_verbatim": dict(
                FROZEN_FAMILY_ROLE_MINIMUMS
            ),
            "total": FROZEN_FAMILY_TOTAL,
        },
        "p1_rejection_incumbent_leg": p1,
        "p2_full_family_regenerated": {
            "fixed_path_bundle_count": len(inv["bundles"]),
            "relation": relation,
            "server_served_bundles": [
                b for b in inv["bundles"] if b["role"] == "server/served"
            ],
            "foreign_predicate_source": inv["foreign_predicate_source"],
            "scanned_globs": inv["scanned_globs"],
            "satisfied": p2,
        },
        "precondition": {
            "p1": p1["landed"],
            "p2": p2,
            "item2_precondition_satisfied": p1["landed"] and p2,
            "meaning": (
                "P1 and P2 are the two product-side conditions the evaluation "
                "lane's v68 item-(2) precondition gate reads. P3 (packet-of-"
                "record 39319405429 counter candidates) is evaluated by the "
                "evaluation lane and stays outside this module."
            ),
        },
        "fixed_path_bundles": inv["bundles"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--direction-version", type=int, default=None)
    ap.add_argument("--out", default=None, help="output json path")
    ap.add_argument("--json", action="store_true", help="print record and exit")
    args = ap.parse_args(argv)

    rec = run(run_id=args.run_id, direction_version=args.direction_version)
    if args.json:
        print(json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True))
        return 0
    out = args.out
    if not out:
        rid = args.run_id or datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%SZ"
        )
        out = str(
            ROOT / "results" / "product" / "v68_item2_precondition"
            / f"CYCLE_{rid}.json"
        )
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    rel = out_path
    try:
        rel = out_path.relative_to(ROOT)
    except ValueError:
        pass
    rel_relation = rec["p2_full_family_regenerated"]["relation"]
    print(f"v68 item-(2) precondition -> {rel}")
    print(f"  P1 rejection/incumbent leg landed: {rec['precondition']['p1']}")
    print(
        "  P2 per-role fixed-path coverage "
        f"(required total {rel_relation['total_required']}): "
        f"satisfied={rec['precondition']['p2']}"
    )
    for role, row in rel_relation["roles"].items():
        if row["required"] or row["have"]:
            print(
                f"    {role}: have={row['have']} required={row['required']} "
                f"{'OK' if row['satisfied'] else 'DEFICIT'}"
            )
    print(
        "  item-(2) precondition satisfied: "
        f"{rec['precondition']['item2_precondition_satisfied']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
