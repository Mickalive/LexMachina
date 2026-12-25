"""Resume-cycle verification for operational resume run 51694353465.

This test is intentionally narrow: it proves the resumed snapshot's keyboard-nav
deliverable and the resume diagnosis artifact are present and internally
consistent. It does not claim frozen-bar passage, serve admissibility, or human
gate readiness.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_resume_diagnosis_artifact_records_clean_snapshot_and_no_new_failure():
    p = ROOT / "results/product/orchestration/CYCLE_51694353465_resume_diagnosis.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["schema"] == "product-operational-resume-diagnosis/1"
    assert d["current_run_id"] == "51694353465"
    assert d["resumed_snapshot_run_id"] == "51694085669"
    assert d["resumed_snapshot_commit"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
    assert d["working_tree_clean"] is True
    assert d["diagnosis"]["introduced_by_snapshot"] is False
    assert d["deliverable_status"]["runnable"] is True
    assert d["deliverable_status"]["human_gate_ready"] is False
    assert d["deliverable_status"]["frozen_bars_met"] is False
    assert d["audit_readiness"]["ready"] is True


def test_keyboard_nav_artifact_still_reproduces_core_invariants():
    p = ROOT / "results/product/keyboard_nav/CYCLE_48906470695.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    inv = d["invariants"]
    assert d["n_decisions"] == 105
    assert inv["canvas_focusable"] is True
    assert inv["kb_arrow_traverses"] is True
    assert inv["kb_enter_opens_detail"] is True
    assert inv["kb_escape_unwinds_one_layer"] is True
    assert inv["new_bundle_resets_keyboard"] is True
    assert inv["hover_contract_intact"] is True
    assert inv["geometry_identical"] is True
