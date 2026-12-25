"""Tests for product.answer - sourced generative answer."""

import sys
sys.path.insert(0, '.')

from product.answer import build_answer, counter_authority_pass


def test_build_answer():
    """Test build_answer produces sourced answer."""
    ranked = [
        {"decision_id": "d1", "snippet": "Kündigung aus wichtigem Grund", "score": 0.95, "certainty": "strong"},
        {"decision_id": "d2", "snippet": "Mietrechtsreform", "score": 0.88, "certainty": "moderate"},
        {"decision_id": "d3", "snippet": "Kündigungsrecht", "score": 0.85, "certainty": "moderate"},
    ]
    answer = build_answer("Kündigung Mietvertrag Mietrecht", ranked, max_cites=3)
    assert "prose" in answer, "Answer missing prose"
    assert "cited_decision_ids" in answer, "Answer missing cited_decision_ids"
    assert answer["status"] in ["ready", "degraded"], f"Unexpected answer status: {answer['status']}"
    assert len(answer["cited_decision_ids"]) <= 3, f"Too many citations: {len(answer['cited_decision_ids'])}"
    print("  test_build_answer PASSED")


def test_counter_authority_pass():
    """Test counter_authority_pass produces counter status."""
    ranked = [
        {"decision_id": "d1", "snippet": "Kündigung aus wichtigem Grund bei Mietvertragsverhältnissen"},
        {"decision_id": "d2", "snippet": "Mietrechtsreform und Kündigungsrecht"},
    ]
    texts = {d["decision_id"]: d.get("snippet", "") for d in ranked}
    hits, counter_info = counter_authority_pass("Kündigung Mietvertrag Mietrecht", ranked, texts)
    assert len(hits) == 2, f"Expected 2 hits, got {len(hits)}"
    for h in hits:
        assert "counter_status" in h, f"Missing counter_status in {h}"
        assert "decision_id" in h, f"Missing decision_id in {h}"
    assert "n_counter_rows" in counter_info, f"Missing n_counter_rows in counter_info"
    assert "n_verified" in counter_info, f"Missing n_verified in counter_info"
    assert "n_unverified" in counter_info, f"Missing n_unverified in counter_info"
    print("  test_counter_authority_pass PASSED")


def test_all():
    test_build_answer()
    test_counter_authority_pass()
    print("\nAll answer tests PASSED")


if __name__ == "__main__":
    test_all()