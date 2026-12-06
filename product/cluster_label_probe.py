#!/usr/bin/env python3
"""Deterministic BEFORE/AFTER probe for cluster-label legibility (MVP §7).

    python3 product/cluster_label_probe.py --run-id CYCLE_<id>
    python3 product/cluster_label_probe.py --run-id CYCLE_<id> --json

Why this exists
---------------
The map's cluster label is supposed to explain *why a group exists*.  The raw
TF-IDF means of the first-page map routinely led with prepositions,
statute-abbreviation scaffolding and Roman enumeration — measured on the live
155-decision rent-law query: ``kündigung, wegen, or, abs, in`` and
``in, iii, nicht, or, wohnung``.  Direction v68's FAST-MVP path treats that as a
comprehension defect.

The fix (``product/query/qmap.py::display_label_terms``) filters only the
*displayed* terms.  It must not touch the vectorizer's ``STOPWORDS`` (that would
move TF-IDF -> SVD -> KMeans points) and it must not renumber clusters.  This
probe proves both halves from the same fixture bytes:

* ``before`` = the historical label (``label_terms`` unfiltered);
* ``after``  = the shipped label (``display_label_terms``);
* ``geometry_identical`` compares ``(x, y, cluster_id)`` for every decision
  between the two builds — it must be ``true``.

It is a product-owned engineering measurement over the offline fixture replay:
it makes no live, legal-usefulness, frozen-bar, serve or human-gate claim.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PRODUCT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PRODUCT_ROOT.parent
sys.path.insert(0, str(PRODUCT_ROOT))
sys.path.insert(0, str(REPO_ROOT))

from query import qmap  # noqa: E402
from query import run_query_initial  # noqa: E402
from reality_check import LEGS  # noqa: E402

SCHEMA = "product-cluster-label-probe/1"
DEFAULT_QUERY = LEGS["rent-default"]


def _geometry(decisions: list[dict]) -> dict:
    return {
        d["decision_id"]: (d["x"], d["y"], d["cluster_id"])
        for d in decisions
    }


def _clusters_by_id(clusters: list[dict]) -> dict:
    return {
        int(c["cluster_id"]): {
            "label": str(c.get("label") or ""),
            "size": int(c.get("size") or 0),
            "member_ids": list(c.get("member_ids") or []),
        }
        for c in clusters
    }


def _filler_tokens(label: str) -> list[str]:
    out = []
    for token in (t.strip() for t in label.split(",")):
        if token and not token.startswith("Cluster") and not qmap._label_term_ok(token):
            out.append(token)
    return out


def probe(query: str, top_n: int, n_clusters: int) -> dict:
    bundle = run_query_initial(query, top_n=top_n, retrieval_mode="fixture")
    decisions = bundle["decisions"]

    after_decisions, after_clusters, _ = qmap.build_map(decisions, n_clusters=n_clusters)

    original = qmap.display_label_terms
    try:
        qmap.display_label_terms = qmap.label_terms
        before_decisions, before_clusters, _ = qmap.build_map(
            decisions, n_clusters=n_clusters)
    finally:
        qmap.display_label_terms = original

    before = _clusters_by_id(before_clusters)
    after = _clusters_by_id(after_clusters)
    rows = []
    for cid in sorted(after):
        b = before.get(cid, {"label": "", "size": 0, "member_ids": []})
        a = after[cid]
        rows.append({
            "cluster_id": cid,
            "size": a["size"],
            "before_label": b["label"],
            "after_label": a["label"],
            "before_filler": _filler_tokens(b["label"]),
            "after_filler": _filler_tokens(a["label"]),
            "members_identical": b["member_ids"] == a["member_ids"],
        })

    geometry_identical = _geometry(before_decisions) == _geometry(after_decisions)
    return {
        "schema": SCHEMA,
        "query": query,
        "retrieval_mode": "fixture",
        "top_n": top_n,
        "n_clusters": n_clusters,
        "n_decisions": len(decisions),
        "clusters": rows,
        "totals": {
            "n_clusters": len(rows),
            "n_filler_tokens_before": sum(len(r["before_filler"]) for r in rows),
            "n_filler_tokens_after": sum(len(r["after_filler"]) for r in rows),
            "n_clusters_with_filler_before": sum(1 for r in rows if r["before_filler"]),
            "n_clusters_with_filler_after": sum(1 for r in rows if r["after_filler"]),
            "n_clusters_with_empty_label_after": sum(1 for r in rows if not r["after_label"]),
            "members_identical_all": all(r["members_identical"] for r in rows),
            "geometry_identical": geometry_identical,
        },
        "claim_ceiling": (
            "REPORTED-ONLY deterministic fixture probe: compares displayed cluster "
            "labels before/after the legibility filter and proves points and cluster "
            "ids are unchanged. No live, legal-usefulness, frozen-bar, serve-verdict "
            "or human-gate claim is made."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True, help="cycle/run id for the artifact name")
    parser.add_argument("--query", default=DEFAULT_QUERY)
    parser.add_argument("--top-n", type=int, default=100)
    parser.add_argument("--n-clusters", type=int, default=8)
    parser.add_argument("--json", action="store_true", help="print the artifact JSON")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    record = probe(args.query, args.top_n, args.n_clusters)
    record["run_id"] = args.run_id
    out = Path(args.out) if args.out else (
        REPO_ROOT / "results" / "product" / "cluster_labels" / f"{args.run_id}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")

    t = record["totals"]
    try:
        shown = out.relative_to(REPO_ROOT)
    except ValueError:
        shown = out  # out-of-tree path (e.g. tmp_path in tests)
    if args.json:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"cluster-label probe -> {shown}")
        print(f"  decisions: {record['n_decisions']}  clusters: {t['n_clusters']}")
        print(f"  filler tokens before: {t['n_filler_tokens_before']} "
              f"({t['n_clusters_with_filler_before']} clusters)")
        print(f"  filler tokens after:  {t['n_filler_tokens_after']} "
              f"({t['n_clusters_with_filler_after']} clusters)")
        print(f"  geometry_identical: {t['geometry_identical']}")
        print(f"  members_identical_all: {t['members_identical_all']}")
    return 0 if record["totals"]["geometry_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
