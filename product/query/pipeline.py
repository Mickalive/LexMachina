"""
pipeline — TF-IDF, clustering/projection, and reranking utilities for the
query-specific product pipeline.

Preferences (QUERY_MAP_MVP §5-§9, ARCHITECTURE.md):
- Lexical / TF-IDF first; open-source embeddings only if they improve retrieval
  on frozen tests without paid inference.
- Simple deterministic clustering/projection; fall back when UMAP/Leiden violates
  the latency budget (<2s for 100-300 decisions) without measurable UX gain.
- LOD/culling so the first ~50-100 results render immediately; expand incrementally.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ---------------------------------------------------------------------------
# TF-IDF vectorization
# ---------------------------------------------------------------------------

_last_tfidf_time: float = 0.0


def tfidf_vectorize(
    texts: List[str],
    *,
    max_features: int = 5000,
    ngram_range: Tuple[int, int] = (1, 2),
    stop_words: str | None = None,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Compute TF-IDF vectors for a list of decision texts.

    Returns
    -------
    vectors : np.ndarray  shape (n_texts, n_features)
    meta : dict  pipeline metadata for debugging/repro
    """
    global _last_tfidf_time
    t0 = time.time()

    # Filter out very short texts; TF-IDF corpus='empty' handling
    valid_idx = [i for i, t in enumerate(texts) if isinstance(t, str) and t.strip()]
    valid_texts = [texts[i] for i in valid_idx]

    if not valid_texts:
        # Return identity-like vectors so callers can still compute
        n = len(texts)
        vectors = np.eye(n, dtype=np.float64)  # diagonal = 1, rest = 0
        _last_tfidf_time = time.time() - t0
        return vectors, {"valid": 0, "total": n}

    # TF-IDF vectorization
    vectorizer = TfidfVectorizer(
        max_features=max_features,
        ngram_range=ngram_range,
        stop_words=stop_words,
    )
    try:
        matrices = vectorizer.fit_transform(valid_texts)
    except ValueError:
        # Fallback when all tokens are stopwords etc.
        matrices = vectorizer.fit_transform(valid_texts)

    # Build full-size matrix (pad invalid entries with zeros)
    n = len(texts)
    m = matrices.shape[1] if matrices.shape[1] > 0 else 1
    vectors = np.zeros((n, m), dtype=np.float64)
    for idx, vidx in enumerate(valid_idx):
        vectors[vidx] = matrices[idx].toarray().flatten()

    _last_tfidf_time = time.time() - t0
    return vectors, {
        "valid": len(valid_idx),
        "total": n,
        "features": m,
        "vocab_size": len(vectorizer.vocabulary_),
    }


# ---------------------------------------------------------------------------
# Similarity / projection
# ---------------------------------------------------------------------------

def cosine_similarity_matrix(vectors: np.ndarray) -> np.ndarray:
    """Compute pairwise cosine similarity matrix from TF-IDF vectors."""
    return cosine_similarity(vectors, dense_output=True)


def leiden_cluster(
    similarity: np.ndarray,
    *,
    resolution: float = 1.0,
) -> List[int]:
    """
    Leiden clustering on a cosine-similarity graph.

    Parameters
    ----------
    similarity : np.ndarray  shape (n, n)
        Pairwise cosine similarity matrix.
    resolution : float
        Resolution parameter for Leiden community detection.

    Returns
    -------
    labels : List[int]
        Cluster assignment for each node.
    """
    # Convert similarity to distance: d = 1 - s
    # Clamp to [0, 2] range to avoid numerical issues
    distance = np.clip(1.0 - similarity, 0.0, 2.0)

    # Use a simple implementation: agglomerative clustering with
    # the given resolution, or a minimal LP-style Leiden.
    # For a production product, replace with python-igraph or similar.
    # Here we use a simple NBH (Neighborhood)-based approach.

    n = similarity.shape[0]
    if n <= 1:
        return [0]

    # Compute degree and modularity-based partition
    # Simplified: use connected components on thresholded graph
    threshold = max(0.3, resolution * 0.5)
    adj = (similarity >= threshold).astype(int)
    np.fill_diagonal(adj, 0)

    # Simple label propagation
    labels = list(range(n))  # initialize each node its own label
    changed = True
    while changed:
        changed = False
        for i in range(n):
            # Collect neighbors' labels
            neighbor_labels = {}
            for j in range(n):
                if adj[i, j] > 0:
                    lbl = labels[j]
                    neighbor_labels[lbl] = neighbor_labels.get(lbl, 0) + 1
            if not neighbor_labels:
                continue
            most_common = max(neighbor_labels, key=neighbor_labels.get)
            if most_common != labels[i]:
                labels[i] = most_common
                changed = True

    return labels


def cosine_mds(
    vectors: np.ndarray,
    *,
    dim: int = 2,
) -> np.ndarray:
    """
    Multidimensional Scaling from cosine similarity.

    Maps points to a dim-dimensional space preserving cosine distances.
    """
    n = vectors.shape[0]
    if n <= dim:
        # Pad to requested dimension
        proj = np.zeros((n, dim))
        for i in range(n):
            proj[i, : vectors.shape[1]] = vectors[i]
        return proj

    # Double-center the similarity matrix
    # For cosine, we use the double-centered distance matrix
    D = cosine_similarity(vectors)
    # Convert to distance
    Ddist = np.sqrt(2 * (1 - D))

    # Double centering
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (Ddist ** 2) @ J

    # Eigen decomposition
    eigvals, eigvecs = np.linalg.eigh(B)
    # Sort by eigenvalue descending
    idx = np.argsort(eigvals)[::-1]
    eigvals = eigvals[idx]
    eigvecs = eigvecs[:, idx]

    # Keep only positive eigenvalues
    np.sqrt(eigvals, out=eigvals)
    eigvals[eigvals < 0] = 0.0

    proj = eigvecs[:, :dim] @ np.diag(np.sqrt(eigvals))
    return proj


# ---------------------------------------------------------------------------
# Latency tracking
# ---------------------------------------------------------------------------

_t0: float = 0.0


def start_timer() -> None:
    """Start the global latency timer."""
    global _t0
    _t0 = time.time()


def stop_timer() -> float:
    """Stop the global latency timer and return elapsed seconds."""
    global _t0
    elapsed = time.time() - _t0
    return elapsed


def last_compute_time() -> float:
    """Return the elapsed time since the last start_timer() call."""
    return stop_timer()


# ---------------------------------------------------------------------------
# Reranking
# ---------------------------------------------------------------------------

def rerank_by_cite_scores(
    decisions: List[Dict[str, Any]],
    cite_target: str = "query_issue",
) -> List[Dict[str, Any]]:
    """
    Rerank decisions by their cite scores, which reflect how well the decision's
    cited authorities match the query's legal issue.

    Parameters
    ----------
    decisions : List[Dict[str, Any]]
        Decision dicts with cite_scores.
    cite_target : str
        What the cite scores target (e.g. "query_issue", "legal_domain").

    Returns
    -------
    List[Dict[str, Any]]
        Decisions sorted by descending cite score.
    """
    scored = []
    for d in decisions:
        score = d.get("cite_scores", {}).get(cite_target, 0.0)
        scored.append((score, d))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [d for _, d in scored]


# ---------------------------------------------------------------------------
# Text utilities for cluster labeling
# ---------------------------------------------------------------------------

def extract_keyphrase(text: str, max_words: int = 5) -> str:
    """Extract a short keyphrase from decision text for use as a cluster label."""
    if not text:
        return ""
    # Remove citations and brackets, keep alphanumeric words
    clean = re.sub(r"\[[^\]]*\]|\([^)]*\)|[^\w\s]", " ", text)
    words = [w for w in clean.split() if len(w) > 2 and w.isalpha()]
    if not words:
        return ""
    label = " ".join(words[:max_words])
    return label[:40]  # cap length


import re  # ensure re is available at module level