"""Contract tests for the v68 correction-of-record instrument, run 51871290330.

Exercises the pure helpers of `evaluation.v68_correction_of_record_51871290330`,
checks the committed result/report/state invariants, and (when the accepted
product mount is available) reads the sha-pinned bundles and current code path.
It never imports or re-executes the falsifier, never calls a D1-D4 classifier,
never mutates state and makes no network calls.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from evaluation import v68_correction_of_record_51871290330 as M

REPO = Path(__file__).resolve().parents[2]
RESULT = REPO / "results/evaluation/v68_correction_of_record/51871290330.json"
REPORT = REPO / "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md"
HYP = REPO / "evaluation/V68_CORRECTION_OF_RECORD_51871290330_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/V68_CORRECTION_OF_RECORD_51871290330_FREEZE_V1.json"
MOUNT = Path("/tmp/lex_accepted/product")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_clause_detector_finds_stale_clause_span():
    lines = [
        "header",
        "  because the product path still sets `fixture_generation=True` and bypasses the",
        "  landed filter.",
    ]
    spans = M.clause_spans(lines)
    assert len(spans) == 1
    assert spans[0]["head_line"] == 2
    assert spans[0]["tail_line"] == 3
    assert spans[0]["head_text"] == lines[1]
    assert spans[0]["tail_text"] == lines[2]


def test_clause_detector_does_not_fire_on_absent_text():
    assert M.clause_spans(["no bypass clause here", "second line"]) == []


def test_measurement_mutation_is_detected():
    rec = _load(REPO / M.FALSIFIER_RECORD_RELPATH)
    freeze = _load(FREEZE)
    pinned = freeze["expected_measurement_of_record"]
    observed, mismatches = M.measurement_mismatches(rec, pinned)
    assert mismatches == {}
    assert observed["n_defective_verified_scored_rows_total"] == 4
    mutated = copy.deepcopy(rec)
    mutated["aggregate"]["n_defective_verified_scored_rows_total"] = 3
    _, mm = M.measurement_mismatches(mutated, pinned)
    assert "n_defective_verified_scored_rows_total" in mm


def test_span_provenance_mutation_is_detected():
    freeze = _load(FREEZE)
    expected = freeze["expected_span_provenance"]
    planted = copy.deepcopy(expected)
    assert M.provenance_mismatches(planted, expected) == {}
    planted["n_selected"] = 1
    assert "n_selected" in M.provenance_mismatches(planted, expected)


def test_item2_requires_all_three_preconditions():
    assert M.item2_decision(True, True, True) == "EXECUTABLE"
    assert M.item2_decision(True, True, False) == "NOT_YET_DISCRIMINATING"
    assert M.item2_decision(True, False, False) == "NOT_YET_DISCRIMINATING"
    assert M.item2_decision(False, True, True) == "NOT_YET_DISCRIMINATING"


def test_forbidden_invocation_scan_detects_planted_import():
    clean = "import json\nprint('ok')\n"
    assert M.forbidden_invocations(clean) == []
    planted = "import fast_mvp_current_head_ca_falsifier\n"
    assert M.forbidden_invocations(planted) == [
        "fast_mvp_current_head_ca_falsifier"]


def test_result_record_is_confirmed_and_pins_match():
    rec = _load(RESULT)
    assert rec["verdict"] == "CORRECTION_AND_RESUME_CONFIRMED"
    assert rec["exit_code"] == 0
    assert rec["n_claims"] == 8 and rec["n_claims_ok"] == 8
    assert rec["failed_claims"] == []
    assert rec["n_controls"] == 6 and rec["n_controls_holding"] == 6
    assert rec["failed_controls"] == []
    assert rec["item_2_status"] == "NOT_YET_DISCRIMINATING"
    assert rec["falsifier_reexecuted"] is False
    assert rec["d2_path_scope_probe_reexecuted"] is False
    assert rec["no_174k_benchmark_rerun"] is True
    assert rec["no_frozen_edit"] is True
    assert rec["serve_verdict_issued"] is False
    assert rec["posture"] == {
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    }
    assert rec["hypothesis"]["sha256"] == _sha(HYP)
    assert rec["freeze"]["sha256"] == _sha(FREEZE)
    assert rec["corrected_statement_of_record"]["bundle_sha256"] == (
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9")
    assert rec["corrected_statement_of_record"]["applied"] is True
    assert rec["corrected_statement_of_record"]["n_selected"] == 0
    assert rec["corrected_statement_of_record"]["abstention_reasons"] == {
        "pivot_absent": 1}


def test_named_correction_note_contains_required_statements():
    text = REPORT.read_text(encoding="utf-8")
    required = [
        "product/query/pipeline.py:1339",
        "product/query/pipeline.py:1343",
        "product/query/pipeline.py:1347",
        "product/query/pipeline.py:1371",
        "product/query/pipeline.py:1404",
        "product/query/pipeline.py:1408",
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
        "applied = true",
        "n_selected = 0",
        "pivot_absent",
        "because the incumbent is left in place",
        "4/5",
        "unchanged",
        "NOT_YET_DISCRIMINATING",
        "PRODUCT_FALSIFIED",
        "39319405429",
        "CYCLE_39965089504_GATE.json",
        "v67 -> v68",
        "51871290330",
        "It does not edit the accepted correction note",
        "No falsifier was re-executed",
        "owner_decision_required=false",
        "continue_recommended=false",
    ]
    missing = [s for s in required if s not in text]
    assert missing == []


def test_prior_broken_snapshot_artifacts_absent():
    for rel in (
        "reports/audit/evaluation/CYCLE_51851842877.md",
        "results/audit/evaluation/CYCLE_51851842877_GATE.json",
        "tests/evaluation/test_smallest_ca_benchmark.py",
    ):
        assert not (REPO / rel).exists(), f"quarantined path present: {rel}"


def test_state_files_valid_direction_68_and_refs_count():
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        state = _load(REPO / rel)
        assert state["direction_version"] == 68
        assert state["cycle_status"] != "INITIALIZED"
        assert state["evidence_refs_n"] == len(state["evidence_refs"])
        assert state["owner_decision_required"] is False
        assert state["continue_recommended"] is False


@pytest.mark.skipif(not MOUNT.is_dir(),
                    reason="accepted product mount not available in this image")
def test_current_mount_bundle_and_code_path_facts():
    bundle_path = MOUNT / M.BUNDLE_OF_RECORD
    assert _sha(bundle_path) == (
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9")
    bundle = _load(bundle_path)
    span = bundle["provenance"]["counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_selected"] == 0
    assert span["n_candidates"] == 1
    assert span["abstained_ids"] == ["gr_gerichte_ERZ 2010 25"]
    assert span["abstention_reasons"] == {"pivot_absent": 1}
    row = next(d for d in bundle["decisions"]
               if d["decision_id"] == "gr_gerichte_ERZ 2010 25")
    assert row["counter_evidence_verified"] is True
    pipe = (MOUNT / "product/query/pipeline.py").read_text(
        encoding="utf-8").splitlines()
    assert pipe[1370] == "    if adversarial_retrieval:"
    assert pipe[1403] == "        audited = apply_verified_span_selection("
    assert pipe[1407] == "        if not fixture_generation:"
    assert pipe[1408] == "            audited = apply_counter_emission_repair(audited)"
    assert "if not fixture_generation and adversarial_retrieval" not in "\n".join(pipe)
    slice_lines = (MOUNT / "product/offline_slice.py").read_text(
        encoding="utf-8").splitlines()
    assert slice_lines[79] == (
        '            initial, retrieval_mode="fixture", fixture_generation=True)')
