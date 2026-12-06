"""Unit tests for the frozen construction helpers of the FAST-MVP
reach-protected-splice benchmark (run 47624947201).

These test ONLY the pure, label-free list construction and the depth-curve
diagnostic. They never touch the frozen retrieval cache, the product mount or
any ground-truth set, so they are not a claim-bearing execution of the
benchmark: the claim-bearing run is
``python -m evaluation.fast_mvp_reach_protected_splice_benchmark``.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from evaluation.fast_mvp_reach_protected_splice_benchmark import (  # noqa: E402
    INF_RANK,
    SPLICE_LABELS,
    _ordered_union,
    _rank_map,
    min_depth_curve,
    splice_ids,
)

BASE = ["a", "b", "c", "d", "e", "f"]
CTR = ["x", "b", "y", "c", "z", "d"]


def test_family_labels_are_frozen():
    assert SPLICE_LABELS == ("MIN_M", "ALT_M", "MIN_B", "ALT_B")


def test_rank_map_first_occurrence_only():
    assert _rank_map(["a", "b", "a", "c"]) == {"a": 0, "b": 1, "c": 3}
    assert _rank_map(["", None, "a"]) == {"a": 2}


def test_ordered_union_drops_empty_and_duplicates():
    assert _ordered_union(["a", "", "b"], ["c", "a", "d"]) == ["a", "b", "c", "d"]


def test_min_keeps_best_rank_of_either_head():
    # 'x' is only in the counter head at rank 0 -> min-rank 0, served first.
    out = splice_ids(BASE, CTR, "MIN", k=3)
    assert out == ["a", "x", "b"]


def test_min_promotes_counter_rows_over_later_base_rows():
    out = splice_ids(["a", "b", "c", "d"], ["x", "y", "z"], "MIN", k=4)
    # min-ranks: a=0, x=0, b=1, y=1, c=2, z=2, d=3
    assert out == ["a", "x", "b", "y"]


def test_min_treats_missing_rank_as_infinite():
    assert INF_RANK > 10 ** 6
    out = splice_ids(["a"], ["z", "y"], "MIN", k=3)
    # 'a' has (0,0,inf); 'z' has (0,inf,1); 'y' has (1,inf,2)
    assert out == ["a", "z", "y"]


def test_min_is_bounded_by_k_and_unique():
    out = splice_ids(BASE, CTR, "MIN", k=4)
    assert len(out) == 4
    assert len(set(out)) == 4
    assert set(out) <= set(BASE) | set(CTR)


def test_alt_strict_round_robin():
    out = splice_ids(BASE, CTR, "ALT", k=6)
    # a, x, b(skip: 'b' is base[1] and already? no - base[1]='b' not yet taken)
    # sequence: base[0]='a', ctr[0]='x', base[1]='b', ctr[1]='b'(taken),
    #            base[2]='c', ctr[2]='y'
    assert out == ["a", "x", "b", "c", "y", "d"]


def test_alt_exhausted_side_continues_from_the_other():
    out = splice_ids(["a", "b", "c", "d"], ["x"], "ALT", k=4)
    assert out == ["a", "x", "b", "c"]


def test_alt_respects_k():
    assert len(splice_ids(BASE, CTR, "ALT", k=5)) == 5


def test_splice_rejects_unknown_mode():
    import pytest
    with pytest.raises(ValueError):
        splice_ids(BASE, CTR, "RRF")


def test_min_depth_curve_counts_best_rank_at_least_t():
    curve = min_depth_curve(BASE, CTR, k=6)
    assert len(curve) == 6
    # best ranks over the 9-id union: a=0 x=0 b=1 c=2 y=2 d=3 e=4 z=4 f=5
    assert curve == [3, 5, 6, 8, 9, 9]
    assert curve == sorted(curve)  # non-decreasing by construction
    assert curve[-1] == len(_ordered_union(BASE, CTR))


def test_depth_curve_equals_union_size_at_t_large_enough():
    curve = min_depth_curve(["a", "b"], ["c", "d"], k=4)
    # best ranks: a=0, b=1, c=0, d=1 -> every id qualifies from t=1 on
    assert curve == [4, 4, 4, 4]
