"""Counter-authority display/audit leg (run 52875883417).

QUERY_MAP_MVP §§6-9 require the counter-authority search, its verbatim evidence
and the uncertainty around a classification to stay inspectable.  The bundle
carries verbatim ``counter_evidence`` that can include upstream ``<mark>``
highlight tags, a numeric ``counter_uncertainty``, and — after the v68
rejection/incumbent leg — ``counter_evidence_unevidenced_reason`` on a
downgraded row.

Before this delta the page:

* displayed literal ``<mark>…</mark>`` markup in the counter card, the hover
  tooltip, the detail panel's "Élément contraire" paragraph, and the
  adversarial sidebar snippet (cycle 52431781119 had cleaned only local
  decision text);
* never displayed ``counter_uncertainty`` on an evidenced counter row and never
  named the v68 downgrade reason, so a downgraded row read as a generic
  "non étayée";
* silently sliced the counter sidebar at 20 rows and the detail relation list
  at 8, hiding the remainder without disclosure.

Shipped delta (``product/static/query.html``): ``counterEvidenceDisplay()``
strips ONLY ``<mark>`` tags for display; ``counterUncertainty()`` and
``counterUnevidencedReason()`` publish the uncertainty and downgrade reason on
cards, tooltip and detail; ``COUNTER_LIST_MAX`` / ``COUNTER_REL_LIST_MAX``
truncations are disclosed.  Raw bundle rows are never mutated.

Tests execute the REAL shipped page through
``product/counter_evidence_display_probe.js`` (dom_shim), on the synthetic
bundle, the fixture bundle, the committed four-question offline slice family
and a committed artifact, with four discrimination controls.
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
PROBE = PRODUCT / "counter_evidence_display_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SLICE_DIR = ROOT / "results" / "product" / "offline_slice"
FAMILY = [
    "40247189361-rent-default/rent-default.bundle.json",
    "40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
    "40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
    "40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
]
ARTIFACT = ROOT / "results" / "product" / "counter_evidence_display" / "CYCLE_52875883417.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_evidence_display_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
CLEAN_EVIDENCE = '  const ev=displayText(d&&d.counter_evidence!=null?d.counter_evidence:"").trim();'
RAW_EVIDENCE = '  const ev=String(d&&d.counter_evidence!=null?d.counter_evidence:"").trim();'
REASON_RETURN = '  return String(d.counter_evidence_unevidenced_reason||"").trim();'
EMPTY_REASON = '  return "";'
COUNTER_MAX = "const COUNTER_LIST_MAX=20;"
COUNTER_MAX_WIDE = "const COUNTER_LIST_MAX=99;"
REL_MAX = "const COUNTER_REL_LIST_MAX=8;"
REL_MAX_WIDE = "const COUNTER_REL_LIST_MAX=99;"


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_bundle_all_counter_display_invariants_hold():
    report = _probe()
    assert report["probe"] == "counter_evidence_display_probe/1"
    assert report["n_decisions"] == 34
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["n_counters"] == 23
    assert s["card_cards_rendered"] == 20
    assert s["card_truncation_disclosed"] is True
    assert s["relations_shown"] == 8
    assert s["relation_truncation_disclosed"] is True
    assert s["bundle_rows_identical"] is True
    assert s["geometry_identical"] is True


def test_fixture_bundle_counter_evidence_is_clean_and_uncertainty_shown():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["n_counters"] == 1
    assert real["n_markup_counters"] == 1
    assert real["n_uncertainty_counters"] == 1
    assert real["failures"] == []
    assert real["detail_markup_free"] is True
    assert real["bundle_rows_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_counter_rows_are_clean_and_reasons_disclosed(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    # The v68 downgrade reason must be visible wherever such a row exists.
    if real["n_reason_counters"]:
        assert real["reason_detail_disclosed"] is True
        assert real["reason_card_disclosed"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "counter_evidence_display_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_uncleaned_counter_evidence_is_detected(tmp_path):
    mutant = _mutant(tmp_path, CLEAN_EVIDENCE, RAW_EVIDENCE, "raw_evidence_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    inv = broken["invariants"]
    assert inv["counter_card_markup_cleaned"] is False
    assert inv["counter_detail_markup_cleaned"] is False
    assert inv["counter_tooltip_markup_cleaned"] is False
    assert broken["states"]["synthetic"]["card_markup_free"] is False


def test_discrimination_control_missing_downgrade_reason_is_detected(tmp_path):
    mutant = _mutant(tmp_path, REASON_RETURN, EMPTY_REASON, "no_reason_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["unevidenced_reason_disclosed"] is False
    assert broken["states"]["synthetic"]["card_has_reason"] is False


def test_discrimination_control_silent_counter_truncation_is_detected(tmp_path):
    mutant = _mutant(tmp_path, COUNTER_MAX, COUNTER_MAX_WIDE, "wide_counter_list_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["counter_list_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["card_cards_rendered"] == 23


def test_discrimination_control_silent_relation_truncation_is_detected(tmp_path):
    mutant = _mutant(tmp_path, REL_MAX, REL_MAX_WIDE, "wide_relation_list_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["relation_list_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["relations_shown"] == 10


def test_shipped_page_contract_covers_the_counter_display_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 99, proc.stdout
    assert "counter-authority card cleans <mark> markup for display" in proc.stdout
    assert "counter card publishes its uncertainty and the v68 downgrade reason" in proc.stdout
    assert "counter detail panel cleans evidence and publishes uncertainty" in proc.stdout
    assert "detail panel discloses truncated relations instead of hiding them" in proc.stdout
