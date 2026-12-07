"""Contract tests for the FAST-MVP label-free signal benchmark (run 47787786042).

These tests pin the PURE label-free construction/metric helpers and the freeze
linkage; they do not import the product mount or touch the network. The
claim-bearing execution is a separate, freeze-first run.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

from evaluation.fast_mvp_label_free_signal_benchmark import (
    ARMS,
    FREEZE_RELPATH,
    HYPOTHESIS_RELPATH,
    HYPOTHESIS_SHA256,
    K_PRIMARY,
    RRF_K_PRIMARY,
    alternate,
    arm_ids,
    channel_partition,
    evaluate_arm,
    protection_priority,
    splice_ids,
    uniq_core,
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


def test_frozen_arm_vocabulary():
    assert ARMS == (
        "AGREE_ALT",
        "FLOOR_B12_C8",
        "FLOOR_B8_C12",
        "FLOOR_B10_C10",
        "AGREE_FLOOR_B10_C10",
    )
    assert K_PRIMARY == 20
    assert RRF_K_PRIMARY == 60


def test_uniq_core_keeps_first_and_drops_empty():
    assert uniq_core(["a", "", "A!", "b", "a?"]) == ["a", "b"]
    assert uniq_core(["a", "b", "c"], limit=2) == ["a", "b"]


def test_alternate_interleaves_one_for_one():
    assert alternate(["a0", "a1", "a2"], ["b0", "b1"]) == \
        ["a0", "b0", "a1", "b1", "a2"]


def test_channel_partition_splits_singles_and_agreement():
    b = ["b1", "b2", "b3"]
    c = ["c1", "b2", "c2"]
    b_single, c_single, agree = channel_partition(b, c, k=3)
    assert b_single == ["b1", "b3"]
    assert c_single == ["c1", "c2"]
    assert agree == ["b2"]


def test_agree_alt_priority_order():
    b = ["b1", "b2", "b3"]
    c = ["c1", "b2", "c2"]
    pri = protection_priority("AGREE_ALT", b, c, k=3)
    # agreement first, then interleaved singles
    assert pri == ["b2", "b1", "c1", "b3", "c2"]


def test_floor_arms_use_fixed_quotas():
    b = [f"b{i}" for i in range(15)]
    c = [f"c{i}" for i in range(15)]
    assert protection_priority("FLOOR_B12_C8", b, c, k=20) == \
        b[:12] + c[:8]
    assert protection_priority("FLOOR_B8_C12", b, c, k=20) == \
        b[:8] + c[:12]
    assert protection_priority("FLOOR_B10_C10", b, c, k=20) == \
        b[:10] + c[:10]


def test_arm_ids_fills_from_rrf_and_caps_budget():
    b = ["b1", "b2", "b3"]
    c = ["c1", "b2", "c2"]
    rrf_fill = ["x", "y", "z"]
    ids = arm_ids("AGREE_ALT", b, c, 4, rrf_fill)
    assert len(ids) == 4
    assert len(set(ids)) == len(set(uniq_core(ids)))
    assert ids[:4] == ["b2", "b1", "c1", "b3"]


def test_splice_dedupes_priority_then_fill():
    assert splice_ids(["p1", "p1", "p2"], ["p2", "p3", "p4"], k=3) == \
        ["p1", "p2", "p3"]


def test_protection_functions_take_no_ground_truth():
    forbidden = {"gt", "gt_ids", "counter_ids", "authority_ids",
                 "known_counter_ids", "labels", "label"}
    for fn in (channel_partition, protection_priority, arm_ids):
        params = set(inspect.signature(fn).parameters)
        assert not (params & forbidden), (fn.__name__, params)


def test_evaluate_arm_success_and_trade():
    c = {"c1", "c2"}
    bctr = {"b1"}
    brel = {"r1"}
    ok = evaluate_arm(counter_union={"c1", "c2", "b1"}, relevant_union={"r1"},
                      c_counter=c, b_counter=bctr, b_relevant=brel)
    assert ok["recover_counter"] and ok["noharm"] and ok["success"]
    assert ok["recover_and_noharm_relevant"]
    trade = evaluate_arm(counter_union={"c1", "c2"}, relevant_union={"r1"},
                         c_counter=c, b_counter=bctr, b_relevant=brel)
    assert trade["recover_counter"] and not trade["noharm_counter"]
    assert trade["counter_missing_vs_B"] == ["b1"]
    # the reported-only diagnostic survives a lost incidental B counter
    assert trade["recover_and_noharm_relevant"]
