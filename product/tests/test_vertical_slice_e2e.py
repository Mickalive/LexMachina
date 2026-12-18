"""Cycle 50268474329 — canonical one-command vertical slice, end to end.

Two things are pinned here:

1. **The shipped path.** ``product/vertical_slice_e2e.py`` boots
   ``python3 product/query_app.py --fixture`` — the README's one-command
   entry point, which no other instrument exercises over a socket — and
   drives start -> status -> expand -> enrich -> bundle the way the browser
   does.  The test runs that flow for real and requires every canonical
   obligation to hold: first-page map with clusters and finite x/y, a sourced
   answer whose citations resolve INSIDE the bundle, counter-authority counts
   published by the owning payload, source links and relation edges, the
   §7 proximity explanation whose neighbours resolve inside the bundle, and
   the 9A local first-page budget measured from the product's own provenance.

2. **The checker discriminates.** ``evaluate_bundle`` is pure, so the test
   feeds it mutated bundles (dangling citation, missing counter counts, no
   source URLs, missing/dangling proximity, blown budget) and requires each
   mutation to fail the exact obligation it should.  A check that cannot fail is not evidence, and the
   discrimination half is what keeps the PASS above honest.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.vertical_slice_e2e import (  # noqa: E402
    evaluate_bundle,
    run,
)

ARTIFACT = (ROOT / "results" / "product" / "vertical_slice"
            / "CYCLE_50268474329_vertical_slice_e2e.json")


def _healthy() -> tuple[dict, dict, dict]:
    decisions = [
        {"decision_id": f"bge_{i}", "x": 0.1 * i, "y": -0.2 * i,
         "source_url": "https://www.bger.ch/ext/eurobulletin/1"}
        for i in range(12)
    ]
    entries = {
        d["decision_id"]: [
            {"neighbor_id": f"bge_{(i + 1) % 12}", "map_distance": 0.2,
             "term_similarity": 0.1, "shared_terms": ["kündigung"]},
            {"neighbor_id": f"bge_{(i + 2) % 12}", "map_distance": 0.4,
             "term_similarity": 0.0, "shared_terms": []},
            {"neighbor_id": f"bge_{(i + 3) % 12}", "map_distance": 0.6,
             "term_similarity": 0.0, "shared_terms": []},
        ]
        for i, d in enumerate(decisions)
    }
    bundle = {
        "decisions": decisions,
        "proximity": {"applied": True, "k": 3, "geometry_changed": False,
                      "entries": entries},
        "clusters": [{"cluster_id": 0, "label": "Kündigungsschutz"}],
        "answer": {
            "status": "ready",
            "prose": "Fixture grounded answer.",
            "statements": [{"text": "…", "decision_id": "bge_0"}],
            "cited_decision_ids": ["bge_0", "bge_1"],
        },
        "relations": [{"source": "bge_0", "target": "bge_1",
                       "type": "cites"}],
        "provenance": {"adversarial_retrieval": {"applied": True},
                       "timing": {"local_total_s": 0.24}},
    }
    status = {"counts": {"decisions": 12, "clusters": 1,
                         "counter_authorities": 0,
                         "counter_status_bearing_rows": 2}}
    timings = {"first_page_total_s": 0.24}
    return bundle, status, timings


def test_healthy_bundle_passes_every_obligation():
    bundle, status, timings = _healthy()
    assert evaluate_bundle(bundle, status, timings) == []


def test_dangling_citation_is_caught():
    bundle, status, timings = _healthy()
    bundle["answer"]["cited_decision_ids"] = ["bge_0", "bge_MISSING"]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("answer_citations_resolve_in_bundle") for f in failures), failures


def test_missing_counter_counts_are_caught():
    bundle, status, timings = _healthy()
    del status["counts"]["counter_authorities"]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("counter_pass_publishes_counts") for f in failures), failures


def test_missing_counter_provenance_is_caught():
    bundle, status, timings = _healthy()
    del bundle["provenance"]["adversarial_retrieval"]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("counter_pass_provenance_present") for f in failures), failures


def test_missing_source_urls_are_caught():
    bundle, status, timings = _healthy()
    for d in bundle["decisions"]:
        d.pop("source_url")
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("decisions_carry_source_urls") for f in failures), failures


def test_blown_local_first_page_budget_is_caught():
    bundle, status, timings = _healthy()
    timings["first_page_total_s"] = 9.9
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("local_first_page_within_1_5s") for f in failures), failures


def test_non_numeric_coordinates_are_caught():
    bundle, status, timings = _healthy()
    bundle = copy.deepcopy(bundle)
    bundle["decisions"][0]["x"] = None
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("map_points_have_numeric_xy") for f in failures), failures


def test_unlabelled_clusters_are_caught():
    bundle, status, timings = _healthy()
    bundle["clusters"] = [{"cluster_id": 0}]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("cluster_labels_present") for f in failures), failures


def test_missing_proximity_explanation_is_caught():
    bundle, status, timings = _healthy()
    del bundle["proximity"]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("proximity_explanation_present") for f in failures), failures


def test_dangling_proximity_neighbour_is_caught():
    bundle, status, timings = _healthy()
    bundle["proximity"]["entries"]["bge_0"][0]["neighbor_id"] = "bge_GONE"
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("proximity_neighbours_resolve_in_bundle")
               for f in failures), failures


def test_proximity_row_without_entries_is_caught():
    bundle, status, timings = _healthy()
    del bundle["proximity"]["entries"]["bge_5"]
    failures = evaluate_bundle(bundle, status, timings)
    assert any(f.startswith("proximity_explanation_present") for f in failures), failures


def test_shipped_one_command_slice_end_to_end():
    """Boot the README entry point for real and require every obligation."""
    result = run("test_vertical_slice_e2e")
    failed = [c for c in result["checks"] if not c["ok"]]
    assert result["verdict"] == "PASS", [f["check"] for f in failed]
    assert result["checks_passed"] == result["checks_total"]
    assert result["checks_total"] >= 20
    # budgets recorded, not guessed
    assert result["timings_s"]["first_page_total_s"] < 1.5
    assert result["timings_s"]["server_boot_s"] < 60


def test_committed_artifact_for_this_cycle_is_pass():
    assert ARTIFACT.is_file(), f"missing {ARTIFACT}"
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert data["schema"] == "product-vertical-slice-e2e/1"
    assert data["run_id"] == "50268474329"
    assert data["verdict"] == "PASS"
    assert data["checks_passed"] == data["checks_total"] >= 20
    assert data["failures"] == []
