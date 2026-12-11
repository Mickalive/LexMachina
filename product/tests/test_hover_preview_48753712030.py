"""Point-hover evidence preview on the query map (direction v68, FAST-MVP).

MVP §7/§9 require that a map point IS a decision and that a decision / counter-
authority is inspectable.  Before this delta the only way to read a point's
identity, cluster, counter state or counter evidence was to CLICK it and open the
modal detail panel.  The shipped page now previews the point under the cursor on
the same map, so a jurist can audit a contrary / unevidenced line without losing
the overview.

These tests execute the REAL page through product/hover_preview_probe.js
(dom_shim + the page's own cv.onmousemove / cv.onclick handlers), not a predicate
copy, and include a discrimination control that removes the show-on-hover branch
to prove the probe would catch a missing implementation.  They assert display
state only; no retrieval, legal-usefulness, frozen-bar or serve claim is made.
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
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "hover_preview" / "CYCLE_48753712030.json"

# The exact show-on-hover branch, kept here so the negative control mutates the
# real implementation rather than a paraphrase of it.
SHOW_LINE = "  if(p)showHover(p);else hideHover();"
NO_SHOW_LINE = "  if(p){void 0}else hideHover();"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/hover_preview_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_hover_preview_invariants_all_hold():
    report = _probe(BUNDLE)
    invariants = report["invariants"]
    assert all(invariants.values()), invariants
    assert report["n_decisions"] > 0
    assert report["hover_radius"] > 0


def test_hover_never_selects_before_a_click():
    report = _probe(BUNDLE)
    first = report["first"]
    assert first["selected"] is None
    assert first["detail_display"] != "block"
    assert report["invariants"]["hover_does_not_select"] is True


def test_hover_preview_names_the_point_under_the_cursor():
    report = _probe(BUNDLE)
    first = report["first"]
    assert first["display"] == "block"
    assert first["hover_id"] == first["target"]
    assert first["mentions_id"] is True
    assert first["mentions_cluster"] is True


def test_moving_between_points_replaces_the_preview():
    report = _probe(BUNDLE)
    moved = report["moved"]
    assert moved is not None, "fixture must expose a second point to hover"
    assert moved["display"] == "block"
    assert moved["hover_id"] == moved["target"]
    assert moved["mentions_id"] is True


def test_empty_space_hides_the_preview():
    report = _probe(BUNDLE)
    assert report["empty_position"] is not None
    assert report["off_point"]["display"] == "none"
    assert report["off_point"]["hover_id"] is None


def test_counter_preview_states_the_evidence_axis():
    report = _probe(BUNDLE)
    tip = report["counter_tip"]
    assert tip is not None, "fixture must expose at least one counter point"
    assert tip["display"] == "block"
    assert tip["hover_id"] == tip["target"]
    assert tip["mentions_status"] is True
    assert tip["states_evidence_axis"] is True


def test_click_after_hover_still_opens_the_detail_panel():
    report = _probe(BUNDLE)
    clicked = report["clicked"]
    assert clicked["selected"] == report["first"]["target"]
    assert clicked["detail_display"] == "block"
    assert clicked["display"] == "none", "hover card must not overlap the detail panel"


def test_hover_is_display_only_and_geometry_is_identical():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-hover-preview-probe/1"
    assert record["run_id"] == "CYCLE_48753712030"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["first"]["target"] == fresh["first"]["target"]
    assert record["n_counter_points"] == fresh["n_counter_points"]


def test_discrimination_control_without_show_branch_is_detected(tmp_path):
    """If the show-on-hover branch is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(SHOW_LINE) == 1, "hover show branch is not the expected one"
    mutant = html.replace(SHOW_LINE, NO_SHOW_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_hover_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["first"]["display"] == "none", broken["first"]
    assert broken["invariants"]["hover_shows_matching_preview"] is False
    assert broken["invariants"]["counter_preview_states_evidence"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
