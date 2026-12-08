#!/usr/bin/env python3
"""Freeze-first contract tests for post-repair family CA falsifier run 47970439386.

Synthetic fixtures only where noted; claim-bearing population pins are read
from the committed hypothesis/freeze and re-hashed against the product mount.
No frozen bar, threshold, predicate or population member is edited here.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
RUN = "47970439386"
HYPO = REPO_ROOT / f"evaluation/POST_REPAIR_FAMILY_CA_FALSIFIER_{RUN}_HYPOTHESIS_V1.json"
FREEZE = REPO_ROOT / f"evaluation/POST_REPAIR_FAMILY_CA_FALSIFIER_{RUN}_FREEZE_V1.json"

EXPECTED_COUNTER_EVIDENCE_SPAN_SHA = (
    "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce"
)
EXPECTED_CQ_BENCH_SHA = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def hyp() -> dict:
    return _load(HYPO)


@pytest.fixture(scope="module")
def freeze() -> dict:
    return _load(FREEZE)


def test_freeze_hashes_hypothesis(hyp: dict, freeze: dict) -> None:
    assert freeze["hypothesis_file"].endswith(f"{RUN}_HYPOTHESIS_V1.json")
    assert freeze["hypothesis_sha256_at_freeze"] == _sha(HYPO)
    assert freeze["lane"] == "evaluation"
    assert freeze["direction_version"] == 68


def test_run_id_and_entry_point(hyp: dict) -> None:
    assert hyp["run_id"] == RUN
    assert f"--run-id {RUN}" in hyp["entry_point"]
    assert f"{RUN}_HYPOTHESIS_V1.json" in hyp["entry_point"]
    assert f"{RUN}_FREEZE_V1.json" in hyp["entry_point"]


def test_frozen_instrument_pins(hyp: dict) -> None:
    pins = hyp["frozen_inputs_REPORTED_ONLY"]
    assert pins["evaluation/counter_evidence_quality_benchmark.py"] == EXPECTED_CQ_BENCH_SHA
    assert (
        pins["mount:product/query/counter_evidence_span.py"]
        == EXPECTED_COUNTER_EVIDENCE_SPAN_SHA
    )
    pop = hyp["population_FROZEN"]
    assert pop["expected_product_mount_head"] == (
        "de704d48d7235736b17e4d50f6e6617c3c0459c8"
    )
    assert pop["expected_product_accepted_cycle"] == "40284658455"


def test_population_is_51_enriched_plus_one_control(hyp: dict) -> None:
    bundles = hyp["population_FROZEN"]["bundles"]
    assert len(bundles) == 52
    assert sum(1 for b in bundles if b["enriched"]) == 51
    assert sum(1 for b in bundles if not b["enriched"]) == 1
    control = [b for b in bundles if not b["enriched"]][0]
    assert "first_page.bundle.json" in control["path"]
    labels = [b["label"] for b in bundles]
    assert len(labels) == len(set(labels)), "duplicate population labels"
    # the two new Dec-6 bundles from inventory growth vs run 40258497460
    paths = {b["path"] for b in bundles}
    assert "results/product/offline_slice/20261206T065333Z/rent-default.bundle.json" in paths
    assert "results/product/offline_slice/20261206T083536Z/rent-default.bundle.json" in paths


def test_population_and_baseline_pins_match_mount(hyp: dict) -> None:
    from evaluation.post_repair_family_ca_falsifier import verify_pins

    pins = verify_pins(hyp, _load(FREEZE))
    assert pins["all_match"] is True, json.dumps(
        [r for r in pins["checks"] if not r["match"]], indent=2
    )


def test_success_rule_is_report_only_not_a_frozen_bar(hyp: dict) -> None:
    rule = hyp["success_rule_FROZEN"]
    assert "NEVER scored as a frozen bar" in rule["note"]
    assert "NEVER able to move one" in rule["note"]


def test_not_in_scope_stays_fail_closed(hyp: dict) -> None:
    scope = " ".join(hyp["not_in_scope"]) if isinstance(hyp["not_in_scope"], list) else hyp["not_in_scope"]
    assert "packet-of-record 39319405429 scoring" in scope
    assert "universal-174k" in scope
    assert "posture flags stay FALSE" in scope
    ceiling = hyp["claim_ceiling"]
    if isinstance(ceiling, list):
        ceiling = " ".join(ceiling)
    assert "does NOT re-run" in ceiling or "NOT scored" in ceiling or "VACUOUS" in ceiling
