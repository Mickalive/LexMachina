"""Contract tests for the multilingual counter-authority probe benchmark.

These pin the LOGIC that the frozen hypothesis relies on; they do not re-run the
benchmark and they move no frozen bar.
"""
from __future__ import annotations

import json
from pathlib import Path

from evaluation.multilingual_counter_probe_benchmark import (
    REQUIRED_LANGUAGES, aggregate, measure_member, restricted_index, sha256_file,
    write_freeze,
)


def _member(slug: str, lang: str, *, candidates=(), labelled=(), retrieved=(),
            harness_pass=True, status="MEASURED", n_decisions=10) -> dict:
    return {
        "slug": slug,
        "query_language": lang,
        "status": status,
        "harness_pass": harness_pass,
        "n_decisions": n_decisions,
        "counter_candidate_ids": list(candidates),
        "n_counter_candidates": len(candidates),
        "known_counter_labelled": {"found": len(labelled),
                                   "hit_ids": list(labelled)},
        "known_counter_retrieved": {"found": len(retrieved),
                                    "hit_ids": list(retrieved)},
    }


def test_restricted_index_isolates_one_language_and_both_channels():
    idx = {
        ("q", "baseline", "de"): {"n": 1},
        ("q", "counter", "de"): {"n": 2},
        ("q", "baseline", "it"): {"n": 3},
        ("other", "baseline", "de"): {"n": 4},
    }
    got = restricted_index(idx, "q", "de")
    assert set(got) == {("q", "baseline", "de"), ("q", "counter", "de")}


def test_measure_member_reports_absent_envelope_not_a_guess():
    spec = {"questions": [{"slug": "q", "queries": {"baseline": {"de": "x"},
                                                   "counter": {"de": "y"},
                                                   "norm_tokens": [],
                                                   "limitation_tokens": []},
                           "authority_ids": [], "known_counter_ids": []}],
            "id_match_rules": {"min_core_length": 4}}
    record = measure_member("q", "de", spec, {("q", "baseline", "de"): {}})
    assert record["status"] == "ENVELOPE_ABSENT"
    assert record["envelopes_present"] == {"baseline": True, "counter": False}


def test_aggregate_detects_language_gap():
    members = [
        _member("q", "de", candidates=["a"]),
        _member("q", "fr", candidates=["b"]),
        _member("q", "it", candidates=[]),
    ]
    agg = aggregate(members)
    assert agg["hypotheses"]["H1_retrieval_valid_all_members"] is True
    assert agg["hypotheses"]["H2_counter_yield_language_dependent"] is True
    assert agg["hypotheses"]["H4_probe_valid_every_language_counter_discriminating"] is False
    assert agg["counter_vacuous_languages"] == ["it"]
    assert agg["language_gaps"][0]["languages_with_zero"] == ["it"]


def test_aggregate_all_languages_discriminating_is_valid():
    members = [_member("q", lang, candidates=[f"c-{lang}"]) for lang in REQUIRED_LANGUAGES]
    agg = aggregate(members)
    assert agg["hypotheses"]["H4_probe_valid_every_language_counter_discriminating"] is True
    assert agg["counter_vacuous_languages"] == []


def test_aggregate_h3_union_strictly_greater():
    members = [
        _member("q", "de", candidates=["a"], labelled=["k1"]),
        _member("q", "fr", candidates=["b"], labelled=["k2"]),
        _member("q", "it", candidates=["c"], labelled=["k2"]),
    ]
    agg = aggregate(members)
    reach = agg["known_counter_reach_by_language"]["q"]
    assert reach["n_union"] == 2 and reach["best_single_language"] == 1
    assert reach["union_strictly_greater"] is True
    assert agg["hypotheses"]["H3_known_counter_reach_language_dependent"] is True


def test_aggregate_harness_failure_breaks_h1():
    members = [_member("q", lang, candidates=["x"]) for lang in REQUIRED_LANGUAGES]
    members[0]["harness_pass"] = False
    agg = aggregate(members)
    assert agg["hypotheses"]["H1_retrieval_valid_all_members"] is False
    assert agg["hypotheses"]["H4_probe_valid_every_language_counter_discriminating"] is False


def test_write_freeze_pins_hypothesis_and_is_reproducible(tmp_path: Path):
    hypothesis = tmp_path / "H.json"
    hypothesis.write_text(json.dumps({"frozen": True}), encoding="utf-8")
    out = tmp_path / "FREEZE.json"
    record = write_freeze(123, hypothesis, out)
    assert record["hypothesis_sha256_at_freeze"] == sha256_file(hypothesis)
    assert record["direction_version"] == 68
    assert json.loads(out.read_text())["github_run"] == 123
