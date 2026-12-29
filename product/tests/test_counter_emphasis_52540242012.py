"""Counter-authority emphasis toggle on the query map (direction v68, FAST-MVP).

MVP §9 requires a "toggle / emphasis for counter-authorities".  The map already
had a counter *filter* that removes unmarked decisions, but removing them
destroys the context the visual map exists to preserve.  The shipped page now
has a toolbar toggle that dims every point carrying NO counter-relevant mark
(qualified counter-authority, independent adversarial discovery, heuristic
contrary surface) while keeping every point on the map; marked rows paint at
full alpha and the surrounding pool stays visible as dimmed context.

These tests execute the REAL page through ``product/counter_emphasis_probe.js``
(``dom_shim`` + ``canvas_probe``'s recording context), not a predicate copy,
and include a discrimination control that removes the emphasis dim branch to
prove the probe would catch a missing implementation.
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
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_52540242012.json"

EMPHASIS_DIM_LINE = "    const isDim=focusDimmed(p)||emphasisDimmed(p);"
NO_EMPHASIS_DIM_LINE = "    const isDim=focusDimmed(p);"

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


def test_emphasis_defaults_off_and_dims_only_unmarked_rows():
    report = _probe(BUNDLE)
    assert report["n_targets"] > 0 and report["n_targets"] < report["n_decisions"]
    assert report["baseline"]["dimmed"] == 0
    assert report["baseline"]["fills"] == report["n_decisions"]
    emphasized = report["emphasized"]
    assert emphasized["fills"] == report["n_decisions"], emphasized
    assert emphasized["full"] == report["n_targets"], emphasized
    assert emphasized["dimmed"] == report["n_decisions"] - report["n_targets"], emphasized
    assert all(report["invariants"].values()), report["invariants"]


def test_targets_match_independent_oracle_and_fixture_marks():
    """The page's target set must match an independent predicate over raw rows."""
    report = _probe(BUNDLE)
    assert report["emphasized"]["page_target_ids"] == report["target_ids"]
    assert report["emphasized"]["page_predicate_ids"] == report["target_ids"]
    # Fixture: 1 qualified counter (bge_BGE_121_III_260) + 2 heuristic surface rows.
    assert report["n_targets"] == 3, report
    assert "bge_BGE_121_III_260" in report["target_ids"]
    assert "bge_BGE_121_III_156" in report["target_ids"]
    assert "bge_BGE_118_II_168" in report["target_ids"]
    assert report["invariants"]["emphasis_targets_match_independent_oracle"] is True


def test_toggle_publishes_state_and_off_restores_full_alpha():
    report = _probe(BUNDLE)
    assert report["baseline"]["aria_pressed"] == "false"
    assert report["emphasized"]["emphasis_active"] is True
    assert report["emphasized"]["aria_pressed"] == "true"
    assert report["emphasized"]["status_mentions_emphasis"] is True
    cleared = report["cleared"]
    assert cleared["emphasis_active"] is False
    assert cleared["aria_pressed"] == "false"
    assert cleared["dimmed"] == 0
    assert cleared["full"] == report["n_decisions"]
    assert report["invariants"]["emphasis_button_publishes_state"] is True
    assert report["invariants"]["toggle_clears_emphasis_and_restores_alpha"] is True


def test_new_bundle_resets_emphasis_and_geometry_never_moves():
    report = _probe(BUNDLE)
    assert report["reset_bundle"]["emphasis_active"] is False
    assert report["reset_bundle"]["aria_pressed"] == "false"
    assert report["reset_bundle"]["dimmed"] == 0
    assert report["geometry_identical"] is True
    assert report["invariants"]["new_bundle_resets_emphasis"] is True
    assert report["invariants"]["geometry_identical"] is True


def test_zero_target_bundle_never_dims_the_whole_map(tmp_path):
    bundle = {
        "decisions": [
            {"decision_id": "plain-a", "x": -0.2, "y": 0.1, "cluster_id": 0,
             "counter_status": "none", "snippet": "a"},
            {"decision_id": "plain-b", "x": 0.2, "y": -0.1, "cluster_id": 0,
             "counter_status": "none", "snippet": "b"},
        ],
        "clusters": [{"cluster_id": 0, "size": 2, "label": "C0"}],
        "relations": [],
        "answer": {"status": "pending"},
    }
    path = tmp_path / "unmarked.bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    report = _probe(path)
    assert report["n_targets"] == 0
    assert report["zero_target_toggle"]["dimmed"] == 0
    assert report["zero_target_toggle"]["counter_emphasis"] is False
    assert report["invariants"]["zero_target_toggle_never_dims_all"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-counter-emphasis-probe/1"
    assert record["run_id"] == "CYCLE_52540242012"
    assert all(record["invariants"].values()), record["invariants"]
    assert record["failed_invariants"] == []
    fresh = _probe(BUNDLE)
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_targets"] == fresh["n_targets"]
    assert record["target_ids"] == fresh["target_ids"]
    assert record["emphasized"]["dimmed"] == fresh["emphasized"]["dimmed"]
    assert record["emphasized"]["full"] == fresh["emphasized"]["full"]


def test_discrimination_control_without_emphasis_branch_is_detected(tmp_path):
    """If the emphasis dim branch is removed, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(EMPHASIS_DIM_LINE) == 1, "emphasis dim branch is not the expected one"
    mutant = html.replace(EMPHASIS_DIM_LINE, NO_EMPHASIS_DIM_LINE, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_emphasis_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["emphasized"]["dimmed"] == 0, broken["emphasized"]
    assert broken["emphasized"]["full"] == broken["n_decisions"]
    assert broken["invariants"]["emphasis_dims_only_unmarked_rows"] is False


def test_shipped_page_contract_still_passes_with_emphasis_toggle():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
