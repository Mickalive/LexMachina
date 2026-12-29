"""Query-map navigation: wheel zoom, drag pan and the fit reset (run 52555887737).

MVP §7 requires the map to expose structure a ranked list hides, and the
product ships 100-300 decisions into ONE fixed fit view: overlapping points,
small branches and tight clusters could not be separated by hover, by cluster
focus or by the member list alone, so the map could not actually be inspected.
The shipped page now navigates — wheel zoom anchored on the cursor, drag pan,
keyboard ``+``/``-``/``0`` and the existing ``Ajuster`` reset — as DISPLAY
state only: ``VIEW`` (scale/ox/oy) sits on top of the untouched fit geometry,
and the identity branch of ``screenPos()`` returns the legacy arithmetic
byte-for-byte so every previously accepted probe still measures the same fit
view it measured before this navigation existed.

These tests execute the REAL shipped page through
``product/map_view_probe.js`` (dom_shim) and drive its own wheel / mousedown /
mousemove / mouseleave / keydown / onclick / fit wiring, plus a committed-artifact
reproduction, a discrimination control that neuters the pan and leaves the rest
of the contract green, and the shipped page contract (100 assertions after the merged emphasis toggle).
Display-only delta: no retrieval, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "map_view_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "map_view" / "CYCLE_52555887737.json"

# Exact shipped-page tokens the discrimination control mutates.
PAN_WIRING = "function panBy(dx,dy){VIEW.ox+=dx;VIEW.oy+=dy;return true}"
PAN_NEUTERED = "function panBy(dx,dy){return true}"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/map_view_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None, expect_fail: bool = False) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    # The probe exits 1 exactly when an invariant fails, so the discrimination
    # control must expect a failure instead of a crash (stdout stays valid JSON).
    if expect_fail:
        assert proc.returncode == 1, proc.stdout + proc.stderr
    else:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_navigation_invariants_on_the_real_fixture_bundle():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["pass"] is True
    # The default view is EXACTLY the legacy fit view, not merely close: any
    # drift here would silently move every accepted ring-stroke measurement.
    assert report["default_view_deviation_px"] == 0
    assert report["canvas"]["pad"] == 46
    assert report["n_points"] > 0
    assert report["hover_max_deviation_px"] == 0
    assert report["bundle_geometry_identical"] is True


def test_zoom_is_anchored_on_the_cursor_and_the_reset_restores_the_fit_view():
    report = _probe(BUNDLE)
    inv = report["invariants"]
    assert inv["wheel_zoom_scales_up"] is True
    assert inv["wheel_zoom_anchors_cursor"] is True
    assert report["scale_after_wheel"] > 1
    assert report["cursor_anchor_drift_px"] < 1e-6
    # One wheel tick is the fixed 1.18 step the page ships.
    assert abs(report["scale_after_wheel"] - 1.18) < 1e-9
    assert inv["keyboard_zoom_and_reset"] is True
    assert report["scale_after_keyboard_zoom"] > report["scale_after_wheel"]
    assert inv["fit_restores_default_view"] is True
    assert report["view_after_reset"] == {"scale": 1, "ox": 0, "oy": 0}


def test_a_drag_pans_and_is_never_mistaken_for_a_selection():
    report = _probe(BUNDLE)
    inv = report["invariants"]
    assert inv["pan_translates_every_point"] is True
    assert report["pan_delta"] == {"dx": 50, "dy": 30}
    assert report["pan_max_deviation_px"] < 1e-6
    assert inv["hover_does_not_pan"] is True
    assert inv["drag_is_not_a_click"] is True
    assert inv["plain_click_still_selects"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-map-view-probe/1"
    assert record["run_id"] == "52555887737"
    assert record["pass"] is True
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["n_points"] == fresh["n_points"]
    assert record["canvas"] == fresh["canvas"]
    assert record["default_view_deviation_px"] == fresh["default_view_deviation_px"]
    assert record["pan_delta"] == fresh["pan_delta"]
    assert abs(record["scale_after_wheel"] - fresh["scale_after_wheel"]) < 1e-9


def test_discrimination_control_a_neutered_pan_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(PAN_WIRING) == 1, "pan wiring is not the expected one"
    mutant = html.replace(PAN_WIRING, PAN_NEUTERED, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_pan_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_fail=True)
    assert broken["invariants"]["pan_translates_every_point"] is False
    # The rest of the contract stays green, so the control fails for the pan
    # alone and not because the page stopped booting.
    assert broken["invariants"]["default_view_matches_legacy"] is True
    assert broken["invariants"]["geometry_identical"] is True
    assert broken["invariants"]["hover_does_not_pan"] is True
    assert broken["pass"] is False


def test_shipped_page_contract_covers_the_navigation_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS 100 assertions" in proc.stdout, proc.stdout
    assert "the default view is the untouched fit view" in proc.stdout, proc.stdout
    assert "wheel zoom scales the map and keeps the point under the cursor fixed" in proc.stdout
    assert "a drag pans every drawn point by the same screen delta" in proc.stdout
    assert "a drag is not a click: panning opens no decision panel" in proc.stdout
    assert "the fit control restores the identity view after zoom and pan" in proc.stdout
