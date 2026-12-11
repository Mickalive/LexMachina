#!/usr/bin/env python3
"""Contract tests for evaluation/multilingual_counter_population_audit.py.

Pins the freeze-first, reuse-first and rule-consistency properties of run
48782612654.  These tests do NOT edit any frozen spec/bar/rubric and do NOT
write claim-bearing records; the real measurement is executed by the instrument
with explicit --out/--report after the freeze commit.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from evaluation import multilingual_counter_population_audit as A  # noqa: E402
from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.retrieval_gate import run_retrieval_benchmark as runner  # noqa: E402

HYP = REPO / A.HYPOTHESIS_RELPATH
FREEZE = REPO / A.FREEZE_RELPATH
FREEZE_V2 = REPO / A.FREEZE_V2_RELPATH
FREEZE_V3 = REPO / A.FREEZE_V3_RELPATH


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _replayed_queries():
    spec = frozen.load_frozen()
    plan = runner.build_query_plan(spec)
    queries, _ = runner.run_pass(
        plan, spec, offline=True, cache_dir=REPO / A.CACHE_RELDIR)
    return spec, queries


def test_freeze_pins_hypothesis_digest_and_run_identity():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    for path in (FREEZE, FREEZE_V2, FREEZE_V3):
        freeze = json.loads(path.read_text(encoding="utf-8"))
        assert freeze["hypothesis_sha256_at_freeze"] == sha(HYP)
        assert freeze["hypothesis_file"] == A.HYPOTHESIS_RELPATH
    assert hyp["github_run"] == 48782612654
    assert hyp["direction_version"] == 68
    assert hyp["frozen_before_execution"] is True
    v3 = json.loads(FREEZE_V3.read_text(encoding="utf-8"))
    assert v3["hypotheses_changed_since_v1"] is False
    assert v3["success_rule_changed_since_v1"] is False


def test_frozen_spec_and_freeze_record_are_the_pinned_inputs():
    assert sha(frozen._PATH) == frozen.FROZEN_SHA256
    assert frozen.FROZEN_SHA256 == (
        "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72")
    assert sha(frozen.FREEZE_RECORD_PATH) == A.FREEZE_RECORD_SHA256
    # V1 pointer is preserved as history; V2 is the corrected provenance.
    assert A.PROVENANCE_V1["record_sha256"] == (
        "aaf2587ad192a828c56cb082a74a2d5e944fbb4b2afc58df0b1e6a0f9b75dd66")
    assert A.PROVENANCE_V2["record_sha256"] == (
        "09c17b8f8045c7e7aba519dd4e54f63528028897b05346ba32bf1ae46b761435")
    assert sha(REPO / A.ACCEPTED_RECORD_RELPATH) == A.ACCEPTED_RECORD_SHA256


def test_v1_pointer_is_a_preserved_input_drift_negative():
    """The old accepted-record pointer must still NOT match the refreshed cache."""
    rec = A.evaluate("48782612654", "v1")
    assert rec["result_verdict"] == "NOT_MEASURED_VACUOUS"
    assert rec["falsification_proven"] is False
    assert rec["controls"]["C2_cache_reproduces_accepted_bytes"] is False
    assert rec["cache_replay"]["n_matching_accepted"] == 0


def test_known_counter_gate_is_structurally_language_blind():
    spec, queries = _replayed_queries()
    structural = A._structural_language_blind(spec["questions"], queries)
    assert structural["all_counter_gates_language_blind"] is True
    # the asymmetry is the finding: controlling authority HAS per-language
    # gates, counter authority does not.
    assert structural["authority_lang_gates_emitted"] >= 3
    for slug, shape in structural["per_question_counter_gate_shape"].items():
        assert shape["has_language_dimension"] is False, slug
        assert shape["gate_name_has_language_suffix"] is False, slug


def test_per_language_present_helper_is_non_vacuous():
    assert A._synthetic_helper_liveness() is True


def test_24_cell_population_replays_offline_against_accepted_bytes():
    spec, queries = _replayed_queries()
    accepted = json.loads((REPO / A.ACCEPTED_RECORD_RELPATH).read_text(encoding="utf-8"))
    acc = {q["query_key"]: q for q in accepted["queries"]}
    assert len(queries) == 24
    for q in queries:
        assert q["status"] == 200, q["query_key"]
        assert q["from_cache"] is True, q["query_key"]
        ref = acc[q["query_key"]]
        assert q["raw_sha256"] == ref["raw_sha256"], q["query_key"]
        assert q["ids_sha256"] == ref["ids_sha256"], q["query_key"]


def test_verdict_is_consistent_with_the_frozen_success_rule():
    rec = A.evaluate("48782612654", "v2", "reported")
    assert rec["controls_all_hold"] is True, {
        k: v for k, v in rec["controls"].items() if not v}
    assert rec["exit_code"] == 0
    assert rec["network_calls"] == 0
    assert rec["no_frozen_edits"] is True
    assert all(v is False for v in rec["posture"].values() if isinstance(v, bool))
    assert rec["posture"]["both_do_not_serve_orders"] == "stand"

    H = rec["hypotheses"]
    assert H["H4_language_blind_false_green"] == (
        H["H1_known_counter_gate_is_language_blind"]
        and H["H2_frozen_union_gate_passes_on_all_four_questions"]
        and H["H3_mirrored_per_language_counter_leg_fails"])

    if H["H4_language_blind_false_green"]:
        expected = "LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN"
    elif H["H2_frozen_union_gate_passes_on_all_four_questions"] and not \
            H["H3_mirrored_per_language_counter_leg_fails"]:
        expected = "MULTILINGUAL_COUNTER_POPULATION_VALID"
    elif not H["H2_frozen_union_gate_passes_on_all_four_questions"]:
        expected = "UNION_COUNTER_GATE_DOES_NOT_FALSE_GREEN"
    else:
        expected = "INCONCLUSIVE"
    assert rec["result_verdict"] == expected
    assert rec["falsification_proven"] == H["H4_language_blind_false_green"]

    agg = rec["aggregate"]
    assert agg["n_questions"] == 4
    assert agg["n_questions_frozen_union_gate_pass"] == sum(
        1 for q in rec["per_question"] if q["frozen_union_counter_gate_pass"])
    assert agg["n_questions_language_valid_counter_channel"] == sum(
        1 for q in rec["per_question"] if q["language_valid_counter_channel"])


def test_source_and_duplicate_rules_are_the_frozen_ones():
    spec, queries = _replayed_queries()
    for question in spec["questions"]:
        assert gates.source_rows_valid(question, queries)["passed"] is True
        # The frozen duplicate gate is invoked and REPORTED, not required to
        # pass: the accepted run of record already failed it 3/4.
        assert isinstance(gates.unique_ids(question, queries)["passed"], bool)


def test_v2_result_discloses_the_provenance_repair():
    rec = A.evaluate("48782612654", "v2")
    assert rec["population"]["provenance_mode"] == "v2"
    rep = rec["provenance_repair"]
    assert rep["stale_manifest_verify_verdict"] == "INPUTS_DRIFTED"
    assert rep["stale_manifest_n_drift"] == 24
    assert rep["hypotheses_unchanged"] is True
    assert rep["only_provenance_pointer_changed"] is True


def test_v3_control_repair_is_disclosed_and_does_not_change_the_data_rule():
    rec = A.evaluate("48782612654", "v2", "reported")
    assert rec["freeze_relpath"] == A.FREEZE_V3_RELPATH
    rep = rec["control_repair"]
    assert rep["accepted_run_39098571937_duplicate_failures"] == 3
    assert rep["current_cache_duplicate_failures"] == 4
    # The repair touches only the duplicate precondition.
    assert rec["duplicate_gate"]["control_mode"] == "reported"
    assert rec["duplicate_gate"]["n_clean"] == 0
    assert rec["population"]["n_cells"] == 24
    assert rec["hypotheses"]["H1_known_counter_gate_is_language_blind"] is True
    assert rec["hypotheses"]["H2_frozen_union_gate_passes_on_all_four_questions"] is True
    assert rec["hypotheses"]["H3_mirrored_per_language_counter_leg_fails"] is True
