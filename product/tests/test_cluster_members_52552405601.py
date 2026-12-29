"""Focused-cluster member list on the query map (run 52552405601).

MVP §7 requires a cluster to be a navigation unit: clicking a cluster card
focuses its branch on the map (cycle 47627550928), but the cluster's own
decisions stay scattered across the canvas and cannot be enumerated from a
dimmed point cloud.  The shipped page now renders, for the FOCUSED cluster
only, a list of its member decisions resolved from the bundle's
``member_ids`` — each row is a direct link into the same decision detail panel
a map click opens, carrying its rank and status marks.  A cluster whose
declared ``size`` exceeds the listed ids (the server caps ``member_ids`` at 50)
discloses the omission instead of pretending the list is complete.

These tests execute the REAL shipped page through
``product/cluster_members_probe.js`` (dom_shim) and drive its own
``renderBundle()`` / ``focusCluster()`` / ``openClusterMember()`` /
``resetClusterFocus()`` wiring, including a synthetic oversized cluster and a
discrimination control that proves the probe fails when the member panel is
removed from the page.  Display-only delta: no retrieval, legal-usefulness,
frozen-bar or serve claim.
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
PROBE = PRODUCT / "cluster_members_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "cluster_members" / "CYCLE_52552405601.json"

# Exact shipped-page tokens the discrimination control mutates.
MEMBER_WIRING = "+(on?clusterMembersPanel(c):\"\")"
MEMBER_DETACHED = ""

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/cluster_members_probe.js unavailable",
)


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _synthetic_bundle(member_ids: list[str], size: int, n_decisions: int = 4) -> dict:
    decisions = []
    for i in range(n_decisions):
        decisions.append({
            "decision_id": f"syn-d{i}",
            "court": "c", "language": "fr", "decision_date": "2024-01-01",
            "rank": i + 1, "cluster_id": 0, "x": 0.1 * i, "y": 0.1 * i,
            "counter_status": "none", "counter_evidence_verified": False,
            "snippet": "s", "provenance": {}, "is_outlier": False,
        })
    return {
        "query": "synthétique",
        "decisions": decisions,
        "clusters": [{
            "cluster_id": 0, "size": size, "label": "cluster synthétique",
            "member_ids": member_ids,
        }],
        "relations": [],
        "provenance": {},
    }


def test_focused_cluster_lists_exactly_its_members_and_opens_detail():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["member_list_absent_before_focus"] is True
    assert report["cluster_id"] is not None
    assert report["rendered_members"] == report["expected_members"]
    assert len(report["rendered_members"]) == len(set(report["rendered_members"]))
    assert report["detail"]["opened"] is True
    assert report["detail"]["opened_id"] == report["rendered_members"][0]
    assert report["detail"]["panel_contains_id"] is True
    assert report["geometry_identical"] is True


def test_declared_size_larger_than_listed_members_discloses_the_omission(tmp_path):
    bundle = _synthetic_bundle(member_ids=["syn-d0", "syn-d1"], size=60)
    path = tmp_path / "oversized.bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    report = _probe(path)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["cluster_size"] == 60
    assert report["declared_member_ids"] == 2
    assert report["rendered_members"] == ["syn-d0", "syn-d1"]
    assert report["omission_expected"] is True
    assert report["omission_disclosed"] is True


def test_cluster_without_member_ids_stays_honest(tmp_path):
    bundle = _synthetic_bundle(member_ids=[], size=4)
    path = tmp_path / "no-members.bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    report = _probe(path)
    assert all(report["invariants"].values()), report["invariants"]
    assert report["rendered_members"] == []
    assert report["omission_expected"] is True
    assert report["omission_disclosed"] is True
    # No clickable member row exists, so no detail is fabricated.
    assert report["detail"]["opened"] is False


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-cluster-members-probe/1"
    assert record["run_id"] == "52552405601"
    assert all(record["invariants"].values()), record["invariants"]
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["cluster_id"] == fresh["cluster_id"]
    assert record["expected_members"] == fresh["expected_members"]
    assert record["rendered_members"] == fresh["rendered_members"]
    assert record["n_decisions"] == fresh["n_decisions"]


def test_discrimination_control_without_the_member_panel_is_detected(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(MEMBER_WIRING) == 1, "member panel wiring is not the expected one"
    mutant = html.replace(MEMBER_WIRING, MEMBER_DETACHED, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_members_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path)
    assert broken["invariants"]["members_match_bundle_member_ids"] is False
    assert broken["invariants"]["member_list_only_when_focused"] is False
    # The rest of the map interaction is untouched by the control.
    assert broken["invariants"]["geometry_identical"] is True
    assert broken["member_list_absent_before_focus"] is True


def test_shipped_page_contract_covers_the_cluster_member_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    assert "focused cluster lists its member decisions" in proc.stdout, proc.stdout
    assert "cluster member rows are clickable decision links" in proc.stdout, proc.stdout
    assert "clearing focus removes the member list" in proc.stdout, proc.stdout
