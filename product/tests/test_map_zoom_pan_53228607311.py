"""Map viewport zoom/pan on the query map (run 53228607311, FAST-MVP).

A query map holds 100-300 decisions.  Before this delta the shipped page
declared a ``VIEW`` viewport (``VIEW={scale:1,ox:0,oy:0}``) that ``screenPos()``
never read: the map could not be zoomed or panned, so the « Ajuster » reset
button reset a value nothing consumed and a dense cluster could not be
inspected in place.  The shipped page now applies VIEW as a pure DISPLAY
transform of the already-drawn bundle:

* wheel zooms about the cursor, anchored (the base point under the pointer
  stays fixed) and clamped to [0.5, 8];
* dragging (mousedown + mousemove past DRAG_THRESHOLD + mouseup) pans, and the
  click a browser fires after a drag never opens a decision;
* a clean click still opens the point under the cursor;
* fit() / « Ajuster », the 0 key and a new bundle reset the viewport;
* the keyboard path gains + / - zoom and 0 reset;
* selected relation edges and the keyboard focus ring track the transform.

These tests execute the REAL shipped page through
``product/map_zoom_pan_probe.js`` (dom_shim + the page's own wheel/mouse/key
wiring and recording canvas context), not a predicate copy.  Five discrimination
controls mutate the shipped implementation to prove the probe is non-vacuous.
Display state only: bundle rows, ranks, cluster ids and geometry are never
mutated; no retrieval / legal-usefulness / frozen-bar / serve claim is made.
"""
from __future__ import annotations

import json
import re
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
PROBE = PRODUCT / "map_zoom_pan_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SLICE_DIR = ROOT / "results" / "product" / "offline_slice"
FAMILY = [
    "40247189361-rent-default/rent-default.bundle.json",
    "40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
    "40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
    "40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
]
ARTIFACT = ROOT / "results" / "product" / "map_zoom_pan" / "CYCLE_53228607311.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/map_zoom_pan_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.  Each occurs
# exactly once in the shipped page; the control replaces it with a no-op so the
# probe must stop being green for the matching invariant.
XFORM_LINE = "return{x:(b.x-cx)*s+cx+VIEW.ox,y:(b.y-cy)*s+cy+VIEW.oy};"
XFORM_MUT = "return{x:b.x,y:b.y};"
WHEEL_LINE = "if(zoomAt(mx,my,delta>0?1/ZOOM_STEP:ZOOM_STEP))draw();"
WHEEL_MUT = "void 0;"
DRAG_LINE = "if(DRAG.moved){"
DRAG_MUT = "if(false){"
CLICK_LINE = "if(DRAG_MOVED){DRAG_MOVED=false;return}"
CLICK_MUT = "void 0;"
FIT_LINE = "VIEW={scale:1,ox:0,oy:0};DRAG=null;DRAG_MOVED=false;draw();"
FIT_MUT = "DRAG=null;DRAG_MOVED=false;draw();"


def _probe(bundle_path: Path, html_path: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_fixture_probe_all_invariants_hold():
    report = _probe(BUNDLE)
    assert report["schema"] == "product-map-zoom-pan-probe/1"
    assert report["n_decisions"] == 105
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), report["failed_invariants"]


def test_default_view_is_identity_and_matches_the_pre_existing_formula():
    report = _probe(BUNDLE)
    base = report["states"]["baseline"]
    assert base["scale"] == 1 and base["ox"] == 0 and base["oy"] == 0
    assert report["measurements"]["max_formula_err"] < 1e-6
    assert report["invariants"]["default_view_identity"] is True
    assert report["invariants"]["default_coords_match_base_formula"] is True


def test_wheel_zoom_is_cursor_anchored_and_clamped():
    report = _probe(BUNDLE)
    m = report["measurements"]
    assert m["zoom_in_scale"] == pytest.approx(1.15)
    assert m["anchor_err"] < 1e-6
    assert m["max_distance_ratio_err"] < 1e-5
    assert m["arc_strokes_checked"] > 0
    assert m["min_clamp_scale"] == pytest.approx(0.5)
    assert m["max_clamp_scale"] == pytest.approx(8.0)
    assert report["invariants"]["wheel_zoom_changes_scale"] is True
    assert report["invariants"]["zoom_anchors_cursor"] is True
    assert report["invariants"]["zoom_scales_relative_distances"] is True
    assert report["invariants"]["zoom_preserves_point_set"] is True
    assert report["invariants"]["painted_strokes_on_transformed_points"] is True
    assert report["invariants"]["zoom_clamps_min"] is True
    assert report["invariants"]["zoom_clamps_max"] is True


def test_drag_pans_without_stealing_a_clean_click():
    report = _probe(BUNDLE)
    m = report["measurements"]
    assert m["pan_offset"]["ox"] == pytest.approx(60)
    assert m["pan_offset"]["oy"] == pytest.approx(30)
    assert m["max_pan_err"] < 1e-6
    for key in (
        "pan_shifts_points",
        "pan_checked",
        "drag_click_suppressed",
        "clean_click_still_selects",
        "drag_threshold_prevents_jitter_pan",
    ):
        assert report["invariants"][key] is True, key


def test_relation_edges_hover_and_keyboard_follow_the_viewport():
    report = _probe(BUNDLE)
    assert report["measurements"]["relation_checked"] is True
    for key in (
        "relation_edges_follow_transform",
        "hover_works_after_zoom",
        "kb_after_zoom_ok",
        "keyboard_zoom_and_reset",
    ):
        assert report["invariants"][key] is True, key


def test_fit_and_new_bundle_reset_the_view():
    report = _probe(BUNDLE)
    for name in ("fit", "new_bundle"):
        v = report["states"][name]
        assert v["scale"] == 1 and v["ox"] == 0 and v["oy"] == 0, name
    assert report["invariants"]["fit_resets_view"] is True
    assert report["invariants"]["new_bundle_resets_view"] is True


def test_viewport_is_display_only_and_never_mutates_the_bundle():
    report = _probe(BUNDLE)
    assert report["invariants"]["geometry_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_pans_and_zooms(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (rel, report["failed_invariants"])


def test_committed_artifact_reproduces_the_probe():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-map-zoom-pan-probe/1"
    assert record["run_id"] == "53228607311"
    assert all(record["invariants"].values()), record["failed_invariants"]
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["constants"] == fresh["constants"]
    assert record["measurements"] == fresh["measurements"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]


@pytest.mark.parametrize(
    "name,line,mutant,fail_key",
    [
        ("transform", XFORM_LINE, XFORM_MUT, "zoom_scales_relative_distances"),
        ("wheel", WHEEL_LINE, WHEEL_MUT, "wheel_zoom_changes_scale"),
        ("drag", DRAG_LINE, DRAG_MUT, "pan_shifts_points"),
        ("click", CLICK_LINE, CLICK_MUT, "drag_click_suppressed"),
        ("fit", FIT_LINE, FIT_MUT, "fit_resets_view"),
    ],
)
def test_discrimination_controls_are_detected(tmp_path, name, line, mutant, fail_key):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(line) == 1, f"{name}: mutant token is not the expected single occurrence"
    mutated = html.replace(line, mutant, 1)
    assert mutated != html
    mutant_path = tmp_path / f"{name}_query.html"
    mutant_path.write_text(mutated, encoding="utf-8")
    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["all_invariants"] is False, name
    assert broken["invariants"][fail_key] is False, (name, fail_key, broken["invariants"])


def test_shipped_page_contract_covers_the_viewport_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 119, proc.stdout
    assert "wheel over the map zooms the query map" in proc.stdout
    assert "drag pans the query map" in proc.stdout
    assert "Ajuster/Fit resets the viewport" in proc.stdout
    assert "zoom/pan mutate no bundle row" in proc.stdout
