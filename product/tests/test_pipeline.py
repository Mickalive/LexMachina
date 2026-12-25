"""Tests for product.query.pipeline - retrieval and bundle generation."""

import sys
sys.path.insert(0, '.')

from product.query.pipeline import run_query_initial, run_retrieval, rerank_product_bundle, _candidates_to_decisions
from product.query.bundle import validate_bundle


def test_run_query_initial():
    """Test run_query_initial produces a valid bundle."""
    bundle = run_query_initial('Kündigung Mietvertrag Mietrecht', top_n=150, mode='fixture')
    assert 'query' in bundle, "Bundle missing query"
    assert 'answer' in bundle, "Bundle missing answer"
    assert 'decisions' in bundle, "Bundle missing decisions"
    assert 'clusters' in bundle, "Bundle missing clusters"
    assert 'provenance' in bundle, "Bundle missing provenance"
    assert len(bundle['decisions']) > 0, "No decisions retrieved"
    assert len(bundle['clusters']) > 0, "No clusters formed"
    print("  test_run_query_initial PASSED")


def test_retrieval_returns_candidates():
    """Test run_retrieval returns a candidate bundle."""
    cfg = {'mode': 'fixture', 'target': 150, 'max_candidates': 250}
    # Just test that the function runs without error
    bundle = run_retrieval('Kündigung Mietvertrag Mietrecht', top_n=150, mode='fixture')
    assert 'candidates' in bundle, "Retrieval missing candidates"
    print("  test_retrieval_returns_candidates PASSED")


def test_rerank_product_bundle():
    """Test rerank_product_bundle sorts decisions by score."""
    bundle = {
        "decisions": [
            {"decision_id": "d1", "score": 0.5, "rank": 1},
            {"decision_id": "d2", "score": 0.9, "rank": 2},
            {"decision_id": "d3", "score": 0.7, "rank": 3},
        ],
        "query": "test",
        "answer": {},
        "clusters": [],
        "relations": [],
        "provenance": {},
    }
    reranked = rerank_product_bundle(bundle, top_n=3)
    # After rerank, should be sorted by score descending
    assert reranked['decisions'][0]['score'] >= reranked['decisions'][1]['score'], \
        "Rerank should sort by score descending"
    print("  test_rerank_product_bundle PASSED")


def test_candidates_to_decisions():
    """Test _candidates_to_decisions converts candidates properly."""
    candidates = [
        {"decision_id": "d1", "court": "BGE", "language": "fr", "rank": 1, "score": 0.95},
        {"decision_id": "d2", "court": "BGE", "language": "de", "rank": 2, "score": 0.90},
    ]
    decisions = _candidates_to_decisions(candidates)
    assert len(decisions) == 2, f"Expected 2 decisions, got {len(decisions)}"
    assert decisions[0]['decision_id'] == 'd1'
    assert decisions[0]['court'] == 'BGE'
    assert decisions[0]['language'] == 'fr'
    assert decisions[1]['decision_id'] == 'd2'
    print("  test_candidates_to_decisions PASSED")


def test_all():
    test_run_query_initial()
    test_retrieval_returns_candidates()
    test_rerank_product_bundle()
    test_candidates_to_decisions()
    print("\nAll pipeline tests PASSED")


if __name__ == "__main__":
    test_all()