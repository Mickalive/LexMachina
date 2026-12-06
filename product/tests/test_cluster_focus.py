"""Cluster-focus interaction on the query map (direction v68, FAST-MVP).

The cluster list used to be inert caption text.  The MVP §7 cluster label is the
sentence a jurist reads to decide whether a group is the branch they care about,
so it must be actionable.  The shipped page renders each cluster as a native
``<button>`` that focuses that branch on the SAME map: geometry, cluster ids and
the bundle are unchanged, the focused cluster paints at its normal alpha and
every other point is dimmed (never removed) so an unselected counter-authority
stays visible as context.

These tests execute the REAL page through ``product/cluster_focus_probe.js``
(``dom_shim`` + ``canvas_probe``'s recording context), not a predicate copy, and
include a discrimination control that mutates out the dim branch to prove the
probe would catch a missing implementation.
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
PROBE = PRODUCT / "cluster_focus_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "cluster_focus" / "CYCLE_47627550928.json"

DIM_LINE = "    ctx.globalAlpha=isDim?FOCUS_DIM_ALPHA:(p.is_outlier?.48:.88);"
NO_DIM_LINE = "    ctx.globalAlpha=p.is_outlier?.48:.88;"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/cluster_focus_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_focus_dims_exactly_the_other_rows_without_deleting_any():
    report = _probe(BUNDLE)
    assert report["focus_cluster_id"] is not None, report
    focused = report["focused"]
    assert focused["fills"] == report["n_decisions"], report
    assert focused["members"] > 0
    assert focused["full"] == focused["members"], report
    assert focused["dimmed"] == report["n_decisions"] - focused["members"], report
    assert report["invariants"]["focus_dims_exactly_the_other_rows"] is True
    assert report["invariants"]["focus_never_deletes_a_point"] is True


def test_focus_publishes_one_pressed_card_and_a_clear_control():
    report = _probe(BUNDLE)
    focused = report["focused"]
    assert focused["metalist_aria_true"] == 1, focused
    assert focused["metalist_aria_false"] == report["n_clusters"] - 1, focused
    assert focused["has_clear_control"] is True
    assert focused["has_selected_marker"] is True
    assert report["invariants"]["one_pressed_card"] is True
    assert report["invariants"]["clear_control_present"] is True


def test_toggle_clears_focus_restores_alpha_and_never_moves_geometry():
    report = _probe(BUNDLE)
    assert report["cleared"]["focus_active"] is False
    assert report["cleared"]["focus_cluster"] is None
    assert report["cleared"]["dimmed"] == 0
    assert report["cleared"]["full"] == report["n_decisions"]
    assert report["geometry_identical"] is True
    assert report["invariants"]["toggle_clears_focus"] is True
    assert report["invariants"]["toggle_restores_full_alpha"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-cluster-focus-probe/1"
    assert record["run_id"] == "CYCLE_47627550928"
    assert all(record["invariants"].values()), record["invariants"]
    # The committed artifact is generated from the same stable fixture bundle.
    fresh = _probe(BUNDLE)
    assert record["focus_cluster_id"] == fresh["focus_cluster_id"]
    assert record["focused"]["members"] == fresh["focused"]["members"]
    assert record["n_decisions"] == fresh["n_decisions"]


def test_discrimination_control_without_the_dim_branch_is_detected(tmp_path):
    """If the focus implementation stops dimming, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DIM_LINE) == 1, "cluster-focus dim branch is not the expected one"
    mutant = html.replace(DIM_LINE, NO_DIM_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_dim_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["focused"]["dimmed"] == 0, broken
    assert broken["focused"]["full"] == broken["n_decisions"], broken
    assert broken["invariants"]["focus_dims_exactly_the_other_rows"] is False


def test_shipped_page_contract_still_passes_with_cluster_focus():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
