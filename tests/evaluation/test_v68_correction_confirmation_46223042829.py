"""Focused tests for the v68 correction-of-record confirmation (run 46223042829).

These tests read committed artifacts only; they never re-execute the frozen
falsifier, the frozen bench, the D2 profile or the packet-of-record scorer.
pytest is absent in the producer image, so they are plain test_* functions
with bare asserts and are run through evaluation/no_pytest_runner.py.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORR = ROOT / "results/evaluation/bypass_clause_correction/46223042829.json"
DISP = ROOT / "results/evaluation/v68_disposition/46223042829.json"
HYP = ROOT / "evaluation/V68_DISPOSITION_46223042829_HYPOTHESIS_V1.json"
FREEZE = ROOT / "evaluation/V68_DISPOSITION_46223042829_FREEZE_V1.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _corr() -> dict:
    return json.loads(CORR.read_text(encoding="utf-8"))


def _disp() -> dict:
    return json.loads(DISP.read_text(encoding="utf-8"))


def test_correction_artifact_is_confirmed_and_claim_bearing():
    c = _corr()
    assert c["verdict"] == "CORRECTION_CONFIRMED"
    assert c["exit_code"] == 0
    assert c["n_claims"] == 11 and c["n_claims_ok"] == 11
    assert c["n_controls"] == 5 and c["n_controls_holding"] == 5
    assert c["failed_claims"] == [] and c["failed_controls"] == []
    assert c["measurement_unchanged"] is True
    assert c["falsifier_reexecuted"] is False
    assert c["no_bar_movement"] is True and c["no_frozen_edit"] is True
    assert c["serve_verdict_issued"] is False


def test_correction_names_exact_head_bundle_and_span_facts():
    c = _corr()
    assert c["product_mount_head"] == (
        "8b5b08dddeda482961ecfd432a5b5b40675b92ab")
    cc3 = c["claim_checks"]["CC3_bundle_sha256_of_record"]["actual"]
    assert cc3["mount_actual"] == (
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9")
    assert cc3["expected"] == cc3["recorded_in_falsifier_record"] == (
        cc3["mount_actual"])
    span = c["details"]["CC4"]["observed"]
    assert span["applied"] is True
    assert span["n_candidates"] == 1 and span["n_selected"] == 0
    assert span["n_abstained"] == 1
    assert span["abstained_ids"] == ["gr_gerichte_ERZ 2010 25"]
    assert span["abstention_reasons"] == {"pivot_absent": 1}


def test_correction_states_file_line_and_51d_diff():
    c = _corr()
    inv = c["details"]["CC6"]["file_line_inventory"]
    assert inv["product/query/pipeline.py:1339"] == (
        "    if adversarial_retrieval:")
    assert "apply_verified_span_selection(" in inv[
        "product/query/pipeline.py:1343"]
    assert inv["product/query/pipeline.py:1347"] == (
        "        if not fixture_generation:")
    assert "fixture_generation=True" in inv["product/offline_slice.py:79"]
    cc7 = c["details"]["CC7"]
    assert cc7["commit"].startswith("51d306ca4b52c6d8ea1200c306cfb33e44e487ac")
    assert cc7["parent"].startswith("e2270c373a8f26c6b826053e8527a216a3304e8b")


def test_four_defective_rows_remain_verified_and_sound_row_preserved():
    c = _corr()
    cc5 = c["details"]["CC5"]
    assert cc5["n_defective"] == 4 and cc5["n_sound"] == 1
    assert all(r["ok"] for r in cc5["rows"])
    assert c["details"]["CC2"]["observed"]["sound_decision_id"] == (
        "bstger_SK.2023.49")
    assert c["details"]["CC2"]["observed"]["defect_histogram"] == {
        "D2_letterhead_zone": 2, "D3_markup_residue": 2,
        "D4_language_marker_mismatch": 1}


def test_item4_three_non_blocking_fixes_are_quoted():
    c = _corr()
    fixes = c["details"]["CC10"]["required_fixes"]
    assert c["details"]["CC10"]["gate"] == "PASS"
    assert len(fixes) == 3
    assert all(str(f).startswith("NON-BLOCKING") for f in fixes)


def test_disposition_is_no_new_discriminating_work_and_fail_closed():
    d = _disp()
    assert d["verdict"] == (
        "V68_ORDERED_WORK_DISCHARGED_NO_NEW_DISCRIMINATING_WORK")
    assert d["n_claims_ok"] == d["n_claims"] == 8
    assert d["failed_claims"] == [] and d["failed_controls"] == []
    assert d["falsifier_reexecuted"] is False
    assert d["frozen_bench_rerun"] is False
    assert d["d2_profile_rerun"] is False
    assert d["packet_of_record_rescored"] is False
    assert d["no_174k_benchmark_rerun"] is True
    assert all(v is False for v in d["posture"].values())


def test_item2_precondition_still_unmet_not_synthetic():
    d = _disp()
    i2 = d["details"]["item2"]
    assert i2["matched_members"] == 14 and i2["of"] == 15
    assert i2["status"].startswith("NOT_YET_DISCRIMINATING")


def test_disposition_hypothesis_hash_still_matches_freeze():
    f = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert _sha(HYP) == f["hypothesis_sha256_at_freeze"]
