"""Contract tests for the FAST-MVP SHIPPED-reranker recall@K benchmark.

Everything here is OFFLINE over committed bytes and synthetic rows: no network,
no product import, no TF-IDF fit, no real cached-cell rerank. The main run of
the instrument (after the freeze-first commit) exercises the shipped reranker;
these tests pin the parts that must stay true regardless of the outcome:

1. the hypothesis, instrument and freeze digests agree with each other;
2. the frozen population pins (spec sha, 24-file cache manifest) are intact;
3. the cell -> shipped-reranker input mapping preserves order and provenance;
4. the reranked order maps back to input row indices deterministically;
5. the instrument targets the shipped function, not the recalled dead helper.
"""
from __future__ import annotations

import hashlib
import json
import py_compile
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

INSTRUMENT = _REPO_ROOT / "evaluation/fast_mvp_shipping_reranker_recall_benchmark.py"
HYPOTHESIS = _REPO_ROOT / "evaluation/FAST_MVP_SHIPPING_RERANKER_RECALL_47065210832_HYPOTHESIS_V1.json"
FREEZE = _REPO_ROOT / "evaluation/FAST_MVP_SHIPPING_RERANKER_RECALL_47065210832_FREEZE_V1.json"
SPEC = _REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
CACHE = _REPO_ROOT / "results/evaluation/retrieval_benchmark/cache"

SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_MANIFEST_SHA = "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047"
SHIPPED = "product.query.relevance.rerank_product_bundle"
RECALLED = "product.query.retrieval.retrieve"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _cache_manifest() -> tuple[int, str]:
    files = sorted(p for p in CACHE.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p.relative_to(CACHE)).encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return len(files), h.hexdigest()


def test_instrument_compiles_from_committed_tree():
    py_compile.compile(str(INSTRUMENT), doraise=True)


def test_hypothesis_freeze_and_instrument_digests_agree():
    import evaluation.fast_mvp_shipping_reranker_recall_benchmark as bench

    freeze = _json(FREEZE)
    assert _sha(HYPOTHESIS) == freeze["hypothesis"]["sha256"]
    assert _sha(HYPOTHESIS) == bench.HYPOTHESIS_SHA256
    assert _sha(INSTRUMENT) == freeze["instrument"]["sha256"]
    assert freeze["frozen_before_execution"] is True
    assert freeze["product_mount"]["shipped_product_arm"] == SHIPPED
    assert freeze["product_mount"]["recalled_product_arm"] == RECALLED


def test_frozen_population_pins_are_intact():
    assert _sha(SPEC) == SPEC_SHA
    n_files, manifest = _cache_manifest()
    assert n_files == 24
    assert manifest == CACHE_MANIFEST_SHA
    freeze = _json(FREEZE)
    assert freeze["cache"]["n_files"] == 24
    assert freeze["cache"]["manifest_sha256"] == CACHE_MANIFEST_SHA


def test_hypothesis_freezes_the_shipped_arm_and_the_same_rules():
    hyp = _json(HYPOTHESIS)
    frozen_arm = hyp["product_arm_FROZEN"]["function"]
    assert frozen_arm.startswith(SHIPPED)
    assert not frozen_arm.startswith(RECALLED)
    assert hyp["provenance_finding_STATIC"]["claim"].startswith(RECALLED)
    # same population, ground truth and k as the recalled benchmark
    assert hyp["metrics_FROZEN"]["retention_at_k"].startswith("|gt in first k")
    rule = hyp["success_rule_FROZEN"]["product_claim_rule"]
    assert "product_retention@20 >= input_retention@20" in rule
    assert "product_hits@20 >= input_hits@20" in rule
    assert "nine" not in rule  # rule is not silently re-parameterised here


def _cell():
    return {
        "query_key": "synthetic:test:de",
        "slug": "rent-default",
        "channel": "counter",
        "language": "de",
        "query": "Mietvertrag Kündigung Retard Zahlung",
        "raw_docs": [
            {"decision_id": "a", "title": "A", "regeste": "Miete", "snippet": "s1"},
            {"decision_id": "b", "title": "B", "regeste": "Loyer", "snippet": "s2"},
            {"decision_id": "c", "title": "C", "regeste": "Locazione", "snippet": "s3"},
        ],
        "rows": [
            {"decision_id": "a", "court": "bger", "language": "de",
             "relevance_score": 40.0, "citation_string_de": "BGer a"},
            {"decision_id": "b", "court": "ge_gerichte", "language": "de",
             "relevance_score": 50.0, "citation_string_de": "Gericht b"},
            {"decision_id": "c", "court": "bger", "language": "de",
             "relevance_score": 30.0, "citation_string_de": "BGer c"},
        ],
    }


def test_product_decisions_preserve_order_and_provenance():
    from evaluation.fast_mvp_shipping_reranker_recall_benchmark import (
        build_product_decisions,
    )

    decisions = build_product_decisions(_cell())
    assert [d["_src_index"] for d in decisions] == [0, 1, 2]
    assert [d["decision_id"] for d in decisions] == ["a", "b", "c"]
    assert [d["score"] for d in decisions] == [40.0, 50.0, 30.0]
    assert all(d["channels"] == ["search"] for d in decisions)
    # the mapping key must never leak into the scored document text
    for d in decisions:
        assert "_src_index" not in d["full_text"]
        assert d["full_text"]  # gates.row_text over the raw doc
        assert d["citation"].startswith(("BGer", "Gericht"))


def test_rerank_order_round_trips_to_input_rows_and_is_deterministic():
    from evaluation.fast_mvp_shipping_reranker_recall_benchmark import rerank_order

    def reverse_rerank(bundle):
        bundle = dict(bundle)
        bundle["decisions"] = list(reversed(bundle["decisions"]))
        bundle["provenance"] = {
            "product_rerank": {"method": "synthetic_reverse",
                               "remote_head_recall": {"n_spliced": 0}},
        }
        return bundle

    order1, ids1, prov1 = rerank_order(reverse_rerank, _cell())
    order2, ids2, _ = rerank_order(reverse_rerank, _cell())
    assert order1 == [2, 1, 0]
    assert ids1 == ["c", "b", "a"]
    assert order1 == order2 and ids1 == ids2
    assert prov1["method"] == "synthetic_reverse"


def test_instrument_targets_the_shipped_not_the_recalled_function():
    import ast

    source = INSTRUMENT.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name)
    # the shipped function is imported by name; the recalled helper is not
    assert "rerank_product_bundle" in imported
    assert "retrieve" not in imported
    assert "product.query.relevance" in {
        n.module for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module
    }
    assert "product.query.retrieval" not in {
        n.module for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module
    }
