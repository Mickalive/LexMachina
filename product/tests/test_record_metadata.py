"""Record title/regeste are searchable from the map and visible in the detail panel.

QUERY_MAP_MVP §9 requires "search within current result set" and a "decision
detail panel".  The bundle carries each decision's own title and regeste, and
``contentState()`` already treats a regeste row as locally inspectable, yet the
shipped page searched only decision_id/court/docket/citation/snippet and the
detail panel rendered only the snippet.  A jurist typing a term from the
Regeste or title therefore got an empty map, and clicking a regeste row showed
no regeste.

The contract is asserted through ``product/record_metadata_probe.js`` against
the REAL page and the committed fixture bundle:

* a regeste-only term (absent from every legacy searchable field) and a
  title-only term both narrow the drawn pool to exactly the rows whose full
  record metadata contains them, target row included;
* the result count follows the filtered pool and says the filter is active;
* matching is case-insensitive, legacy fields still match, reset restores the
  full pool;
* the detail panel renders title and regeste escaped/verbatim alongside the
  snippet and source link;
* bundle geometry is byte-identical throughout (display/search state only).

Two discrimination controls rewrite the page to (a) the old bodyText() without
title/regeste and (b) an empty detail-metadata render, and the probe must fail
the corresponding invariants.  Display/search only: no retrieval, re-ranking,
legal-usefulness, frozen-bar or serve claim.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "record_metadata_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

NEW_BODY = (
    "function bodyText(d){return [d.decision_id,d.court,d.docket_number,"
    "d.title,d.regeste,d.snippet,"
    'Array.isArray(d.citation)?d.citation.join(" "):d.citation]'
    '.join(" ").toLowerCase()}'
)
OLD_BODY = (
    "function bodyText(d){return [d.decision_id,d.court,d.docket_number,"
    'd.snippet,Array.isArray(d.citation)?d.citation.join(" "):d.citation]'
    '.join(" ").toLowerCase()}'
)
DETAIL_RENDER_CALL = "    recordMetaHtml(d)+\n"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/record_metadata_probe.js unavailable",
)


def _run(bundle_path: Path = BUNDLE,
         html_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


def _report(bundle_path: Path = BUNDLE,
            html_path: Path | None = None) -> dict:
    proc = _run(bundle_path, html_path)
    data = json.loads(proc.stdout)
    return {"rc": proc.returncode, "report": data}


def test_real_page_searches_and_displays_record_metadata():
    out = _report()
    assert out["rc"] == 0, out["report"]
    report = out["report"]
    assert report["schema"] == "product-record-metadata-probe/1"
    assert report["all_invariants"] is True
    inv = report["invariants"]
    for name, value in inv.items():
        assert value is True, f"{name} failed on the shipped page"
    picks = report["picks"]
    assert picks["regeste_legacy_matches"] == 0
    assert picks["title_legacy_matches"] == 0
    assert picks["regeste_expected_matches"] >= 1
    assert picks["title_expected_matches"] >= 1
    assert report["geometry_identical"] is True


def test_filter_matches_recomputed_from_the_committed_bundle():
    report = _report()["report"]
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    decisions = bundle["decisions"]
    picks = report["picks"]

    def record_body(d):
        cite = " ".join(d["citation"]) if isinstance(d.get("citation"), list) else (d.get("citation") or "")
        return " ".join(str(d.get(k) or "") for k in (
            "decision_id", "court", "docket_number", "title", "regeste", "snippet")) + " " + cite

    for term_key, matches_key, state_key in (
        ("regeste_term", "regeste_expected_matches", "regeste_filtered"),
        ("title_term", "title_expected_matches", "title_filtered"),
    ):
        term = picks[term_key].lower()
        expected = sorted(d["decision_id"] for d in decisions
                          if term in record_body(d).lower())
        assert len(expected) == picks[matches_key]
        assert sorted(report["states"][state_key]["ptsIds"]) == expected
        assert picks[state_key.replace("_filtered", "_decision_id")] in expected
    assert sorted(report["states"]["reset"]["ptsIds"]) == sorted(
        d["decision_id"] for d in decisions)


def test_discrimination_control_old_filter_body_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(NEW_BODY) == 1, "bodyText() is not the expected one"
    mutant = html.replace(NEW_BODY, OLD_BODY, 1)
    assert mutant != html
    mutant_path = tmp_path / "legacy_filter_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _report(html_path=mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["regeste_term_filters_pool"] is False
    assert broken["invariants"]["title_term_filters_pool"] is False
    assert broken["invariants"]["detail_regeste_rendered"] is True


def test_discrimination_control_missing_detail_metadata_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DETAIL_RENDER_CALL) == 1, (
        "showDetail() recordMetaHtml call is not the expected one")
    mutant = html.replace(DETAIL_RENDER_CALL, "", 1)
    assert mutant != html
    mutant_path = tmp_path / "no_detail_metadata_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _report(html_path=mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["detail_regeste_rendered"] is False
    assert broken["invariants"]["detail_title_rendered"] is False
    assert broken["invariants"]["regeste_term_filters_pool"] is True
