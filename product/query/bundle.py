"""query_result_bundle: central integration contract (ARCHITECTURE.md, QUERY_MAP_MVP.md).

Minimum conceptual fields (ARCHITECTURE.md §2):
- query + query variants/provenance;
- generated answer + cited decision IDs;
- decisions with stable decision_id, canonical URL/citation, court/date/language and retrieved text/snippets;
- retrieval/rerank scores and source provenance;
- counter-authority status + uncertainty/evidence;
- cluster ID/label;
- projection coordinates;
- citation/typed relations.

The pivot changes the data flow, not the value of working code.
"""

from __future__ import annotations

from typing import Any


def content_state(decision: dict) -> str:
    """Classify local inspectability of one decision row.

    ``pointer`` means the row is only a reference (citation/leading-case shell):
    the map may still show it (it is a real decision identity) but the UI must
    say that the notice is at the source URL rather than pretending to have the
    text.
    """
    for field, state in (
        ("full_text", "full_text"),
        ("regeste", "regeste"),
        ("snippet", "snippet"),
        ("title", "snippet"),
    ):
        if str(decision.get(field) or "").strip():
            return state
    return "pointer"


def annotate_content_state(bundle: dict) -> dict:
    """Write ``content_state`` on every decision and publish the coverage.

    Called at the boundaries where a bundle is handed to a consumer (initial
    map, enriched bundle) so the state is always measured on the final bytes,
    not on a pre-hydration snapshot.  Returns the same object for chaining.
    """
    decisions = bundle.get("decisions") or []
    for decision in decisions:
        if isinstance(decision, dict):
            decision["content_state"] = content_state(decision)
    return bundle


def bundle_summary(bundle: dict) -> dict[str, Any]:
    """Produce a small summary suitable for diagnostics / provenance."""
    decs = bundle.get("decisions") or []
    langs: dict[str, int] = {}
    for d in decs:
        langs[d.get("language", "?")] = langs.get(d.get("language", "?"), 0) + 1
    return {
        "n_decisions": len(decs),
        "n_counter_authorities": len(
            [d for d in decs if d.get("counter_status") != "none"]
        ),
        "languages": langs,
        "answer_citations": len(bundle.get("answer", {}).get("cited_decision_ids", [])),
    }


def build_bundle(
    query: str,
    query_variants: list[str],
    answer: dict,
    decisions: list[dict],
    clusters: list[dict],
    relations: list[dict],
    provenance: dict,
) -> dict:
    """Build a query_result_bundle from the pipeline components."""
    return {
        "query": query,
        "query_variants": query_variants,
        "answer": answer,
        "decisions": decisions,
        "clusters": clusters,
        "relations": relations,
        "provenance": provenance,
    }


REQUIRED_TOP = ["query", "answer", "decisions", "clusters", "provenance"]
REQUIRED_DECISION = [
    "decision_id", "court", "language", "rank", "score",
    "provenance", "snippet", "cluster_id", "x", "y",
    "counter_status", "canonical_url", "citation",
]


def validate_bundle(bundle: dict) -> list[str]:
    """Return list of validation errors (empty = valid)."""
    errors = []
    for key in REQUIRED_TOP:
        if key not in bundle:
            errors.append(f"missing top-level key: {key}")
    if errors:
        return errors
    if not isinstance(bundle["decisions"], list) or not bundle["decisions"]:
        errors.append("decisions must be a non-empty list")
        return errors
    ids = set()
    for i, d in enumerate(bundle["decisions"]):
        for key in REQUIRED_DECISION:
            if key not in d:
                errors.append(f"decision[{i}] missing key: {key}")
        did = d.get("decision_id")
        if did in ids:
            errors.append(f"duplicate decision_id: {did}")
        ids.add(did)
    cited = set(bundle.get("answer", {}).get("cited_decision_ids", []))
    unknown = cited - ids
    if unknown:
        errors.append(f"answer cites unknown decision_ids: {sorted(unknown)}")
    for c in bundle.get("clusters", []):
        if "cluster_id" not in c or "label" not in c:
            errors.append(f"cluster missing id/label: {c}")
    return errors