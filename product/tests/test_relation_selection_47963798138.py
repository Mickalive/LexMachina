"""Selected-decision relation trace on the query map (direction v68, FAST-MVP).

MVP §7 requires "citation/relation edges available on selection".  Before this
delta the map could only show relations as escaped TEXT in the side detail
panel: selecting a decision never showed WHICH other points on the map it
relates to.  The shipped page now paints the incident citation /
shared-authority edges on the SAME map while a decision is selected, rings the
selected point, and clears the trace on a background click or the panel close
button.

These tests execute the REAL page through product/relation_selection_probe.js
(dom_shim + canvas_probe's recording context), not a predicate copy, and include
a discrimination control that removes the edge-drawing branch to prove the probe
would catch a missing implementation.  They assert display state only; no
retrieval, legal-usefulness, frozen-bar or serve claim is made.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "relation_selection_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "relation_selection" / "CYCLE_47963798138.json"

# The exact edge-drawing branch, kept here so the negative control mutates the
# real implementation rather than a paraphrase of it.
EDGE_LINE = "    const edges=selectedRelationEdges();"
NO_EDGE_LINE = "    const edges=[];"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/relation_selection_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_plain_map_paints_no_relation_trace():
    report = _probe(BUNDLE)
    assert report["baseline"]["selected"] is None
    assert report["baseline"]["edges"] == 0
    assert report["baseline"]["rings"] == 0
    assert report["invariants"]["no_edges_without_selection"] is True


def test_selecting_a_decision_paints_only_its_incident_edges():
    report = _probe(BUNDLE)
    first = report["first"]
    assert first["selected"] is not None
    assert first["expected_edges"] > 0
    assert first["edges"] == first["expected_edges"], first
    assert first["rings"] == 1, first
    assert first["detail_display"] == "block"
    assert report["invariants"]["selection_paints_all_incident_edges"] is True


def test_edge_geometry_joins_the_two_endpoint_points():
    report = _probe(BUNDLE)
    assert report["first"]["geometry_ok"] is True
    assert report["second"]["geometry_ok"] is True
    assert report["invariants"]["edge_geometry_matches_points"] is True


def test_every_point_still_paints_and_geometry_never_moves():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_switching_selection_replaces_the_trace():
    report = _probe(BUNDLE)
    first, second = report["first"], report["second"]
    assert second["selected"] != first["selected"]
    assert second["edges"] == second["expected_edges"], second
    assert second["rings"] == 1
    assert report["invariants"]["switching_selection_replaces_edges"] is True


def test_clearing_removes_every_edge_ring_and_the_panel():
    report = _probe(BUNDLE)
    cleared = report["cleared"]
    assert cleared["selected"] is None
    assert cleared["edges"] == 0
    assert cleared["rings"] == 0
    assert cleared["detail_display"] == "none"
    assert report["invariants"]["clear_removes_trace_and_panel"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-relation-selection-probe/1"
    assert record["run_id"] == "CYCLE_47963798138"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["first"]["selected"] == fresh["first"]["selected"]
    assert record["first"]["edges"] == fresh["first"]["edges"]
    assert record["n_decisions"] == fresh["n_decisions"]


def test_discrimination_control_without_the_edge_branch_is_detected(tmp_path):
    """If the edge-drawing branch is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(EDGE_LINE) == 1, "relation-edge drawing branch is not the expected one"
    mutant = html.replace(EDGE_LINE, NO_EDGE_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_edges_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["first"]["edges"] == 0, broken["first"]
    assert broken["first"]["expected_edges"] > 0, broken["first"]
    assert broken["invariants"]["selection_paints_all_incident_edges"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
