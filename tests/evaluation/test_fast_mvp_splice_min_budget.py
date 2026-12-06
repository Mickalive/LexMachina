"""Unit tests for the frozen helpers of the FAST-MVP minimum-rank-depth
(budget) benchmark (run 47628901891).

These test ONLY pure, label-free depth arithmetic, the exactness properties
the instrument's C12 control relies on, and the sha/key pins of the committed
frontiers the C11 boundary control reads. They never run the shipped reranker
and never build a claim-bearing artifact: the claim-bearing run is
``python -m evaluation.fast_mvp_splice_min_budget_benchmark --run-id ...``.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from evaluation.fast_mvp_reach_protected_splice_benchmark import (  # noqa: E402
    SPLICE_LABELS,
    ids_to_pool_order,
    splice_ids,
)
from evaluation.fast_mvp_splice_min_budget_benchmark import (  # noqa: E402
    ARM_LABELS,
    CACHE_MANIFEST_SHA256,
    CACHE_RELDIR,
    FREEZE_RELPATH,
    HYPOTHESIS_RELPATH,
    K_REFERENCE,
    PRIOR_COMPOSITION_RELPATH,
    PRIOR_COMPOSITION_SHA256,
    PRIOR_SPLICE_RELPATH,
    depth_of,
    k_star_of,
    question_depth,
    satisfies_at,
)

# synthetic pool: 6 rows, cores a..f at the same indices
ROWS = [{"decision_id": f"d{i}", "text": ch} for i, ch in enumerate("abcdef")]
INDEX = {ch: [i] for i, ch in enumerate("abcdef")}
ORDER = [0, 1, 2, 3, 4, 5]


def test_arm_labels_are_frozen():
    assert ARM_LABELS == ("M", "MIN_M", "ALT_M", "MIN_B", "ALT_B")
    assert ARM_LABELS[1:] == SPLICE_LABELS
    assert K_REFERENCE == 20


def test_depth_of_is_one_based_and_none_when_absent():
    d = depth_of(["a", "d", "zzz"], INDEX, [3, 0, 1, 2, 4, 5])
    assert d["a"] == 2          # 'a' row sits at position 1 of the order
    assert d["d"] == 1
    assert d["zzz"] is None     # not carried by the pool at all


def test_question_depth_is_min_over_languages():
    per_lang = {
        "fr": {"g1": 30, "g2": 5},
        "de": {"g1": 7, "g2": 40},
        "it": {"g1": None, "g2": None},
    }
    res = question_depth({"g1", "g2"}, per_lang)
    assert res["k_star"] == 7
    assert res["binding_id"] == "g1"
    assert res["per_id"]["g1"]["depth"] == 7
    assert res["per_id"]["g2"]["depth"] == 5


def test_question_depth_null_when_any_id_unreachable():
    # g2 missing everywhere -> unreachable, even though g1 is reachable
    per_lang = {"fr": {"g1": 3}, "de": {"g1": 3, "g2": None},
                "it": {"g1": 4, "g2": None}}
    res = question_depth({"g1", "g2"}, per_lang)
    assert res["k_star"] is None
    assert res["reason"] == "unreachable"
    assert res["unreachable_ids"] == ["g2"]


def test_k_star_is_max_over_questions_and_null_propagates():
    res = k_star_of({"q1": {"k_star": 30, "binding_id": "x"},
                     "q2": {"k_star": 25, "binding_id": "y"}})
    assert res["k_star"] == 30
    assert res["binding_question"] == "q1"
    assert res["binding_id"] == "x"

    res = k_star_of({"q1": {"k_star": None, "reason": "unreachable"},
                     "q2": {"k_star": 25}})
    assert res["k_star"] is None
    assert res["unreachable_questions"] == ["q1"]


def test_satisfies_at_boundary_is_exact():
    per_lang = {"fr": {"g": 21}, "de": {"g": 21}, "it": {"g": 21}}
    assert not satisfies_at({"g"}, per_lang, K_REFERENCE)
    assert satisfies_at({"g"}, per_lang, K_REFERENCE + 1)
    # union over languages: one language at depth 2 suffices
    per_lang = {"fr": {"g": 40}, "de": {"g": 19}, "it": {"g": None}}
    assert satisfies_at({"g"}, per_lang, K_REFERENCE)
    # empty required set is vacuously satisfied
    assert satisfies_at(set(), per_lang, K_REFERENCE)


def test_satisfies_at20_equals_recover_and_noharm_conjunction():
    """The C11 equivalence, in pure form.

    required = C_counter u B_counter u B_relevant at k=20; the frozen frontier
    says recover AND noharm iff each of those three sets is contained in the
    arm's reach. Both formulations must agree on every synthetic case.
    """
    c_counter, b_counter, b_rel = {"c1", "c2"}, {"b1"}, {"r1"}
    required = c_counter | b_counter | b_rel
    cases = [
        # (arm reaches all three within 20)
        ({"fr": {g: 5 for g in required}}, True),
        # one counter id only at depth 21 -> recover fails or noharm fails
        ({"fr": {**{g: 5 for g in required}, "c1": 21}}, False),
        # baseline counter id missing entirely -> noharm_counter fails
        ({"fr": {g: 5 for g in required if g != "b1"}}, False),
        # relevant id only reachable in a second language at 20
        ({"fr": {g: 5 for g in required if g != "r1"},
          "de": {"r1": 20}}, True),
    ]
    for per_lang, expected in cases:
        sat = satisfies_at(required, per_lang, K_REFERENCE)
        # frontier formulation: each id reached by SOME language at <= 20
        frontier = all(
            any((per_lang.get(l) or {}).get(g) is not None
                and (per_lang.get(l) or {}).get(g) <= K_REFERENCE
                for l in per_lang)
            for g in required)
        assert sat == expected
        assert sat == frontier


def test_full_union_splice_is_unique_and_drawn_from_inputs():
    base = ["a", "b", "c", "d", "e", "f"]
    ctr = ["x", "b", "y", "c", "z", "d"]
    for mode in ("MIN", "ALT"):
        out = splice_ids(base, ctr, mode, k=10 ** 9)
        assert len(set(out)) == len(out)
        assert set(out) <= set(base) | set(ctr)
        # full-union build contains every non-empty input id
        assert set(out) == set(base) | set(ctr)


def test_ids_to_pool_order_maps_to_unique_pool_indices():
    ids = ["d2", "d0", "zzz", "d2", "d5"]
    order = ids_to_pool_order(ids, ROWS)
    assert order == [2, 0, 5]      # unknown id dropped, duplicate collapsed
    assert len(set(order)) == len(order)


def test_freeze_record_pins_match_files_when_present():
    freeze_path = REPO / FREEZE_RELPATH
    if not freeze_path.is_file():
        return  # freeze not yet written; the claim-bearing run refuses to start
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    pins = freeze["pins"]
    hyp = REPO / HYPOTHESIS_RELPATH
    instr = REPO / "evaluation/fast_mvp_splice_min_budget_benchmark.py"
    assert hashlib.sha256(hyp.read_bytes()).hexdigest() == pins["hypothesis_sha256"]
    assert hashlib.sha256(instr.read_bytes()).hexdigest() == pins["instrument_sha256"]


def test_prior_committed_frontiers_exist_with_c11_keys():
    """C11 reads these exact structures; a schema drift must fail here first."""
    splice_path = REPO / PRIOR_SPLICE_RELPATH
    comp_path = REPO / PRIOR_COMPOSITION_RELPATH
    assert splice_path.is_file(), "committed 47624947201 splice frontier missing"
    assert comp_path.is_file(), "committed 47292473016 composition missing"
    assert hashlib.sha256(comp_path.read_bytes()).hexdigest() == \
        PRIOR_COMPOSITION_SHA256

    splice = json.loads(splice_path.read_text(encoding="utf-8"))
    families = {r.get("family") for r in splice.get("splice_frontier", [])}
    assert families == set(SPLICE_LABELS)
    for row in splice["splice_frontier"]:
        assert set(row["per_question"]) == {
            "rent-default", "corporate-criminal-liability",
            "business-judgment-rule", "petty-theft-dismissal"}
        for pq in row["per_question"].values():
            assert {"recover_counter", "noharm_counter",
                    "noharm_relevant"} <= set(pq)

    comp = json.loads(comp_path.read_text(encoding="utf-8"))
    for q in comp["questions"]:
        assert "M_merged_product_user_query" in q["reach_union"]


def test_cache_manifest_helper_matches_freeze_pin():
    cache = REPO / CACHE_RELDIR
    if not cache.is_dir():
        return  # cache not mounted in this environment
    files = sorted(p for p in cache.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p.relative_to(cache)).encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    assert h.hexdigest() == CACHE_MANIFEST_SHA256
    assert len(files) == 24
