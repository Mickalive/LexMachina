"""Contract tests for the FAST-MVP counter-authority LOSS ATTRIBUTION benchmark.

Everything here is OFFLINE over committed bytes and synthetic ranks: no network,
no product import, no TF-IDF fit, no real cached-cell rerank. The main run of
the instrument (after the freeze-first commit) exercises the shipped reranker
and the no-splice ablation; these tests pin the parts that must stay true
regardless of the outcome:

1. the hypothesis, instrument and freeze digests agree with each other;
2. the frozen population pins (spec sha, 24-file cache manifest) are intact;
3. the hypothesis freezes BOTH arms and the exact ablation knob;
4. the status classifier and the federal/cantonal split behave as specified;
5. the instrument declares no network, no frozen edit and a false posture.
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

INSTRUMENT = _REPO_ROOT / "evaluation/fast_mvp_ca_loss_attribution_benchmark.py"
HYPOTHESIS = _REPO_ROOT / (
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_HYPOTHESIS_V1.json")
FREEZE = _REPO_ROOT / (
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_FREEZE_V1.json")
SPEC = _REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
CACHE = _REPO_ROOT / "results/evaluation/retrieval_benchmark/cache"

SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_MANIFEST_SHA = "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047"
SHIPPED = "product.query.relevance.rerank_product_bundle"
KNOB = "REMOTE_HEAD_RECALL_MAX_MOVED"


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
    import evaluation.fast_mvp_ca_loss_attribution_benchmark as bench

    freeze = _json(FREEZE)
    assert _sha(HYPOTHESIS) == freeze["hypothesis"]["sha256"]
    assert _sha(HYPOTHESIS) == bench.HYPOTHESIS_SHA256
    assert _sha(INSTRUMENT) == freeze["instrument"]["sha256"]
    assert freeze["frozen_before_execution"] is True
    assert freeze["product_mount"]["shipped_product_arm"] == SHIPPED


def test_frozen_population_pins_are_intact():
    assert _sha(SPEC) == SPEC_SHA
    n_files, manifest = _cache_manifest()
    assert n_files == 24
    assert manifest == CACHE_MANIFEST_SHA
    freeze = _json(FREEZE)
    assert freeze["cache"]["n_files"] == 24
    assert freeze["cache"]["manifest_sha256"] == CACHE_MANIFEST_SHA
    assert freeze["frozen_spec"]["sha256"] == SPEC_SHA


def test_hypothesis_freezes_both_arms_and_the_exact_ablation_knob():
    hyp = _json(HYPOTHESIS)
    arms = hyp["product_arm_FROZEN"]
    assert arms["shipped_arm"]["function"] == SHIPPED
    assert arms["shipped_arm"]["module_defaults"] is True
    assert arms["no_federal_splice_ablation_arm"]["function"] == SHIPPED
    assert KNOB in arms["no_federal_splice_ablation_arm"]["change"]
    assert arms["no_federal_splice_ablation_arm"]["accepted_default_value"] == 3
    assert arms["recalled_dead_helper_NOT_measured"] == "product.query.retrieval.retrieve"
    assert hyp["metrics_FROZEN"]["k"] == 20
    assert hyp["metrics_FROZEN"]["no_new_threshold"] is True


def test_hypothesis_declares_no_network_no_frozen_edit_and_false_posture():
    hyp = _json(HYPOTHESIS)
    assert "no universal-174k benchmark" in " ".join(hyp["not_in_scope"])
    assert "no live OpenCaseLaw fetch" in " ".join(hyp["not_in_scope"])
    assert "no serve verdict" in " ".join(hyp["not_in_scope"])
    assert "network_calls=0" in hyp["claim_ceiling"]
    # the freeze is claim-bearing only after an execution, which the state file
    # records separately; the freeze itself makes no human-gate claim.
    assert "human-gate" in hyp["claim_ceiling"]


def test_status_classifier_matches_the_frozen_definitions():
    from evaluation.fast_mvp_ca_loss_attribution_benchmark import _classify

    k = 20
    assert _classify(None, None, False, k) == "absent_from_ocl"
    assert _classify(5, 3, True, k) == "retained"
    assert _classify(16, 22, True, k) == "product_loss"
    assert _classify(16, None, True, k) == "product_loss"
    assert _classify(25, 22, True, k) == "below_input_k"
    assert _classify(None, 3, True, k) == "below_input_k"


def test_federal_cantonal_split_uses_only_the_three_federal_courts():
    from evaluation.fast_mvp_ca_loss_attribution_benchmark import FEDERAL_COURTS

    assert FEDERAL_COURTS == frozenset({"bger", "bge", "bstger"})
    assert "ge_gerichte" not in FEDERAL_COURTS
    assert "bge_egmr" not in FEDERAL_COURTS


def test_named_loss_is_the_committed_prior_measurement():
    hyp = _json(HYPOTHESIS)
    loss = hyp["prior_result_FROZEN"]["named_loss"]
    assert loss["query_key"] == "counter:petty-theft-dismissal:fr"
    assert loss["gt_id"] == "ge_gerichte_CAPH_107_2004"
    assert loss["input_rank"] == 16
    assert loss["product_rank"] == 22
    assert loss["k"] == 20
    assert _sha(_REPO_ROOT / hyp["prior_result_FROZEN"]["path"]) == (
        hyp["prior_result_FROZEN"]["sha256"])
