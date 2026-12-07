"""Contract tests for the FAST-MVP rank-fusion (RRF) benchmark.

These tests pin the PURE fusion/metric helpers and the freeze linkage; they do
not import the product mount or touch the network. The claim-bearing execution
is a separate, freeze-first run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation.fast_mvp_rank_fusion_benchmark import (
    HYPOTHESIS_RELPATH,
    HYPOTHESIS_SHA256,
    FREEZE_RELPATH,
    K_PRIMARY,
    RRF_K_PRIMARY,
    RRF_K_SENSITIVITY,
    SPLICE_QUOTAS,
    evaluate_arm,
    reached_from_ids,
    rrf_ids,
    splice_ids,
)

REPO = Path(__file__).resolve().parents[2]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_hypothesis_digest_matches_instrument_pin():
    assert _sha(REPO / HYPOTHESIS_RELPATH) == HYPOTHESIS_SHA256


def test_freeze_record_pins_hypothesis_and_instrument():
    freeze = json.loads((REPO / FREEZE_RELPATH).read_text(encoding="utf-8"))
    assert freeze["hypothesis_sha256"] == HYPOTHESIS_SHA256
    inst = REPO / freeze["instrument"]["path"]
    assert _sha(inst) == freeze["instrument"]["sha256"]
    assert freeze["frozen_before_execution"] is True


def test_frozen_rrf_and_quota_vocabulary():
    assert RRF_K_PRIMARY == 60
    assert RRF_K_SENSITIVITY == (0, 10, 60)
    assert SPLICE_QUOTAS == (5, 10, 15, 20)
    assert K_PRIMARY == 20


def test_rrf_prefers_ids_ranked_by_both_channels():
    b = ["x", "a", "b"]
    c = ["a", "y", "b"]
    ids = rrf_ids(b, c, k=5, rrf_k=60)
    # a and b appear in both channels; a has the best combined rank.
    assert ids[0] == "a"
    assert set(ids[:2]) == {"a", "b"}
    assert set(ids) == {"a", "b", "x", "y"}


def test_rrf_is_argument_order_invariant():
    b = ["x", "a", "b", "z"]
    c = ["a", "y", "b", "w"]
    assert rrf_ids(b, c, k=4, rrf_k=60) == rrf_ids(c, b, k=4, rrf_k=60)


def test_rrf_respects_k_and_dedupes_non_empty():
    b = ["a", "", "a", "b", "c"]
    c = ["a", "b", "", "d"]
    ids = rrf_ids(b, c, k=3, rrf_k=60)
    assert len(ids) == 3
    assert len(set(ids)) == 3
    assert all(ids)


def test_rrf_empty_inputs_are_empty():
    assert rrf_ids([], [], k=20, rrf_k=60) == []


def test_splice_puts_protected_then_counter_quota():
    protected = ["p1", "p2"]
    base = [f"b{i}" for i in range(30)]
    ctr = [f"c{i}" for i in range(30)]
    ids = splice_ids(protected, base, ctr, quota=5, k=20)
    assert ids[:2] == ["p1", "p2"]
    assert ids[2:7] == ["c0", "c1", "c2", "c3", "c4"]
    assert len(ids) == 20
    assert len(set(ids)) == 20


def test_splice_dedupes_and_caps_budget():
    protected = ["x"]
    base = ["x", "", "y", "z"]
    ctr = ["x", "z", "w", ""]
    ids = splice_ids(protected, base, ctr, quota=2, k=4)
    assert ids == ["x", "z", "y", "w"]


def test_reached_from_ids_core_match_and_cutoff():
    gt = ["bge_BGE_117_II_415"]
    assert reached_from_ids(gt, ["BGE 117 II 415"], 20) == {"bge_BGE_117_II_415"}
    ids = ["noise"] * 20 + ["bge_BGE_117_II_415"]
    assert reached_from_ids(gt, ids, 20) == set()


def test_evaluate_arm_success_and_trade():
    c = {"c1", "c2"}
    bctr = {"b1"}
    brel = {"r1"}
    ok = evaluate_arm(counter_union={"c1", "c2", "b1"}, relevant_union={"r1"},
                      c_counter=c, b_counter=bctr, b_relevant=brel)
    assert ok["recover_counter"] and ok["noharm"] and ok["success"]
    trade = evaluate_arm(counter_union={"c1", "c2"}, relevant_union={"r1"},
                         c_counter=c, b_counter=bctr, b_relevant=brel)
    assert trade["recover_counter"] and not trade["noharm_counter"]
    assert trade["counter_missing_vs_B"] == ["b1"]
