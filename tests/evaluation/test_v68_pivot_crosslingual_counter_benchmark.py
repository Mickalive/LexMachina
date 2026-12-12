"""Contract tests for the committed v68 PIVOT cross-lingual counter benchmark.

Locks the producer deliverable of evaluation run 48966506651 (operational
resume 48972627988) without re-executing it: the committed result is read and
its claim-bearing structure is checked against the frozen hypothesis, the frozen
retrieval spec and the accepted multilingual suite.  A test that re-ran the
benchmark would be a new claim-bearing execution; this file only asserts that
the bytes on disk say what the state block says they say.

The replay/reproducibility measurement is recorded separately (and only) in
results/evaluation/operational_resume_48972627988/benchmark_replay_comparison_*.json
under the operational-resume freeze; it is intentionally NOT a pytest here.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

RESULT_REL = "results/evaluation/v68_pivot_crosslingual_counter/48966506651.json"
COMPARISON_REL = (
    "results/evaluation/v68_pivot_crosslingual_counter/48966506651_COMPARISON.json")
HYPOTHESIS_REL = (
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json")
FREEZE_REL = (
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1.json")
SPEC_REL = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
INSTRUMENT_REL = "evaluation/v68_pivot_crosslingual_counter_benchmark.py"

RESULT_SHA = "7cf19d9f65dd3e7b78668995c24ea100596e5e13ae7133a5537535f43018a9e1"
COMPARISON_SHA = "a1d3118cf4bd451ec1a38c0857fd321686b0c341703cf84ffaed2bb8609b489a"
HYPOTHESIS_SHA = "375b93c09416e2dbafa03346dffe6676c27df7e77dae409ab0297e017138c70f"
FREEZE_SHA = "ff4d35de52570699f18b39b4f15652bdc3cff24556717fad1dc84524fdc9e7cc"
SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_MANIFEST_SHA = "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047"
INSTRUMENT_SHA = "5479bacf04cc9bd6794f795e679a6390c5c5edeb111be93665f8acce1aa76db8"

VERDICT = "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
BURIAL = {
    "corporate-criminal-liability": {"fr": ["bger_6B_7_2014"]},
    "business-judgment-rule": {"de": ["zh_handelsgericht_HG120149"]},
    "petty-theft-dismissal": {"it": ["bge_BGE_130_III_28"]},
}
LANGS = ("fr", "de", "it")


def _load(rel: str) -> dict:
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def _cache_manifest() -> str:
    cache = REPO / CACHE_RELDIR
    h = hashlib.sha256()
    for p in sorted(x for x in cache.rglob("*") if x.is_file()):
        rel = str(p.relative_to(cache))
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def test_committed_result_and_pins_are_byte_stable():
    assert _sha(RESULT_REL) == RESULT_SHA
    assert _sha(COMPARISON_REL) == COMPARISON_SHA
    assert _sha(HYPOTHESIS_REL) == HYPOTHESIS_SHA
    assert _sha(FREEZE_REL) == FREEZE_SHA
    assert _sha(SPEC_REL) == SPEC_SHA
    assert _sha(INSTRUMENT_REL) == INSTRUMENT_SHA
    assert _cache_manifest() == CACHE_MANIFEST_SHA


def test_verdict_and_scope_are_the_frozen_ones():
    rec = _load(RESULT_REL)
    assert rec["schema"] == "lex-evaluation-v68-pivot-crosslingual-counter-benchmark/1"
    assert rec["lane"] == "evaluation"
    assert rec["direction_version"] == 68
    assert rec["run_id"] == "48966506651"
    assert rec["verdict"] == VERDICT
    assert rec["exit_code"] == 1
    assert rec["primary_k"] == 20
    assert rec["secondary_k_reported_only"] == 10
    assert rec["no_new_thresholds"] is True
    assert rec["no_universal_174k_benchmarks"] is True
    assert rec["product_arm"] == "product.query.relevance.rerank_product_bundle"
    assert rec["product_mount_head"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"


def test_four_questions_three_languages_and_twenty_eight_ground_truth_ids():
    rec = _load(RESULT_REL)
    questions = rec["questions"]
    assert len(questions) == 4
    assert {q["slug"] for q in questions} == {
        "corporate-criminal-liability", "business-judgment-rule",
        "petty-theft-dismissal", "rent-default"}
    assert sum(len(q["gt_ids"]) for q in questions) == 28
    assert rec["claim"]["any_known_counter_present"] is True
    for q in questions:
        # the three per-language own arms must be present and keyed by language
        assert set(q["arms"].keys()) == set(LANGS), (q["slug"], list(q["arms"]))


def test_h1_no_added_reach_and_h2_three_burial_cells():
    rec = _load(RESULT_REL)
    assert rec["claim"]["crosslingual_added_by_question"] == {
        "corporate-criminal-liability": [],
        "business-judgment-rule": [],
        "petty-theft-dismissal": [],
        "rent-default": [],
    }
    for q in rec["questions"]:
        assert q["crosslingual_added"] == [], q["slug"]
        expected = BURIAL.get(q["slug"], {})
        for lang in LANGS:
            got = q["crosslingual_buried_by_lang"][lang]
            assert got == expected.get(lang, []), (q["slug"], lang, got)


def test_controls_are_eleven_with_only_c8_reported_only():
    rec = _load(RESULT_REL)
    controls = {c["gate"]: c for c in rec["controls"]}
    assert len(controls) == 11
    assert set(controls) == {
        "C1_frozen_spec_digest", "C2_cache_raw_sha_rehash", "C3_non_vacuity",
        "C4_deterministic_replay_and_rerank", "C5_source_validity_blocking",
        "C6_offline_no_network", "C7_pins_before_after",
        "C8_duplicates_reported_only", "C9_metric_liveness",
        "C10_merged_pool_nonvacuous", "C11_no_forbidden_work"}
    assert controls["C8_duplicates_reported_only"]["passed"] is False
    assert controls["C8_duplicates_reported_only"]["measured"]["reported_only"] is True
    for name, ctrl in controls.items():
        if name != "C8_duplicates_reported_only":
            assert ctrl["passed"] is True, name
    assert rec["claim"]["crosslingual_added_by_question"] is not None


def test_post_execution_pins_unchanged_and_offline():
    rec = _load(RESULT_REL)
    rehash = rec["rehash_after_execution"]
    assert rehash["hypothesis_sha256"] == HYPOTHESIS_SHA
    assert rehash["spec_sha256"] == SPEC_SHA
    assert rehash["cache_manifest_sha256"] == CACHE_MANIFEST_SHA
    assert rehash["mount_head_after"] == rec["product_mount_head"]
    assert rehash["hypothesis_unchanged"] is True
    assert rehash["spec_unchanged"] is True
    assert rehash["cache_manifest_unchanged"] is True
    assert rec["network_calls"] == 0
    assert rec["deterministic_offline_only"] is True


def test_comparison_record_agrees_with_result():
    rec = _load(RESULT_REL)
    comp = _load(COMPARISON_REL)
    assert comp["verdict"] == rec["verdict"]
    assert comp["exit_code"] == rec["exit_code"]
    assert comp["measured"]["n_questions"] == 4
    assert comp["measured"]["n_languages"] == 3
    assert comp["measured"]["n_gt_ids"] == 28
    assert comp["measured"]["n_burial_cells"] == 3
    assert comp["negative_result_preserved"] is True
    assert comp["no_frozen_edit"] is True
    assert comp["no_174k_benchmark_rerun"] is True
    assert comp["human_gate_ready"] is False
