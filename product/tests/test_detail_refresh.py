"""Progressive bundle refreshes must not leave a stale decision detail panel.

The query page replaces its bundle mid-session (first-page map -> background
expansion -> sourced answer + counter-authority pass).  Before this fix
``renderBundle()`` reset ``SELECTED_ID`` but left ``#detail`` open with the
previous bundle's HTML: a jurist could keep reading a rank/snippet/evidence
that the refreshed map no longer showed or ringed.

The shipped contract is asserted through ``product/detail_refresh_probe.js``
against the REAL page and the committed fixture bundle:

* a same-query refresh keeps the inspected decision open and re-renders its
  panel from the new bundle (new rank, snippet, counter evidence, source link);
* a different-query bundle (even with a shared decision_id) clears and hides;
* a same-query bundle that dropped the decision clears and hides;
* a refresh with no selection leaves the panel hidden and empty;
* map geometry is untouched.

A discrimination control mutates out the refresh/hide behaviour and asserts
the probe reports FAIL, so the test cannot pass on the old page.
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
PROBE = PRODUCT / "detail_refresh_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

REFRESH_LINE = "  if(keepSel)showDetail(prevSel);\n  else if(detail){detail.style.display=\"none\";detail.innerHTML=\"\"}"
OLD_BEHAVIOUR = "  void keepSel;void detail;"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/detail_refresh_probe.js unavailable",
)


def _run(bundle_path: Path, html_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


def _report(bundle_path: Path = BUNDLE) -> dict:
    proc = _run(bundle_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_same_query_refresh_preserves_and_updates_the_open_detail():
    report = _report()
    states = report["states"]
    assert states["initial"]["visible"] is False
    assert states["initial"]["selected"] is None
    assert states["opened"]["visible"] is True
    assert states["opened"]["selected"] == report["picks"]["decision_id"]

    refresh = states["same_query_refresh"]
    assert refresh["selected"] == report["picks"]["decision_id"]
    assert refresh["visible"] is True
    assert refresh["has_new_rank"] is True
    assert refresh["has_old_rank"] is False
    assert refresh["has_new_snippet"] is True
    assert refresh["has_new_evidence"] is True
    assert report["invariants"]["same_query_refresh_preserves_selection"] is True
    assert report["invariants"]["same_query_refresh_updates_rank_and_evidence"] is True
    assert report["invariants"]["same_query_refresh_has_source_link"] is True


def test_different_query_or_missing_decision_clears_and_hides_the_panel():
    report = _report()
    states = report["states"]
    assert states["other_query"]["selected"] is None
    assert states["other_query"]["visible"] is False
    assert states["other_query"]["display"] == "none"
    assert states["other_query"]["html_empty"] is True
    assert states["removed_decision"]["selected"] is None
    assert states["removed_decision"]["visible"] is False
    assert states["removed_decision"]["display"] == "none"
    assert states["removed_decision"]["html_empty"] is True
    assert states["no_selection"]["selected"] is None
    assert states["no_selection"]["visible"] is False
    assert states["no_selection"]["html_empty"] is True
    assert report["all_invariants"] is True


def test_refresh_is_display_only_and_keeps_map_geometry():
    report = _report()
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_discrimination_control_old_render_bundle_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(REFRESH_LINE) == 1, "refresh/hide branch is not the expected one"
    mutant = html.replace(REFRESH_LINE, OLD_BEHAVIOUR, 1)
    assert mutant != html
    mutant_path = tmp_path / "stale_detail_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    proc = _run(BUNDLE, mutant_path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    broken = json.loads(proc.stdout)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["same_query_refresh_preserves_selection"] is False
    assert broken["invariants"]["same_query_refresh_updates_rank_and_evidence"] is False
    assert broken["invariants"]["other_query_clears_and_hides"] is False
