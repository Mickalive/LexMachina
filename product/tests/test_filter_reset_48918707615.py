"""In-result-set search, live result count, empty state and reset on the query map
(run 48918707615, direction v68, lane=product).

QUERY_MAP_MVP §9 requires "result count", "search within current result set" and
"reset / fit view".  Before this delta the text filter searched only a
decision's id/court/docket/snippet/citation, so a doctrine term that appears in
the REGESTE, court name, legal area or the verbatim counter evidence was
unfindable on the map even though the detail panel showed it after a click.
There was no live count of what the filters left on the map, no message when a
filter matched nothing, and no way to clear text + language + counter filters,
cluster focus, selection and keyboard focus in one action.

These tests execute the REAL shipped page through
``product/filter_reset_probe.js`` (dom_shim + a recording 2D context + the
page's own input/click/keydown wiring), not a predicate copy.  Two
discrimination controls mutate the real implementation — the legacy
snippet-only search text, and the reset wiring — and prove the probe catches a
regression.  Display state only: no retrieval / legal-usefulness / frozen-bar /
serve claim.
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
NODE = shutil.which("node")
PROBE = PRODUCT / "filter_reset_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

# The exact broadening this delta added, kept verbatim so the discrimination
# control mutates the shipped function rather than a paraphrase.
BROADENED_RETURN = (
    "return [d.decision_id,d.court,d.court_name,d.docket_number,d.title,d.regeste,\n"
    "    d.snippet,cit,d.legal_area,d.counter_status,d.counter_evidence,channels]"
)
LEGACY_RETURN = "return [d.decision_id,d.court,d.docket_number,d.snippet,cit]"
RESET_WIRING = 'document.getElementById("reset").addEventListener("click",resetView);'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/filter_reset_probe.js unavailable",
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


def _write_variant(tmp_path: Path, html: str) -> Path:
    path = tmp_path / "query_variant.html"
    path.write_text(html, encoding="utf-8")
    return path


def test_page_exposes_count_empty_state_and_reset_controls():
    html = PAGE.read_text(encoding="utf-8")
    assert 'id="resultCount"' in html and "aria-live" in html
    assert 'id="emptyState"' in html
    assert 'id="reset"' in html
    assert "Réinitialiser" in html


def test_regeste_only_term_is_searchable_and_count_and_empty_state_are_live():
    report = _probe(BUNDLE)
    inv = report["invariants"]

    # The term really is invisible to the LEGACY snippet-only text: this is what
    # makes the delta a fix rather than a no-op.
    assert report["states"]["regeste_term"]["legacy_hits"] == []
    assert len(report["states"]["regeste_term"]["regeste_only_rows"]) > 0

    assert inv["regeste_search_selects_rows"] is True
    assert inv["legacy_filter_would_have_missed"] is True
    assert inv["result_count_describes_drawn"] is True
    assert inv["no_match_shows_empty_state"] is True
    assert inv["empty_retrieval_has_distinct_message"] is True
    assert inv["reset_clears_all_filters"] is True
    assert inv["reset_clears_focus_and_selection"] is True
    assert inv["reset_restores_full_map"] is True
    assert inv["pre_reset_was_actually_modified"] is True
    assert inv["geometry_identical"] is True
    assert report["all_invariants"] is True


def test_discrimination_control_legacy_search_text_fails_regeste_leg(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert BROADENED_RETURN in html
    legacy_html = html.replace(BROADENED_RETURN, LEGACY_RETURN)
    assert legacy_html != html

    report = _probe(BUNDLE, _write_variant(tmp_path, legacy_html), expect_ok=False)
    assert report["invariants"]["regeste_search_selects_rows"] is False
    assert report["all_invariants"] is False
    # The rest of the map still works; only the broadening leg is caught.
    assert report["invariants"]["reset_restores_full_map"] is True


def test_discrimination_control_missing_reset_wiring_fails_reset_leg(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert RESET_WIRING in html
    unwired = html.replace(RESET_WIRING, "/* reset wiring removed by control */")
    assert unwired != html

    report = _probe(BUNDLE, _write_variant(tmp_path, unwired), expect_ok=False)
    assert report["invariants"]["reset_clears_all_filters"] is False
    assert report["invariants"]["reset_restores_full_map"] is False
    assert report["all_invariants"] is False
    # Search/count legs are independent of the reset wiring.
    assert report["invariants"]["regeste_search_selects_rows"] is True
