"""Tests for product.qmap - query-specific map generation."""

import sys
sys.path.insert(0, '.')

from product.qmap import build_map, color_for, cluster_summary, find_citations


def test_color_for():
    """Test color_for returns valid colors."""
    palette = ["#2459a8", "#d4771d", "#27845b", "#a83b4b", "#6d54a8", "#8a653a", "#b34d91", "#65717f"]
    # Cluster 0
    assert color_for(0, 8) == palette[0], f"Expected {palette[0]}, got {color_for(0, 8)}"
    # Last valid cluster id
    assert color_for(7, 8) == palette[7], f"Expected {palette[7]}, got {color_for(7, 8)}"
    # Cluster id beyond palette size (capped, not wrapped)
    assert color_for(100, 8) == palette[7], f"Expected capped {palette[7]}, got {color_for(100, 8)}"
    # Negative cluster_id (outlier)
    assert color_for(-1, 8) == "#9aa3ad", f"Expected neutral color for -1, got {color_for(-1, 8)}"
    print("  test_color_for PASSED")


def test_build_map():
    """Test build_map produces map data."""
    bundle = {
        "decisions": [
            {"decision_id": "d1", "cluster_id": 0, "x": 0.5, "y": 0.5, "counter_status": "none"},
            {"decision_id": "d2", "cluster_id": 1, "x": -0.5, "y": -0.5, "counter_status": "cited"},
        ],
        "clusters": [
            {"cluster_id": 0, "label": "Cluster FR", "n_decisions": 1},
            {"cluster_id": 1, "label": "Cluster DE", "n_decisions": 1},
        ],
        "provenance": {},
    }
    map_data = build_map(bundle, n_clusters=2)
    assert "decisions" in map_data, "Map missing decisions"
    assert "clusters" in map_data, "Map missing clusters"
    assert "relations" in map_data, "Map missing relations"
    assert map_data["n_clusters"] == 2, f"Expected 2 clusters, got {map_data['n_clusters']}"
    # Check colors
    colors = set()
    for d in map_data["decisions"]:
        colors.add(d.get("color", "unknown"))
    assert len(colors) > 0, "No colors assigned"
    print("  test_build_map PASSED")


def test_cluster_summary():
    """Test cluster_summary produces expected output."""
    clusters = [
        {"cluster_id": 0, "label": "Cluster FR", "n_decisions": 2},
        {"cluster_id": 1, "label": "Cluster DE", "n_decisions": 1},
    ]
    decisions = [
        {"decision_id": "d1", "cluster_id": 0},
        {"decision_id": "d2", "cluster_id": 0},
        {"decision_id": "d3", "cluster_id": 1},
    ]
    summary = cluster_summary(clusters, decisions)
    assert summary["n_clusters"] == 2, f"Expected 2 clusters, got {summary['n_clusters']}"
    assert "Cluster FR" in summary["cluster_labels"], f"Expected FR label, got {summary['cluster_labels']}"
    assert "Cluster DE" in summary["cluster_labels"], f"Expected DE label, got {summary['cluster_labels']}"
    assert summary["n_decisions_total"] == 3, f"Expected 3 decisions, got {summary['n_decisions_total']}"
    print("  test_cluster_summary PASSED")


def test_find_citations():
    """Test find_citations extracts citations from body text."""
    text = "This decision cites BGE 110 II 391 and BGE 121 III 260."
    citations = find_citations(text, max_results=10)
    assert len(citations) > 0, f"Expected citations, got {citations}"
    print("  test_find_citations PASSED")


def test_all():
    test_color_for()
    test_build_map()
    test_cluster_summary()
    test_find_citations()
    print("\nAll qmap tests PASSED")


if __name__ == "__main__":
    test_all()