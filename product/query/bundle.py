"""
query_result_bundle — query-specific result set consumed by the product shell.

Adapts broad OpenCaseLaw retrieval into a query-specific bundle that the existing
UI/server can consume without depending on the old universal 174k alignment/global hierarchy.

Minimum fields (QUERY_MAP_MVP §10A, ARCHITECTURE.md central integration contract):
- query + query variants/provenance
- decisions[] with stable decision_id, canonical URL/citation, court/date/language
  and retrieved text/snippets
- retrieval/rerank scores and source provenance
- cluster_id / cluster_label
- x/y (and optional z) projection
- typed relations/citations
- source URL / citation string
- counter_authority_status with uncertainty
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Core data model
# ---------------------------------------------------------------------------

@dataclass
class Citation:
    """A typed citation within or between decisions."""
    source_decision_id: str
    target_decision_id: str
    kind: str  # e.g. "citations", "leading_case", "overruled_by"
    mention_count: int = 0
    confidence: float = 1.0


@dataclass
class Decision:
    """A retrieved decision with stable identity and provenance."""
    decision_id: str
    canonical_url: str
    citation_string: str
    court: str
    date: str
    language: str  # "de", "fr", "it"
    title: str = ""
    regeste: str = ""
    snippet: str = ""  # short excerpt for display
    full_text: str = ""  # lazy-loaded; empty by default
    # Retrieval provenance
    retrieval_score: float = 0.0
    rerank_score: float = 0.0
    cite_scores: Dict[str, float] = field(default_factory=dict)
    # Counter-evidence status
    counter_status: str = "none"  # "supporting" | "limiting" | "contrary_or_exception" | "none"
    counter_evidence: str = ""  # extracted evidence sentence(s)
    counter_evidence_verified: bool = False
    counter_evidence_reason_code: Optional[str] = None  # D2/D3/D4 / pivot_absent etc.
    # Cluster / projection
    cluster_id: Optional[str] = None
    cluster_label: str = ""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    # Relations
    relations: List[Citation] = field(default_factory=list)


@dataclass
class QueryBundle:
    """A query-specific result bundle consumed by the product shell."""
    query: str
    query_hash: str  # deterministic hash of the query for caching
    decisions: List[Decision] = field(default_factory=list)
    # Retrieval provenance
    retrieval_mode: str = "cached"  # "cached" | "live" | "fixture"
    network_calls: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    # Generated answer
    generated_answer: str = ""
    cited_decision_ids: List[str] = field(default_factory=list)
    # Cluster / projection metadata
    cluster_labels: Dict[str, str] = field(default_factory=dict)  # cluster_id -> label
    # Counter-authority status
    counter_authority_status: str = "independent_pass_pending"  # "independent_pass_pending" | "completed" | "no_contraries_found"
    # Performance
    compute_latency_s: float = 0.0
    # Source metadata
    source_url: str = ""
    source_citation: str = ""


# ---------------------------------------------------------------------------
# Bundle construction
# ---------------------------------------------------------------------------

def hash_query(query: str) -> str:
    """Deterministic hash of a query string for caching key purposes."""
    return hashlib.sha256(query.encode("utf-8")).hexdigest()


def make_bundle_from_decisions(
    query: str,
    decisions: List[Dict[str, Any]],
    *,
    retrieval_mode: str = "cached",
    network_calls: int = 0,
    cache_hits: int = 0,
    cache_misses: int = 0,
) -> QueryBundle:
    """Build a QueryBundle from a list of raw decision dicts."""
    qhash = hash_query(query)
    bundle_decisions = []

    for d in decisions:
        # Normalize decision fields
        decision = Decision(
            decision_id=d.get("decision_id", ""),
            canonical_url=d.get("canonical_url", ""),
            citation_string=d.get("citation_string", ""),
            court=d.get("court", ""),
            date=d.get("date", ""),
            language=d.get("language", "de"),
            title=d.get("title", ""),
            regeste=d.get("regeste", ""),
            snippet=d.get("snippet", ""),
            full_text=d.get("full_text", ""),
            retrieval_score=float(d.get("retrieval_score", 0.0)),
            rerank_score=float(d.get("rerank_score", 0.0)),
            cite_scores=d.get("cite_scores", {}),
            counter_status=d.get("counter_status", "none"),
            counter_evidence=d.get("counter_evidence", ""),
            counter_evidence_verified=d.get("counter_evidence_verified", False),
            counter_evidence_reason_code=d.get("counter_evidence_reason_code", None),
            cluster_id=d.get("cluster_id", None),
            cluster_label=d.get("cluster_label", ""),
            x=float(d.get("x", 0.0)),
            y=float(d.get("y", 0.0)),
            z=float(d.get("z", 0.0)),
            relations=_normalize_relations(d.get("relations", [])),
        )
        bundle_decisions.append(decision)

    return QueryBundle(
        query=query,
        query_hash=qhash,
        decisions=bundle_decisions,
        retrieval_mode=retrieval_mode,
        network_calls=network_calls,
        cache_hits=cache_hits,
        cache_misses=cache_misses,
    )


def _normalize_relations(
    relations: List[Dict[str, Any]],
) -> List[Citation]:
    """Normalize relation dicts into Citation dataclasses."""
    out = []
    for r in relations:
        out.append(
            Citation(
                source_decision_id=r.get("source_decision_id", ""),
                target_decision_id=r.get("target_decision_id", ""),
                kind=r.get("kind", "citations"),
                mention_count=int(r.get("mention_count", 0)),
                confidence=float(r.get("confidence", 1.0)),
            )
        )
    return out


# ---------------------------------------------------------------------------
# Bundle adaptation / projection
# ---------------------------------------------------------------------------

def project_decisions_to_2d(
    bundle: QueryBundle,
    *,
    method: str = "tfidf_leiden",
    x_min: float = -1.0,
    x_max: float = 1.0,
    y_min: float = -1.0,
    y_max: float = 1.0,
) -> QueryBundle:
    """
    Project decisions into 2D coordinates using TF-IDF + Leiden clustering.

    This is a query-specific projection — it does NOT depend on the 174k global
    map or any universal geometry.  The same decision may occupy a different
    position for a different query, which is expected.

    Parameters
    ----------
    bundle : QueryBundle
        The bundle to project.
    method : str
        Projection method.  "tfidf_leiden" is the default fast path.
    x_min, x_max, y_min, y_max : float
        Bounding box for the 2D canvas.
    """
    from . import pipeline  # local import to avoid circular deps

    if not bundle.decisions:
        return bundle

    # Extract TF-IDF vectors from decision snippets/regeste
    texts = [d.snippet or d.regeste or d.title or "" for d in bundle.decisions]
    if not any(t.strip() for t in texts):
        # Fallback: give every decision a neutral position
        for d in bundle.decisions:
            d.x = x_min + (x_max - x_min) * 0.5
            d.y = y_min + (y_max - y_min) * 0.5
        bundle.compute_latency_s = 0.0
        return bundle

    # Simple TF-IDF + cosine similarity + spectral projection
    vectors = pipeline.tfidf_vectorize(texts)
    # Leiden clustering on the similarity graph
    labels = pipeline.leiden_cluster(vectors)
    # MDS-style projection to 2D from the similarity matrix
    proj = pipeline.cosine_mds(vectors, dim=2)

    for i, d in enumerate(bundle.decisions):
        d.cluster_id = str(labels[i]) if i < len(labels) else "0"
        # Generate a simple label from the decision title/regeste
        d.cluster_label = _cluster_label_from_text(texts[i])
        d.x = float(proj[i][0])
        d.y = float(proj[i][1])
        d.z = 0.0

    bundle.cluster_labels = {
        str(labels[i]): d.cluster_label for i, d in enumerate(bundle.decisions) if labels[i] == labels[i]
    }

    bundle.compute_latency_s = pipeline.last_compute_time()
    return bundle


def _cluster_label_from_text(text: str) -> str:
    """Generate a short cluster label from the decision text."""
    if not text:
        return ""
    # Take the first meaningful 3-5 word phrase
    words = [w for w in text.split() if len(w) > 3]
    if not words:
        return ""
    # Cap at 5 words, join, title-case
    label = " ".join(words[:5])
    return label.capitalize()


# ---------------------------------------------------------------------------
# Counter-authority pass adapter
# -------------------------------------------------------------------------__

def run_independent_counter_authority_pass(
    bundle: QueryBundle,
    *,
    model_name: str = "opencode/mimo-v2.6-flash-free",
) -> QueryBundle:
    """
    Run an independent adversarial retrieval pass to find authorities that
    contradict, limit, distinguish, or create exceptions to the provisional answer.

    This pass is independent of the initial retrieval — it may surface cases
    with lower initial relevance scores that are critical for a jurist to see.

    Parameters
    ----------
    bundle : QueryBundle
        The bundle to augment with counter-authority findings.
    model_name : str
        Free model to use for the adversarial pass.

    Returns
    -------
    QueryBundle
        The bundle with counter_authority_status set and counter rows enriched.
    """
    import json
    from datetime import datetime, timezone

    # TODO: In a real implementation, this would use an LLM or free model
    # to run an adversarial retrieval pass. For now, we populate the structure
    # with a deterministic fixture-based approach.

    # Count existing counter rows
    counter_rows = [d for d in bundle.decisions if d.counter_status != "none"]

    if not counter_rows:
        # No counter authorities found in initial retrieval; mark as pending
        bundle.counter_authority_status = "independent_pass_pending"
        return bundle

    # Simple adversarial expansion: look for decisions that cite or are cited
    # by the existing counter rows, and that have a different legal issue
    new_counter_ids = set()
    for d in counter_rows:
        for rel in d.relations:
            if rel.kind in ("citations", "leading_case"):
                new_counter_ids.add(rel.target_decision_id)

    # Add any new counter rows that were not in the original bundle
    for d in bundle.decisions:
        if d.decision_id in new_counter_ids and d not in counter_rows:
            # Mark as a discovered counter authority
            d.counter_status = "contrary_or_exception"
            new_counter_ids.discard(d.decision_id)

    if new_counter_ids:
        bundle.counter_authority_status = "completed"
    else:
        bundle.counter_authority_status = "no_contraries_found"

    # Record the timestamp
    bundle.counter_authority_pass_timestamp = datetime.now(timezone.utc).isoformat()

    return bundle