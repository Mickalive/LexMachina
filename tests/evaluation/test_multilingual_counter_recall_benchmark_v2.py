"""Contract tests for the V2 repaired-control counter-recall benchmark.

Pins (1) the V2 language-sanity logic (baseline prose agreement + plan
fidelity + keyword abstention diagnostic), (2) end-to-end internal consistency
on the committed cache, (3) that V1's result file is not mutated by V2, and
(4) a NEGATIVE control showing V2 still refuses to claim on bad inputs.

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

from evaluation import multilingual_counter_recall_benchmark_v2 as B2  # noqa: E402
from evaluation import multilingual_counter_recall_benchmark as B1  # noqa: E402


def _item(slug, channel, lang, query):
    return {"slug": slug, "channel": channel, "language": lang,
            "query": query, "query_key": f"{channel}:{slug}:{lang}"}


def _spec() -> dict:
    # natural-language baseline strings are the frozen spec's own baseline
    # (the accepted prose classifier recognises these; short toy sentences can
    # legitimately classify as "und").
    return {"questions": [{
        "slug": "q1",
        "queries": {
            "baseline": {
                "fr": "Sous quelles conditions un bailleur peut-il résilier un bail d'habitation pour retard dans le paiement du loyer ?",
                "de": "Unter welchen Voraussetzungen kann der Vermieter einen Wohnmietvertrag wegen Zahlungsverzug kündigen?",
                "it": "In quali condizioni il locatore può risolvere un contratto di locazione per ritardo nel pagamento dell'affitto?",
            },
            "counter": {"fr": "art. 337", "de": "art. 337", "it": "art. 337"},
        },
    }]}


def _plan(spec: dict) -> list[dict]:
    out = []
    for q in spec["questions"]:
        for channel in ("baseline", "counter"):
            for lang in ("fr", "de", "it"):
                out.append(_item(q["slug"], channel, lang,
                                 q["queries"][channel][lang]))
    return out


def test_language_sanity_passes_on_definitional_map():
    spec = _spec()
    out = B2.language_sanity(spec, _plan(spec))
    assert out["baseline_mismatches"] == []
    assert out["fidelity_mismatches"] == []
    # keyword counter queries are recorded as abstentions, not failures
    assert len(out["abstentions"]) <= 3
    assert all(a["declared"] in ("fr", "de", "it") for a in out["abstentions"])


def test_language_sanity_flags_plan_fidelity_mismatch():
    spec = _spec()
    plan = _plan(spec)
    plan[0]["query"] = "totally different text"
    out = B2.language_sanity(spec, plan)
    assert len(out["fidelity_mismatches"]) == 1
    assert out["fidelity_mismatches"][0]["query_key"] == plan[0]["query_key"]


def test_v2_end_to_end_holds_controls_and_matches_frozen_rule():
    v1_path = REPO / B2.V1_RESULT_RELPATH
    v1_sha_before = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    rec = B2.evaluate_v2(
        "test_contract_v2",
        REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
        REPO / "results/evaluation/retrieval_benchmark/cache")

    assert rec["controls_all_hold"] is True
    assert "C4_query_language_classifier_agrees" not in rec["controls"]
    assert rec["controls"]["C4a_baseline_prose_classifier_agrees"]["passed"] is True
    assert rec["controls"]["C4a_baseline_prose_classifier_agrees"]["observed"][
        "n_baseline_queries"] == 12
    assert rec["controls"]["C4b_plan_fidelity_24_of_24"]["passed"] is True
    diag = rec["reported_only_diagnostics"][
        "counter_keyword_classifier_abstention"]
    assert diag["n_counter_queries"] == 12
    assert 0 <= diag["n_abstentions"] <= 12
    assert "C4a" not in json.dumps(rec["reported_only_diagnostics"])

    verdict, _ = B1.verdict_for(
        [q["counter_language_coverage"] for q in rec["questions"]],
        rec["controls"]["C5_non_vacuity"]["observed"][
            "total_counter_channel_known_counter_hits"])
    assert rec["verdict"] == verdict
    assert rec["population"] == {
        "n_questions": 4, "languages": ["fr", "de", "it"],
        "channels": ["baseline", "counter"], "n_queries": 24}
    assert rec["v1_preserved_negative"] is not None
    assert rec["network_calls"] == 0

    # V2 must not mutate V1's claim-bearing result file
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha_before


def test_v2_negative_control_refuses_to_claim(tmp_path):
    src = REPO / "results/evaluation/retrieval_benchmark/cache"
    dst = tmp_path / "cache"
    shutil.copytree(src, dst)
    sorted(dst.glob("*/*.json"))[0].unlink()
    rec = B2.evaluate_v2(
        "test_negative_control_v2",
        REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
        dst)
    assert rec["controls"]["C3_offline_cache_pins_match"]["passed"] is False
    assert rec["controls_all_hold"] is False
    assert rec["verdict"] == "NOT_MEASURED_CONTROL_FAILURE"
    assert rec["exit_code"] == B1.EXIT_VACUOUS
