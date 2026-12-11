"""Contract tests for the operational-resume verification of run 48799200550.

These tests pin the frozen hypothesis, the committed orchestration capture and
the reproduced 24-cell cache counts. They make NO network calls and do not
import Product code.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation import operational_resume_48800155537 as resume  # noqa: E402
from evaluation.retrieval_gate import frozen  # noqa: E402

HYP = REPO_ROOT / resume.HYPOTHESIS_RELPATH
RAW = REPO_ROOT / resume.RAW_JOBS_RELPATH
SPEC = REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
OFFLINE = REPO_ROOT / "results/evaluation/retrieval_benchmark/offline_verify.json"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def record() -> dict:
    return resume.build_result("48800155537")


def test_hypothesis_exists_and_is_frozen_before_execution() -> None:
    hyp = _json(HYP)
    assert hyp["frozen_before_execution"] is True
    assert hyp["operational_resume_of"] == 48799200550
    assert hyp["run_id"] == 48800155537
    assert hyp["direction_version"] == 68
    assert hyp["prior_record"]["result_sha256"] == (
        "f8b9ca018adfaae1b2e06d7c82bf25373ce9a8f9101a9606aa33edb80b0d550b")


def test_frozen_pins_match_committed_inputs() -> None:
    hyp = _json(HYP)
    assert resume.sha256_file(SPEC) == hyp["frozen_inputs"]["frozen_spec_sha256"]
    assert resume.sha256_file(OFFLINE) == (
        hyp["frozen_inputs"]["offline_verify_sha256"])
    assert frozen.FROZEN_SHA256 == hyp["frozen_inputs"]["frozen_spec_sha256"]


def test_raw_jobs_capture_records_the_prior_failure() -> None:
    raw = _json(RAW)
    run = raw["run"]
    assert run["id"] == 48799200550
    assert run["head_sha"] == "1b60c3d73bf52f9abc0321510c663c9669c2e7fa"
    assert run["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    refs = raw["refs_observed"]
    assert refs["cycle_team"] == refs["lab_evaluation"]
    assert refs["audit_ref_present"] is False


def test_diagnosis_is_fact_based_and_marks_rc_unresolved(record: dict) -> None:
    diag = record["orchestration_diagnosis"]
    assert diag["root_cause_class"] == "AGENT_STEP_FAILURE_BEFORE_DURABLE_WRITE"
    assert diag["no_committed_delta"] is True
    assert diag["valid_work_lost"] is False
    assert diag["wrapper_child_exit_code"] == "UNRESOLVED"
    assert diag["failed_step"]["name"] == "Run lane cycle"
    assert diag["failed_step"]["seconds"] >= 60
    assert diag["audit_gate_produced"] is False


def test_reproduction_matches_pinned_prior_values(record: dict) -> None:
    agg = record["reproduction"]["aggregate"]
    expected = _json(HYP)["expected_reproduction"]
    for key in (
        "union_counter_gate_passed_questions",
        "n_questions",
        "per_language_counter_testable_questions",
        "per_language_counter_present_total",
        "n_known_counter_ids_total",
        "n_known_counter_ids_present_in_zero_languages",
        "n_known_counter_ids_present_in_all_three_languages",
        "n_questions_language_valid_counter_channel",
    ):
        assert agg[key] == expected[key], key


def test_hypotheses_and_controls_and_verdict(record: dict) -> None:
    assert record["hypotheses"]["H1_union_counter_gate_is_language_blind"] is True
    assert record["hypotheses"]["H2_union_gate_false_green"] is True
    assert record["hypotheses"]["H3_per_language_gate_not_constructible"] is True
    assert all(record["controls"].values()), record["controls"]
    assert record["result_verdict"] == (
        "PRIOR_FINDING_REPRODUCED_PER_LANGUAGE_GATE_NOT_CONSTRUCTIBLE")
    assert record["falsification_proven"] is True
    assert record["network_calls"] == 0
    assert record["no_frozen_edits"] is True


def test_no_known_counter_id_carries_a_language_field(record: dict) -> None:
    gt = record["ground_truth_language_dimension"]
    assert gt["any_question_has_language_field"] is False
    for view in gt["per_question"].values():
        assert "language" not in {k.lower() for k in view["fields_observed"]}


def test_cache_is_complete_and_offline(record: dict) -> None:
    rows = record["cache_replay"]
    assert len(rows) == 24
    assert all(r["from_cache"] for r in rows)
    assert all(r["matches_offline_verify"] for r in rows)
    assert all(r["status"] == 200 for r in rows)
