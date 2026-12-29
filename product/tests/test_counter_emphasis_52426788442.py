"""Counter-authority emphasis on the query map (run 52426788442).

MVP §7/§9 require contrary / limiting authority to be visually discoverable
without hiding the jurisprudential structure that gives those authorities
meaning.  Until this delta the map's only counter affordance was the
``counterFilter`` select, which REMOVES every non-counter point from the map.

The shipped page now has a native ``#counterEmphasis`` toggle that dims
non-counter points at FOCUS_DIM_ALPHA while keeping every point drawn, so the
cluster and outlier context around a counter row stays visible.  Qualification
is untouched: ``isCounter`` / ``counterEvidenced`` remain the exclusive product
of the accepted emission path, and emphasis discloses evidenced vs unevidenced
rows instead of manufacturing a legal label.

These tests execute the REAL shipped page through
``product/counter_emphasis_probe.js`` (dom_shim + a recording 2D context + the
page's own button wiring), plus two discrimination controls that remove the
wiring and the dim predicate.  Display state only: no retrieval,
legal-usefulness, frozen-bar or serve claim.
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
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_52426788442.json"

# Exact tokens in the shipped page, kept so the negative controls mutate the
# real implementation rather than a paraphrase.
CLICK_WIRING = 'document.getElementById("counterEmphasis").addEventListener("click",toggleCounterEmphasis);'
DETACHED_WIRING = 'document.getElementById("counterEmphasis").addEventListener("click-detached",toggleCounterEmphasis);'
DIM_PREDICATE = "function emphasisDimmed(d){return EMPHASIS_COUNTER&&!isCounter(d)}"
NO_DIM_PREDICATE = "function emphasisDimmed(d){return false}"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_emphasis_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_every_emphasis_invariant_holds_on_the_real_fixture_bundle():
    report = _probe(BUNDLE)
    assert report["all_invariants"] is True, report["invariants"]
    assert report["n_decisions"] == 105
    assert report["n_counter_rows"] >= 1 and report["n_context_rows"] >= 1


def test_the_toggle_is_native_keyboard_accessible_and_documented():
    report = _probe(BUNDLE)
    assert report["invariants"]["focusable_toggle_and_legend"] is True
    html = PAGE.read_text(encoding="utf-8")
    assert html.count('<button id="counterEmphasis" type="button" aria-pressed="false"') == 1
    assert "Mettre en évidence" in html and "sans le masquer" in html


def test_draw_keeps_counter_rows_full_contrast_and_dims_context_not_hidden():
    report = _probe(BUNDLE)
    base = report["states"]["baseline"]
    on = report["states"]["on"]
    assert on["pressed"] == "true" and on["emphasis_active"] is True
    assert on["n_points"] == base["n_points"] == on["n_fills"] == base["n_fills"]
    for row in base["rows"]:
        live = next(r for r in on["rows"] if r["id"] == row["id"])
        if row["counter"]:
            assert live["fill_alpha"] == row["fill_alpha"] > 0.12
        else:
            assert abs(live["fill_alpha"] - 0.12) < 1e-9
            assert live["fill_style"] == row["fill_style"]
    assert report["invariants"]["counter_rows_stay_full_contrast"] is True
    assert report["invariants"]["context_is_dimmed_not_hidden"] is True


def test_contract_contours_and_status_disclosure_survive_emphasis():
    report = _probe(BUNDLE)
    assert report["invariants"]["contract_contours_preserved"] is True
    assert report["states"]["on"]["strokes"] == report["states"]["baseline"]["strokes"]
    assert report["invariants"]["status_discloses_counts"] is True
    assert report["states"]["on"]["status"].count("contexte atténué, pas masqué") == 1


def test_toggle_off_new_bundle_and_cluster_focus_compose_cleanly():
    report = _probe(BUNDLE)
    assert report["invariants"]["toggle_off_restores_contrast"] is True
    assert report["invariants"]["new_bundle_resets_emphasis"] is True
    assert report["invariants"]["cluster_focus_composes"] is True
    assert report["invariants"]["geometry_identical"] is True
    assert report["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-counter-emphasis-probe/1"
    assert record["run_id"] == "52426788442"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_counter_rows"] == fresh["n_counter_rows"]
    assert record["states"]["on"]["pressed"] == fresh["states"]["on"]["pressed"]
    assert record["states"]["on"]["status"] == fresh["states"]["on"]["status"]


def test_discrimination_control_without_click_wiring_is_detected(tmp_path):
    """Removing the button wiring must turn the probe red, not leave a green facade."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(CLICK_WIRING) == 1, "click wiring is not the expected one"
    mutant_path = tmp_path / "unwired_query.html"
    mutant_path.write_text(html.replace(CLICK_WIRING, DETACHED_WIRING, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["counter_rows_stay_full_contrast"] is False
    assert broken["invariants"]["context_is_dimmed_not_hidden"] is False
    # The control isolates the button wiring only: the markup and geometry stay.
    assert broken["invariants"]["focusable_toggle_and_legend"] is True
    assert broken["invariants"]["geometry_identical"] is True


def test_discrimination_control_without_dim_predicate_is_detected(tmp_path):
    """A no-op dim predicate must be caught by the painted alpha, not by markup."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DIM_PREDICATE) == 1, "dim predicate is not the expected one"
    mutant_path = tmp_path / "no_dim_query.html"
    mutant_path.write_text(html.replace(DIM_PREDICATE, NO_DIM_PREDICATE, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["all_invariants"] is False
    assert broken["invariants"]["context_is_dimmed_not_hidden"] is False


def test_shipped_page_contract_still_passes_with_the_emphasis_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # INTEGRATION COUNT (operational-resume run 52435642216): this cycle's own
    # page contract was "PASS 86 assertions" on its base (81 baseline + 5 from
    # the emphasis leg).  The lane record it was written against was superseded
    # in parallel by cycle 52431781119 (+4 detail-evidence assertions), and this
    # resume integrates BOTH legs on one page, so the shipped contract is now
    # 81 + 5 + 4 = 90.  The pin stays EXACT (never a range): a dropped
    # assertion anywhere still fails here.
    assert "PASS 90 assertions" in proc.stdout, proc.stdout
    assert "emphasis keeps every point drawn" in proc.stdout, proc.stdout
    assert "a new bundle resets counter emphasis" in proc.stdout, proc.stdout
