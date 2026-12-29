"""Retrieval-provenance panel of the query-map slice (run 52479208911).

MVP §5 makes retrieval coverage the FIRST product metric, and the query bundle
already records exactly what was searched — every query variant (original,
lexicon expansion with the terms it added, language filters), every upstream
search with its returned/total counts, and the candidate / dedupe / language
summary.  Before this delta none of it was visible, so a jurist could not tell
a retrieval gap (the search ran, N results upstream) from a map or answer gap,
and could not see that the search really spanned FR/DE/IT.

Shipped delta (``product/static/query.html``):

* a ``#retrievalProvenance`` panel renders the searched variants, every
  upstream search with its returned/total counts (lower bounds disclosed as
  lower bounds), and the candidate / dedupe / language / source summary;
* absent provenance is stated as absent — no number is ever invented;
* capped lists disclose exactly how many rows they hide;
* display-only: the panel reads fields the bundle already carries, mutates
  nothing, and clears with the answer when a new query starts.

These tests execute the REAL shipped page through
``product/retrieval_provenance_probe.js`` (dom_shim), with two discrimination
controls that prove the probe catches a removed implementation.  Display-only
delta: no retrieval-quality, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "retrieval_provenance_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = (ROOT / "results" / "product" / "retrieval_provenance"
            / "CYCLE_52479208911.json")
SLICES = [
    ROOT / "results" / "product" / "offline_slice" / "20261212T010321Z"
    / "rent-default.bundle.json",
    ROOT / "results" / "product" / "offline_slice" / "20261025T204610Z"
    / "petty-theft-dismissal.bundle.json",
    ROOT / "results" / "product" / "offline_slice" / "20261025T204620Z"
    / "corporate-criminal-liability.bundle.json",
    ROOT / "results" / "product" / "offline_slice" / "20261025T204630Z"
    / "business-judgment-rule.bundle.json",
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/retrieval_provenance_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
RENDER_CALL = "renderContentCoverage();renderRetrievalProvenance();renderRelationChannel();"
RENDER_CALL_DETACHED = "renderContentCoverage();renderRelationChannel();"
RETRUNC_ESC = "if(s.length<=cap)return esc(s);"
RETRUNC_RAW = "if(s.length<=cap)return s;"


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


def test_real_bundle_panel_exposes_searched_variants_and_totals():
    report = _probe(BUNDLE)
    inv = report["invariants"]
    applicable = {k: v for k, v in inv.items() if v is not None}
    assert applicable, "the probe must assert something on the real bundle"
    assert all(applicable.values()), {k: v for k, v in applicable.items() if v is not True}
    # Measured, non-vacuous numbers from the shipped fixture bundle.
    assert report["n_variants"] == 5
    assert report["n_searches"] == 7
    assert report["states"]["variants"]["first_text_present"] is True
    assert report["states"]["searches"]["first_returned"] == 20
    assert report["states"]["searches"]["first_total"] == 770
    assert report["states"]["searches"]["lower_bound_disclosed"] is True
    assert report["states"]["candidates"]["n_candidates"] == 105
    assert report["states"]["candidates"]["languages"]["de"] == 55
    assert report["states"]["candidates"]["languages"]["fr"] == 20
    assert report["states"]["candidates"]["languages"]["it"] == 20
    assert report["states"]["mutation"]["provenance_unchanged"] is True


def test_cross_family_offline_slices_render_the_panel():
    """Fresh offline slices (different queries/languages) must show the panel."""
    for path in SLICES:
        assert path.is_file(), f"missing slice bundle: {path}"
        report = _probe(path)
        assert report["failed_invariants"] == [], (path, report["failed_invariants"])
        assert report["invariants"]["panel_renders"] is True, path
        assert report["invariants"]["honest_absent_provenance"] is True, path
        assert report["states"]["panel"]["chars"] > 200, path


def test_absent_hostile_and_capped_provenance_are_handled_honestly():
    """The probe's own synthetic controls run inside every measurement."""
    report = _probe(BUNDLE)
    inv = report["invariants"]
    assert inv["honest_absent_provenance"] is True
    assert inv["hostile_text_escaped"] is True
    assert inv["caps_disclosed"] is True
    assert inv["plain_variant_fallback"] is True
    absent = report["states"]["absent_provenance"]
    assert absent["no_invented_candidates"] is True
    assert absent["no_invented_searches"] is True
    hostile = report["states"]["hostile"]
    assert hostile["no_script_tag"] is True and hostile["script_escaped"] is True
    caps = report["states"]["caps"]
    assert caps["hidden_searches_disclosed"] is True
    assert caps["shown_searches"] == 20


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-retrieval-provenance-probe/1"
    assert record["run_id"] == "52479208911"
    assert record["direction_version"] == 68
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_variants"] == fresh["n_variants"]
    assert record["n_searches"] == fresh["n_searches"]
    assert record["states"] == fresh["states"]
    # The artifact names the exact bytes it was measured on.
    import hashlib
    digest = hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
    assert record["bundle_sha256"] == digest


def test_discrimination_control_without_the_render_call_is_detected(tmp_path):
    """If renderBundle stops calling the panel, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(RENDER_CALL) == 1, "render wiring is not the expected one"
    mutant = html.replace(RENDER_CALL, RENDER_CALL_DETACHED, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_retrieval_panel_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["panel_renders"] is False
    assert broken["invariants"]["honest_absent_provenance"] is False
    # The rest of the page still renders: the control isolates the panel call.
    assert broken["invariants"]["no_bundle_mutation"] is True


def test_discrimination_control_without_variant_escaping_is_detected(tmp_path):
    """If variant text is rendered unescaped, hostile provenance must surface."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(RETRUNC_ESC) == 1, "retrunc escape is not the expected one"
    mutant = html.replace(RETRUNC_ESC, RETRUNC_RAW, 1)
    assert mutant != html
    mutant_path = tmp_path / "unescaped_variant_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["hostile_text_escaped"] is False
    # Escaping is the only thing removed: the real-bundle panel still renders.
    assert broken["invariants"]["panel_renders"] is True
    assert broken["invariants"]["shows_query_variants"] is True


def test_shipped_page_contract_covers_the_retrieval_provenance_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    assert "boot exposes the retrieval provenance panel" in proc.stdout, proc.stdout
    assert "panel states how many query variants were searched" in proc.stdout, proc.stdout
    assert "panel lists upstream searches with returned/total counts" in proc.stdout, proc.stdout
    assert "panel discloses lower-bound upstream totals" in proc.stdout, proc.stdout
    assert "panel states the unique candidate count" in proc.stdout, proc.stdout
