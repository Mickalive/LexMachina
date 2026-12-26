"""Zoom/pan navigation + answer→map audit linkage (run 51887008168).

MVP §7 (proximity, inspection, "Ajuster" reset) and §8 ("the map must remain
available after the answer so the user can independently audit what the AI
said") could not be exercised on the shipped page:

* ``VIEW={scale,ox,oy}`` was declared and reset by ``fit()`` but never applied
  in ``screenPos()``, so the map could not be zoomed or panned over a 100–300
  point result set and the required reset control reset nothing;
* opening a cited source opened the detail panel without bringing the point
  back into the viewport, so a zoomed-away citation "opened" over empty canvas;
* a decision hidden by an active filter was described while absent from the
  map, with no disclosure and no way back;
* a citation retrieval never returned was silently dropped from the Sources row.

These tests execute the REAL shipped page through
``product/answer_map_audit_probe.js`` (dom_shim + a recording 2D context +
the page's own wheel/drag/click/openCited/revealSelected/locateSources
handlers).  Four discrimination controls remove the view transform, the wheel
wiring, the pan-to-source call and the absent-citation disclosure to prove the
probe would catch a missing implementation.  Display state only: no retrieval /
legal-usefulness / frozen-bar / serve claim.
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
PROBE = PRODUCT / "answer_map_audit_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "answer_map_audit" / "CYCLE_51887008168.json"

# Exact tokens of the shipped implementation, kept here so the negative
# controls mutate the real code rather than a paraphrase of it.
WHEEL_WIRING = 'cv.addEventListener("wheel",e=>{'
DETACHED_WIRING = 'cv.addEventListener("wheel-detached",e=>{'
SCREEN_X = "return{x:t.cx+(p.x*VIEW.scale+VIEW.ox)*t.W/2,"
SCREEN_X_UNZOOMED = "return{x:t.cx+p.x*t.W/2,"
SCREEN_Y = "         y:t.cy-(p.y*VIEW.scale+VIEW.oy)*t.H/2};"
SCREEN_Y_UNZOOMED = "         y:t.cy-p.y*t.H/2};"
CENTER_ON_CALL = "  if(drawn)centerOn(d);"
CENTER_ON_NEVER = "  if(false)centerOn(d);"
ABSENT_TOKEN = 'id="answerAbsent"'
# The mutant must NOT contain the original as a substring, or the probe's
# indexOf("answerAbsent") would still match a renamed id.
ABSENT_TOKEN_MUTANT = 'id="absentCitations"'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/answer_map_audit_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        # A deliberately broken page must report non-green invariants (exit 1)
        # while still emitting parseable JSON — never crash.
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _mutant(tmp_path: Path, name: str, old: str, new: str, *, count: int = 1) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == count, f"token not found exactly {count}x: {old!r}"
    mutant = html.replace(old, new)
    assert mutant != html
    path = tmp_path / name
    path.write_text(mutant, encoding="utf-8")
    return path


def test_default_view_is_byte_identical_to_the_accepted_transform():
    """The transform must be invisible until the jurist actually zooms."""
    report = _probe(BUNDLE)
    assert report["invariants"]["default_view_matches_accepted_transform"] is True
    for sample in report["states"]["identity"]:
        assert sample["max_abs_diff"] < 1e-9, sample
    assert report["states"]["zoom"]["scale"] > 1  # the zoom leg really ran


def test_the_legend_documents_the_new_navigation_gestures():
    report = _probe(BUNDLE)
    legend = report["states"]["legend"]
    assert legend["has_zoom"] is True, "the legend does not teach the zoom"
    assert legend["has_pan"] is True, "the legend does not teach the pan"
    assert legend["has_reset"] is True, "the legend does not name the reset control"
    assert report["invariants"]["legend_documents_the_navigation"] is True
    html = PAGE.read_text(encoding="utf-8")
    assert "molette = zoom" in html and "glisser = déplacer" in html


def test_wheel_zoom_anchors_at_the_cursor_and_is_clamped():
    report = _probe(BUNDLE)
    zoom = report["states"]["zoom"]
    assert zoom["scale"] > 1, "the wheel handler did not change the scale"
    assert zoom["anchor_drift"] < 1e-9, "the world point under the cursor moved"
    assert "Ajuster" in zoom["status"], "the reset control is not advertised"
    assert report["invariants"]["zoom_is_clamped"] is True
    assert report["states"]["bounds"]["extreme_scale"] <= 12 + 1e-9


def test_drag_pans_the_paint_within_bounds_and_is_not_a_click():
    report = _probe(BUNDLE)
    pan = report["states"]["pan"]
    assert pan["screen_moved"] is True, "dragging did not move the paint"
    assert pan["pts_count"] == report["n_decisions"], "panning lost points"
    drag = report["states"]["dragClick"]
    assert drag["selection_before"] == drag["expected_preserved"]
    assert drag["selection_after"] == drag["selection_before"], "a pan stole the selection"
    plain = report["states"]["plainClick"]
    assert plain["selected"] == plain["expected"], "a plain click no longer selects"
    assert plain["panel_visible"] is True
    assert report["invariants"]["pan_moves_the_paint_and_is_clamped"] is True
    assert report["invariants"]["drag_is_not_a_click"] is True


def test_fit_restores_the_accepted_transform_exactly():
    report = _probe(BUNDLE)
    bounds = report["states"]["bounds"]
    assert bounds["after_fit"] == {"scale": 1, "ox": 0, "oy": 0}
    assert bounds["fit_max_abs_diff"] < 1e-9
    assert report["invariants"]["fit_restores_the_accepted_transform"] is True


def test_opening_a_cited_source_brings_its_point_into_view():
    """§8: the map must stay auditable — a zoomed-away citation must land ON
    the point, proven non-vacuously by the point having left the canvas first."""
    report = _probe(BUNDLE)
    reveal = report["states"]["reveal"]
    assert reveal["was_off_canvas"] is True, "the citation never left the canvas"
    assert reveal["selected"] == reveal["id"]
    assert reveal["panel_visible"] is True
    assert reveal["inside"] is True, f"still outside after openCited: {reveal}"
    assert reveal["selected_ring_painted"] is True, "draw() did not ring the point"
    assert report["invariants"]["opening_a_source_brings_it_into_view"] is True


def test_a_filtered_source_is_disclosed_then_revealed_by_one_click():
    report = _probe(BUNDLE)
    hidden = report["states"]["hidden"]
    revealed = report["states"]["revealed"]
    assert hidden["pts_while_hidden"] < hidden["pts_before"], "the filter hid nothing"
    assert hidden["disclosure_present"] is True, "the panel did not disclose the hidden point"
    assert hidden["wiring_present"] is True, "the reveal button is not wired"
    assert hidden["selected"] == hidden["id"]
    assert revealed["lang_filter"] == "all", "reveal did not relax the blocking facet"
    assert revealed["pts_after"] == hidden["pts_before"], "the point did not come back"
    assert revealed["disclosure_gone"] is True
    assert revealed["still_selected"] == hidden["id"]
    assert report["invariants"]["a_filtered_source_is_disclosed_and_revealed"] is True


def test_an_absent_citation_is_disclosed_not_silently_dropped():
    report = _probe(BUNDLE)
    absent = report["states"]["absent"]
    assert absent["disclosed_in_sources"] is True, "the Sources row hid the citation"
    assert absent["absent_block"] is True
    assert absent["data_id_wired"] is True, "the disclosed id is not clickable"
    assert absent["status_says_absent"] is True
    assert absent["panel_opened"] is False, "an absent citation opened an empty panel"
    assert report["invariants"]["an_absent_citation_is_disclosed_not_dropped"] is True


def test_locate_sources_fits_every_cited_point_and_new_bundle_resets_the_view():
    report = _probe(BUNDLE)
    locate = report["states"]["locate"]
    assert locate["control_in_sources"] is True, "the Sources row has no locate control"
    assert locate["cited_on_map"], "no cited point was on the map"
    assert locate["all_cited_visible"] is True, locate
    assert report["invariants"]["locate_sources_fits_every_cited_point"] is True
    new_bundle = report["states"]["newBundle"]
    assert new_bundle["before"]["scale"] > 1, "the control zoom never happened"
    assert new_bundle["after"] == {"scale": 1, "ox": 0, "oy": 0}
    assert report["invariants"]["new_bundle_resets_the_view"] is True


def test_navigation_is_display_only():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["navigation_never_mutates_geometry"] is True
    assert report["invariants"]["navigation_never_deletes_a_point"] is True


def test_discrimination_control_without_the_view_transform_is_detected(tmp_path):
    """Removing the VIEW application must fail the zoom legs while the default
    view stays green — proving the zoom assertions read the real transform."""
    path = _mutant(tmp_path, "unzoomed_query.html", SCREEN_X, SCREEN_X_UNZOOMED)
    html = path.read_text(encoding="utf-8")
    assert html.count(SCREEN_Y) == 1
    path.write_text(html.replace(SCREEN_Y, SCREEN_Y_UNZOOMED), encoding="utf-8")

    broken = _probe(BUNDLE, path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["wheel_zoom_keeps_the_cursor_anchor"] is False
    assert broken["invariants"]["pan_moves_the_paint_and_is_clamped"] is False
    assert broken["invariants"]["opening_a_source_brings_it_into_view"] is False
    # The control isolates the ZOOM transform: identity and fit still hold.
    assert broken["invariants"]["default_view_matches_accepted_transform"] is True
    assert broken["invariants"]["fit_restores_the_accepted_transform"] is True


def test_discrimination_control_without_the_wheel_wiring_is_detected(tmp_path):
    path = _mutant(tmp_path, "no_wheel_query.html", WHEEL_WIRING, DETACHED_WIRING)
    broken = _probe(BUNDLE, path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["wheel_zoom_keeps_the_cursor_anchor"] is False
    assert broken["invariants"]["zoom_is_clamped"] is False
    # Non-vacuity: the untouched legs still pass on the same mutant page.
    assert broken["invariants"]["default_view_matches_accepted_transform"] is True
    assert broken["invariants"]["drag_is_not_a_click"] is True


def test_discrimination_control_without_the_pan_to_source_is_detected(tmp_path):
    path = _mutant(tmp_path, "no_centeron_query.html", CENTER_ON_CALL, CENTER_ON_NEVER)
    broken = _probe(BUNDLE, path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["opening_a_source_brings_it_into_view"] is False
    assert broken["states"]["reveal"]["inside"] is False
    # The audit selection itself still works: only the pan leg is broken.
    assert broken["states"]["reveal"]["selected"] == broken["states"]["reveal"]["id"]
    assert broken["invariants"]["a_filtered_source_is_disclosed_and_revealed"] is True


def test_discrimination_control_without_the_absent_citation_disclosure_is_detected(tmp_path):
    path = _mutant(tmp_path, "silent_absent_query.html", ABSENT_TOKEN, ABSENT_TOKEN_MUTANT)
    broken = _probe(BUNDLE, path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["an_absent_citation_is_disclosed_not_dropped"] is False
    assert broken["states"]["absent"]["absent_block"] is False
    # The other audit legs are untouched by this control.
    assert broken["invariants"]["a_filtered_source_is_disclosed_and_revealed"] is True
    assert broken["invariants"]["opening_a_source_brings_it_into_view"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-answer-map-audit-probe/1"
    assert record["run_id"] == "51887008168"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["geometry_identical"] is True
    for key in ("identity", "zoom", "reveal", "hidden", "absent", "locate"):
        assert record["states"][key] == fresh["states"][key], key


def test_shipped_page_contract_still_passes_with_the_zoom_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
