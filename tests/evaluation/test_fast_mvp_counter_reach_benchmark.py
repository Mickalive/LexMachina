"""Contract tests for the FAST-MVP counter-reach benchmark (offline, no network).

These tests exercise the frozen metric/verdict helpers on synthetic rows and
assert the freeze-first provenance of the benchmark artefacts. They never call
OpenCaseLaw, never run a 174k benchmark and never import the product package.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import fast_mvp_counter_reach_benchmark as bench

REPO_ROOT = Path(__file__).resolve().parents[2]


def _row(did: str, court: str = "bger") -> dict:
    return {
        "decision_id": did,
        "canonical_decision_id": "",
        "docket_number": "",
        "citation_string_de": "",
        "citation_string_fr": "",
        "citation_string_it": "",
        "language": "de",
        "decision_date": "",
        "canonical_url": "https://mcp.opencaselaw.ch/x",
        "court": court,
        "relevance_score": 1.0,
        "text_head": "text",
    }


def test_freeze_record_pins_committed_hypothesis_and_instrument():
    hyp = REPO_ROOT / bench.HYPOTHESIS_RELPATH
    inst = REPO_ROOT / "evaluation" / "fast_mvp_counter_reach_benchmark.py"
    freeze = REPO_ROOT / bench.FREEZE_RELPATH
    assert hyp.is_file(), "hypothesis missing"
    assert inst.is_file(), "instrument missing"
    assert freeze.is_file(), "freeze record missing"
    f = json.loads(freeze.read_text(encoding="utf-8"))
    assert hashlib.sha256(hyp.read_bytes()).hexdigest() == bench.HYPOTHESIS_SHA256
    assert f["hypothesis_sha256"] == bench.HYPOTHESIS_SHA256
    assert f["instrument_sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    assert f["frozen_before_execution"] is True


def test_spec_pin_is_the_accepted_frozen_spec():
    spec = REPO_ROOT / bench.SPEC_RELPATH
    assert hashlib.sha256(spec.read_bytes()).hexdigest() == bench.SPEC_SHA256


def test_no_174k_and_no_network():
    src = (REPO_ROOT / "evaluation" /
           "fast_mvp_counter_reach_benchmark.py").read_text(encoding="utf-8")
    assert "174k" not in src.lower() or "no_universal_174k" in src
    assert "requests." not in src
    assert "urllib.request" not in src
    assert bench.NO_174K


def test_reach_and_present_matches_accepted_id_semantics():
    ids = ["bger_4A_123_2020", "ge_gerichte_CAPH_107_2004"]
    rows = [_row("bger_4A_123_2020"), _row("ge_gerichte_CAPH_107_2004"),
            _row("other_1")]
    # order: first row at rank 0, second at rank 1, third at rank 2
    reached, present = bench.reach_and_present(ids, rows, [0, 1, 2], k=1)
    assert reached == {"bger_4A_123_2020"}
    assert present == set(ids)
    reached2, _ = bench.reach_and_present(ids, rows, [0, 1, 2], k=2)
    assert reached2 == set(ids)
    empty, _ = bench.reach_and_present(ids, rows, [], k=20)
    assert empty == set()


def test_reach_handles_fr_citation_variants_via_alnum_core():
    # frozen ids are legacy style; row carries an ATF-style citation string
    ids = ["bge_BGE_124_III_25"]
    row = _row("bge_124 III 25")
    row["citation_string_de"] = "BGE 124 III 25"
    reached, present = bench.reach_and_present(ids, [row], [0], k=20)
    assert present == {ids[0]}
    assert reached == {ids[0]}


def test_union_of_sets():
    assert bench.union_of([{"a"}, {"b", "a"}, set()]) == {"a", "b"}
    assert bench.union_of([]) == set()


@pytest.mark.parametrize("vacuous,buried,under,noinc,expected,code", [
    (True, True, True, True, "NOT_MEASURED_VACUOUS", 2),
    (False, True, True, True,
     "PRODUCT_FALSIFIED_RERANKER_HIDES_BASELINE_COUNTER_AUTHORITY", 1),
    (False, False, True, True,
     "COUNTER_PASS_FALSIFIED_UNDERPERFORMS_BASELINE", 1),
    (False, False, False, True,
     "COUNTER_PASS_FALSIFIED_NO_INCREMENTAL_REACH", 1),
    (False, False, False, False,
     "COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS", 0),
])
def test_verdict_precedence_is_frozen(vacuous, buried, under, noinc,
                                      expected, code):
    verdict, rc = bench.decide_verdict(
        vacuous=vacuous, any_reranker_buried=buried,
        any_underperform=under, no_incremental=noinc)
    assert (verdict, rc) == (expected, code)


def test_vacuous_never_returns_a_pass():
    verdict, rc = bench.decide_verdict(
        vacuous=True, any_reranker_buried=False,
        any_underperform=False, no_incremental=False)
    assert rc == bench.EXIT_NOT_MEASURED
    assert verdict == "NOT_MEASURED_VACUOUS"


def test_run_id_and_version_constants():
    assert bench.SPEC_SHA256 == "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
    assert bench.K_PRIMARY == 20
    assert bench.K_SECONDARY == 10
    assert bench.EXIT_OK == 0 and bench.EXIT_FALSIFIED == 1
    assert bench.EXIT_NOT_MEASURED == 2
