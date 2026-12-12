"""Keyboard path to the query map's detail/tooltip affordances (direction v68, FAST-MVP).

MVP §9 requires a decision detail panel and lets the jurist inspect any decision
on the map.  Every affordance that delivered that inspection was pointer-only:
hover painted the evidence card, click opened the panel, so a keyboard user could
reach the canvas but could not read a single point on it.  Cycle 48897653392
makes the canvas focusable and routes the SAME two affordances through the
page's own ``keydown`` wiring: arrows walk the points in retrieval-rank order,
the hover card and the aria-live region follow the cursor, Enter opens the
decision panel (and the panel follows the cursor while it is open), Escape
closes it, Home/End jump to the ends.

These tests execute the REAL shipped page through
``product/keyboard_nav_probe.js`` (dom_shim + the page's own keydown wiring and
``dispatchEvent``), not a predicate copy.  Two discrimination controls remove
the arrow handling and the canvas tabindex to prove the probe is not vacuous.
Display state only: no retrieval / legal-usefulness / frozen-bar / serve claim.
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
PROBE = PRODUCT / "keyboard_nav_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "keyboard_nav" / "CYCLE_48897653392.json"

# The exact arrow branch in the shipped keydown handler.  Kept here so the
# negative control mutates the real implementation rather than a paraphrase.
ARROW_LINE = '  if(k==="ArrowRight"||k==="ArrowDown")kbMove(1);'
NO_ARROW_LINE = "  if(false)kbMove(1);"
# The accessibility contract lives in markup, so the second control removes it
# from the markup rather than from a JS copy.
TABINDEX_LINE = '<canvas id="cv" tabindex="0" role="application"'
NO_TABINDEX_LINE = '<canvas id="cv" role="application"'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/keyboard_nav_probe.js unavailable",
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


def test_canvas_is_focusable_and_advertises_its_keys():
    report = _probe(BUNDLE)
    assert report["invariants"]["canvas_focusable"] is True
    assert report["canvas"]["tabindex"] == "0"
    assert report["invariants"]["live_region_present"] is True


def test_arrows_walk_the_points_in_retrieval_rank_order():
    report = _probe(BUNDLE)
    assert report["invariants"]["arrows_walk_rank_order"] is True
    assert report["states"]["walk_ids"] == report["states"]["expected_first_ids"]
    # The order is the bundle's own rank order, not an invented one: the first
    # cursor stop is the row the ranked list shows first.
    assert report["order_head"][0] == report["states"]["walk_ids"][0]


def test_the_evidence_card_and_the_live_region_follow_the_cursor():
    report = _probe(BUNDLE)
    assert report["invariants"]["card_follows_cursor"] is True
    assert report["invariants"]["live_announces_cursor"] is True
    last = report["states"]["walk"][-1]
    assert last["tooltip_visible"] is True
    assert last["tooltip_id"] == report["states"]["walk_ids"][-1]
    assert last["live"].startswith("point ")


def test_home_and_end_jump_to_the_ranked_extremes():
    report = _probe(BUNDLE)
    assert report["invariants"]["home_jumps_to_first"] is True
    assert report["invariants"]["end_jumps_to_last"] is True
    assert report["invariants"]["wrap_at_the_end"] is True


def test_enter_opens_the_decision_panel_and_the_panel_follows_the_cursor():
    report = _probe(BUNDLE)
    assert report["invariants"]["enter_opens_detail"] is True
    assert report["invariants"]["panel_follows_cursor"] is True
    opened = report["states"]["enter"]
    assert opened["detail_visible"] is True
    assert opened["kb_id"] in opened["detail_html"]


def test_escape_closes_the_panel_but_keeps_the_cursor():
    report = _probe(BUNDLE)
    assert report["invariants"]["escape_closes_detail"] is True
    assert report["invariants"]["escape_keeps_cursor"] is True
    assert report["states"]["escape"]["selected_id"] is None


def test_the_cursor_ring_is_painted_only_while_a_cursor_exists():
    report = _probe(BUNDLE)
    assert report["states"]["baseline"]["cursor_ring_strokes"] == 0
    assert report["states"]["cursor_ring_after_move"] >= 1
    assert report["invariants"]["cursor_ring_painted"] is True
    # The cursor radius equals no contract radius, so the F1 concentric-
    # underpaint guard has nothing to flag.
    assert report["states"]["underpaints"] == []
    assert report["invariants"]["cursor_ring_never_underpaints"] is True


def test_keyboard_navigation_is_display_only():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_new_bundle_clears_the_cursor():
    report = _probe(BUNDLE)
    assert report["invariants"]["new_bundle_clears_cursor"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-keyboard-nav-probe/1"
    assert record["run_id"] == "48897653392"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["order_head"] == fresh["order_head"]
    assert record["states"]["walk_ids"] == fresh["states"]["walk_ids"]


def test_discrimination_control_without_the_arrow_branch_is_detected(tmp_path):
    """If the arrow branch is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(ARROW_LINE) == 1, "arrow branch is not the expected one"
    mutant = html.replace(ARROW_LINE, NO_ARROW_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_arrows_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["arrows_walk_rank_order"] is False
    assert broken["invariants"]["card_follows_cursor"] is False
    assert broken["states"]["walk_ids"] == [None, None, None]
    assert broken["all_invariants"] is False


def test_discrimination_control_without_the_tabindex_is_detected(tmp_path):
    """The accessibility contract lives in markup; dropping it must be caught."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TABINDEX_LINE) == 1, "canvas markup is not the expected one"
    mutant = html.replace(TABINDEX_LINE, NO_TABINDEX_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_tabindex_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["canvas_focusable"] is False
    assert broken["all_invariants"] is False


def test_shipped_page_contract_covers_the_keyboard_path():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = proc.stdout
    assert "PASS" in out and "FAIL" not in out, out
    for label in (
        "the map canvas is reachable with the keyboard",
        "the first arrow lands on the top-ranked decision",
        "Enter opens the decision panel for the focused point",
        "Escape closes the decision panel",
    ):
        assert f"ok - {label}" in out, out
