"""Query-map viewport zoom/pan/fit (run 52635740205).

QUERY_MAP_MVP §9 requires an interactive map with a reset / fit view.  Before
this delta ``product/static/query.html`` carried a dead ``VIEW={scale,ox,oy}``
and an "Ajuster" button that reset a view that could never change: on a
100-300 point query map no branch could be zoomed or panned, and the bug fix
cannot rely on cosmetic redesign.

Shipped delta (``product/static/query.html``):

* ``screenPos`` applies ``VIEW`` as a DISPLAY transform over the bundle's fixed
  query-conditioned coordinates (identity is bit-exact, so every existing
  geometry probe is unchanged); ``zoomAt`` anchors the world point under the
  cursor and clamps to [0.5, 8]; ``panBy`` translates the view; ``resetView``
  and ``fit`` return to identity; wheel / drag / keyboard ``+`` ``-`` ``0`` are
  wired; ``#zoomLevel`` reports the current scale; a new bundle resets the view;
* drag panning never selects a decision (``DRAG_MOVED`` consumes the drag
  click) while a plain click still opens the detail panel;
* bundle rows, ranks, cluster ids and x/y are never mutated.

These tests execute the REAL shipped page through ``product/map_viewport_probe.js``
(dom_shim) on a synthetic and the real fixture bundle, reproduce the committed
artifact, prove three discrimination controls are detected (removed transform,
removed drag suppression, removed wheel zoom), and assert the shipped-page
contract carries the viewport leg.  Display-only delta: no retrieval,
legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "map_viewport_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "map_viewport" / "CYCLE_52635740205.json"

# Exact shipped-page tokens the discrimination controls mutate.
TRANSFORM_CALL = "  return viewApply(pad+(p.x+1)/2*W,pad+(1-(p.y+1)/2)*H);"
TRANSFORM_IDENTITY = "  return{x:pad+(p.x+1)/2*W,y:pad+(1-(p.y+1)/2)*H};"
DRAG_SUPPRESS = "  if(DRAG_MOVED){DRAG_MOVED=false;return}"
DRAG_NO_SUPPRESS = "  if(false&&DRAG_MOVED){DRAG_MOVED=false;return}"
WHEEL_ZOOM_CALL = "  zoomAt(e.clientX-rect.left,e.clientY-rect.top,factor);"
WHEEL_NO_ZOOM = "  void 0;"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/map_viewport_probe.js unavailable",
)


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        if bundle_path is None:
            cmd.append(str(BUNDLE))
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_bundle_all_viewport_invariants_hold():
    report = _probe()
    assert report["schema"] == "product-map-viewport-probe/1"
    assert report["n_decisions"] == 5
    assert all(report["invariants"].values()), report["invariants"]
    assert report["states"]["baseline"]["zoom"] == "×1.00"
    assert report["states"]["wheel_zoom"]["scale"] == pytest.approx(1.25)
    assert report["states"]["wheel_zoom"]["anchor_drift"] < 1e-6
    assert report["states"]["clamp"] == {"min_scale": 0.5, "max_scale": 8}
    assert report["states"]["pan"]["ox"] == 37
    assert report["states"]["pan"]["oy"] == -23
    assert report["states"]["drag"]["selected_after_drag"] is None
    assert report["states"]["plain_click"]["selected_id"] == "vp-a"


def test_real_fixture_bundle_viewport_invariants_hold():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["n_decisions"] == 105
    assert report["n_clusters"] == 8
    assert report["states"]["wheel_zoom"]["zoom_text"].startswith("×")
    assert report["states"]["bundle_reset"]["fresh_scale"] == 1
    assert report["states"]["bundle_reset"]["dirty_scale"] != 1


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["schema"] == fresh["schema"] == "product-map-viewport-probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["target_id"] == fresh["target_id"]
    assert record["states"] == fresh["states"]


def test_discrimination_control_without_view_transform_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TRANSFORM_CALL) == 1, "view transform call is not the expected one"
    mutant = tmp_path / "no_transform_query.html"
    mutant.write_text(html.replace(TRANSFORM_CALL, TRANSFORM_IDENTITY, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["wheel_zoom_scales_about_cursor"] is False
    assert broken["invariants"]["pan_translates_all_points_by_delta"] is False


def test_discrimination_control_without_drag_suppression_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DRAG_SUPPRESS) == 1, "drag suppression guard is not the expected one"
    mutant = tmp_path / "no_drag_suppress_query.html"
    mutant.write_text(html.replace(DRAG_SUPPRESS, DRAG_NO_SUPPRESS, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["drag_does_not_select"] is False
    assert broken["invariants"]["plain_click_selects_after_drag"] is True


def test_discrimination_control_without_wheel_zoom_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(WHEEL_ZOOM_CALL) == 1, "wheel zoom call is not the expected one"
    mutant = tmp_path / "no_wheel_zoom_query.html"
    mutant.write_text(html.replace(WHEEL_ZOOM_CALL, WHEEL_NO_ZOOM, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["wheel_zoom_reports_level"] is False
    assert broken["invariants"]["zoom_clamps"] is False


def test_shipped_page_contract_covers_the_viewport_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # +10 retrieval-provenance assertions at cycle 52665430900 (98 -> 108);
    # the viewport assertions below are still required.
    assert "PASS 108 assertions" in proc.stdout, proc.stdout
    assert "the map opens at an identity viewport and reports ×1.00" in proc.stdout
    assert "wheel zooms the map and reports the new zoom level" in proc.stdout
    assert "wheel zoom stays anchored under the cursor" in proc.stdout
    assert "dragging pans the map by the pointer delta" in proc.stdout
    assert "fit resets the map viewport to bit-identical identity geometry" in proc.stdout
