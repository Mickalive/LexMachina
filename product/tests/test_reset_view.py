"""The query-map reset control clears every display layer, not just zoom.

QUERY_MAP_MVP §9 requires both "reset / fit view".  The shipped toolbar had
only "Ajuster" (zoom fit); a jurist who filtered the result set, focused a
cluster, opened a decision panel and walked the map with the keyboard had no
single way back to the unfiltered whole-query map.  ``resetView()`` now clears
all of those DISPLAY layers in one action and redraws from the same bundle.

The contract is asserted through ``product/reset_view_probe.js`` against the
REAL page and the committed fixture bundle:

* text/counter/language filters return to their defaults;
* cluster focus, decision selection, keyboard/hover focus and zoom are cleared;
* the decision panel is hidden and emptied (no stale HTML);
* every decision is drawn again and the bundle geometry is byte-identical
  (the reset never mutates retrieval, ranks, cluster ids or counter labels);
* a later same-query progressive bundle refresh still renders normally.

A discrimination control mutates resetView() into a no-op and asserts the probe
reports FAIL, so this test cannot pass on a page that never wired the control.
Display-state only: no retrieval, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "reset_view_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

#: The final three statements of resetView(); replacing them with a bare
#: `return false;` leaves the button present but the control inert.
RESET_BODY = '''  renderClusters();
  fit();
  status("Vue réinitialisée : toutes les décisions","carte");
  return false;
}'''
NOOP_BODY = "  return false;\n}"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/reset_view_probe.js unavailable",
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


def test_real_page_reset_clears_every_display_layer():
    out = _report()
    assert out["rc"] == 0, out["report"]
    report = out["report"]
    assert report["schema"] == "product-reset-view-probe/1"
    assert report["all_invariants"] is True
    inv = report["invariants"]
    for name, value in inv.items():
        assert value is True, f"{name} failed on the shipped page"


def test_reset_restores_the_unfiltered_map_and_keeps_geometry():
    report = _report()["report"]
    states = report["states"]
    assert states["dirty"]["pts"] < states["dirty"]["nDecisions"]
    assert states["reset"]["pts"] == states["reset"]["nDecisions"]
    assert report["geometry_identical"] is True
    assert report["invariants"]["progressive_refresh_ok"] is True


def test_discrimination_control_inert_reset_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(RESET_BODY) == 1, "resetView() body is not the expected one"
    mutant = html.replace(RESET_BODY, NOOP_BODY, 1)
    assert mutant != html
    mutant_path = tmp_path / "inert_reset_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _report(html_path=mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["all_decisions_redrawn"] is False
    assert broken["invariants"]["status_announced"] is False
