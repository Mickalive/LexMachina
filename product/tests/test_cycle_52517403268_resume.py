"""Direction v68 operational resume of persisted snapshot run 52504452719.

Pins the audit-readiness deliverable with executable evidence:

1. the prior snapshot (312b2e76) is control-plane-only (0 product-owned files)
   while the adopted accepted tree (35ebf5cce) carries the full product slice;
2. exact core-lane.yml write-scope allowlist, with a control rejecting
   out-of-scope paths (state/factory_direction.json, results/audit/…, .github/…);
3. the landed v68 P0 rejection/incumbent leg on the 4 defective + 1 sound row;
4. a network-blocked offline-slice build, the shipped page contract and the
   local decision-evidence probe;
5. fail-closed state hygiene, with a control that rejects a lifted posture flag
   or the stale internal CYCLE_1792824384 accepted_run_id.

No frozen gate, rubric, threshold, bar or serve verdict is touched. This is not
an independent audit gate and does not mint one.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "product" / "resume_snapshot_verify.py"
ARTIFACT = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52517403268_resume_diagnosis.json"
)
_spec = importlib.util.spec_from_file_location("resume_snapshot_verify", PROBE)
assert _spec and _spec.loader
rsv = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rsv
_spec.loader.exec_module(rsv)


def test_persisted_snapshot_is_control_only_and_accepted_tree_is_adopted():
    topo = rsv.diagnose_topology()
    assert topo["prior_snapshot_is_control_only"] is True
    assert topo["refs"]["prior_team_snapshot"]["n_product_files"] == 0
    assert topo["refs"]["prior_team_snapshot"]["subject"].startswith("control: refresh free model health")
    assert topo["refs"]["accepted_product"]["n_product_files"] > 300
    assert topo["refs"]["accepted_product"]["has_server"] is True
    assert topo["refs"]["accepted_product"]["has_query_page"] is True
    assert topo["refs"]["current_head"]["n_product_files"] > 300
    assert topo["refs"]["main"]["n_product_files"] == 0
    assert topo["merge_base_head_accepted"] == topo["refs"]["accepted_product"]["sha"]
    assert topo["scope_clean"] is True
    assert topo["scope_violations"] == []
    assert "no lane deliverable" in topo["root_cause"]


def test_write_scope_allowlist_discrimination_control():
    """The scope classifier accepts only product-owned paths."""
    assert rsv._scope_ok("product/server.py")
    assert rsv._scope_ok("product/query/counter_evidence_span.py")
    assert rsv._scope_ok("tests/product/test_cycle_52517403268_resume.py")
    assert rsv._scope_ok("results/product/orchestration/CYCLE_52517403268_resume_diagnosis.json")
    assert rsv._scope_ok("reports/product/CYCLE_52517403268.md")
    assert rsv._scope_ok("state/product.json")
    for forbidden in (
        "state/factory_direction.json",
        "state/model_health.json",
        "results/audit/product/CYCLE_52517403268_GATE.json",
        "reports/audit/product/CYCLE_52517403268.md",
        ".github/workflows/core-lane.yml",
        "evaluation/counter_evidence_quality_benchmark.py",
    ):
        assert not rsv._scope_ok(forbidden), f"scope guard must reject {forbidden}"


def test_p0_rejection_incumbent_leg_still_holds():
    p0 = rsv.verify_p0_rejection_leg()
    assert p0["pass"] is True
    assert [r["decision_id"] for r in p0["defective_rows"]] == [
        d[1] for d in rsv.DEFECTIVE
    ]
    for row in p0["defective_rows"]:
        assert row["defects_before"] == row["expected_defects"]
        assert row["verified_before"] is True
        assert row["verified_after"] is False
        assert row["downgraded"] is True
    assert p0["sound_row"]["decision_id"] == "bstger_SK.2023.49"
    assert p0["sound_row"]["verified_after"] is True


def test_runnable_query_to_clickable_map_slice():
    sl = rsv.verify_runnable_slice()
    assert sl["pass"] is True
    shape = sl["offline_slice"]
    assert shape["n_decisions"] == 100
    assert shape["n_clusters"] >= 2
    assert shape["all_source_links"] is True
    assert shape["all_xy"] is True
    assert shape["answer_status"] == "ready"
    assert shape["n_cited_decision_ids"] >= 1
    assert shape["geometry_preserved_by_enrich"] is True
    assert shape["content_filter_sha256"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
    )
    assert sl["page_contract"]["pass"] is True
    assert sl["detail_evidence_probe"]["pass"] is True
    assert all(sl["detail_evidence_probe"]["invariants"].values())


def test_fail_closed_state_hygiene_and_lifted_flag_control():
    state = json.loads((ROOT / "state" / "product.json").read_text(encoding="utf-8"))
    assert rsv.state_hygiene_ok(state) is True
    assert rsv.verify_state_hygiene()["pass"] is True
    # Non-vacuity: a lifted posture flag or stale internal accepted_run_id fails.
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        bad = dict(state, **{key: True})
        assert not rsv.state_hygiene_ok(bad), f"must reject {key}=true while bars are unmet"
    assert not rsv.state_hygiene_ok(dict(state, continue_recommended=False))
    assert not rsv.state_hygiene_ok(dict(state, accepted_run_id="CYCLE_1792824384"))


def test_committed_diagnosis_artifact_matches_recomputation():
    assert ARTIFACT.is_file(), "run the probe to publish the diagnosis artifact"
    doc = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert doc["verdict"] == "AUDIT_READY_RESTORED_ACCEPTED_TREE"
    assert doc["not_an_audit_gate"] is True
    assert doc["topology"]["scope_clean"] is True
    assert doc["topology"]["prior_snapshot_is_control_only"] is True
    assert doc["p0_rejection_incumbent_leg"]["pass"] is True
    assert doc["runnable_slice"]["pass"] is True
    assert doc["state_hygiene"]["pass"] is True
    assert doc["posture"] == {
        "continue_recommended": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    }
