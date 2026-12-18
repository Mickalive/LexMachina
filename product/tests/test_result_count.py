"""The map's result count follows the CURRENT displayed pool and names an empty filter.

QUERY_MAP_MVP §9 requires a "result count" and "search within current result
set".  The page previously reported the bundle totals only in the transient
sidebar status; filtering the map left that status stale, and a zero-match
filter produced an unexplained blank canvas.  ``draw()`` now writes the
displayed-pool count into the map's ``#resultCount`` live region (derived only
from the already-loaded bundle + display filters).

The contract is asserted through ``product/result_count_probe.js`` against the
REAL page and the committed fixture bundle:

* the full-pool count is visible on load and equals the bundle decision count;
* a matching text filter narrows the count and names the active filter;
* a zero-match filter renders an explicit empty-result line, never a blank map;
* counter/language filters re-derive the count from the same bundle;
* resetView() restores the full-pool count;
* a progressive bundle refresh keeps the count coherent;
* an empty bundle clears the count without throwing;
* bundle geometry is byte-identical throughout (display state only).

A discrimination control removes the render call from ``draw()`` and asserts
the probe reports FAIL, so this test cannot pass on a page that never wires
the count.  Display-state only: no retrieval, legal-usefulness, frozen-bar or
serve claim.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "result_count_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

#: The one line draw() must call; replacing it with nothing leaves the
#: #resultCount node present but permanently empty.
RENDER_CALL = "  renderResultCount(PTS.length,(BUNDLE?.decisions||[]).length);"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/result_count_probe.js unavailable",
)


def _run(bundle_path: Path, html_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


def _report(bundle_path: Path = BUNDLE, html_path: Path | None = None) -> dict:
    proc = _run(bundle_path, html_path)
    data = json.loads(proc.stdout)
    return {"rc": proc.returncode, "report": data}


def test_real_page_result_count_matches_displayed_pool():
    out = _report()
    assert out["rc"] == 0, out["report"]
    report = out["report"]
    assert report["schema"] == "product-result-count-probe/1"
    assert report["all_invariants"] is True
    inv = report["invariants"]
    for name, value in inv.items():
        assert value is True, f"{name} failed on the shipped page"


def test_result_count_tracks_filters_and_geometry_is_unchanged():
    report = _report()["report"]
    states = report["states"]
    total = states["initial"]["nDecisions"]
    assert states["initial"]["countText"] == f"{total} décision{'s' if total > 1 else ''} sur la carte"
    assert states["empty"]["pts"] == 0
    assert "aucun résultat" in states["empty"]["countText"].lower()
    assert states["reset"]["pts"] == total
    assert report["geometry_identical"] is True
    assert report["invariants"]["empty_bundle_clears_count"] is True


def test_discrimination_control_unwired_count_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(RENDER_CALL) == 1, "draw() renderResultCount call is not the expected one"
    mutant = html.replace(RENDER_CALL, "", 1)
    assert mutant != html
    mutant_path = tmp_path / "unwired_result_count_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _report(html_path=mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["initial_count_is_full_pool"] is False
    assert broken["invariants"]["text_filter_count_matches"] is False
