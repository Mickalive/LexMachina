"""Snapshot d00b792d (run 50275528910) added four ``query_result_bundle``
adapter routes to product/query_app.py and shipped NO test.  This cycle pins
them.

1. **The seam runs.** ``python3 product/query_bundle_adapter_e2e.py`` boots the
   README one-command entry point, runs a real fixture query over a socket and
   requires all four views (/data/bundle.json, /data/visualization.json,
   /api/overview, /api/map) to describe ONE coherent query-specific result set,
   including the cold 404 contract before a query.

2. **The checker discriminates.** ``evaluate_adapter`` is pure: mutate any
   view (wrong query, count mismatch, non-finite/outside bounds, missing map
   summary) and the exact obligation must fail.  A check that cannot fail is
   not evidence.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.query_bundle_adapter_e2e import (  # noqa: E402
    evaluate_adapter,
    run,
)

ARTIFACT = (ROOT / "results" / "product" / "vertical_slice"
            / "CYCLE_50278215348_query_bundle_adapter.json")


def _healthy():
    decisions = [
        {"decision_id": f"d_{i}", "x": -0.5 + 0.1 * i, "y": 0.4 - 0.1 * i}
        for i in range(10)
    ]
    bundle = {
        "query": "Kündigung Mietvertrag Mietrecht",
        "decisions": decisions,
        "clusters": [{"cluster_id": 0, "label": "Kündigungsschutz"}],
        "relations": [{"source": "d_0", "target": "d_1"}],
    }
    data_bundle = copy.deepcopy(bundle)
    viz = {
        "decisions": decisions,
        "clusters": bundle["clusters"],
        "relations": bundle["relations"],
        "summary": {"n_decisions": 10, "n_clusters": 1, "n_relations": 1},
        "bounds": {"x_min": -1.0, "x_max": 1.0, "y_min": -1.0, "y_max": 1.0},
    }
    overview = {
        "n_decisions": 10, "n_clusters": 1, "n_relations": 1,
        "bounds": viz["bounds"], "languages": ["de"],
    }
    map_data = {
        "decisions": decisions, "clusters": bundle["clusters"],
        "relations": bundle["relations"], "summary": viz["summary"],
    }
    return bundle, data_bundle, viz, overview, map_data


def _failures_after(mutator):
    args = list(_healthy())
    mutator(*args)
    return evaluate_adapter(*args)


def test_healthy_adapter_views_pass():
    assert evaluate_adapter(*_healthy()) == []


def test_data_bundle_query_mismatch_is_caught():
    fs = _failures_after(lambda b, db, v, o, m: db.update(query="unrelated"))
    assert any(f.startswith("data_bundle_query_matches") for f in fs), fs


def test_data_bundle_count_mismatch_is_caught():
    def mut(b, db, v, o, m):
        db["decisions"] = db["decisions"][:5]
    fs = _failures_after(mut)
    assert any(f.startswith("data_bundle_decision_count_matches") for f in fs), fs


def test_viz_count_mismatch_is_caught():
    def mut(b, db, v, o, m):
        v["decisions"] = v["decisions"][:3]
    fs = _failures_after(mut)
    assert any(f.startswith("viz_decision_count_matches") for f in fs), fs


def test_viz_non_finite_bounds_are_caught():
    def mut(b, db, v, o, m):
        v["bounds"]["x_max"] = None
    fs = _failures_after(mut)
    assert any(f.startswith("viz_bounds_finite") for f in fs), fs


def test_viz_bounds_not_containing_points_are_caught():
    def mut(b, db, v, o, m):
        v["bounds"]["x_max"] = -10.0
    fs = _failures_after(mut)
    assert any(f.startswith("viz_bounds_contain_points") for f in fs), fs


def test_overview_count_mismatch_is_caught():
    def mut(b, db, v, o, m):
        o["n_decisions"] = 999
    fs = _failures_after(mut)
    assert any(f.startswith("overview_decision_count_matches") for f in fs), fs


def test_map_summary_missing_is_caught():
    def mut(b, db, v, o, m):
        m.pop("summary")
    fs = _failures_after(mut)
    assert any(f.startswith("map_summary_present") for f in fs), fs


def test_empty_view_is_caught():
    def mut(b, db, v, o, m):
        m.clear()
    fs = _failures_after(mut)
    assert any(f.startswith("map_present") for f in fs), fs


def test_shipped_one_command_adapter_seam_end_to_end():
    result = run("test_query_bundle_adapter_e2e")
    failed = [c for c in result["checks"] if not c["ok"]]
    assert result["verdict"] == "PASS", [c["check"] for c in failed]
    assert result["checks_passed"] == result["checks_total"] >= 20
    assert result["bundle_decisions"] >= 10
    assert result["bundle_clusters"] >= 2


def test_committed_artifact_for_this_cycle_is_pass():
    assert ARTIFACT.is_file(), f"missing {ARTIFACT}"
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert data["schema"] == "product-query-bundle-adapter-e2e/1"
    assert data["run_id"] == "50278215348"
    assert data["verdict"] == "PASS"
    assert data["checks_passed"] == data["checks_total"] >= 20
    assert data["failures"] == []
