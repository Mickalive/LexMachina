"""Point-hover evidence preview on the query map (direction v68, FAST-MVP).

MVP §8/§9 require the user to inspect a decision.  Before this delta the map
revealed a point's rank / court / counter evidence only after a click into the
side panel.  Hovering a point now shows the decision identity, rank, cluster and
the verbatim counter evidence (or snippet) in place, so the jurist can audit the
map before committing to a panel.

These tests execute the REAL shipped page through
``product/point_hover_probe.js`` (dom_shim + the page's own mousemove wiring and
``dispatchEvent``), not a predicate copy.  A discrimination control removes the
hit test to prove the probe would catch a missing implementation.  Display state
only: no retrieval / legal-usefulness / frozen-bar / serve claim.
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
PROBE = PRODUCT / "point_hover_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "point_hover" / "CYCLE_48791442480.json"

# The exact hit-test call in the shipped mousemove handler.  Kept here so the
# negative control mutates the real implementation rather than a paraphrase.
HIT_LINE = "  const p=pointAt(e.clientX-r.left,e.clientY-r.top);"
NO_HIT_LINE = "  const p=null;"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/point_hover_probe.js unavailable",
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


def test_no_card_is_shown_before_a_hover():
    report = _probe(BUNDLE)
    assert report["states"]["baseline"]["visible"] is False
    assert report["invariants"]["no_card_without_hover"] is True


def test_hovering_a_point_reveals_it_and_its_counter_evidence():
    report = _probe(BUNDLE)
    counter = report["states"]["over_counter"]
    assert counter["visible"] is True
    assert counter["decision_id"] == report["picks"]["counter"]
    assert counter["has_id"] is True
    assert "Élément contraire" in counter["html"]
    assert "rang " in counter["html"]
    assert report["invariants"]["counter_evidence_previewed"] is True
    assert report["invariants"]["rank_and_cluster_previewed"] is True


def test_plain_point_previews_its_snippet():
    report = _probe(BUNDLE)
    plain = report["states"]["over_plain"]
    assert plain["visible"] is True
    assert plain["has_snippet"] is True
    assert report["invariants"]["plain_snippet_previewed"] is True


def test_empty_space_and_mouseleave_hide_the_card():
    report = _probe(BUNDLE)
    assert report["states"]["empty"]["visible"] is False
    assert report["states"]["mouseleave"]["visible"] is False
    assert report["invariants"]["empty_space_hides"] is True
    assert report["invariants"]["mouseleave_hides"] is True


def test_new_bundle_clears_the_card():
    report = _probe(BUNDLE)
    assert report["states"]["new_bundle"]["visible"] is False
    assert report["invariants"]["new_bundle_hides"] is True


def test_hover_is_display_only_and_never_moves_the_map():
    report = _probe(BUNDLE)
    assert report["geometry_identical"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-point-hover-probe/1"
    assert record["run_id"] == "48791442480"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["picks"] == fresh["picks"]
    assert record["n_decisions"] == fresh["n_decisions"]
    # The committed artifact records the card as it was when this leg shipped
    # (cycle 48791442480): literal <mark> markup and no uncertainty pill.
    # Cycle 52875883417 deliberately cleans that markup for display and
    # publishes counter_uncertainty.  Preserve the historical artifact and
    # reconcile exactly that display-only delta instead of overwriting it.
    historical = record["states"]["over_counter"]["html"]
    current = fresh["states"]["over_counter"]["html"]
    assert "&lt;mark&gt;" in historical, "historical artifact was overwritten"
    assert "&lt;mark&gt;" not in current and "<mark" not in current
    assert '<span class="pill">incertitude 0.2</span>' in current
    historical_cleaned = (
        historical
        .replace("&lt;mark&gt;", "")
        .replace("&lt;/mark&gt;", "")
    )
    current_core = current.replace('<span class="pill">incertitude 0.2</span>', "")
    # Cycle 53078438680 bounds a long tooltip cluster label with an ellipsis.
    # This fixture point's label exceeds 60 chars, so reconcile exactly that
    # display-only delta instead of overwriting the historical artifact.
    assert "mietvertrag, kündigung, kündigungsschutz, locazione, contrat</span>" in historical_cleaned
    assert "mietvertrag, kündigung, kündigungsschutz, locazione, contrat…</span>" in current_core
    current_core = current_core.replace(
        "mietvertrag, kündigung, kündigungsschutz, locazione, contrat…",
        "mietvertrag, kündigung, kündigungsschutz, locazione, contrat",
    )
    assert historical_cleaned == current_core


def test_discrimination_control_without_the_hit_test_is_detected(tmp_path):
    """If the mousemove hit test is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(HIT_LINE) == 1, "hover hit-test branch is not the expected one"
    mutant = html.replace(HIT_LINE, NO_HIT_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_hover_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["states"]["over_counter"]["visible"] is False
    assert broken["invariants"]["hover_reveals_decision"] is False
    assert broken["invariants"]["counter_evidence_previewed"] is False


def test_shipped_page_contract_still_passes():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
