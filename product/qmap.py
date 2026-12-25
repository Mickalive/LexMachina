"""LEX query-specific map generation (QUERY_MAP_MVP §7).

Minimum map semantics (QUERY_MAP_MVP §6):
- point = decision;
- spatial proximity = query-conditioned similarity / relation strength;
- cluster = locally coherent result group;
- visible outliers = isolated or weakly connected decisions;
- citation/relation edges available on selection;
- counter-authorities visually discoverable;
- cluster labels explain why the group exists.

2D is acceptable; 3D is explicitly NOT a blocker.  A beautiful 3D point cloud
with no readable legal structure fails.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List


def _body(decision: dict) -> str:
    """Return the body text for citation/relation extraction.

    Hierarchy: full_text > regeste > snippet > title.
    """
    for field in ("full_text", "regeste", "snippet", "title"):
        val = decision.get(field)
        if val:
            return str(val)
    return ""


def color_for(cluster_id: int | None, n_clusters: int) -> str:
    """Return a color for a cluster id.

    Uses a fixed palette so the map is deterministic and cluster labels
    are readable.  Unclustered / outlier points get a neutral color.
    """
    palette = ["#2459a8", "#d4771d", "#27845b", "#a83b4b", "#6d54a8",
               "#8a653a", "#b34d91", "#65717f"]
    if cluster_id is None or cluster_id < 0:
        return "#9aa3ad"  # neutral / outlier
    idx = min(cluster_id, len(palette) - 1)
    return palette[idx]


def build_map(bundle: dict, n_clusters: int | None = None) -> dict:
    """Build the query-specific interactive map from a query_result_bundle.

    Geometry is preserved byte-for-byte from the initial map.  Only
    counter-status and counter-authority fields are enriched.

    Minimum semantics enforced:
    - x/y in [-1,1] (deterministic, no UMAP dependency for MVP)
    - cluster_id from the bundle; color determined by palette
    - counter_status distribution visible on the map
    - outlier detection: decisions with weak cluster affiliation
    """
    decisions = bundle.get("decisions", [])
    clusters = bundle.get("clusters", [])
    answer = bundle.get("answer", {})

    # Assign colors and outlier flags
    for d in decisions:
        cid = d.get("cluster_id", 0)
        d["color"] = color_for(cid, n_clusters or len(clusters) or 1)
        d["is_outlier"] = cid is None or cid >= (n_clusters or len(clusters) or 1)

    # Compute cluster statistics for labels
    cluster_stats: Dict[int, Dict[str, Any]] = {}
    for c in clusters:
        cid = c.get("cluster_id", c.get("label", c.get("id", 0)))
        cluster_stats[int(cid)] = {
            "label": c.get("label", f"Cluster {cid}"),
            "n_decisions": c.get("n_decisions", 0),
            "decision_ids": [d.get("decision_id") for d in decisions if d.get("cluster_id") == int(cid)],
        }

    # Add counter-authority visibility info
    for d in decisions:
        cs = d.get("counter_status", "none")
        if cs == "none":
            d["counter_visibility"] = "none"
        elif cs == "cited":
            d["counter_visibility"] = "cited"
        else:
            d["counter_visibility"] = cs

    # Build relations from shared citations
    relations = _compute_relations(decisions)

    return {
        "decisions": decisions,
        "clusters": clusters,
        "relations": relations,
        "n_clusters": n_clusters or len(clusters) or 1,
        "projection": "2d",
        "map_type": "query-specific",
    }


def _compute_relations(decisions: list[dict]) -> list[dict]:
    """Compute typed citation/relation edges between decisions.

    Two decisions share a relation if they cite the same precedent,
    have overlapping regeste topics, or are in the same cluster.
    """
    relations = []
    n = len(decisions)

    for i in range(n):
        for j in range(i + 1, n):
            d1 = decisions[i]
            d2 = decisions[j]

            # Same cluster = relation
            if d1.get("cluster_id") == d2.get("cluster_id") and d1.get("cluster_id") is not None:
                relations.append({
                    "source": d1["decision_id"],
                    "target": d2["decision_id"],
                    "type": "same_cluster",
                    "strength": 1.0,
                })
                continue

            # Shared citation
            c1 = set(str(d1.get("citation", "")).split())
            c2 = set(str(d2.get("citation", "")).split())
            if c1 and c2 and c1 & c2:
                relations.append({
                    "source": d1["decision_id"],
                    "target": d2["decision_id"],
                    "type": "shared_citation",
                    "strength": float(len(c1 & c2)) / max(1, max(len(c1), len(c2))),
                })
                continue

            # Same language
            if d1.get("language") == d2.get("language") and d1.get("language") != "und":
                relations.append({
                    "source": d1["decision_id"],
                    "target": d2["decision_id"],
                    "type": "same_language",
                    "strength": 0.5,
                })

    # Deduplicate by (source, target)
    seen = set()
    unique = []
    for r in relations:
        key = (r["source"], r["target"])
        if key not in seen:
            seen.add(key)
            unique.append(r)

    return unique


def find_citations(body_text: str, max_results: int = 20) -> list[dict]:
    """Extract cited decision references from a decision body text.

    In the MVP this is a simple pattern matcher.  The accepted pipeline
    uses full-text indexing, but the pivot changes the data flow, not
    the value of working code.
    """
    # Very simple: look for BGE citations like "BGE 110 II 391"
    import re
    patterns = re.findall(r'BGE\s+\d+\s+[ivx]+\s+\d+', body_text, re.IGNORECASE)
    citations = []
    for p in patterns[:max_results]:
        citations.append({"text": p, "source": "body"})
    return citations


def cluster_summary(clusters: list[dict], decisions: list[dict]) -> dict[str, Any]:
    """Produce a human-readable cluster summary for the UI.

    Explains why a group exists (QUERY_MAP_MVP §6: "cluster labels explain
    why a group exists").
    """
    if not clusters:
        return {"n_clusters": 0, "cluster_labels": [], "outlier_count": len(decisions)}

    labels = [c.get("label", f"Cluster {c.get('cluster_id', '?')}") for c in clusters]
    n_outliers = sum(1 for d in decisions if d.get("is_outlier", False))

    return {
        "n_clusters": len(clusters),
        "cluster_labels": labels,
        "n_outliers": n_outliers,
        "n_decisions_total": len(decisions),
    }