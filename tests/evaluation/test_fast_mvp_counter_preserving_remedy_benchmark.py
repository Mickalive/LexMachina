"""Contract tests for the FAST-MVP counter-preserving remedy benchmark.

These tests pin the PURE remedy/metric helpers and the freeze linkage; they do
not import the product mount or touch the network. The claim-bearing execution
is a separate, freeze-first run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation.fast_mvp_counter_preserving_remedy_benchmark import (
    HYPOTHESIS_RELPATH,
    HYPOTHESIS_SHA256,
    FREEZE_RELPATH,
    K_PRIMARY,
    REMEDY_FAMILIES,
    REMEDY_QUOTAS,
    reached_from_ids,
    remedy_ids,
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


def test_frozen_quota_family_vocabulary():
    assert REMEDY_FAMILIES == ("CPM", "LF")
    assert REMEDY_QUOTAS == (5, 10, 15, 20)
    assert K_PRIMARY == 20


def test_remedy_q_full_puts_counter_head_first():
    base = [f"b{i}" for i in range(50)]
    ctr = [f"c{i}" for i in range(30)]
    ids = remedy_ids(base, ctr, 20)
    assert ids[:20] == ctr[:20]
    assert len(ids) == 20


def test_remedy_q_quota_reserves_counter_slots_and_caps_budget():
    base = [f"b{i}" for i in range(50)]
    ctr = [f"c{i}" for i in range(30)]
    ids = remedy_ids(base, ctr, 5)
    assert len(ids) == 20
    assert len(set(ids)) == 20
    # first k-q slots are the base head
    assert ids[:15] == base[:15]
    # the guaranteed counter quota is present
    assert all(c in ids for c in ctr[:5])
    assert not any(c in ids for c in ctr[5:])


def test_remedy_dedupes_intersection_and_skips_empty():
    base = ["x", "", "y", "z"]
    ctr = ["x", "z", "w", ""]
    # priority = base[:2] + ctr[:2] + base[2:] + ctr[2:]
    #          = [x, "", x, z, y, z, w, ""] -> first 4 unique non-empty
    ids = remedy_ids(base, ctr, 2, k=4)
    assert ids == ["x", "z", "y", "w"]


def test_remedy_short_pool_returns_available_only():
    base = ["a", "b"]
    ctr = ["c"]
    ids = remedy_ids(base, ctr, 5, k=20)
    assert ids == ["a", "b", "c"]


def test_reached_from_ids_core_match_and_cutoff():
    gt = ["bge_BGE_117_II_415"]
    assert reached_from_ids(gt, ["BGE 117 II 415"], 20) == {"bge_BGE_117_II_415"}
    # beyond the k cutoff -> not reached
    ids = ["noise"] * 20 + ["bge_BGE_117_II_415"]
    assert reached_from_ids(gt, ids, 20) == set()


def test_reached_from_ids_empty_is_empty():
    assert reached_from_ids(["a"], [], 20) == set()
