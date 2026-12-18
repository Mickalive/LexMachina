"""Query-conditioned proximity explanation for one rendered map.

Why this exists
---------------
``QUERY_MAP_MVP`` §7 lists ``spatial proximity = query-conditioned similarity /
relation strength`` among the minimum map semantics, and the master prompt
requires the map to help a jurist *understand* structure rather than just see
it.  The shipped bundle carried ``x``/``y``, ``cluster_id`` and typed
relations, but nothing answered the first question a jurist asks when clicking
a point: **why is this decision sitting here, next to that one?**  Without it
the map's geometry is an assertion the page never justifies.

What it produces
---------------
For every decision row that has finite ``x``/``y``, the k nearest neighbours
*as rendered* (euclidean distance in the shipped coordinates — the distance the
eye actually sees), each annotated with:

* ``map_distance``      — that rendered distance, rounded to the coordinate
                          precision the page draws with;
* ``term_similarity``   — cosine over a deterministic TF-IDF refit of this
                          bundle's own rows using ``product/query/qmap.py``'s
                          exact vectorizer parameters, i.e. the same lexical
                          signal the projection was built from;
* ``shared_terms``      — the strongest terms both rows carry (bounded);
* ``relation``          — the typed relation this pair already has in
                          ``bundle.relations`` (``citation`` /
                          ``shared_citation``), when one exists.

Claim ceiling
-------------
This is an **explanatory disclosure over bytes the map already had**.  It never
changes ``x``, ``y``, ``cluster_id``, ``score``, ``counter_status`` or any
label, it never re-projects, and it never asserts a legal relationship: shared
terms and map distance are lexical/spatial facts, not a qualification.  The
provenance block records ``geometry_changed: false`` and the exact definition,
so an auditor can recompute every number from the committed bundle.

Determinism
-----------
The refit uses fixed vectorizer parameters over the bundle's own rows; ties are
broken by ``decision_id``; all floats are rounded before they are written, so
re-annotating the same bundle bytes reproduces the same ``proximity`` bytes.

Usage
-----
    from product.query.bundle import annotate_proximity
    annotate_proximity(bundle)   # writes bundle["proximity"] + provenance
"""
from __future__ import annotations

import math
import time
from typing import Any

TOP_K = 3
MAX_TERMS = 5

PROXIMITY_DEFINITION = (
    "map_distance = euclidean distance between the two rows' shipped x/y (the "
    "rendered map); term_similarity = cosine over a deterministic TF-IDF "
    "refit of this bundle's own rows using product/query/qmap.py's vectorizer "
    "parameters (same lexical signal the projection was built from); "
    "shared_terms = strongest terms both rows carry; relation = the typed "
    "relation this pair already has in bundle.relations. Explanatory only: "
    "no geometry, cluster, score or counter label is changed by this layer."
)

#: Source label published with the numbers so nobody mistakes the refit for a
#: second, invisible model: it is the bundle's own text, nothing else.
TERM_SOURCE = (
    "bundle-local tf-idf refit (qmap vectorizer parameters) over this "
    "bundle's decision rows"
)


def _xy(decision: dict) -> tuple[float, float] | None:
    try:
        x = float(decision.get("x"))
        y = float(decision.get("y"))
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(x) and math.isfinite(y)):
        return None
    return x, y


def _texts(bundle: dict) -> tuple[list[str], list[str]]:
    """Row texts in decision order, plus the ids that supplied them."""
    decisions = bundle.get("decisions") or []
    ids = [str(d.get("decision_id") or i) for i, d in enumerate(decisions)]
    try:
        from . import qmap
    except Exception:
        # Minimal env (no numpy/sklearn): cannot refit the lexical signal, so
        # return no texts -> _fit() yields None and the module publishes zero
        # term similarity honestly (no invented terms).  Map distance and
        # relation annotation still run; geometry is never touched.
        return ["" for _ in ids], ids
    texts = [qmap._body(d)[:6000] for d in decisions]
    # Mirror build_map exactly: when NO row has usable text the map was built
    # from decision-id pseudo-terms, so the explanation must refit the same way
    # instead of raising on an empty vocabulary.
    if texts and not any(t.strip() for t in texts):
        texts = list(ids)
    return texts, ids


def _fit(bundle: dict):
    """Return ``(vectorizer, matrix)`` or ``(None, None)`` when unfit."""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
    except Exception:  # pragma: no cover - runtime incomplete, recorded not raised
        return None, None
    from . import qmap

    texts, _ids = _texts(bundle)
    if not texts:
        return None, None
    vectorizer = TfidfVectorizer(
        token_pattern=r"(?u)\b[^\W\d_]{2,}\b",
        lowercase=True,
        sublinear_tf=True,
        max_features=5000,
        max_df=0.9,
        min_df=1,
        stop_words=list(qmap.STOPWORDS),
    )
    try:
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        # Empty vocabulary (every row stripped to stopwords/short tokens):
        # publish zero similarity honestly rather than inventing terms.
        return None, None
    return vectorizer, matrix


def _relation_index(relations: list) -> dict[frozenset, dict]:
    """First typed relation per unordered pair, in bundle order."""
    out: dict[frozenset, dict] = {}
    for rel in relations or []:
        if not isinstance(rel, dict):
            continue
        src, dst = rel.get("source"), rel.get("target")
        if not src or not dst or src == dst:
            continue
        key = frozenset((str(src), str(dst)))
        if key in out:
            continue
        entry: dict[str, Any] = {"kind": str(rel.get("kind") or "relation")}
        shared = rel.get("shared")
        if isinstance(shared, list) and shared:
            entry["shared"] = [str(s) for s in shared[:5]]
        out[key] = entry
    return out


def proximity_explanations(bundle: dict, *, top_k: int = TOP_K,
                           max_terms: int = MAX_TERMS) -> dict[str, Any]:
    """Compute (without writing) the bounded proximity explanation."""
    decisions = bundle.get("decisions") or []
    rows: list[tuple[str, tuple[float, float]]] = []
    without_coords: list[str] = []
    for i, d in enumerate(decisions):
        did = str(d.get("decision_id") or i)
        point = _xy(d)
        if point is None:
            without_coords.append(did)
        else:
            rows.append((did, point))

    entries: dict[str, list[dict[str, Any]]] = {}
    if len(rows) < 2:
        return {
            "k": top_k,
            "n_decisions": len(decisions),
            "n_explained": 0,
            "n_entries": 0,
            "entries": {},
            "n_rows_without_coords": len(without_coords),
            "rows_without_coords": without_coords[:20],
            "definition": PROXIMITY_DEFINITION,
            "term_similarity_source": TERM_SOURCE,
            "geometry_changed": False,
            "applied": False,
            "reason": "fewer than two decisions with finite x/y",
        }

    order = sorted(rows, key=lambda kv: kv[0])
    ids = [did for did, _ in order]

    vectorizer, matrix = _fit(bundle)
    # ``matrix`` rows follow the bundle's own decision order (``_texts``), so
    # the id -> row index map must be built from that order, not from the
    # sorted id order used for neighbour iteration.
    index_of = {
        str(d.get("decision_id") or i): i for i, d in enumerate(decisions)
    }
    relations = _relation_index(bundle.get("relations") or [])

    for did, point in order:
        dists: list[tuple[float, str]] = []
        for other, other_point in order:
            if other == did:
                continue
            dist = math.hypot(point[0] - other_point[0],
                              point[1] - other_point[1])
            dists.append((dist, other))
        dists.sort(key=lambda kv: (round(kv[0], 4), kv[1]))
        nearest: list[dict[str, Any]] = []
        for dist, other in dists[: max(1, top_k)]:
            entry: dict[str, Any] = {
                "neighbor_id": other,
                "map_distance": round(float(dist), 4),
                "term_similarity": 0.0,
                "shared_terms": [],
            }
            if vectorizer is not None and matrix is not None:
                i, j = index_of[did], index_of[other]
                sim = float(matrix[i].multiply(matrix[j]).sum())
                entry["term_similarity"] = round(sim, 4)
                if sim > 0:
                    common = matrix[i].multiply(matrix[j])
                    names = vectorizer.get_feature_names_out()
                    pairs = sorted(
                        ((float(common[0, k]), str(names[k]))
                         for k in common.indices),
                        key=lambda kv: (-round(kv[0], 4), kv[1]),
                    )
                    entry["shared_terms"] = [t for _w, t in pairs[:max_terms]]
            rel = relations.get(frozenset((did, other)))
            if rel is not None:
                entry["relation"] = rel
            nearest.append(entry)
        entries[did] = nearest

    n_entries = sum(len(v) for v in entries.values())
    payload: dict[str, Any] = {
        "k": top_k,
        "n_decisions": len(decisions),
        "n_explained": len(entries),
        "n_entries": n_entries,
        "entries": entries,
        "n_rows_without_coords": len(without_coords),
        "rows_without_coords": without_coords[:20],
        "definition": PROXIMITY_DEFINITION,
        "term_similarity_source": TERM_SOURCE,
        "geometry_changed": False,
        "applied": True,
    }
    if vectorizer is None:
        payload["reason"] = (
            "no term vocabulary in this bundle; term_similarity stays 0 and "
            "shared_terms empty"
        )
    return payload


def annotate_proximity(bundle: dict, *, top_k: int = TOP_K,
                       max_terms: int = MAX_TERMS) -> dict:
    """Write ``bundle["proximity"]`` and its provenance block (chainable).

    The measured compute time lives ONLY in provenance: the ``proximity``
    payload itself must re-annotate byte-identically, so no clock value is
    ever written into it.
    """
    started = time.monotonic()
    payload = proximity_explanations(bundle, top_k=top_k, max_terms=max_terms)
    elapsed = round(time.monotonic() - started, 4)
    n_entries = int(payload.get("n_entries") or 0)
    bundle["proximity"] = payload
    if isinstance(bundle.get("provenance"), dict):
        bundle["provenance"]["proximity_explanation"] = {
            "applied": bool(payload.get("applied")),
            "k": payload.get("k"),
            "n_explained": payload.get("n_explained"),
            "n_entries": n_entries,
            "geometry_changed": False,
            "definition": PROXIMITY_DEFINITION,
            "local_s": elapsed,
        }
    return bundle
