#!/usr/bin/env python3
"""Contract tests for evaluation/fast_mvp_shipped_family_pool_recall.py.

Pins the freeze-first, reuse-first and no-product-import properties of the
run 48770656142 shipped-family pool-recall benchmark. These tests read NO
shipped bundle bytes and perform NO hit reconnaissance: every assertion here
works on the frozen hypothesis, on synthetic rows, or on pure functions.
The claim-bearing measurement is executed only by the instrument.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from evaluation import fast_mvp_shipped_family_pool_recall as I  # noqa: E402
from evaluation.retrieval_gate import gates as G  # noqa: E402
from evaluation.retrieval_gate import frozen as FG  # noqa: E402

HYP = REPO / I.HYPOTHESIS_RELPATH
FREEZE = REPO / I.FREEZE_RELPATH


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def hyp() -> dict:
    return json.loads(HYP.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# freeze-first
# --------------------------------------------------------------------------- #
def test_freeze_pins_hypothesis_and_instrument_digests():
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert freeze["hypothesis_file"] == I.HYPOTHESIS_RELPATH
    assert freeze["hypothesis_sha256_at_freeze"] == sha(HYP)
    assert freeze["instrument_file"] == "evaluation/fast_mvp_shipped_family_pool_recall.py"
    assert freeze["instrument_sha256_at_freeze"] == sha(
        REPO / "evaluation/fast_mvp_shipped_family_pool_recall.py")
    assert freeze["run_id"] == "48770656142"


def test_hypothesis_is_frozen_before_execution(hyp):
    assert hyp["status"] == "FROZEN_BEFORE_EXECUTION"
    assert hyp["run_id"] == "48770656142"
    assert hyp["direction_version"] == 68
    assert hyp["lane"] == "evaluation"
    assert "BEFORE any shipped-bundle decision id" in hyp["order_discipline"]


def test_verdict_vocabulary_and_exit_codes_are_frozen(hyp):
    vocab = hyp["verdict_vocabulary"]
    for key in (I.VERDICT_HELD, I.VERDICT_LOST, "QUERY_LANGUAGE_COVERAGE_COMPLETE",
                "QUERY_LANGUAGE_COVERAGE_INCOMPLETE", I.VERDICT_VACUOUS):
        assert key in vocab, key
    assert hyp["exit_codes"]["0"] == "verdict SHIPPED_FAMILY_POOL_REACH_HELD (controls all held and both H_A1 and H_A2 hold)"
    assert hyp["exit_codes"]["1"] == "verdict SHIPPED_FAMILY_POOL_REACH_LOST (controls held and at least one of H_A1, H_A2 failed)"
    assert hyp["exit_codes"]["2"].startswith("NOT_MEASURED_VACUOUS")


def test_controls_are_frozen(hyp):
    ids = [c["id"] for c in hyp["controls"]]
    assert ids == [
        "C1_frozen_spec_pin",
        "C2_matcher_pin_and_nonvacuity",
        "C3_population_integrity",
        "C4_admissible_pairs_exist",
        "C5_set_relation_discipline",
        "C6_union_equals_concat_match",
        "C7_currency_requirement4_product_pointer",
    ]


def test_claim_ceiling_and_prohibitions_frozen(hyp):
    assert "cannot show that the map is useful to a jurist" in hyp["claim_ceiling"]
    assert hyp["claim_ceiling"].startswith(
        "This benchmark measures whether the retrieved decision pool")
    joined = "\n".join(hyp["prohibited"])
    assert "No Product code is imported" in joined
    assert "No analyst subject mapping" in joined
    assert "retracted product_counter_recall" in joined
    assert "run_bar_gates" in joined


# --------------------------------------------------------------------------- #
# population / admissibility (structural only, no bundle bytes read)
# --------------------------------------------------------------------------- #
def test_members_recipe_reproduces_the_frozen_digest(hyp):
    members = hyp["population_FROZEN"]["members"]
    assert len(members) == hyp["population_FROZEN"]["expected_member_count"] == 51
    assert I.members_digest(members) == hyp["population_FROZEN"]["expected_members_sha256"]
    assert I.members_digest(members) == I.MEMBERS_SHA256


def test_admissibility_is_filename_stem_set_identity(hyp):
    frozen_slugs = set(hyp["frozen_ground_truth"]["authority_ids_by_slug"])
    assert frozen_slugs == set(FG.SLUG_ORDER)
    for rel in hyp["population_FROZEN"]["members"]:
        stem = I.bundle_stem(rel)
        admitted = stem in frozen_slugs
        # exact set identity, no token/fuzzy rule
        assert admitted == (stem in frozen_slugs)
        if rel.startswith("results/product/server_slice/"):
            assert stem == "served" and not admitted
        else:
            assert admitted, rel


def test_expected_role_counts_are_internally_consistent(hyp):
    pop = hyp["population_FROZEN"]
    assert sum(pop["expected_role_counts"].values()) == pop["expected_member_count"]
    assert sum(pop["expected_admissible_role_counts"].values()) == 48
    assert sum(pop["expected_inadmissible_role_counts"].values()) == 3
    assert (sum(pop["expected_admissible_role_counts"].values())
            + sum(pop["expected_inadmissible_role_counts"].values())
            == pop["expected_member_count"])


# --------------------------------------------------------------------------- #
# reuse-first: only accepted predicates, nothing re-implemented
# --------------------------------------------------------------------------- #
def test_frozen_ground_truth_matches_the_accepted_spec(hyp):
    spec = json.loads((REPO / hyp["frozen_ground_truth"]["spec_relpath"])
                      .read_text(encoding="utf-8"))
    assert sha(REPO / hyp["frozen_ground_truth"]["spec_relpath"]) == I.FROZEN_SPEC_SHA256
    assert hyp["frozen_ground_truth"]["spec_sha256"] == I.FROZEN_SPEC_SHA256
    for q in spec["questions"]:
        slug = q["slug"]
        assert (hyp["frozen_ground_truth"]["authority_ids_by_slug"][slug]
                == list(q["authority_ids"]))
        assert (hyp["frozen_ground_truth"]["known_counter_ids_by_slug"][slug]
                == [c["id"] for c in q["known_counter_ids"]])


def test_reused_symbols_are_the_accepted_ones():
    assert I.M.classify_query_language is not None
    assert I.M.distinct_ranked_sequences is not None
    assert I.M._decision_languages is not None
    assert I.MD.mount_head is not None
    assert I.MD._role_key is not None
    assert I.G.authority_recall is G.authority_recall
    assert I.G.known_counter_recall is G.known_counter_recall
    assert I.G.source_rows_valid is G.source_rows_valid
    assert I.G.unique_ids is G.unique_ids
    assert I.G.match_authorities is G.match_authorities
    assert I.FG.FROZEN_SHA256 == I.FROZEN_SPEC_SHA256


def test_matcher_non_vacuity_self_test():
    """C2's frozen self-test: matches the documented id-match rule, and must
    not match an unrelated id."""
    hit = G.match_authorities(["bger_4A_219_2015"],
                              [{"decision_id": "bge_4A 219/2015"}])
    miss = G.match_authorities(["bger_4A_219_2015"],
                               [{"decision_id": "bge_BGE_142_IV_333"}])
    assert hit["bger_4A_219_2015"] == "4a2192015"
    assert miss["bger_4A_219_2015"] is None


def test_instrument_does_not_import_product_code():
    src = (REPO / "evaluation/fast_mvp_shipped_family_pool_recall.py").read_text(
        encoding="utf-8")
    forbidden = ["from product", "import product", "product.search", "product_map",
                 "requests.", "urllib.request", "http.client", "socket."]
    for token in forbidden:
        assert token not in src, token


# --------------------------------------------------------------------------- #
# outcome contract (pure)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("h1,h2,failed,verdict,exit_code,proven", [
    (False, False, [], I.VERDICT_HELD, 0, False),
    (True, False, [], I.VERDICT_LOST, 1, True),
    (False, True, [], I.VERDICT_LOST, 1, True),
    (True, True, [], I.VERDICT_LOST, 1, True),
    (False, False, ["C1_frozen_spec_pin"], I.VERDICT_VACUOUS, 2, None),
    (True, True, ["C3_population_integrity"], I.VERDICT_VACUOUS, 2, None),
])
def test_classify_outcome_contract(h1, h2, failed, verdict, exit_code, proven):
    got_v, got_e, got_p, reason = I.classify_outcome(h1, h2, failed)
    assert (got_v, got_e, got_p) == (verdict, exit_code, proven)
    assert isinstance(reason, str) and reason


def test_control_failure_is_never_a_pass_or_falsification():
    _, _, proven, _ = I.classify_outcome(True, True, ["C4_admissible_pairs_exist"])
    assert proven is None


# --------------------------------------------------------------------------- #
# legs on synthetic data only (no shipped bytes)
# --------------------------------------------------------------------------- #
def _synthetic_population():
    return {
        "records": [
            {"path": "results/product/offline_slice/x/rent-default.bundle.json",
             "stem": "rent-default", "role": "offline/rent-default",
             "query": "Sous quelles conditions un bailleur", "query_sha256": "a",
             "query_language": "fr", "n_decisions": 2, "admitted": True,
             "admitted_to": "rent-default", "decisions": []},
            {"path": "results/product/offline_slice/y/rent-default.bundle.json",
             "stem": "rent-default", "role": "offline/rent-default",
             "query": "Unter welchen Voraussetzungen", "query_sha256": "b",
             "query_language": "de", "n_decisions": 2, "admitted": True,
             "admitted_to": "rent-default", "decisions": []},
            {"path": "results/product/server_slice/z/served.bundle.json",
             "stem": "served", "role": "server/served",
             "query": "Kündigung Mietvertrag Mietrecht", "query_sha256": "c",
             "query_language": "de", "n_decisions": 2, "admitted": False,
             "admitted_to": None, "decisions": []},
        ],
        "admitted_by_slug": {"rent-default": [
            "results/product/offline_slice/x/rent-default.bundle.json",
            "results/product/offline_slice/y/rent-default.bundle.json"]},
        "excluded_by_role": {"server/served": [
            "results/product/server_slice/z/served.bundle.json"]},
    }


def test_leg_b_counts_cells_and_ignores_inadmissible_bundles(hyp):
    out = I.leg_b(hyp, _synthetic_population())
    assert out["status"] == "REPORTED_ONLY"
    assert out["cells_total"] == 4 * 3
    # only fr+de present for rent-default, nothing for the other slugs
    assert out["cells_covered"] == 2
    assert out["holds"] is False
    assert out["verdict"] == I.COV_INCOMPLETE
    assert out["cells"]["rent-default"]["fr"]["covered"] is True
    assert out["cells"]["rent-default"]["it"]["covered"] is False
    # the inadmissible server bundle must never contribute a cell
    assert out["cells"]["rent-default"]["de"]["n_admitted_bundles"] == 1
    assert all("server_slice" not in p
               for c in out["cells"].values()
               for v in c.values()
               for p in v["paths"])


def test_bundle_stem_and_members_digest_are_pure():
    assert I.bundle_stem("results/product/offline_slice/a/b/b-j-r.bundle.json") == "b-j-r"
    assert I.bundle_stem("x.bundle.json") == "x"
    assert I.members_digest(["b", "a"]) == I.members_digest(["a", "b"])
    assert I.members_digest(["a"]) != I.members_digest(["a", "a"])


def test_c5_partition_predicate_handles_interleaved_ids():
    """Regression for repair_1: present and absent that interleave
    alphabetically are still a valid partition.  The first implementation
    compared ``sorted(present) + sorted(absent)`` against ``sorted(frozen)``
    and reported a false failure on exactly this shape."""
    present = ["bge_BGE_146_IV_68", "bger_6B_7_2014", "so_gerichte_BKBES.2026.74"]
    absent = ["bstger_BG.2016.5"]
    frozen = ["bge_BGE_146_IV_68", "bger_6B_7_2014", "bstger_BG.2016.5",
              "so_gerichte_BKBES.2026.74"]
    assert sorted(present + absent) == sorted(frozen)
    assert not (set(present) & set(absent))
    # the shape that must NOT be mistaken for a failure
    assert sorted(present) + sorted(absent) != sorted(frozen)
    # a genuine failure is still caught
    bad_present = ["bge_BGE_146_IV_68"]
    bad_absent = ["bstger_BG.2016.5"]
    assert sorted(bad_present + bad_absent) != sorted(frozen)
