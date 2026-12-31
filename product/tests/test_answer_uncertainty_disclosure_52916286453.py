"""Answer uncertainty disclosure: gap-contract measurement + completeness fills.

QUERY_MAP_MVP §8 requires a sourced answer that is honest about what the
retrieved corpus supports.  The server already writes two provenance records:
``answer_gap_contract`` (measured per-concept coverage of the retrieved set,
quoted decisions for the covered concepts, and the under-covered concept tokens
when the model declined to cite) and ``answer_coverage`` (verbatim source fills
the product appended for omitted material conditions, plus the elements it
could not fill).  Neither was visible on the shipped page: an extractive answer
referred to ``provenance.answer_gap_contract`` in prose, and a product-appended
fill was indistinguishable from the model's own statement.

Shipped delta (``product/static/query.html``, display only):

* ``renderAnswer()`` renders ``id="answerGapCoverage"`` only when
  ``answer_gap_contract.fired === true``: under-covered concept tokens with
  their measured row counts over the retrieved denominator, covered concepts
  with counts, the reason code, the measurement's claim ceiling, and every
  quoted decision as a link into the decision panel (an id absent from this
  bundle is disclosed as absent instead of rendering a dead link; quotes
  beyond the cap are disclosed);
* ``renderAnswer()`` renders ``id="answerCompleteness"`` only when
  ``answer_coverage`` carries at least one fill or unfilled element: what the
  product filled from cited sources (attributed to the product and linked to
  its source decision) and what remains unsupported;
* a bundle whose gap did not fire and whose coverage report has nothing to say
  renders neither card, and the reports are read without mutating the bundle.

Tests execute the REAL shipped page through
``product/answer_uncertainty_disclosure_probe.js`` (dom_shim) on synthetic
bundles, the fixture bundle, the real gap-fired gate bundle and the committed
four-question offline slice family, plus committed artifacts, the shared page
contract and five discrimination controls.
"""
from __future__ import annotations

import json
import re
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
PROBE = PRODUCT / "answer_uncertainty_disclosure_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
GAP_BUNDLE = (ROOT / "results" / "product" / "gate_packet" / "38838116453"
              / "questions" / "de-kapitalverletzung.bundle.json")
SLICE_DIR = ROOT / "results" / "product" / "offline_slice"
FAMILY = [
    "40247189361-rent-default/rent-default.bundle.json",
    "40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
    "40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
    "40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
]
COVERAGE_BUNDLE = SLICE_DIR / FAMILY[0]
ARTIFACT_DIR = (ROOT / "results" / "product" / "answer_uncertainty_disclosure")
ARTIFACTS = [
    ("CYCLE_52916286453.json", BUNDLE),
    ("CYCLE_52916286453_gap_fixture.json", GAP_BUNDLE),
    ("CYCLE_52916286453_coverage_fixture.json", COVERAGE_BUNDLE),
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/answer_uncertainty_disclosure_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate (each verified
# unique in the shipped page before this test asserts on it).
GAP_GATE = 'if(gap&&typeof gap==="object"&&gap.fired===true){'
GAP_GATE_MUTANT = 'if(gap&&typeof gap==="object"){'
COUNT_MAP = "+under.map(x=>'«'+esc(x)+'» ('+esc(countText(x))+')').join(\" · \")+'<br>';"
COUNT_MAP_MUTANT = "+under.map(x=>'«'+esc(x)+'»').join(\" · \")+'<br>';"
QUOTE_MAX = "const ANSWER_GAP_QUOTES_MAX=12;"
QUOTE_MAX_WIDE = "const ANSWER_GAP_QUOTES_MAX=99;"
PRODUCT_ATTRIBUTION = "' par le produit à partir de sources citées</b> (pas par le modèle) : '"
PRODUCT_ATTRIBUTION_MUTANT = "' complété automatiquement</b> : '"
UNFILLED_ELEMENT = "'<span class=\"pill amber\">'+esc(u.element??\"?\")+'</span>'"
UNFILLED_ELEMENT_MUTANT = "'<span class=\"pill amber\">?</span>'"


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT),
                          timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_uncertainty_disclosure_invariants_hold():
    report = _probe()
    assert report["probe"] == "answer_uncertainty_disclosure_probe/1"
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["failures"] == []
    assert s["gap_card_present"] is True
    assert s["gap_under_covered"] is True
    assert s["gap_covered"] is True
    assert s["gap_denominator_detail"] is True
    assert s["gap_reason"] is True and s["gap_claim_ceiling"] is True
    assert s["gap_quotes_listed"] is True
    assert s["gap_quotes_truncation"] is True
    assert s["gap_absent_quote"] is True
    assert s["gap_quote_link_opens_detail"] is True
    assert s["gap_bundle_identical"] is True
    assert s["coverage_card_present"] is True
    assert s["coverage_gap_card_absent"] is True
    assert s["coverage_fill"] is True and s["coverage_unfilled"] is True
    assert s["coverage_contract"] is True
    assert s["coverage_fill_link_opens_detail"] is True
    assert s["coverage_bundle_identical"] is True
    assert s["quiet_no_gap_card"] is True
    assert s["quiet_no_coverage_card"] is True
    assert s["quiet_no_claim"] is True
    assert s["malformed_threw"] is None
    assert s["malformed_no_literals"] is True
    assert s["malformed_no_false_gap_claim"] is True


def test_fixture_bundle_renders_no_uncertainty_card_when_reports_are_quiet():
    report = _probe(BUNDLE)
    assert report["failed_invariants"] == []
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["gap_fired"] is False
    assert real["coverage_applicable"] is False
    assert real["gap_card_present"] is False
    assert real["coverage_card_present"] is False
    assert real["bundle_identical"] is True
    assert real["skipped"] is not None


def test_real_gap_bundle_publishes_measured_under_coverage_and_quotes():
    if not GAP_BUNDLE.is_file():
        pytest.skip(f"gap fixture absent: {GAP_BUNDLE}")
    report = _probe(GAP_BUNDLE)
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["gap_fired"] is True
    assert real["gap_card_present"] is True
    assert real["missing_under_covered"] == []
    assert real["reason_published"] is True
    assert real["bundle_identical"] is True


def test_real_coverage_bundle_publishes_product_fills_and_links():
    if not COVERAGE_BUNDLE.is_file():
        pytest.skip(f"coverage fixture absent: {COVERAGE_BUNDLE}")
    report = _probe(COVERAGE_BUNDLE)
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["gap_fired"] is False
    assert real["coverage_applicable"] is True
    assert real["n_fills"] >= 1
    assert real["coverage_card_present"] is True
    assert real["missing_coverage_elements"] == []
    assert real["bundle_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_uncertainty_disclosure_holds(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["coverage_card_present"] is real["coverage_applicable"]
    assert real["gap_card_present"] is real["gap_fired"]
    assert real["missing_coverage_elements"] == []
    assert real["bundle_identical"] is True


@pytest.mark.parametrize("name,bundle", ARTIFACTS)
def test_committed_artifact_reproduces_the_probe(name, bundle):
    artifact = ARTIFACT_DIR / name
    assert artifact.is_file(), f"missing committed artifact: {artifact}"
    record = json.loads(artifact.read_text(encoding="utf-8"))
    fresh = _probe(bundle)
    assert record["probe"] == fresh["probe"]
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def test_shipped_page_contract_covers_the_uncertainty_disclosure():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 130, proc.stdout
    assert "answer panel publishes the fired answer_gap_contract measurement" in proc.stdout
    assert "measured under-covered concepts carry their row count and denominator" in proc.stdout
    assert "a product-appended fill is attributed to the product and linked to its source" in proc.stdout
    assert "a quiet bundle renders no uncertainty card and no uncovered claim" in proc.stdout
    assert "uncertainty disclosure reads the reports without mutating the bundle" in proc.stdout


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_unfired_gap_card_is_detected(tmp_path):
    mutant = _mutant(tmp_path, GAP_GATE, GAP_GATE_MUTANT,
                     "unfired_gap_claims_card_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["quiet_bundle_makes_no_uncertainty_claim"] is False
    assert broken["invariants"]["coverage_card_reports_fills_and_unfilled"] is False
    s = broken["states"]["synthetic"]
    assert s["quiet_no_gap_card"] is False
    assert s["coverage_gap_card_absent"] is False


def test_discrimination_control_under_coverage_without_counts_is_detected(tmp_path):
    mutant = _mutant(tmp_path, COUNT_MAP, COUNT_MAP_MUTANT,
                     "under_coverage_no_counts_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["gap_coverage_measurement_published"] is False
    assert broken["states"]["synthetic"]["gap_under_covered"] is False


def test_discrimination_control_silent_quote_truncation_is_detected(tmp_path):
    mutant = _mutant(tmp_path, QUOTE_MAX, QUOTE_MAX_WIDE,
                     "wide_gap_quotes_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["gap_quotes_disclosed_without_dead_link"] is False
    s = broken["states"]["synthetic"]
    assert s["gap_quotes_listed"] is False
    assert s["gap_quotes_truncation"] is False


def test_discrimination_control_unattributed_product_fill_is_detected(tmp_path):
    mutant = _mutant(tmp_path, PRODUCT_ATTRIBUTION, PRODUCT_ATTRIBUTION_MUTANT,
                     "unattributed_fill_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["coverage_card_reports_fills_and_unfilled"] is False
    assert broken["states"]["synthetic"]["coverage_fill"] is False


def test_discrimination_control_hidden_unfilled_element_is_detected(tmp_path):
    mutant = _mutant(tmp_path, UNFILLED_ELEMENT, UNFILLED_ELEMENT_MUTANT,
                     "hidden_unfilled_element_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["coverage_card_reports_fills_and_unfilled"] is False
    assert broken["states"]["synthetic"]["coverage_unfilled"] is False
