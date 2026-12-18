"""Run 50285904403: the documented one-shot query endpoint must feed the map.

``product/query_app.py`` exposes four ``query_result_bundle`` adapter routes
(``/data/bundle.json``, ``/data/visualization.json``, ``/api/overview``,
``/api/map``).  The progressive ``/api/query/start`` path calls ``_remember``
and seeds them; the README's one-command ``/api/query/run`` path historically
did not, so a completed one-shot query left every map-shell route at 404.
These tests pin the repair with a real fixture socket and guard the artifact.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.query_bundle_adapter_e2e import (  # noqa: E402
    ADAPTER_ROUTES,
    SCHEMA_ONE_SHOT,
    run_one_shot,
)

ARTIFACT = (ROOT / "results" / "product" / "vertical_slice"
            / "CYCLE_50285904403_one_shot_adapter.json")


def test_one_shot_run_seeds_all_four_adapter_routes():
    result = run_one_shot("test_query_run_adapter_seed")
    assert result["verdict"] == "PASS", result["failures"]
    assert result["checks_passed"] == result["checks_total"] >= 12
    assert result["bundle_decisions"] >= 10
    assert result["seed_run_id"], "one-shot run must register a run_id"
    names = {c["check"] for c in result["checks"]}
    assert list(result["adapter_routes"]) == list(ADAPTER_ROUTES)
    for route in ADAPTER_ROUTES:
        tag = route.strip("/").replace("/", "_")
        assert f"one_shot_warm_{tag}_http_200" in names
        assert f"one_shot_cold_{tag}_no_data" in names


def test_committed_one_shot_artifact_is_pass():
    assert ARTIFACT.is_file(), f"missing {ARTIFACT}"
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert data["schema"] == SCHEMA_ONE_SHOT
    assert data["run_id"] == "50285904403"
    assert data["verdict"] == "PASS"
    assert data["checks_passed"] == data["checks_total"] >= 12
    assert data["failures"] == []
