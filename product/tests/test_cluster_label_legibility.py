"""Cluster labels must explain *why a group exists* (MVP §7), not print noise.

The map's cluster label is a navigation aid, not decoration: it is the sentence a
jurist reads to decide whether a group of decisions is the branch they care
about.  The raw TF-IDF means of short or pointer-only clusters used to lead with
prepositions, statute-abbreviation scaffolding and Roman enumeration (measured on
the live 155-decision rent-law query: ``kündigung, wegen, or, abs, in`` and
``in, iii, nicht, or, wohnung``).  Direction v68's FAST-MVP path treats that as a
comprehension defect, not a rendering preference.

The fix filters only *displayed* label terms.  It deliberately leaves the
vectorizer's ``STOPWORDS`` untouched, because that set feeds the TF-IDF -> SVD ->
KMeans stack: changing it would move points and cluster ids.  The tests below
pin that separation — the geometry must be provably identical whether or not the
display filter runs.
"""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
sys.path.insert(0, str(PRODUCT))
sys.path.insert(0, str(ROOT))

from query import qmap  # noqa: E402
from query import run_query_initial  # noqa: E402

QUERY = "Kündigung Mietvertrag Mietrecht"


def _fixture_decisions(n=100):
    bundle = run_query_initial(QUERY, top_n=n, retrieval_mode="fixture")
    return bundle["decisions"]


def _geometry(decisions):
    return {
        d["decision_id"]: (d["x"], d["y"], d["cluster_id"])
        for d in decisions
    }


def test_display_filter_drops_filler_keeps_rank_order():
    terms = ["iii", "in", "kündigung", "or", "abs", "mietvertrag", "lit", "nicht"]
    mean = np.zeros(len(terms), dtype=float)
    # Descending means in the listed order: the ranking is authoritative.
    for i in range(len(terms)):
        mean[i] = float(len(terms) - i)
    shown = qmap.display_label_terms(mean, terms, top_k=5)
    assert shown == ["kündigung", "mietvertrag"], shown
    # The unfiltered ranking still contains the filler, so the filter is what
    # removed it rather than the term never having been ranked.
    assert qmap.label_terms(mean, terms, top_k=5)[:2] == ["iii", "in"]


def test_display_filter_returns_nothing_when_only_filler_remains():
    terms = ["iii", "in", "or", "abs", "lit"]
    mean = np.array([5.0, 4.0, 3.0, 2.0, 1.0])
    assert qmap.display_label_terms(mean, terms, top_k=5) == []


def test_romans_and_short_terms_are_not_eligible():
    for token in ["iii", "ii", "iv", "in", "or", "abs", "lit", "wegen", "nicht"]:
        assert not qmap._label_term_ok(token), token
    # "civil" is all roman letters (c-i-v-i-l) but is a real legal word, not an
    # enumeration marker; the length bound must keep it.
    for token in ["kündigung", "mietvertrag", "disdetta", "locazione", "civil", "zivilrecht"]:
        assert qmap._label_term_ok(token), token


def test_fixture_map_labels_are_readable():
    decisions = _fixture_decisions(100)
    _, clusters, _ = qmap.build_map(decisions, n_clusters=8)
    assert len(clusters) >= 2
    for c in clusters:
        label = str(c.get("label") or "")
        assert label, f"cluster {c['cluster_id']} has no label"
        if label.startswith("Cluster "):
            # Only an all-filler/pointer cluster may fall back to the neutral
            # label; a cluster with content words must never take this branch.
            continue
        for token in (t.strip() for t in label.split(",")):
            assert qmap._label_term_ok(token), (c["cluster_id"], token, label)


def test_geometry_is_independent_of_the_display_filter():
    """The whole point: filtering labels must not move a point or renumber a id."""
    decisions = _fixture_decisions(100)

    def raw(mean, terms, top_k=qmap.LABEL_TOP_K):
        return qmap.label_terms(mean, terms, top_k=top_k)

    baseline, base_clusters, _ = qmap.build_map(decisions, n_clusters=8)
    original = qmap.display_label_terms
    try:
        qmap.display_label_terms = raw
        filtered, filtered_clusters, _ = qmap.build_map(decisions, n_clusters=8)
    finally:
        qmap.display_label_terms = original

    assert _geometry(baseline) == _geometry(filtered)
    assert [(c["cluster_id"], c["size"]) for c in base_clusters] == [
        (c["cluster_id"], c["size"]) for c in filtered_clusters
    ]


def test_labels_are_deterministic_across_two_builds():
    decisions = _fixture_decisions(100)
    _, a, _ = qmap.build_map(decisions, n_clusters=8)
    _, b, _ = qmap.build_map(decisions, n_clusters=8)
    assert [(c["cluster_id"], c["label"], c["size"]) for c in a] == [
        (c["cluster_id"], c["label"], c["size"]) for c in b
    ]


def test_all_coordinates_still_finite_after_change():
    decisions = _fixture_decisions(100)
    mapped, _, _ = qmap.build_map(decisions, n_clusters=8)
    for d in mapped:
        assert math.isfinite(d["x"]) and math.isfinite(d["y"])
