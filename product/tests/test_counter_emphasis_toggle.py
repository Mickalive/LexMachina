"""Counter-authority emphasis toggle on the query map (direction v68, FAST-MVP).

MVP §7 requires counter-authorities to be visually discoverable and §9
requires a "toggle / emphasis for counter-authorities".  Before this delta
the page offered only the counter FILTER, which hides every non-counter
point and destroys the map structure.  The shipped toolbar now carries an
emphasis toggle: counter rows (evidenced or explicitly unevidenced-but-kept)
stay at full intensity, every other point is dimmed but still painted.

These tests execute the REAL shipped page through
``product/counter_emphasis_probe.js`` (dom_shim + the page's own button click
wiring + canvas recording), not a predicate copy.  Expected counts come from
the page's own ``counterEmphasisCounts()``.  A discrimination control removes
the predicate's return to prove the probe would catch a missing
implementation.  Display state only: no retrieval / legal-usefulness /
frozen-bar / serve claim, and emphasis asserts no legal qualification — the
status line publishes the evidenced/unevidenced split alongside the count.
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
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_48863125267.json"

# The exact predicate return in the shipped counterDimmed().  Kept here so
# the negative control mutates the real implementation rather than a paraphrase.
PREDICATE_LINE = "  return !isCounter(d);"
NO_DIM_LINE = "  return false;"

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
        # A deliberately broken page is expected to report non-green invariants
        # (the probe exits 1); it must still emit parseable JSON, never crash.
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_baseline_paints_everything_at_full_intensity():
    report = _probe(BUNDLE)
    assert report["baseline"]["dimmed"] == 0
    assert report["baseline"]["full"] == report["n_decisions"]
    assert report["baseline"]["pressed"] == "false"
    assert report["invariants"]["baseline_nothing_dimmed"] is True


def test_emphasis_dims_exactly_the_non_counter_rows():
    report = _probe(BUNDLE)
    on = report["on"]
    assert on["active"] is True
    assert on["full"] == report["counts"]["counters"]
    assert on["dimmed"] == report["n_decisions"] - report["counts"]["counters"]
    assert report["invariants"]["emphasis_dims_exactly_the_non_counters"] is True


def test_emphasis_never_removes_a_point():
    """Emphasis is not the filter: every decision is still painted."""
    report = _probe(BUNDLE)
    assert report["on"]["fills"] == report["n_decisions"]
    assert report["invariants"]["emphasis_never_removes_a_point"] is True


def test_emphasis_discloses_counts_with_evidenced_split():
    report = _probe(BUNDLE)
    html = report["on"]["status_html"]
    assert "Contre-autorités en avant" in html
    assert str(report["counts"]["counters"]) in html
    assert str(report["counts"]["shown"]) in html
    assert "étayée" in html
    assert report["invariants"]["emphasis_discloses_counts"] is True
    assert report["invariants"]["emphasis_button_publishes_pressed"] is True


def test_toggle_off_and_new_bundle_restore_full_alpha():
    report = _probe(BUNDLE)
    assert report["off"]["dimmed"] == 0
    assert report["off"]["full"] == report["n_decisions"]
    assert report["invariants"]["toggle_off_restores_full_alpha"] is True
    assert report["invariants"]["new_bundle_resets_emphasis"] is True


def test_emphasis_composes_with_cluster_focus_by_intersection():
    report = _probe(BUNDLE)
    composed = report["composed"]
    assert composed is not None
    # Full intensity only for a counter inside the focused cluster.
    assert composed["full"] == composed["fills"] - composed["dimmed"]
    assert report["invariants"][
        "emphasis_composes_with_cluster_focus_by_intersection"
    ] is True


def test_emphasis_is_display_only_and_never_moves_the_map():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-counter-emphasis-probe/1"
    assert record["run_id"] == "48863125267"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["counts"] == fresh["counts"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["on"]["status_html"] == fresh["on"]["status_html"]


def test_discrimination_control_without_the_predicate_is_detected(tmp_path):
    """If counterDimmed stops dimming, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(PREDICATE_LINE) == 1, "counterDimmed return is not the expected one"
    mutant = html.replace(PREDICATE_LINE, NO_DIM_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_emphasis_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["on"]["dimmed"] == 0
    assert broken["invariants"]["emphasis_dims_exactly_the_non_counters"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
