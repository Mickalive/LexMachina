"""Keyboard path to the query map's evidence preview / decision detail (FAST-MVP).

MVP §7/§9 make the map the research interface, but a canvas is unreachable by
keyboard and invisible to a screen reader unless the page exposes it.  The
shipped page now makes the map a focusable ``application``: arrows walk the
DRAWN points, Home/End jump, Enter opens the same detail panel a click opens,
Escape closes, and every move is announced through the ``#kbdStatus`` live
region.

These tests execute the REAL shipped page through
``product/keyboard_map_probe.js`` (dom_shim + the page's own keydown wiring),
not a predicate copy.  A discrimination control removes the keydown listener to
prove the probe would catch a missing implementation.  Display state only: no
retrieval / legal-usefulness / frozen-bar / serve claim.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
NODE = shutil.which("node")
PROBE = PRODUCT / "keyboard_map_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "keyboard_nav" / "CYCLE_48875081003.json"

# The exact keydown listener registration in the shipped page.  Kept here so the
# negative control mutates the real implementation rather than a paraphrase.
KEY_LINE = 'cv.addEventListener("keydown",e=>{'
NO_KEY_LINE = 'cv.addEventListener("keydown-disabled",e=>{'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/keyboard_map_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        # A deliberately broken page is expected to report non-green invariants
        # (the probe exits 1); it must still emit parseable JSON, never crash.
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_map_canvas_is_keyboard_reachable():
    """Markup reachability: focusable, named, described and with a live region."""
    html = PAGE.read_text(encoding="utf-8")
    canvas = re.search(r"<canvas id=\"cv\"[^>]*>", html)
    assert canvas, "the page no longer declares #cv"
    tag = canvas.group(0)
    assert 'tabindex="0"' in tag, tag
    assert 'role="application"' in tag, tag
    assert "aria-label=" in tag, tag
    assert "aria-describedby=" in tag and "kbdHelp" in tag, tag
    assert 'id="kbdHelp"' in html
    assert 'id="kbdStatus"' in html and 'aria-live="polite"' in html


def test_no_cursor_before_any_key():
    report = _probe(BUNDLE)
    assert report["states"]["baseline"]["key_id"] is None
    assert report["states"]["baseline"]["tooltip_visible"] is False
    assert report["invariants"]["no_cursor_before_keys"] is True


def test_arrows_walk_the_drawn_points():
    report = _probe(BUNDLE)
    assert report["invariants"]["arrow_right_focuses_first"] is True
    assert report["invariants"]["arrow_right_advances"] is True
    assert report["invariants"]["arrow_left_returns"] is True
    assert report["invariants"]["home_focuses_first"] is True
    assert report["invariants"]["end_focuses_last"] is True


def test_move_previews_and_announces_the_focused_decision():
    report = _probe(BUNDLE)
    first = report["states"]["first"]
    assert first["tooltip_visible"] is True
    assert first["status_text"].startswith("1 / ")
    assert report["invariants"]["tooltip_follows_keyboard"] is True
    assert report["invariants"]["move_is_announced"] is True


def test_focus_ring_is_actually_painted():
    report = _probe(BUNDLE)
    ring = report["states"]["ring"]
    assert ring["dark"] == 1 and ring["background"] == 1, ring
    assert report["invariants"]["focus_ring_painted"] is True


def test_enter_opens_the_same_detail_panel_and_escape_closes_it():
    report = _probe(BUNDLE)
    assert report["states"]["enter"]["detail_display"] == "block"
    assert report["invariants"]["enter_opens_detail"] is True
    assert report["invariants"]["escape_closes"] is True


def test_filter_change_drops_a_stale_cursor():
    report = _probe(BUNDLE)
    assert report["invariants"]["filter_change_drops_stale_cursor"] is True


def test_keyboard_navigation_is_display_only():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-keyboard-map-probe/1"
    assert record["run_id"] == "48875081003"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_points"] == fresh["n_points"]
    assert record["states"]["first"] == fresh["states"]["first"]
    assert record["states"]["ring"] == fresh["states"]["ring"]


def test_discrimination_control_without_keydown_wiring_is_detected(tmp_path):
    """If the keydown listener is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(KEY_LINE) == 1, "keydown wiring is not the expected one"
    mutant = html.replace(KEY_LINE, NO_KEY_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_keyboard_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["states"]["first"]["key_id"] is None
    assert broken["invariants"]["arrow_right_focuses_first"] is False
    assert broken["invariants"]["tooltip_follows_keyboard"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
