"""Contract tests for the FAST-MVP multilingual counter-union benchmark.

These tests pin the frozen hypothesis/spec, the pure verdict rule, the union
dedupe, and the reach/liveness metric. They do NOT re-run the benchmark and do
NOT import the product mount (the product is imported only inside ``measure``),
so they run in the plain lane environment.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

from evaluation import fast_mvp_multilingual_counter_union_benchmark as bench  # noqa: E402
from evaluation.retrieval_gate import frozen as rg_frozen  # noqa: E402
from evaluation.retrieval_gate import gates as rg_gates  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def test_frozen_spec_pin_matches_disk():
    assert sha256_file(REPO / bench.SPEC_RELPATH) == bench.SPEC_SHA256


def test_hypothesis_pin_matches_disk():
    assert sha256_file(REPO / bench.HYPOTHESIS_RELPATH) == bench.HYPOTHESIS_SHA256


def test_frozen_spec_loads_and_has_expected_shape():
    spec = rg_frozen.load_frozen()
    assert [q["slug"] for q in spec["questions"]] == bench.SLUGS
    for q in spec["questions"]:
        assert q["record_language"] in bench.LANGUAGES
        for channel in ("baseline", "counter"):
            assert set(q["queries"][channel]) == set(bench.LANGUAGES)


def test_cache_manifest_pins_match_disk():
    cache = REPO / bench.CACHE_RELPATH
    assert bench._cache_manifest(cache, nul=True) == bench.CACHE_MANIFEST_NUL
    assert bench._cache_manifest(cache, nul=False) == bench.CACHE_MANIFEST_COLON


def test_verdict_precedence():
    v, code, _ = bench._verdict(blocking_ok=False, any_present=True, buried_any=True)
    assert (v, code) == ("NOT_MEASURED_VACUOUS", 2)

    v, code, _ = bench._verdict(blocking_ok=True, any_present=False, buried_any=True)
    assert (v, code) == ("NOT_MEASURED_VACUOUS", 2)

    v, code, _ = bench._verdict(blocking_ok=True, any_present=True, buried_any=True)
    assert (v, code) == (
        "PRODUCT_FALSIFIED_MULTILINGUAL_UNION_BURIES_COUNTER_AUTHORITY", 1)

    v, code, _ = bench._verdict(blocking_ok=True, any_present=True, buried_any=False)
    assert (v, code) == (
        "MULTILINGUAL_COUNTER_UNION_PRESERVES_PRESENT_AUTHORITY", 0)


def _cell(slug, channel, lang, rows):
    return {
        "slug": slug, "channel": channel, "language": lang,
        "status": 200, "from_cache": True, "query": f"{slug}-{lang}",
        "rows": rows, "raw_docs": [{"row": r} for r in rows],
        "raw_sha256": "x", "rows_aligned": True,
    }


def test_union_dedupes_by_decision_identity():
    rows = [
        {"decision_id": "id_aaaa_111", "court": "bger"},
        {"decision_id": "id_bbbb_222", "court": "bger"},
    ]
    cells = [
        _cell("s", "counter", "fr", rows),
        _cell("s", "counter", "de", [rows[0], {"decision_id": "id_cccc_333"}]),
        _cell("s", "counter", "it", [{"decision_id": "id_dddd_444"}]),
    ]
    union = bench._union_of_cells(cells, "s")
    ids = [r["decision_id"] for r in union["rows"]]
    assert ids == ["id_aaaa_111", "id_bbbb_222", "id_cccc_333", "id_dddd_444"]
    assert union["src_lang"] == ["fr", "fr", "de", "it"]
    decs = bench._union_decisions(union)
    assert [d["_union_index"] for d in decs] == [0, 1, 2, 3]
    assert len(decs) == len(union["rows"])


def test_reach_oracle_and_empty_liveness():
    rows = [
        {"decision_id": "aaa_111", "regeste": "aaa111"},
        {"decision_id": "bbb_222", "regeste": "bbb222"},
        {"decision_id": "ccc_333", "regeste": "ccc333"},
    ]
    index = bench.presence_index(rows)
    gt = ["aaa_111", "ccc_333"]
    oracle = bench._oracle_order(rows, gt)
    hits, detail = bench._reached(gt, index, oracle, k=2)
    assert hits == 2
    assert detail["reached"] == sorted(gt)

    empty_hits, empty_detail = bench._reached(gt, index, [], k=2)
    assert empty_hits == 0
    assert empty_detail["reached"] == []

    # a row inside the pool but past k is "present but buried"
    bottom_hits, bottom_detail = bench._reached(gt, index, [2, 1, 0], k=1)
    assert bottom_detail["reached"] == ["ccc_333"]
    assert bottom_hits == 1


def test_report_names_verdict_and_claim_ceiling():
    m = {
        "slug": "s", "n_known": 2, "n_present": 1, "n_aperture_absent": 1,
        "n_buried_any_arm": 0, "cross_language_fragility": False,
        "arms": {
            "fr": {"n_reached": 1, "n_buried": 0},
            "de": {"n_reached": 1, "n_buried": 0},
            "it": {"n_reached": 1, "n_buried": 0},
        },
        "union_pool": {"aperture_absent": ["x"], "leave_one_language_out": {
            "fr": ["x"], "de": [], "it": []}},
    }
    rec = {
        "run_id": "x",
        "verdict": {"verdict": "V", "exit_code": 0, "reason": "r"},
        "product": {"mount_head": "h"},
        "primary_k": 20,
        "cache": {"manifest_sha256_nul": "c"},
        "population": {"languages": ["fr", "de", "it"]},
        "measurement": {"slugs": [m]},
        "controls": [],
        "claim_ceiling": "ceiling",
    }
    text = bench._report(rec)
    assert "`V`" in text
    assert "ceiling" in text
    assert "**s**" in text
