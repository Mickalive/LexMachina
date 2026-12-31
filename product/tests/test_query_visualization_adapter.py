"""query_result_bundle -> clickable-map visualization adapter and data routes.

Run 52922280786 persisted the first adapter pass but wrote ``product/static/
data/*.json`` on every ``/api/query/start`` and referenced a non-existent
``query_map.html``.  This suite pins the repaired contract:

* the adapter lives in ``product/query/visualization.py``, validates the bundle,
  reuses the single accepted counter-authority predicate and gives every point
  the display fields a query-specific map reads;
* ``/data/visualization.json`` and ``/data/bundle.json`` serve the latest run
  in memory (or a requested ``run_id``), falling back to the shipped read-only
  seed before the first query, and never write into the repository.

No external network, no paid inference, no frozen-bar claim.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
sys.path.insert(0, str(PRODUCT))
sys.path.insert(0, str(ROOT))

from query.counter_status import (  # noqa: E402
    counter_authority_count,
    counter_status_bearing_count,
    counter_status_histogram,
)
from query.visualization import bundle_to_visualization  # noqa: E402

SEED_BUNDLE = PRODUCT / "static" / "data" / "bundle.json"
SEED_VIZ = PRODUCT / "static" / "data" / "visualization.json"
REAL_RELATION_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice"
    / "20261025T070356Z" / "rent-default.bundle.json"
)
QUERY = "Kündigung Mietvertrag Mietrecht"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _get_json(base: str, path: str, timeout: float = 120.0):
    try:
        with urllib.request.urlopen(base + path, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read()
        try:
            payload = json.loads(body)
        except Exception:
            payload = {"raw": body.decode("utf-8", "replace")}
        return exc.code, payload


def test_adapter_contract_matches_committed_seed_and_preserves_bundle():
    bundle = _load(SEED_BUNDLE)
    before = copy.deepcopy(bundle)
    viz = bundle_to_visualization(bundle)

    # The shipped seed visualization is kept current with the adapter.
    assert viz == _load(SEED_VIZ)
    assert bundle == before, "adapter must not mutate its input bundle"

    for key in (
        "bundle_version", "query", "query_variants", "decisions", "clusters",
        "relations", "answer", "provenance", "bounds", "summary",
        "n_decisions", "n_clusters", "n_relations", "n_counter", "n_cited",
        "n_outliers", "languages",
    ):
        assert key in viz, key
    assert viz["query"] == bundle["query"]
    assert viz["n_decisions"] == len(bundle["decisions"]) == len(viz["decisions"])
    assert viz["n_clusters"] == len(bundle["clusters"]) == len(viz["clusters"])
    assert viz["n_relations"] == len(viz["relations"])
    assert viz["summary"]["n_decisions"] == viz["n_decisions"]
    assert viz["summary"]["n_clusters"] == viz["n_clusters"]
    assert viz["languages"] == sorted(viz["languages"])

    xs = [d["x"] for d in bundle["decisions"]]
    ys = [d["y"] for d in bundle["decisions"]]
    bounds = viz["bounds"]
    assert bounds["x_min"] <= min(xs) <= max(xs) <= bounds["x_max"]
    assert bounds["y_min"] <= min(ys) <= max(ys) <= bounds["y_max"]

    cluster_ids = {c["cluster_id"] for c in viz["clusters"]}
    for decision in viz["decisions"]:
        assert decision["cluster_id"] in cluster_ids
        assert decision["cluster_label"]
        assert decision["cluster_color"].startswith("#")
        assert decision["lang_color"].startswith("#")
        assert decision["counter_label"]
        assert decision["counter_color"].startswith("#")
        assert decision["canonical_url"].startswith("http")
        assert decision["content_state"] in {"full_text", "regeste", "snippet", "pointer"}

    members = {d["decision_id"] for d in bundle["decisions"]}
    for cluster in viz["clusters"]:
        assert cluster["color"].startswith("#")
        assert set(cluster["member_ids"]).issubset(members)
        assert isinstance(cluster["centroid_x"], float)
        assert isinstance(cluster["centroid_y"], float)


def test_real_bundle_relations_are_preserved_for_the_map():
    if not REAL_RELATION_BUNDLE.is_file():
        pytest.skip("tracked rent-default offline slice bundle is absent")
    bundle = _load(REAL_RELATION_BUNDLE)
    viz = bundle_to_visualization(bundle)
    assert viz["n_relations"] == len(bundle["relations"]) > 0
    assert len(viz["relations"]) == len(bundle["relations"])
    for original, adapted in zip(bundle["relations"], viz["relations"]):
        for key in ("source", "target", "kind"):
            assert adapted[key] == original[key]
        assert adapted["shared_count"] == len(adapted["shared"])
        assert set(adapted) >= set(original)


def test_counter_summary_uses_the_single_shared_predicate():
    bundle = _load(SEED_BUNDLE)
    decisions = bundle["decisions"]
    statuses = [
        "cited", "candidate-contrary", "supporting-candidate",
        "context", "unclassified", "candidate-limiting",
        "abstained_unevidenced",
    ]
    for decision, status in zip(decisions, statuses):
        decision["counter_status"] = status
    citations = [decisions[0]["decision_id"]]
    bundle["answer"]["cited_decision_ids"] = citations

    viz = bundle_to_visualization(bundle)
    expected_counter = counter_authority_count(decisions)
    expected_bearing = counter_status_bearing_count(decisions)
    expected_cited = sum(1 for d in decisions if d["counter_status"] == "cited")
    assert expected_counter == 3  # contrary + limiting + abstained; cited is not
    assert expected_bearing == 7
    assert expected_cited == 1
    assert viz["n_counter"] == expected_counter
    assert viz["n_counter_authorities"] == expected_counter
    assert viz["n_counter_status_bearing_rows"] == expected_bearing
    assert viz["n_cited"] == expected_cited
    assert viz["summary"]["n_counter"] == expected_counter
    assert viz["summary"]["n_counter_status_bearing_rows"] == expected_bearing
    assert viz["summary"]["counter_status_histogram"] == counter_status_histogram(decisions)
    assert viz["counter_status_histogram"] == counter_status_histogram(decisions)
    # cited rows are not counter authorities; they keep their cited colour/label
    cited = next(d for d in viz["decisions"] if d["decision_id"] == citations[0])
    assert cited["counter_label"] == "Cited in Answer"
    assert cited["counter_color"] == "#ffd43b"
    # A future evidence-supported status outside the display table is still
    # counted as a counter and remains visibly ringed on the map.
    abstained_id = decisions[6]["decision_id"]
    abstained = next(d for d in viz["decisions"]
                     if d["decision_id"] == abstained_id)
    assert abstained["counter_color"] == "#c00"
    assert abstained["stroke_width"] == 2.5
    assert abstained["stroke_color"] == "#c00"


def test_invalid_bundle_is_rejected_not_visualized():
    bundle = _load(SEED_BUNDLE)
    del bundle["decisions"]
    with pytest.raises(ValueError, match="missing top-level key: decisions"):
        bundle_to_visualization(bundle)


def test_data_routes_serve_seed_then_latest_run_without_writing_repo():
    from query_app import make_server

    seed_bundle = _load(SEED_BUNDLE)
    seed_digests = {p.name: _digest(p) for p in (SEED_BUNDLE, SEED_VIZ)}
    seed_listing = sorted(p.name for p in SEED_BUNDLE.parent.iterdir())

    srv = make_server("127.0.0.1", 0, fixture_mode=True, verbose=False)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        # Before any query on this server, the seed is served read-only.
        status, bundle = _get_json(base, "/data/bundle.json")
        assert status == 200
        assert bundle == seed_bundle
        status, viz = _get_json(base, "/data/visualization.json")
        assert status == 200
        assert viz == bundle_to_visualization(seed_bundle)

        # A real fixture query on this server replaces the compatibility view.
        status, first = _get_json(
            base,
            "/api/query/start?q=" + urllib.parse.quote(QUERY) + "&n=100",
        )
        assert status == 200
        run_id = first["run_id"]
        assert first["bundle"]["query"] == QUERY

        # Expansion is a fast fixture replay; wait so the run is stable.
        deadline = 30.0
        waited = 0.0
        while waited < deadline:
            status, poll = _get_json(base, "/api/query/status?run_id=" + run_id)
            assert status == 200
            if poll["jobs"]["expand"]["status"] != "running":
                break
            threading.Event().wait(0.1)
            waited += 0.1
        assert poll["jobs"]["expand"]["status"] == "done", poll

        status, served_bundle = _get_json(base, "/data/bundle.json?run_id=" + run_id)
        assert status == 200
        status, served_viz = _get_json(base, "/data/visualization.json")
        assert status == 200
        status, api_bundle = _get_json(base, "/api/query/bundle?run_id=" + run_id)
        assert status == 200
        assert served_bundle == api_bundle["bundle"]
        assert served_bundle["query"] == QUERY
        assert served_viz == bundle_to_visualization(served_bundle)
        assert served_viz["decisions"]
        assert served_viz["clusters"]
        assert served_viz["n_decisions"] == len(served_bundle["decisions"])

        # Explicit unknown run ids fail closed instead of leaking another run.
        status, err = _get_json(base, "/data/visualization.json?run_id=does-not-exist")
        assert status == 404 and "error" in err
    finally:
        srv.shutdown()
        srv.server_close()

    # The regression that motivated this fix: querying must not rewrite the
    # tracked seed files or create new files under product/static/data.
    assert {p.name: _digest(p) for p in (SEED_BUNDLE, SEED_VIZ)} == seed_digests
    assert sorted(p.name for p in SEED_BUNDLE.parent.iterdir()) == seed_listing


def test_each_server_has_its_own_latest_run_pointer():
    from query_app import make_server

    first_srv = make_server("127.0.0.1", 0, fixture_mode=True, verbose=False)
    second_srv = make_server("127.0.0.1", 0, fixture_mode=True, verbose=False)
    for srv in (first_srv, second_srv):
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        first_base = f"http://127.0.0.1:{first_srv.server_address[1]}"
        second_base = f"http://127.0.0.1:{second_srv.server_address[1]}"
        status, first = _get_json(
            first_base,
            "/api/query/start?q=" + urllib.parse.quote(QUERY) + "&n=100",
        )
        assert status == 200 and first["run_id"]
        # The second server has not run a query; it still serves the seed, not
        # the first server's in-memory run.
        status, second_bundle = _get_json(second_base, "/data/bundle.json")
        assert status == 200
        assert second_bundle == _load(SEED_BUNDLE)
    finally:
        for srv in (first_srv, second_srv):
            srv.shutdown()
            srv.server_close()
