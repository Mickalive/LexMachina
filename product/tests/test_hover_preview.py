"""Hover evidence preview + per-cluster evidence tallies (direction v68, FAST-MVP).

The map is an inspection interface.  Before this delta the only way to read a
point's evidence was to open the side panel (which covers the map), and a
cluster card said how many decisions it held but not whether a contrary line
sat inside it.  The shipped page now previews a point on hover from the
already-loaded bundle and annotates each cluster card with its qualified,
unevidenced, discovered and surface-only counts.

These tests execute the REAL page through ``product/hover_preview_probe.js``
(``dom_shim`` + ``canvas_probe``'s recording context), not a predicate copy.
They include discrimination controls that mutate out each feature to prove the
probe would catch a missing implementation.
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
PROBE = PRODUCT / "hover_preview_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
FIXTURE_BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SERVED_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice" / "20261206T083536Z" / "rent-default.bundle.json"
)
ARTIFACT = ROOT / "results" / "product" / "hover_preview" / "CYCLE_48736366951.json"

HOVER_HANDLER = """cv.onmousemove=e=>{
  const r=cv.getBoundingClientRect();
  hoverPointAt(e.clientX-r.left,e.clientY-r.top);
};"""
TALLY_RENDER = "      +(tally?'<br>'+tally:\"\")+'</div></button>';"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file() or not SERVED_BUNDLE.is_file(),
    reason="node runtime, hover probe or served query bundle unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_hover_shows_the_hovered_decisions_own_evidence_and_one_ring():
    report = _probe(SERVED_BUNDLE)
    assert report["n_decisions"] == 100, report
    assert report["picked"]["verified"] is True, report["picked"]
    assert report["hover"]["shown"] is True
    assert report["hover"]["hover_id"] == report["picked"]["id"]
    assert report["hover"]["rings"] == 1, report["hover"]
    assert report["invariants"]["hover_shows_id"] is True
    assert report["invariants"]["hover_shows_evidence"] is True
    assert report["invariants"]["hover_ring_painted"] is True


def test_leave_hides_the_preview_and_click_still_opens_the_detail_panel():
    report = _probe(SERVED_BUNDLE)
    assert report["leave"] == {"shown": False, "hover_id": None, "rings": 0}, report["leave"]
    assert report["click"]["selected_id"] == report["picked"]["id"]
    assert report["click"]["detail_open"] is True
    assert report["invariants"]["leave_hides_hover"] is True
    assert report["invariants"]["leave_clears_ring"] is True
    assert report["invariants"]["click_opens_detail"] is True


def test_cluster_tallies_equal_the_rows_actually_rendered_and_never_move_geometry():
    report = _probe(SERVED_BUNDLE)
    clusters = report["clusters"]
    assert clusters["n_clusters"] == 8
    assert clusters["cards"] == clusters["n_clusters"]
    assert clusters["tally_totals"] == clusters["raw"], clusters
    assert clusters["card_matches"] is True
    assert report["invariants"]["cluster_tally_totals_match"] is True
    assert report["invariants"]["cluster_tally_cards_match"] is True
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_probe_also_holds_on_the_synthetic_fixture_bundle():
    report = _probe(FIXTURE_BUNDLE)
    assert report["n_decisions"] > 0
    assert all(report["invariants"].values()), report["invariants"]


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-hover-preview-probe/1"
    assert record["run_id"] == "CYCLE_48736366951"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(SERVED_BUNDLE)
    assert record["picked"]["id"] == fresh["picked"]["id"]
    assert record["clusters"]["tally_totals"] == fresh["clusters"]["tally_totals"]


def test_discrimination_control_without_the_hover_handler_is_detected(tmp_path):
    """If hover stops wiring, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(HOVER_HANDLER) == 1, "hover handler is not the expected one"
    mutant = html.replace(HOVER_HANDLER, "", 1)
    assert mutant != html
    mutant_path = tmp_path / "no_hover_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(SERVED_BUNDLE, mutant_path)
    assert broken["invariants"]["hover_shows_id"] is False
    assert broken["invariants"]["hover_ring_painted"] is False


def test_discrimination_control_without_cluster_tally_text_is_detected(tmp_path):
    """If the per-cluster evidence counts stop rendering, the probe must catch it."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TALLY_RENDER) == 1, "cluster tally render line is not the expected one"
    mutant = html.replace(TALLY_RENDER, "      +'</div></button>';", 1)
    assert mutant != html
    mutant_path = tmp_path / "no_tally_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(SERVED_BUNDLE, mutant_path)
    assert broken["invariants"]["cluster_tally_cards_match"] is False
    # Totals are computed from the bundle, so they still match; only the visible
    # card text is missing.  This proves the card assertion is discriminating.
    assert broken["invariants"]["cluster_tally_totals_match"] is True


def test_shipped_page_contract_still_passes_with_hover_and_cluster_tallies():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(FIXTURE_BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
