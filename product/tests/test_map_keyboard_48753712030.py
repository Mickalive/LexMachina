"""Keyboard traversal of the query map (direction v68, FAST-MVP).

MVP §7/§9 make the map the primary evidence view: point = decision, cluster =
branch, and a decision/counter-authority must be inspectable.  Before this delta
the map was mouse-only, so a jurist who cannot use a pointing device could not
reach a point, read its evidence preview, or open its detail panel.  The shipped
page now makes the canvas focusable and walks the map with the Arrow keys, using
the SAME hover preview, with Enter to open and Escape to close.

These tests execute the REAL page through product/map_keyboard_probe.js
(dom_shim + the page's own cv.onfocus / cv.onkeydown handlers), not a predicate
copy, and include a discrimination control that removes the ArrowRight branch to
prove the probe would catch a missing implementation.  They assert display state
only; no retrieval, legal-usefulness, frozen-bar or serve claim is made.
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
PROBE = PRODUCT / "map_keyboard_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "map_keyboard" / "CYCLE_48753712030.json"

# The exact ArrowRight branch, kept here so the negative control mutates the real
# implementation rather than a paraphrase of it.
RIGHT_LINE = '  if(k==="ArrowRight"){e.preventDefault();keyMove(1,0)}'
NO_RIGHT_LINE = '  if(k==="ArrowRight"){e.preventDefault();void 0}'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/map_keyboard_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_keyboard_invariants_all_hold():
    report = _probe(BUNDLE)
    invariants = report["invariants"]
    assert all(invariants.values()), invariants
    assert report["n_decisions"] > 0


def test_focus_starts_on_the_best_ranked_visible_point_and_previews_it():
    report = _probe(BUNDLE)
    focus = report["focus"]
    assert focus["cursor"] is not None
    assert focus["tip_display"] == "block"
    assert focus["mentions_id"] is True
    assert focus["mentions_cluster"] is True
    assert focus["is_best_rank"] is True


def test_each_arrow_moves_to_a_point_in_that_half_plane():
    report = _probe(BUNDLE)
    moves = report["moves"]
    assert [m["key"] for m in moves] == ["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp"]
    for move in moves:
        assert move["moved"] is True, move
        assert move["to"] != move["from"], move
        assert move["right_half_plane"] is True, move
        assert move["tip_display"] == "block", move
        assert move["tip_mentions_target"] is True, move


def test_enter_opens_the_focused_detail_panel_and_dismisses_the_preview():
    report = _probe(BUNDLE)
    activated = report["activated"]
    target = report["activate_target"]["id"]
    assert activated["selected"] == target
    assert activated["detail_display"] == "block"
    assert activated["detail_mentions_id"] is True
    assert activated["tip_display"] == "none"


def test_escape_closes_the_detail_panel():
    report = _probe(BUNDLE)
    cancelled = report["cancelled"]
    assert cancelled["selected"] is None
    assert cancelled["detail_display"] != "block"


def test_keyboard_is_display_only_and_geometry_is_identical():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_canvas_is_focusable_in_the_shipped_page():
    html = PAGE.read_text(encoding="utf-8")
    assert 'id="cv" tabindex="0"' in html
    assert 'aria-label="Carte des décisions' in html


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-map-keyboard-probe/1"
    assert record["run_id"] == "CYCLE_48753712030"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["focus"]["cursor"] == fresh["focus"]["cursor"]
    assert [m["to"] for m in record["moves"]] == [m["to"] for m in fresh["moves"]]


def test_discrimination_control_without_arrow_right_is_detected(tmp_path):
    """If the ArrowRight branch stops moving the cursor, the probe must go red."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(RIGHT_LINE) == 1, "keyboard ArrowRight branch is not the expected one"
    mutant = html.replace(RIGHT_LINE, NO_RIGHT_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_arrow_right_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    right = next(m for m in broken["moves"] if m["key"] == "ArrowRight")
    assert right["moved"] is False, right
    assert broken["invariants"]["arrow_keys_move_in_arrow_direction"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
