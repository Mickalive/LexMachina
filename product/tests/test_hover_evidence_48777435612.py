"""Hover evidence tooltip on the query map (direction v68, FAST-MVP).

MVP §9 requires that a jurist can inspect any decision on the map; §7 makes the
map a research surface where contrary / minority authority must stay
discoverable.  Before this delta a hover did nothing: the only way to read a
point's counter status and its verbatim counter evidence was to open the detail
panel one point at a time.  The shipped page now shows a hover card with the
decision id, retrieval rank, cluster label, counter status and the VERBATIM
counter evidence the bundle already carries — or the explicit "non étayée"
state — so the map can be swept and audited without a panel per point.

These tests execute the REAL page through product/hover_evidence_probe.js
(dom_shim + canvas_probe's recording context), dispatching real mousemove /
mouseleave events at the shipped listener.  They include a discrimination
control that removes the listener wiring to prove the probe catches a missing
implementation.  Display state only: no retrieval, legal-usefulness, frozen-bar
or serve claim is made.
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
PROBE = PRODUCT / "hover_evidence_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "hover_evidence" / "CYCLE_48777435612.json"

# The exact shipped listener wiring, kept here so the negative control mutates
# the real implementation rather than a paraphrase of it.
MOVE_CALL = "  hoverAt(e.clientX-r.left,e.clientY-r.top);"
NO_MOVE_CALL = "  void 0;"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/hover_evidence_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_no_card_without_hover_and_empty_space_hides_it():
    report = _probe(BUNDLE)
    assert report["baseline"]["display"] != "block"
    assert report["baseline"]["hovered"] is None
    assert report["empty"]["display"] != "block"
    assert report["empty"]["hovered"] is None
    assert report["invariants"]["no_card_without_hover"] is True
    assert report["invariants"]["empty_space_hides_card"] is True


def test_hovering_a_point_shows_its_decision_rank_and_status():
    report = _probe(BUNDLE)
    on_point = report["on_point"]
    assert report["evidenced_target"]["id"] is not None
    assert on_point["hovered"] == report["evidenced_target"]["id"], on_point
    assert on_point["display"] == "block"
    assert on_point["aria_hidden"] == "false"
    assert on_point["names_decision"] is True
    assert on_point["states_status"] is True
    assert report["invariants"]["hover_shows_the_point"] is True
    assert report["invariants"]["card_names_decision_rank_status"] is True


def test_card_shows_verbatim_evidence_and_escapes_markup():
    report = _probe(BUNDLE)
    # The fixture's evidenced counter row carries a literal <mark> tag; the card
    # must show the reason text, not inject the tag.
    assert report["on_point"]["shows_evidence_prefix"] is True
    assert report["on_point"]["escapes_markup"] is True
    assert report["invariants"]["card_shows_verbatim_evidence"] is True
    assert report["invariants"]["card_escapes_markup"] is True


def test_moving_replaces_the_card_and_leaving_clears_it():
    report = _probe(BUNDLE)
    assert report["plain"] is not None
    assert report["plain"]["display"] == "block"
    assert report["plain"]["hovered"] != report["evidenced_target"]["id"]
    assert report["leave"]["display"] != "block"
    assert report["leave"]["hovered"] is None
    assert report["invariants"]["moving_replaces_card"] is True
    assert report["invariants"]["leave_clears_card"] is True


def test_unevidenced_counter_is_never_shown_as_confident():
    report = _probe(BUNDLE)
    payload = report["unevidenced_payload"]
    assert payload["is_counter"] is True
    assert payload["verified"] is False
    assert payload["evidence"] == "non étayée · conservée pour visibilité"
    assert report["invariants"]["unevidenced_counter_is_not_confident"] is True


def test_non_counter_row_makes_no_contrary_claim():
    report = _probe(BUNDLE)
    payload = report["plain_payload"]
    assert payload["is_counter"] is False
    assert payload["status"] == "aucune qualification contraire"
    assert payload["evidence"] == "plain snippet"
    assert report["invariants"]["non_counter_makes_no_contrary_claim"] is True


def test_hover_is_display_only_and_clears_on_rebundle():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["after_rebundle"]["display"] != "block"
    assert report["after_rebundle"]["hovered"] is None
    assert report["invariants"]["hover_changes_no_selection_or_geometry"] is True
    assert report["invariants"]["rebundle_clears_card"] is True


def test_discrimination_control_detects_missing_listener_wiring(tmp_path: Path):
    html = PAGE.read_text(encoding="utf-8")
    assert MOVE_CALL in html, "the shipped mousemove wiring moved; update the control"
    mutated = html.replace(MOVE_CALL, NO_MOVE_CALL)
    page_path = tmp_path / "query_no_hover.html"
    page_path.write_text(mutated, encoding="utf-8")
    report = _probe(BUNDLE, page_path)
    # Without the listener the dispatched mousemove shows no card at all, so the
    # positive invariants must fail: the probe is not vacuously green.
    assert report["on_point"]["hovered"] is None
    assert report["invariants"]["hover_shows_the_point"] is False
    assert not all(report["invariants"].values())


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-hover-evidence-probe/1"
    assert record["run_id"] == "CYCLE_48777435612"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["evidenced_target"] == fresh["evidenced_target"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["invariants"] == fresh["invariants"]
