"""Retrieval provenance & corpus identity display leg (run 53106669795, FAST-MVP).

QUERY_MAP_MVP §5 makes retrieval coverage the first product metric (DE/FR/IT
search, query expansion, citation expansion) and §3 requires cached,
source-tracked retrieval that fails gracefully.  Every ``query_result_bundle``
already carries ``query_variants``, ``provenance`` (mode, fixture_mode,
degraded, failures, cache_stats, adapter, base_url) and per-decision
``provenance`` / ``court_name`` / ``docket_number`` / ``legal_area`` — but the
shipped page rendered NONE of it: a jurist auditing recall could not see which
variants were searched, whether the map came from a live retrieval or an
offline fixture, whether retrieval degraded, or the DE/FR/IT language
distribution of the retrieved corpus; and opening a decision showed only the
short court code, not its docket/court/area or the retrieval path that surfaced
it.

Shipped delta (``product/static/query.html``):
* ``renderProvenance()`` renders ``#provenancePanel``: deduplicated,
  markup-cleaned, bounded query variants (long ones clipped at 180 chars, list
  capped at 6, both disclosed with the hidden remainder); retrieval mode with
  an explicit fixture/offline honesty note; cache hits/misses, adapter and
  base URL; a degraded warning with the recorded failures (bounded at 3 and
  disclosed); and the language distribution of the retrieved decisions;
* ``detailIdentityHtml()`` / ``detailProvenanceHtml()`` show court_name,
  docket_number, legal_area and the row's cleaned retrieval provenance inside
  the decision detail panel, omitting absent fields (never ``undefined``);
* ``#provenancePanel`` is silent when the bundle carries nothing to say.

Raw bundle rows, provenance and geometry are never mutated.  Tests execute the
REAL shipped page through ``product/retrieval_provenance_probe.js``
(dom_shim) on synthetic bundles, the fixture bundle, the committed
four-question offline slice family and a committed artifact, plus seven
discrimination controls.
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
PROBE = PRODUCT / "retrieval_provenance_probe.js"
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
ARTIFACT = ROOT / "results" / "product" / "retrieval_provenance" / "CYCLE_53106669795.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/retrieval_provenance_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
RAW_VARIANT_TEXT = (
    "    text=displayText(text).trim();\n    if(text)out.push(text);"
)
UNSAFE_VARIANT_TEXT = (
    "    text=String(text).trim();\n    if(text)out.push(text);"
)
DEDUP = "if(!seen.has(t)){seen.add(t);unique.push(t)}"
NO_DEDUP = "unique.push(t)"
VARIANT_CHARS = "const PROVENANCE_VARIANT_CHARS=180;"
VARIANT_CHARS_WIDE = "const PROVENANCE_VARIANT_CHARS=9999;"
VARIANT_MAX = "const PROVENANCE_VARIANT_MAX=6;"
VARIANT_MAX_WIDE = "const PROVENANCE_VARIANT_MAX=99;"
DEGRADED_GUARD = "if(p.degraded===true){"
DEGRADED_OFF = "if(false){"
FIXTURE_NOTE = "if(p.fixture_mode===true)bits.push("
FIXTURE_OFF = "if(false)bits.push("
LANG_GUARD = "if(langs.total){"
LANG_OFF = "if(false){"
DETAIL_PROV = (
    "    detailAnswerEvidenceHtml(d.decision_id)+\n    detailProvenanceHtml(d)+"
)
DETAIL_PROV_OFF = "    detailAnswerEvidenceHtml(d.decision_id)+"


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


def test_synthetic_bundle_all_provenance_invariants_hold():
    report = _probe()
    assert report["probe"] == "retrieval_provenance_probe/1"
    assert report["n_decisions"] == 6
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["n_variants_raw"] == 11
    assert s["n_variants_unique"] == 10
    assert s["rows_rendered"] == 6
    assert s["dedup_disclosed"] is True
    assert s["degraded_disclosed"] is True
    assert s["language_coverage_shown"] is True
    assert s["detail_provenance_shown_cleaned"] is True
    assert s["detail_absent_fields_not_fabricated"] is True
    assert s["bundle_rows_identical"] is True
    assert s["bundle_provenance_identical"] is True
    assert s["bundle_variants_identical"] is True
    assert s["geometry_identical"] is True
    assert report["states"]["fixtures"]["fixture_not_live"] is True
    assert report["states"]["empty"]["empty_panel_silent"] is True


def test_fixture_bundle_provenance_is_auditable_and_honest():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["n_decisions"] == 105
    assert real["n_variants_raw"] == 5
    assert real["n_variants_unique"] == 2
    assert real["failures"] == []
    assert real["markup_free"] is True
    assert real["mode_note_present"] is True
    assert real["language_line_present"] is True
    assert real["detail_provenance_present"] is True
    assert real["detail_identity_present"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_provenance_is_auditable(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["markup_free"] is True
    assert real["variant_line_present"] is True
    assert real["language_line_present"] is True
    assert real["mode_note_present"] is True
    assert real["detail_identity_present"] is True
    assert real["detail_provenance_present"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "retrieval_provenance_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def test_page_contract_carries_the_provenance_assertions():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], capture_output=True, text=True,
        cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "provenance panel lists deduplicated query variants with duplicate disclosure" in proc.stdout
    assert "provenance publishes the DE/FR/IT language distribution of the retrieved set" in proc.stdout
    assert "decision detail shows court name, docket, legal area and cleaned retrieval provenance" in proc.stdout
    assert "fixture bundle is honestly labelled as offline test data, never as live retrieval" in proc.stdout
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 109, proc.stdout


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_uncleaned_variant_markup_is_detected(tmp_path):
    mutant = _mutant(tmp_path, RAW_VARIANT_TEXT, UNSAFE_VARIANT_TEXT, "raw_variant_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_variants_markup_cleaned"] is False


def test_discrimination_control_missing_dedup_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DEDUP, NO_DEDUP, "nodedup_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_variants_dedup_disclosed"] is False


def test_discrimination_control_unbounded_variant_length_is_detected(tmp_path):
    mutant = _mutant(tmp_path, VARIANT_CHARS, VARIANT_CHARS_WIDE, "wide_variant_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_variant_length_disclosed"] is False


def test_discrimination_control_wide_variant_list_is_detected(tmp_path):
    mutant = _mutant(tmp_path, VARIANT_MAX, VARIANT_MAX_WIDE, "widemax_variant_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_variants_list_truncation_disclosed"] is False


def test_discrimination_control_removed_degraded_warning_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DEGRADED_GUARD, DEGRADED_OFF, "nodegraded_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_degraded_failures_disclosed"] is False


def test_discrimination_control_removed_fixture_honesty_is_detected(tmp_path):
    mutant = _mutant(tmp_path, FIXTURE_NOTE, FIXTURE_OFF, "nofixnote_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_fixture_honesty"] is False


def test_discrimination_control_removed_language_line_is_detected(tmp_path):
    mutant = _mutant(tmp_path, LANG_GUARD, LANG_OFF, "nolang_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["provenance_language_coverage_shown"] is False


def test_discrimination_control_removed_detail_provenance_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DETAIL_PROV, DETAIL_PROV_OFF, "nodetailprov_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["detail_provenance_shown_cleaned"] is False
