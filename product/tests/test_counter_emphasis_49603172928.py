"""Counter-authority emphasis toggle on the query map (run 49603172928).

QUERY_MAP_MVP §9 requires a "toggle / emphasis for counter-authorities".  The
page had a counterFilter select that REMOVES non-matching rows, but no
non-destructive emphasis: a jurist could not make counter-authorities stand out
while keeping the surrounding structure visible as context.  The shipped page
now has #emphCounter, a native <button aria-pressed> that dims (never removes)
the non-counter points through the SAME draw() alpha path as cluster focus.

These tests execute the REAL shipped page through
``product/counter_emphasis_probe.js`` (dom_shim + canvas_probe's recording
context + the button's own click listener), not a predicate copy, and include
two discrimination controls that mutate out the dim branch and the click wiring
to prove the probe would catch a missing implementation.  Display state only:
no retrieval / legal-usefulness / frozen-bar / serve claim.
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
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_49603172928.json"

# Exact shipped lines kept here so the negative controls mutate the real
# implementation rather than a paraphrase (frozen-shape guards require count==1).
DIM_LINE = "    const isDim=focusDimmed(p)||emphDimmed(p);"
NO_EMPH_LINE = "    const isDim=focusDimmed(p);"
WIRING_LINE = 'if(emphBtn)emphBtn.addEventListener("click",toggleCounterEmphasis);'
DETACHED_LINE = 'if(emphBtn)emphBtn.addEventListener("click-detached",toggleCounterEmphasis);'
BUTTON_TOKEN = '<button id="emphCounter" type="button" aria-pressed="false"'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_emphasis_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_button_is_present_and_starts_unpressed():
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(BUTTON_TOKEN) == 1, "shipped page lacks the emphasis toggle markup"
    report = _probe(BUNDLE)
    assert report["button_present"] is True
    assert report["baseline"]["aria_pressed"] == "false"
    assert report["baseline"]["emphasis_active"] is False
    assert report["baseline"]["dimmed"] == 0
    assert report["baseline"]["full"] == report["n_decisions"]


def test_emphasis_dims_exactly_the_non_counter_rows_without_deleting_any():
    report = _probe(BUNDLE)
    assert report["n_counters"] >= 1
    em = report["emphasized"]
    assert em["fills"] == report["n_decisions"], "emphasis must never remove a point"
    assert em["full"] == report["n_counters"], em
    assert em["dimmed"] == report["n_decisions"] - report["n_counters"], em
    assert em["aria_pressed"] == "true"
    assert em["emphasis_active"] is True
    assert report["invariants"]["emphasis_dims_only_non_counters"] is True
    assert report["invariants"]["emphasis_never_deletes_a_point"] is True
    assert report["invariants"]["emphasis_turns_on"] is True


def test_toggle_off_restores_full_alpha_and_resets_on_new_bundle():
    report = _probe(BUNDLE)
    off = report["toggled_off"]
    assert off["emphasis_active"] is False
    assert off["aria_pressed"] == "false"
    assert off["dimmed"] == 0
    assert off["full"] == report["n_decisions"]
    new = report["new_bundle"]
    assert new["emphasis_active"] is False
    assert new["aria_pressed"] == "false"
    assert new["dimmed"] == 0
    assert new["full"] == report["n_decisions"]
    assert report["invariants"]["toggle_off_restores_full_alpha"] is True
    assert report["invariants"]["new_bundle_resets_emphasis"] is True


def test_emphasis_is_display_only_and_never_moves_the_map():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-counter-emphasis-probe/1"
    assert record["run_id"] == "49603172928"
    assert all(record["invariants"].values()), record["invariants"]
    assert record["all_invariants"] is True
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_counters"] == fresh["n_counters"]
    assert record["emphasized"] == fresh["emphasized"]
    assert record["baseline"] == fresh["baseline"]


def test_discrimination_control_without_the_dim_branch_is_detected(tmp_path):
    """If emphasis stops dimming, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DIM_LINE) == 1, "emphasis dim branch is not the expected one"
    mutant = html.replace(DIM_LINE, NO_EMPH_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_emphasis_dim_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["emphasized"]["dimmed"] == 0, broken
    assert broken["emphasized"]["full"] == broken["n_decisions"], broken
    assert broken["invariants"]["emphasis_dims_only_non_counters"] is False
    assert broken["all_invariants"] is False


def test_discrimination_control_without_click_wiring_is_detected(tmp_path):
    """If the button click is not wired, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(WIRING_LINE) == 1, "emphasis click wiring is not the expected one"
    mutant = html.replace(WIRING_LINE, DETACHED_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_emphasis_click_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["emphasized"]["emphasis_active"] is False
    assert broken["emphasized"]["aria_pressed"] == "false"
    assert broken["invariants"]["emphasis_turns_on"] is False
    assert broken["all_invariants"] is False


def test_shipped_page_contract_still_passes_with_the_emphasis_toggle():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    # non-vacuity: the contract must have executed the emphasis assertions
    assert "counter-authority emphasis toggle" in proc.stdout, proc.stdout
    assert "emphasis dims exactly the non-counter rows" in proc.stdout, proc.stdout
    assert "emphasis never removes a point" in proc.stdout, proc.stdout
