"""query_result_bundle -> visualization payload adapter.

This is the product-owned seam between the accepted ``query_result_bundle``
contract (``product/query/bundle.py``) and a query-specific clickable map
consumer.  The shipped page (``product/static/query.html``) consumes
``/api/query/*`` bundles directly; this adapter also feeds the compatible
``/data/visualization.json`` and ``/data/bundle.json`` routes in
``product/query_app.py`` so the frontier query-map UI can consume a query
result without rebuilding retrieval, clustering or projection.

It reuses the accepted counter-authority predicate
(``query.counter_status.counter_authority_count``) instead of keeping a second
definition; ``n_counter`` therefore excludes cited / supporting-candidate /
context / unclassified rows.

No global 174k alignment, dense embeddings or paid services are involved.
"""
from __future__ import annotations

from typing import Any

try:
    from .bundle import validate_bundle
    from .counter_status import (
        counter_authority_count,
        counter_status_bearing_count,
        counter_status_histogram,
        is_counter_status,
    )
except ImportError:  # file-path / script import with product/ on sys.path
    from product.query.bundle import validate_bundle
    from product.query.counter_status import (
        counter_authority_count,
        counter_status_bearing_count,
        counter_status_histogram,
        is_counter_status,
    )

#: Cluster palette mirrored from the existing query-map renderer.
CLUSTER_COLORS = [
    "#7c8aff", "#ff6b6b", "#51cf66", "#ffd43b", "#cc5de8",
    "#20c997", "#ff922b", "#4dabf7", "#e599f7", "#69db7c",
    "#fcc419", "#ff8787", "#748ffc", "#63e6be", "#da77f2",
    "#a9e34b", "#ffa94d", "#74c0fc", "#b2f2bb", "#f783ac",
]

LANG_COLORS = {
    "de": "#4dabf7",
    "fr": "#ffd43b",
    "it": "#51cf66",
    "unknown": "#666",
}

COUNTER_STATUS_COLORS = {
    "cited": "#ffd43b",
    "candidate-limiting": "#c00",
    "candidate-distinguishing": "#ff922b",
    "candidate-contrary": "#c00",
    "candidate-exception": "#ff6b6b",
    "none": "#7c8aff",
    "supporting-candidate": "#7c8aff",
    "context": "#7c8aff",
}

COUNTER_STATUS_LABELS = {
    "cited": "Cited in Answer",
    "candidate-limiting": "Limiting Authority",
    "candidate-distinguishing": "Distinguishing",
    "candidate-contrary": "Contrary Authority",
    "candidate-exception": "Exception",
    "none": "Context",
    "supporting-candidate": "Supporting",
    "context": "Context",
}

_FALLBACK_COLOR = "#7c8aff"


def _cluster_color(index: int) -> str:
    return CLUSTER_COLORS[index % len(CLUSTER_COLORS)]


def _decision_counter_color(status: str, cluster_index: int) -> str:
    if status in COUNTER_STATUS_COLORS and status not in {"none"}:
        return COUNTER_STATUS_COLORS[status]
    if is_counter_status(status):
        # Any future evidence-supported counter status (e.g. the accepted
        # ``abstained_unevidenced``) must still be visibly ringed on the map.
        return "#c00"
    return _cluster_color(cluster_index)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalise_relations(relations: list[Any]) -> list[dict]:
    adapted: list[dict] = []
    for relation in relations or []:
        if not isinstance(relation, dict):
            continue
        row = dict(relation)
        shared = row.get("shared")
        if not isinstance(shared, list):
            shared = [] if shared is None else [shared]
        row["shared"] = shared
        row["shared_count"] = len(shared)
        row.setdefault("kind", "shared_citation")
        adapted.append(row)
    return adapted


def bundle_to_visualization(bundle: dict) -> dict:
    """Adapt one valid ``query_result_bundle`` to the visualization contract.

    The returned object keeps the fields consumed by the existing map UI
    (decisions, clusters, relations, answer, provenance, bounds, summary and
    flat ``n_*`` aliases) and adds display colours/labels and cluster centroids.
    Invalid bundles raise ``ValueError`` instead of returning a partial map.
    """
    errors = validate_bundle(bundle)
    if errors:
        raise ValueError(f"Invalid bundle: {errors}")

    decisions = list(bundle.get("decisions") or [])
    clusters = list(bundle.get("clusters") or [])
    relations = _normalise_relations(list(bundle.get("relations") or []))
    answer = bundle.get("answer") or {}
    provenance = bundle.get("provenance") or {}

    cluster_colors: dict[Any, str] = {}
    cluster_labels: dict[Any, str] = {}
    cluster_index_by_id: dict[Any, int] = {}
    for index, cluster in enumerate(clusters):
        cid = cluster.get("cluster_id")
        cluster_index_by_id[cid] = index
        cluster_colors[cid] = _cluster_color(index)
        cluster_labels[cid] = str(cluster.get("label") or f"Cluster {cid}")

    adapted_decisions: list[dict] = []
    for decision in decisions:
        cid = decision.get("cluster_id")
        index = cluster_index_by_id.get(cid, 0)
        status = str(decision.get("counter_status") or "none")
        is_outlier = bool(decision.get("is_outlier", False))
        language = str(decision.get("language") or "unknown")
        cluster_color = cluster_colors.get(cid, _cluster_color(index))
        counter_color = _decision_counter_color(status, index)
        is_counter = is_counter_status(status)
        canonical_url = (
            decision.get("canonical_url")
            or decision.get("source_url")
            or ""
        )
        adapted_decisions.append({
            "decision_id": decision.get("decision_id"),
            "x": decision.get("x"),
            "y": decision.get("y"),
            "cluster_id": cid,
            "cluster_label": cluster_labels.get(cid, f"Cluster {cid}"),
            "cluster_color": cluster_color,
            "language": language,
            "lang_color": LANG_COLORS.get(language, LANG_COLORS["unknown"]),
            "rank": decision.get("rank"),
            "score": decision.get("score"),
            "snippet": decision.get("snippet", ""),
            "counter_status": status,
            "counter_label": COUNTER_STATUS_LABELS.get(status, status),
            "counter_color": counter_color,
            "counter_evidence": decision.get("counter_evidence", ""),
            "counter_markers": decision.get("counter_markers", []),
            "counter_uncertainty": decision.get("counter_uncertainty"),
            "counter_evidence_verified": decision.get("counter_evidence_verified"),
            "is_outlier": is_outlier,
            "outlier_alpha": 0.55 if is_outlier else 0.9,
            "canonical_url": canonical_url,
            "citation": decision.get("citation"),
            "court": decision.get("court", ""),
            "court_name": decision.get("court_name", ""),
            "decision_date": decision.get("decision_date", ""),
            "docket_number": decision.get("docket_number", ""),
            "title": decision.get("title"),
            "legal_area": decision.get("legal_area"),
            "content_state": decision.get("content_state"),
            "provenance": decision.get("provenance", ""),
            "radius": 7 if status == "cited" else 5,
            "stroke_width": (
                2.5 if is_counter
                else (2 if status == "cited" else 0)
            ),
            "stroke_color": counter_color if (is_counter or status == "cited") else "transparent",
            "stroke_dash": [2, 2] if is_outlier else [],
            # Local inspectability from the bundle (never invented here).
            "full_text_status": decision.get("full_text_status"),
            "detail_status": decision.get("detail_status"),
        })

    by_cluster: dict[Any, list[dict]] = {}
    for decision in decisions:
        by_cluster.setdefault(decision.get("cluster_id"), []).append(decision)

    adapted_clusters: list[dict] = []
    for index, cluster in enumerate(clusters):
        cid = cluster.get("cluster_id")
        members = by_cluster.get(cid, [])
        member_ids = list(cluster.get("member_ids") or [d.get("decision_id") for d in members])
        xs = [_safe_float(d.get("x")) for d in members if d.get("x") is not None]
        ys = [_safe_float(d.get("y")) for d in members if d.get("y") is not None]
        adapted_clusters.append({
            "cluster_id": cid,
            "label": cluster_labels.get(cid, f"Cluster {cid}"),
            "size": cluster.get("size", len(member_ids)),
            "color": cluster_colors.get(cid, _cluster_color(index)),
            "member_ids": member_ids,
            "outlier_count": sum(1 for d in members if d.get("is_outlier")),
            "counter_count": sum(
                1 for d in members
                if is_counter_status(d.get("counter_status"))
            ),
            "cited_count": sum(
                1 for d in members
                if str(d.get("counter_status") or "none") == "cited"
            ),
            "centroid_x": (sum(xs) / len(xs)) if xs else 0.0,
            "centroid_y": (sum(ys) / len(ys)) if ys else 0.0,
        })

    adapted_answer = {
        "prose": answer.get("prose", ""),
        "statements": list(answer.get("statements") or []),
        "cited_decision_ids": sorted(
            {str(cid) for cid in (answer.get("cited_decision_ids") or [])}
        ),
        "method": answer.get("method", ""),
        "model": answer.get("model", ""),
        "status": answer.get("status", ""),
    }

    xs = [_safe_float(d.get("x")) for d in decisions if d.get("x") is not None]
    ys = [_safe_float(d.get("y")) for d in decisions if d.get("y") is not None]
    if xs and ys:
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        x_pad = (x_max - x_min) * 0.1 or 0.2
        y_pad = (y_max - y_min) * 0.1 or 0.2
        bounds = {
            "x_min": x_min - x_pad,
            "x_max": x_max + x_pad,
            "y_min": y_min - y_pad,
            "y_max": y_max + y_pad,
        }
    else:
        bounds = {"x_min": -1.0, "x_max": 1.0, "y_min": -1.0, "y_max": 1.0}

    n_counter = counter_authority_count(decisions)
    n_counter_status_bearing = counter_status_bearing_count(decisions)
    n_cited = sum(
        1 for d in decisions
        if str(d.get("counter_status") or "none") == "cited"
    )
    n_outliers = sum(1 for d in decisions if d.get("is_outlier"))
    languages = sorted({str(d.get("language") or "unknown") for d in decisions})

    summary = {
        "n_decisions": len(adapted_decisions),
        "n_clusters": len(adapted_clusters),
        "n_relations": len(relations),
        "n_counter": n_counter,
        "n_counter_authorities": n_counter,
        "n_counter_status_bearing_rows": n_counter_status_bearing,
        "counter_status_histogram": counter_status_histogram(decisions),
        "n_cited": n_cited,
        "n_outliers": n_outliers,
        "languages": languages,
        "answer_citations": len(adapted_answer["cited_decision_ids"]),
    }

    adapted_provenance = {
        "latency_seconds": provenance.get("latency_seconds"),
        "map_component": provenance.get("map_component"),
        "retrieval_component": provenance.get("retrieval_component"),
        "geometry_variant": provenance.get("geometry_variant"),
        "mode": provenance.get("mode"),
        "phase": provenance.get("phase"),
        "degraded": provenance.get("degraded"),
        "progressive": provenance.get("progressive"),
        "timing": provenance.get("timing"),
        "content_coverage": provenance.get("content_coverage"),
    }

    return {
        "bundle_version": bundle.get("bundle_version", "1.0"),
        "query": bundle.get("query", ""),
        "query_variants": list(bundle.get("query_variants") or []),
        "decisions": adapted_decisions,
        "clusters": adapted_clusters,
        "relations": relations,
        "answer": adapted_answer,
        "provenance": adapted_provenance,
        "bounds": bounds,
        "summary": summary,
        "n_decisions": len(adapted_decisions),
        "n_clusters": len(adapted_clusters),
        "n_relations": len(relations),
        "n_counter": n_counter,
        "n_counter_authorities": n_counter,
        "n_counter_status_bearing_rows": n_counter_status_bearing,
        "counter_status_histogram": summary["counter_status_histogram"],
        "n_cited": n_cited,
        "n_outliers": n_outliers,
        "languages": languages,
    }


# Explicit alias for callers that prefer the frontier adapter's name.
adapt_bundle_to_visualization = bundle_to_visualization

__all__ = [
    "CLUSTER_COLORS",
    "LANG_COLORS",
    "COUNTER_STATUS_COLORS",
    "COUNTER_STATUS_LABELS",
    "bundle_to_visualization",
    "adapt_bundle_to_visualization",
]
