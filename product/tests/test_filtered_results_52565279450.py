"""Filtered-results reading order on the query map (run 52565279450).

MVP §9 requires "search within current result set" and a decision detail panel.
A map filter narrows the points, but overlapping points and off-view clusters
leave the filtered subset with no reading order and no way to enumerate which
decisions matched.  The shipped page now renders a "Résultats filtrés" list
while any filter (text / counter / language) is active: exactly the rows
surviving the active filter, sorted by retrieval rank then decision_id, with
the same status marks as the map, each row a direct link into the decision
detail panel, an explicit N / total count, a clear-filters button, and an
omission disclosure when the list cap truncates matches.

These tests execute the REAL shipped page through
``product/filtered_results_probe.js`` (dom_shim) and drive the page's own
``renderBundle()`` / ``applyMapFilters()`` / ``openFilteredResult()`` /
``clearMapFilters()`` wiring, including an oversized synthetic bundle and a
discrimination control that removes the render call.  Display-only delta: no
retrieval, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "filtered_results_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "filtered_results" / "CYCLE_52565279450.json"

WIRING = "function applyMapFilters(){renderFilteredResults();draw();}"
MUTANT = "function applyMapFilters(){draw();}"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/filtered_results_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _synthetic_bundle(n_decisions: int = 70) -> dict:
    decisions = []
    for i in range(n_decisions):
        decisions.append({
            "decision_id": f"syn-f{i:03d}",
            "court": "c", "language": "fr", "decision_date": "2024-01-01",
            "rank": n_decisions - i,
            "cluster_id": 0, "x": (i % 10) * 0.05, "y": (i // 10) * 0.05,
            "counter_status": "candidate-limiting" if i % 7 == 0 else "none",
            "counter_evidence": "preuve" if i % 7 == 0 else "",
            "counter_evidence_verified": i % 7 == 0,
            "snippet": "eee texte synthétique", "provenance": {},
            "is_outlier": i % 11 == 0,
        })
    return {
        "query": "synthétique",
        "decisions": decisions,
        "clusters": [{"cluster_id": 0, "size": n_decisions, "label": "cluster synthétique",
                      "member_ids": [d["decision_id"] for d in decisions[:50]]}],
        "relations": [],
        "provenance": {},
    }


def test_filtered_results_invariants_on_the_real_fixture_bundle():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["n_decisions"] == 105
    assert report["list_cap"] == 60
    assert report["lang_scenario"]["rendered_count"] == report["lang_scenario"]["expected_count"]
    assert report["text_scenario"]["rendered_count"] == 1
    assert report["detail"]["opened"] is True
    assert report["detail"]["panel_contains_id"] is True
    assert report["cap_disclosure"]["exercised"] is True
    assert report["cap_disclosure"]["shown_count"] == 60
    assert report["cap_disclosure"]["omission_disclosed"] is True


def test_oversized_synthetic_result_set_discloses_the_list_cap(tmp_path):
    path = tmp_path / "oversized.bundle.json"
    path.write_text(json.dumps(_synthetic_bundle(70)), encoding="utf-8")
    report = _probe(path)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["cap_disclosure"]["exercised"] is True
    assert report["cap_disclosure"]["expected_count"] == 70
    assert report["cap_disclosure"]["shown_count"] == 60
    assert report["cap_disclosure"]["omission_disclosed"] is True
    assert report["lang_scenario"]["expected_count"] == 70
    assert report["lang_scenario"]["rendered_count"] == 60


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-filtered-results-probe/1"
    assert record["run_id"] == "52565279450"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["detail"] == fresh["detail"]


def test_discrimination_control_without_the_render_call_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(WIRING) == 1, "filtered-results wiring is not the expected one"
    mutant = html.replace(WIRING, MUTANT, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_filtered_results_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")
    broken = _probe(BUNDLE, mutant_path)
    assert broken["invariants"]["lang_filter_renders_exact_rows"] is False
    assert broken["invariants"]["counter_filter_renders_exact_rows"] is False
    assert broken["invariants"]["text_filter_renders_exact_rows"] is False
    # Display geometry remains untouched by the control.
    assert broken["invariants"]["geometry_identical"] is True


def test_shipped_page_contract_covers_the_filtered_results_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    assert "filtered results panel lists exactly the rows surviving the active filter" in proc.stdout
    assert "filtered result rows are clickable decision links" in proc.stdout
    assert "clearing filters hides the filtered list and restores the full map" in proc.stdout
