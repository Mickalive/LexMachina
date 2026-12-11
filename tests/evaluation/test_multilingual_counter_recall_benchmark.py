"""Contract tests for the per-language FR/DE/IT counter-recall benchmark.

These tests pin the *logic and integrity* of
``evaluation/multilingual_counter_recall_benchmark.py`` without asserting the
measured outcome (that is the claim-bearing result, not a contract):

* the frozen coverage -> verdict rule (robust / language-dependent / vacuous);
* the per-language coverage extractor;
* the frozen marker-rule boolean on explicit row pools;
* frozen authority matching;
* end-to-end internal consistency on the committed 24-envelope cache;
* a NEGATIVE control: removing one cache envelope must fail C3 and produce
  NOT_MEASURED_CONTROL_FAILURE (the benchmark can falsify its own inputs).

No network. No writes to committed result/report paths.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from evaluation import multilingual_counter_recall_benchmark as B  # noqa: E402


# --------------------------------------------------------------------------- #
# pure rule tests
# --------------------------------------------------------------------------- #
def _lang(reach_n: int) -> dict:
    return {"counter_channel": {"reach_n": reach_n},
            "baseline_channel": {"reach_n": 0},
            "counter_marker_fire": False,
            "baseline_marker_fire": False}


def test_verdict_robust_when_all_or_none_covered():
    assert B.verdict_for([["fr", "de", "it"]], 3)[0] == "COUNTER_LANGUAGE_ROBUST"
    assert B.verdict_for([[], ["fr", "de", "it"]], 2)[0] == "COUNTER_LANGUAGE_ROBUST"


def test_verdict_falsified_on_partial_coverage():
    verdict, code = B.verdict_for([["de"]], 3)
    assert verdict == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER"
    assert code == B.EXIT_FALSIFIED
    assert B.verdict_for([["fr", "de"], []], 2)[0] == \
        "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER"


def test_verdict_vacuous_when_no_language_reaches_anything():
    verdict, code = B.verdict_for([[], [], [], []], 0)
    assert verdict == "NOT_MEASURABLE_VACUOUS"
    assert code == B.EXIT_VACUOUS


def test_coverage_for_selects_only_reached_languages():
    per_lang = {"fr": _lang(0), "de": _lang(3), "it": _lang(1)}
    assert B.coverage_for(per_lang) == ["de", "it"]
    assert B.coverage_for({"fr": _lang(0), "de": _lang(0), "it": _lang(0)}) == []


# --------------------------------------------------------------------------- #
# reach / marker helpers
# --------------------------------------------------------------------------- #
def test_reach_matches_by_alnum_core():
    rows = [{"decision_id": "bge_BGE_117_II_415", "canonical_decision_id": "",
             "docket_number": "", "court": "",
             "citation_string_de": "", "citation_string_fr": "",
             "citation_string_it": ""}]
    out = B._reach(["bge_BGE_117_II_415", "bger_4A_332_2025"], rows)
    assert out["reach_n"] == 1
    assert out["hits"] == ["bge_BGE_117_II_415"]
    assert out["missing"] == ["bger_4A_332_2025"]


def _question(norm: str, lim: str) -> dict:
    return {"queries": {"norm_tokens": [norm], "limitation_tokens": [lim]}}


def test_marker_fire_requires_both_tokens_in_one_row():
    q = _question("art. 337", "ausnahme")
    assert B.marker_fire(q, [{"text_head": "Art. 337 OR Ausnahme gilt"}]) is True
    # norm token only / limitation token only / split across rows -> no fire
    assert B.marker_fire(q, [{"text_head": "Art. 337 OR Kündigung"}]) is False
    assert B.marker_fire(q, [{"text_head": "Ausnahme gilt"}]) is False
    assert B.marker_fire(q, [{"text_head": "Art. 337 OR"},
                             {"text_head": "Ausnahme"}]) is False
    assert B.marker_fire(q, []) is False


# --------------------------------------------------------------------------- #
# frozen-input integrity
# --------------------------------------------------------------------------- #
def test_frozen_spec_pin_matches_committed_spec():
    spec = REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
    assert B.sha256_file(spec) == B.FROZEN_SPEC_SHA256


def test_cache_manifest_is_deterministic_and_matches_freeze():
    manifest, entries = B.cache_manifest(
        REPO / "results/evaluation/retrieval_benchmark/cache")
    assert len(entries) == 24
    assert manifest == B.FROZEN_CACHE_MANIFEST_SHA256
    manifest2, _ = B.cache_manifest(
        REPO / "results/evaluation/retrieval_benchmark/cache")
    assert manifest2 == manifest


# --------------------------------------------------------------------------- #
# end-to-end internal consistency + negative control
# --------------------------------------------------------------------------- #
def test_evaluate_is_internally_consistent_and_controls_hold():
    rec = B.evaluate(
        "test_contract",
        REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
        REPO / "results/evaluation/retrieval_benchmark/cache")
    assert rec["population"] == {
        "n_questions": 4, "languages": ["fr", "de", "it"],
        "channels": ["baseline", "counter"], "n_queries": 24}
    # V1 froze C4 as prose-classifier agreement on all 24 queries. The
    # accepted classifier abstains ("und") on keyword COUNTER queries, so V1's
    # own control MUST fail and V1 must refuse to claim. This is the preserved
    # V1 negative (V2 repairs only this control).
    assert rec["controls_all_hold"] is False
    assert rec["controls"]["C4_query_language_classifier_agrees"]["passed"] is False
    for name in ("C1_frozen_spec_sha_unchanged", "C2_cache_manifest_unchanged",
                 "C3_offline_cache_pins_match", "C5_non_vacuity"):
        assert rec["controls"][name]["passed"] is True, name
    assert rec["verdict"] == "NOT_MEASURED_CONTROL_FAILURE"
    assert rec["exit_code"] == B.EXIT_VACUOUS
    # verdict must be the frozen rule applied to the recorded coverages, gated
    # by the control outcome
    verdict, _ = B.verdict_for(
        [q["counter_language_coverage"] for q in rec["questions"]],
        rec["controls"]["C5_non_vacuity"]["observed"][
            "total_counter_channel_known_counter_hits"])
    assert verdict == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER"
    # every question carries all three languages and a disclosure string
    for q in rec["questions"]:
        assert set(q["per_language"]) == {"fr", "de", "it"}
        assert isinstance(q["raw_union_disclosure"], str)
    assert rec["network_calls"] == 0


def test_missing_cache_envelope_fails_control(tmp_path):
    src = REPO / "results/evaluation/retrieval_benchmark/cache"
    dst = tmp_path / "cache"
    shutil.copytree(src, dst)
    victim = sorted(dst.glob("*/*.json"))[0]
    victim.unlink()
    rec = B.evaluate(
        "test_negative_control",
        REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
        dst)
    assert rec["controls"]["C3_offline_cache_pins_match"]["passed"] is False
    assert rec["controls_all_hold"] is False
    assert rec["verdict"] == "NOT_MEASURED_CONTROL_FAILURE"
    assert rec["exit_code"] == B.EXIT_VACUOUS
