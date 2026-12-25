"""Tests for product.query.bundle - query_result_bundle contract validation."""

import sys
sys.path.insert(0, '.')

from product.query.bundle import build_bundle, validate_bundle, annotate_content_state, bundle_summary, content_state


def test_content_state():
    """Test content_state classification."""
    # Full text
    d = {"full_text": "Some full text content"}
    assert content_state(d) == "full_text", f"Expected full_text, got {content_state(d)}"
    
    # Regeste
    d = {"regeste": "Regeste summary"}
    assert content_state(d) == "regeste", f"Expected regeste, got {content_state(d)}"
    
    # Snippet
    d = {"snippet": "A snippet"}
    assert content_state(d) == "snippet", f"Expected snippet, got {content_state(d)}"
    
    # Title
    d = {"title": "Case Title"}
    assert content_state(d) == "snippet", f"Expected snippet, got {content_state(d)}"
    
    # Pointer (no content)
    d = {"decision_id": "bge_123"}
    assert content_state(d) == "pointer", f"Expected pointer, got {content_state(d)}"
    
    print("  test_content_state PASSED")


def test_annotate_content_state():
    """Test annotate_content_state adds content_state to decisions."""
    bundle = {
        "query": "test",
        "answer": {"prose": "test", "cited_decision_ids": []},
        "decisions": [
            {"decision_id": "d1", "snippet": "text1"},
            {"decision_id": "d2", "court": "BGE"},
        ],
        "clusters": [],
        "relations": [],
        "provenance": {},
    }
    result = annotate_content_state(bundle)
    assert "content_state" in bundle["decisions"][0], "content_state not added to first decision"
    assert "content_state" in bundle["decisions"][1], "content_state not added to second decision"
    assert bundle["decisions"][0]["content_state"] == "snippet"
    assert bundle["decisions"][1]["content_state"] == "pointer"
    print("  test_annotate_content_state PASSED")


def test_bundle_summary():
    """Test bundle_summary produces expected fields."""
    bundle = {
        "query": "test query",
        "answer": {"prose": "test prose", "cited_decision_ids": ["d1", "d2"]},
        "decisions": [
            {"decision_id": "d1", "language": "fr", "counter_status": "cited"},
            {"decision_id": "d2", "language": "de", "counter_status": "none"},
        ],
        "clusters": [
            {"cluster_id": 0, "label": "Cluster FR", "n_decisions": 1},
        ],
        "relations": [],
        "provenance": {},
    }
    summary = bundle_summary(bundle)
    assert summary["n_decisions"] == 2, f"Expected 2 decisions, got {summary['n_decisions']}"
    assert summary["answer_citations"] == 2, f"Expected 2 answer citations, got {summary['answer_citations']}"
    assert "fr" in summary["languages"], f"Expected FR in languages, got {summary['languages']}"
    assert "de" in summary["languages"], f"Expected DE in languages, got {summary['languages']}"
    assert summary["n_counter_authorities"] == 1, f"Expected 1 counter authority, got {summary['n_counter_authorities']}"
    print("  test_bundle_summary PASSED")


def test_validate_bundle():
    """Test bundle validation."""
    # Valid bundle
    valid = {
        "query": "test",
        "answer": {"prose": "test", "cited_decision_ids": []},
        "decisions": [
            {"decision_id": "d1", "court": "BGE", "language": "fr", "rank": 1, "score": 0.9,
             "provenance": {}, "snippet": "text", "cluster_id": 0, "x": 0.0, "y": 0.0,
             "counter_status": "none", "canonical_url": "", "citation": "BGE 110 II 391"},
        ],
        "clusters": [{"cluster_id": 0, "label": "Cluster FR", "n_decisions": 1}],
        "relations": [],
        "provenance": {},
    }
    errors = validate_bundle(valid)
    assert len(errors) == 0, f"Valid bundle should have no errors, got: {errors}"
    
    # Missing query
    invalid = {"answer": {"prose": "test"}, "decisions": []}
    errors = validate_bundle(invalid)
    assert len(errors) > 0, "Invalid bundle should have errors"
    print("  test_validate_bundle PASSED")


def test_build_bundle():
    """Test build_bundle creates proper structure."""
    bundle = build_bundle(
        query="test query",
        query_variants=["variant1"],
        answer={"prose": "test", "cited_decision_ids": ["d1"]},
        decisions=[{"decision_id": "d1", "court": "BGE", "language": "fr", "rank": 1, "score": 0.9,
                    "provenance": {}, "snippet": "text", "cluster_id": 0, "x": 0.0, "y": 0.0,
                     "counter_status": "none", "canonical_url": "", "citation": "BGE 110 II 391"}],
        clusters=[{"cluster_id": 0, "label": "Cluster FR", "n_decisions": 1}],
        relations=[],
        provenance={},
    )
    assert bundle["query"] == "test query"
    assert bundle["answer"]["cited_decision_ids"] == ["d1"]
    assert len(bundle["decisions"]) == 1
    assert len(bundle["clusters"]) == 1
    print("  test_build_bundle PASSED")


def test_all():
    test_content_state()
    test_annotate_content_state()
    test_bundle_summary()
    test_validate_bundle()
    test_build_bundle()
    print("\nAll bundle tests PASSED")


if __name__ == "__main__":
    test_all()