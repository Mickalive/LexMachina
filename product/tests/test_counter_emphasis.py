"""Counter-authority emphasis toggle on the query map (QUERY_MAP_MVP §9).

The map already had a `counterFilter` select that HIDES non-counter rows and a
cluster-focus interaction that dims outside a branch.  §9 separately asks for a
"toggle / emphasis for counter-authorities": the map should be able to make
contrary authority stand out WITHOUT removing the retrieved context a jurist
needs to read it in.  The shipped page now renders a native
`#counterEmphasis` button that dims non-counter points on the SAME map, leaving
every point drawn, clickable and counted.

These tests drive the REAL page through `product/counter_emphasis_probe.js`
(`dom_shim` + `canvas_probe`'s recording context) and include two
discrimination controls (an unpainted emphasis branch and an unwired button),
so a page that loses either half cannot pass.  Display-state only: no
retrieval, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "counter_emphasis_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

DIM_BRANCH = "    const isDim=focusDimmed(p)||emphasisDimmed(p);"
NO_EMPHASIS_BRANCH = "    const isDim=focusDimmed(p);"
WIRE_LINE = (
    "if(counterEmphasisBtn)counterEmphasisBtn.addEventListener("
    '"click",toggleCounterEmphasis);'
)

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_emphasis_probe.js unavailable",
)


def _run(bundle_path: Path = BUNDLE, html_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


def _report(bundle_path: Path = BUNDLE) -> dict:
    proc = _run(bundle_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_shipped_page_renders_counter_emphasis_toggle():
    report = _report()
    assert report["schema"] == "product-counter-emphasis-probe/1"
    assert report["all_invariants"] is True, report["invariants"]
    assert all(report["invariants"].values())
    assert len(report["invariants"]) == 12
    initial = report["states"]["initial"]
    active = report["states"]["active"]
    assert initial["button_present"] is True
    assert initial["tag"] == "BUTTON" and initial["type"] == "button"
    assert initial["aria_pressed"] == "false"
    assert initial["active"] is False
    assert active["aria_pressed"] == "true"
    assert active["active"] is True
    assert active["label"] != initial["label"]


def test_emphasis_dims_exactly_non_counter_rows_and_keeps_context_visible():
    report = _report()
    picks = report["picks"]
    active = report["pixels"]["active"]
    base = report["pixels"]["base"]
    assert picks["counter_rows"] >= 1
    assert picks["noncounter_rows"] == picks["total_decisions"] - picks["counter_rows"]
    assert base["dimmed"] == 0 and base["full"] == picks["total_decisions"]
    # Every decision remains drawn and counted; only alpha changes.
    active_state = report["states"]["active"]
    initial_state = report["states"]["initial"]
    assert active_state["pts"] == initial_state["pts"] == picks["total_decisions"]
    assert active_state["countText"] == initial_state["countText"]
    assert active["fills"] == picks["total_decisions"]
    assert active["dimmed"] == picks["noncounter_rows"]
    assert active["full"] == picks["counter_rows"]
    assert active["counter_dimmed"] == 0
    assert active["counter_full"] == picks["counter_rows"]
    assert active["noncounter_dimmed"] == picks["noncounter_rows"]
    assert active["noncounter_full"] == 0
    assert active["per_row_all_match"] is True
    assert report["geometry_identical"] is True


def test_toggle_off_focus_composition_reset_and_refresh():
    report = _report()
    cleared = report["states"]["cleared"]
    cleared_paint = report["pixels"]["cleared"]
    assert cleared["aria_pressed"] == "false" and cleared["active"] is False
    assert cleared_paint["dimmed"] == 0
    assert cleared_paint["full"] == report["picks"]["total_decisions"]
    focused = report["states"]["focused"]
    focused_emph = report["states"]["focused_emph"]
    assert focused is not None and focused["focus_active"] is True
    assert focused_emph["focus_active"] is True and focused_emph["active"] is True
    assert focused_emph["per_row_all_match"] is True
    assert report["states"]["focus_restored"]["focus_active"] is True
    assert report["states"]["reset"]["active"] is False
    assert report["states"]["reset"]["aria_pressed"] == "false"
    assert report["states"]["reset"]["focus_active"] is False
    assert report["states"]["refreshed"]["active"] is False
    assert report["states"]["refreshed"]["aria_pressed"] == "false"
    assert report["invariants"]["composes_with_cluster_focus"] is True


def test_discrimination_control_without_emphasis_dim_fails(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DIM_BRANCH) == 1, "emphasis dim branch is not the expected one"
    mutant = html.replace(DIM_BRANCH, NO_EMPHASIS_BRANCH, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_emphasis_dim_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    proc = _run(BUNDLE, mutant_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    broken = json.loads(proc.stdout)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["emphasis_dims_exactly_non_counter_rows"] is False
    assert broken["invariants"]["emphasis_per_row_alpha_matches"] is False
    assert broken["pixels"]["active"]["dimmed"] == 0


def test_discrimination_control_unwired_button_fails(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(WIRE_LINE) == 1, "counter-emphasis wiring line is not the expected one"
    mutant = html.replace(WIRE_LINE, "", 1)
    assert mutant != html
    mutant_path = tmp_path / "unwired_emphasis_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    proc = _run(BUNDLE, mutant_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    broken = json.loads(proc.stdout)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["press_publishes_aria_true_and_label"] is False
    assert broken["states"]["active"]["aria_pressed"] == "false"
