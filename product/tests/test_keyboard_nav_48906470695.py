"""Keyboard path to the detail/tooltip affordances on the query map (run 48906470695).

MVP §8/§9 require the jurist to inspect a decision.  Until this delta the map's
preview card (hover) and decision panel (click) were reachable only with a
mouse, so a jurist driving the map from the keyboard — or unable to use a
mouse — lost exactly the audit affordances the product exists for.

The shipped page now makes the canvas a keyboard stop: ArrowLeft/Right/Up/Down
walk the drawn points in map order with wrap-around, Home/End jump to the ends,
the focused point gets the SAME preview card hover gives plus a focus-ring
stroke from the page's own ``draw()``, Enter opens the SAME detail panel a
click opens, and Escape unwinds one layer at a time (open panel first, then the
focus card).

These tests execute the REAL shipped page through
``product/keyboard_nav_probe.js`` (dom_shim + a recording 2D context + the
page's own keydown wiring driven by ``dispatchEvent``), not a predicate copy.
Two discrimination controls remove the keydown wiring and the tabindex to
prove the probe would catch a missing implementation.  Display state only: no
retrieval / legal-usefulness / frozen-bar / serve claim.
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
ARTIFACT = ROOT / "results" / "product" / "keyboard_nav" / "CYCLE_48906470695.json"

# The exact keydown registration in the shipped page.  Kept here so the
# negative control mutates the real implementation rather than a paraphrase.
KEYDOWN_WIRING = 'cv.addEventListener("keydown",e=>{'
DETACHED_WIRING = 'cv.addEventListener("keydown-detached",e=>{'
# The exact focusable-canvas markup the keyboard stop depends on.
TABINDEX_TOKEN = '<canvas id="cv" tabindex="0"'
UNFOCUSABLE_TOKEN = '<canvas id="cv"'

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


def test_canvas_is_a_keyboard_stop_and_the_legend_documents_the_keys():
    report = _probe(BUNDLE)
    assert report["invariants"]["canvas_focusable"] is True
    assert report["invariants"]["legend_documents_keys"] is True
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TABINDEX_TOKEN) == 1
    assert "clavier" in html and "Entrée ouvrir" in html


def test_arrow_keys_walk_the_drawn_points_with_the_preview_card():
    report = _probe(BUNDLE)
    first = report["states"]["arrow_first"]
    assert first["kb_id"] == first["expected_id"]
    assert first["card"]["visible"] is True
    assert first["has_id"] is True and first["has_rank"] is True
    assert report["invariants"]["kb_arrow_focuses_first_point"] is True
    assert report["invariants"]["kb_arrow_traverses"] is True
    assert report["invariants"]["kb_wraps"] is True
    assert report["invariants"]["kb_home_end"] is True


def test_focus_ring_is_painted_by_the_real_draw():
    report = _probe(BUNDLE)
    ring = report["states"]["arrow_first"]["ring_strokes"]
    assert ring, "the keyboard step painted no focus-ring stroke"
    assert any(op["r"] == 11.5 and op["lineWidth"] == 2.6 for op in ring)
    assert report["invariants"]["kb_focus_ring_painted"] is True


def test_enter_opens_the_same_detail_panel_as_a_click():
    report = _probe(BUNDLE)
    enter = report["states"]["enter_opens"]
    assert enter["visible"] is True
    assert enter["selected_id"] == enter["focused_id"]
    assert enter["has_id"] is True
    assert enter["has_source_link"] is True
    assert report["invariants"]["kb_enter_opens_detail"] is True


def test_escape_unwinds_one_layer_at_a_time():
    report = _probe(BUNDLE)
    panel = report["states"]["escape_panel"]
    focus = report["states"]["escape_focus"]
    # first Escape: the open panel closes, the keyboard focus stays put
    assert panel["detail"]["visible"] is False
    assert panel["kb_id"] == panel["focused_id"]
    assert panel["card"]["visible"] is True
    # second Escape: the focus card itself is dropped
    assert focus["kb_id"] is None
    assert focus["card"]["visible"] is False
    assert report["invariants"]["kb_escape_unwinds_one_layer"] is True


def test_the_accepted_hover_contract_survives_keyboard_usage():
    report = _probe(BUNDLE)
    assert report["invariants"]["hover_contract_intact"] is True
    hover = report["states"]["hover_after"]
    assert hover["visible"] is True and hover["has_id"] is True
    assert report["states"]["mouseleave"]["visible"] is False


def test_new_bundle_resets_keyboard_focus():
    report = _probe(BUNDLE)
    state = report["states"]["new_bundle"]
    assert state["focused_before"] is not None, "the control focus never engaged"
    assert state["kb_id"] is None
    assert state["card"]["visible"] is False
    assert state["ring_strokes_after_reset"] == 0
    assert report["invariants"]["new_bundle_resets_keyboard"] is True


def test_keyboard_cycle_is_display_only_and_never_moves_the_map():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-keyboard-nav-probe/1"
    assert record["run_id"] == "48906470695"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["order_head"] == fresh["order_head"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["states"]["arrow_first"]["kb_id"] == fresh["states"]["arrow_first"]["kb_id"]
    # Cycle 53078438680 discloses a clipped tooltip snippet with its local
    # length; the historical artifact predates that display delta and must not
    # be overwritten, so reconcile exactly the added disclosure note.
    historical = record["states"]["arrow_first"]["card"]["html"]
    current = fresh["states"]["arrow_first"]["card"]["html"]
    assert "extrait limité à 200 caractères sur" not in historical, \
        "historical artifact was overwritten"
    note = '<div class="muted">… extrait limité à 200 caractères sur 503</div>'
    assert note in current
    assert current.replace(note, "", 1) == historical


def test_discrimination_control_without_keydown_wiring_is_detected(tmp_path):
    """If the page's keydown registration is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(KEYDOWN_WIRING) == 1, "keydown wiring is not the expected one"
    mutant = html.replace(KEYDOWN_WIRING, DETACHED_WIRING, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_keydown_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["kb_arrow_focuses_first_point"] is False
    assert broken["invariants"]["kb_focus_ring_painted"] is False
    assert broken["invariants"]["kb_enter_opens_detail"] is False
    # The control isolates the KEYBOARD wiring only: the page still boots, the
    # tabindex markup is untouched and the accepted hover contract still holds.
    assert broken["invariants"]["canvas_focusable"] is True
    assert broken["invariants"]["hover_contract_intact"] is True
    assert broken["states"]["arrow_first"]["kb_id"] is None


def test_discrimination_control_without_tabindex_is_detected(tmp_path):
    """The focusable-canvas assertion must read the real markup, not hardcode true."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TABINDEX_TOKEN) == 1, "focusable canvas markup is not the expected one"
    mutant = html.replace(TABINDEX_TOKEN, UNFOCUSABLE_TOKEN, 1)
    assert mutant != html
    mutant_path = tmp_path / "unfocusable_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["canvas_focusable"] is False


def test_shipped_page_contract_still_passes_with_the_keyboard_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    # non-vacuity: the contract must have executed the keyboard assertions
    assert "keyboard stop" in proc.stdout, proc.stdout
    assert "ArrowRight focuses the first drawn point" in proc.stdout, proc.stdout
    assert "Escape unwinds the keyboard layers" in proc.stdout, proc.stdout
