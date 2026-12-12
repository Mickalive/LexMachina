"""Contract tests for the v2 FAST-MVP map counter/stability benchmark."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from evaluation import fast_mvp_map_counter_stability as V1
from evaluation import fast_mvp_map_counter_stability_v2 as V2

REPO = Path(__file__).resolve().parents[2]


def test_same_set_helper():
    # _same_set tests the KEY SET only (the retrieved decision set); cluster
    # labels are irrelevant to eligibility and are compared separately.
    assert V2._same_set({"a": 0, "b": 0}, {"a": 1, "b": 1}) is True
    assert V2._same_set({"a": 0, "b": 0}, {"a": 0, "b": 1}) is True
    assert V2._same_set({"a": 0}, {"a": 0, "b": 1}) is False


def test_v1_result_is_preserved_untouched():
    p = REPO / "results/evaluation/fast_mvp_map_counter_stability/48953045494.json"
    if not p.is_file():
        pytest.skip("v1 result not present")
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["verdict"] == "NOT_MEASURED_VACUOUS"
    assert r["verdict_exit_code"] == 2
    assert "C6_non_vacuity_population" in r["failed_controls"]
    assert "C7_source_validity" in r["failed_controls"]


def test_frozen_input_pins_resolve():
    assert V1.sha256_file(REPO / V1.SPEC_REL) == V1.SPEC_SHA
    assert V1.sha256_file(REPO / V1.GATES_REL) == V1.GATES_SHA
    assert V1.sha256_file(REPO / V1.FROZEN_REL) == V1.FROZEN_SHA


def test_v2_instrument_is_pure_python():
    src = (REPO / "evaluation/fast_mvp_map_counter_stability_v2.py").read_text(
        encoding="utf-8")
    bad = re.findall(r"^\s*(?:import|from)\s+(numpy|sklearn|scipy|pytest)\b",
                     src, flags=re.MULTILINE)
    assert bad == []


def test_v2_runs_and_gates_hold_on_mount_if_present():
    if not (V1.MOUNT / "state/product.json").is_file():
        pytest.skip("accepted product mount not present")
    r = V2.evaluate()
    by_id = {c["id"]: c for c in r["controls"]}
    for cid in ("C1_frozen_spec_sha", "C2_mount_head", "C3_identity_liveness",
                "C4_discrimination_liveness", "C5_id_form_liveness",
                "C6_known_ids_total_28", "C7a_row_id_url_validity",
                "C8_duplicate_core_control", "C9_all_queries_mapped",
                "C10_same_query_references"):
        assert by_id[cid]["ok"] is True, (cid, by_id[cid]["detail"])
    assert r["verdict"] in {
        "COUNTER_AUTHORITY_RETENTION_LOSS",
        "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT",
        "SHIPPED_MAP_COUNTER_RETAINED_AND_REPRODUCIBLE_ON_IDENTICAL_INPUT",
        "NOT_MEASURED_VACUOUS",
    }
    # same-query references now resolve for both rent-default query groups
    refs = [g["reference_rel"] for g in r["population"]["query_groups"].values()]
    assert all(x and not str(x).startswith("CONTROL_FAIL") for x in refs)
    assert r["population"]["n"] > 0
