"""Counter-authority emphasis toggle on the query map (direction v68, FAST-MVP).

QUERY_MAP_MVP §9 requires "toggle / emphasis for counter-authorities", §6
requires contrary/limiting authority to stay visible even when out of the top
ranked results, and §7 requires counter-authorities to be visually discoverable.
The old 'Contre-autorités' select isolated counter rows by HIDING every other
point, destroying the branch context the map exists to show.  The shipped page
adds a native toggle that dims (never removes) non-counter points to the
accepted FOCUS_DIM_ALPHA, publishes the ranks of the emphasized rows over the
drawn set, composes with cluster focus, and discloses sidebar truncation.

These tests execute the REAL page through ``product/counter_emphasis_probe.js``
(dom_shim + canvas_probe's recording context), not a predicate copy, and include
discrimination controls that mutate out the dim branch and the click wiring.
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
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_52534765952.json"

DIM_EXPR = "    const isDim=focusDimmed(p)||counterEmphasisDimmed(p);"
NO_COUNTER_DIM_EXPR = "    const isDim=focusDimmed(p);"
CLICK_WIRING = 'document.getElementById("counterEmphasis").addEventListener("click",toggleCounterEmphasis);'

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


def _synthetic_bundle(n_rows: int, n_counter: int, tmp_path: Path) -> Path:
    base = json.loads(BUNDLE.read_text(encoding="utf-8"))
    rows = []
    for i in range(n_rows):
        r = dict(base["decisions"][i % len(base["decisions"])])
        r["decision_id"] = f"synth_ce_{i}"
        r["x"] = -0.9 + 1.8 * (i / max(1, n_rows - 1))
        r["y"] = 0.0
        r["cluster_id"] = i % 2
        r["rank"] = i + 1
        r["counter_status"] = "candidate-limiting" if i < n_counter else "none"
        r["counter_evidence"] = "verbatim synthetic evidence" if i < n_counter else ""
        r["counter_evidence_verified"] = True if i < n_counter else False
        rows.append(r)
    base["decisions"] = rows
    base["clusters"] = [
        {"cluster_id": 0, "label": "cluster 0", "size": sum(1 for r in rows if r["cluster_id"] == 0)},
        {"cluster_id": 1, "label": "cluster 1", "size": sum(1 for r in rows if r["cluster_id"] == 1)},
    ]
    base["relations"] = []
    out = tmp_path / "synthetic_counter_emphasis.bundle.json"
    out.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
    return out


def test_emphasis_dims_exactly_non_counter_rows_without_deleting_any():
    report = _probe(BUNDLE)
    assert report["n_counter"] > 0, report
    e = report["emphasized"]
    assert e["fills"] == report["n_decisions"], e
    assert e["dimmed"] == report["n_decisions"] - report["n_counter"], e
    assert e["full"] == report["n_counter"], e
    assert report["invariants"]["emphasis_dims_exactly_non_counter_rows"] is True


def test_emphasis_publishes_pressed_state_and_rank_context():
    report = _probe(BUNDLE)
    e = report["emphasized"]
    assert e["active"] is True and e["aria_pressed"] == "true", e
    assert "rangs " in e["note"] and "sur " + str(report["n_decisions"]) + " décisions affichées" in e["note"], e
    assert report["cleared"]["active"] is False
    assert report["cleared"]["aria_pressed"] == "false"
    assert report["cleared"]["note"] == ""
    assert report["invariants"]["toggle_clears_emphasis"] is True


def test_emphasis_composes_with_cluster_focus_and_filtered_subset():
    report = _probe(BUNDLE)
    assert report["composed"] is not None, report
    assert report["composed"]["expected_full"] > 0, report["composed"]
    assert report["invariants"]["composes_with_cluster_focus"] is True
    assert report["invariants"]["filtered_disclosure_scopes_to_drawn_rows"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_new_bundle_resets_emphasis_and_bundle_rows_never_mutate():
    report = _probe(BUNDLE)
    assert report["before_reset"]["active"] is True
    assert report["after_reset"]["active"] is False
    assert report["invariants"]["new_bundle_resets_emphasis"] is True
    assert report["geometry_identical"] is True


def test_synthetic_22_counter_bundle_discloses_sidebar_truncation(tmp_path):
    """Truncation disclosure is vacuous on a 1-counter fixture; this exercises it."""
    p = _synthetic_bundle(30, 22, tmp_path)
    report = _probe(p)
    assert report["n_counter"] == 22, report
    assert report["truncation"]["truncated_rows"] == 2, report["truncation"]
    assert report["truncation"]["disclosure_present"] is True, report["truncation"]
    assert report["emphasized"]["dimmed"] == 8 and report["emphasized"]["full"] == 22
    assert report["all_invariants"] is True, report["invariants"]


def test_synthetic_empty_counter_bundle_states_zero_without_false_claim(tmp_path):
    p = _synthetic_bundle(12, 0, tmp_path)
    report = _probe(p)
    assert report["n_counter"] == 0
    assert "Aucune contre-autorité qualifiée" in report["emphasized"]["note"]
    assert report["emphasized"]["dimmed"] == 12
    assert report["all_invariants"] is True, report["invariants"]


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-counter-emphasis-probe/1"
    assert record["run_id"] == "CYCLE_52534765952"
    assert record["all_invariants"] is True, record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["emphasized"]["dimmed"] == fresh["emphasized"]["dimmed"]
    assert record["emphasized"]["full"] == fresh["emphasized"]["full"]
    assert record["emphasized"]["note"] == fresh["emphasized"]["note"]
    assert record["geometry_identical"] is True


def test_discrimination_control_without_the_counter_dim_branch_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DIM_EXPR) == 1, "counter-emphasis dim branch is not the expected one"
    mutant = html.replace(DIM_EXPR, NO_COUNTER_DIM_EXPR, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_counter_dim_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["emphasized"]["dimmed"] == 0, broken
    assert broken["emphasized"]["full"] == broken["n_decisions"], broken
    assert broken["invariants"]["emphasis_dims_exactly_non_counter_rows"] is False
    assert broken["all_invariants"] is False


def test_discrimination_control_without_the_click_wiring_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(CLICK_WIRING) == 1, "counter-emphasis click wiring is not the expected one"
    mutant = html.replace(CLICK_WIRING, "/* click wiring removed */", 1)
    assert mutant != html
    mutant_path = tmp_path / "unwired_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["emphasized"]["active"] is False, broken
    assert broken["invariants"]["emphasis_publishes_pressed_and_ranks"] is False
    assert broken["all_invariants"] is False


def test_shipped_page_contract_still_passes_with_counter_emphasis():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    assert "emphasis toggle switches on" in proc.stdout, proc.stdout
    assert "discloses counter authorities hidden past its 20-row cap" in proc.stdout, proc.stdout
