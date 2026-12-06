"""Cycle 47617844948 — cluster-label legibility (direction v68, FAST-MVP).

Deliverable: cluster labels displayed on the query map must explain *why a group
exists* (MVP §7), not print prepositions / statute-abbreviation scaffolding /
Roman enumeration.  The change filters only the displayed terms in
``product/query/qmap.py``; it must not move a point or renumber a cluster.

This test pins both the product behaviour and the cycle's durable evidence:

* ``product/cluster_label_probe.py`` recomputes BEFORE/AFTER on the frozen
  ``rent-default`` fixture and proves ``geometry_identical`` and
  ``members_identical_all``;
* the committed artifact ``results/product/cluster_labels/CYCLE_47617844948.json``
  reproduces the probe's own invariants;
* the out-of-tree output-path regression (``--out /tmp/...`` used to crash on
  ``Path.relative_to(REPO_ROOT)``) is fixed;
* posture is unchanged: no frozen bar, no serve verdict, no human-gate flag.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
sys.path.insert(0, str(PRODUCT))
sys.path.insert(0, str(ROOT))

from cluster_label_probe import probe  # noqa: E402
from query.qmap import _label_term_ok  # noqa: E402

ARTIFACT = ROOT / "results" / "product" / "cluster_labels" / "CYCLE_47617844948.json"
STATE = ROOT / "state" / "product.json"


def test_probe_geometry_and_members_are_unchanged():
    record = probe("Kündigung Mietvertrag Mietrecht", 100, 8)
    totals = record["totals"]
    assert totals["geometry_identical"] is True
    assert totals["members_identical_all"] is True
    assert totals["n_filler_tokens_after"] == 0
    assert totals["n_clusters_with_empty_label_after"] == 0


def test_probe_reduces_filler_and_keeps_readable_terms():
    record = probe("Kündigung Mietvertrag Mietrecht", 100, 8)
    # The historical label had filler; the shipped label must not.
    assert record["totals"]["n_filler_tokens_before"] > 0
    for cluster in record["clusters"]:
        for token in (t.strip() for t in cluster["after_label"].split(",")):
            if token:
                assert _label_term_ok(token), (cluster["cluster_id"], token)


def test_committed_artifact_matches_the_probe_invariants():
    assert ARTIFACT.exists(), f"missing cycle artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-cluster-label-probe/1"
    assert record["run_id"] == "CYCLE_47617844948"
    totals = record["totals"]
    assert totals["geometry_identical"] is True
    assert totals["members_identical_all"] is True
    assert totals["n_filler_tokens_after"] == 0
    # Membership must be identical cluster-by-cluster.
    assert all(c["members_identical"] for c in record["clusters"])


def test_probe_runs_with_an_out_of_tree_output_path(tmp_path):
    out = tmp_path / "probe.json"
    proc = subprocess.run(
        [sys.executable, str(PRODUCT / "cluster_label_probe.py"),
         "--run-id", "CYCLE_TEST", "--out", str(out)],
        capture_output=True, text=True, timeout=240,
    )
    assert proc.returncode == 0, proc.stderr
    assert out.exists()
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["totals"]["geometry_identical"] is True


def test_posture_flags_are_fail_closed():
    state = json.loads(STATE.read_text(encoding="utf-8"))
    assert state["direction_version"] >= 68
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    # current_cycle_run_id names the *executing* cycle and advances every run;
    # this test must not pin a moving field to its own historical run id.  The
    # cycle-specific record below remains the durable pin for this run.
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["current_cycle_run_id"] >= 47617844948
    assert state["cycle_47617844948_cluster_label_legibility"]["run_id"] == 47617844948
