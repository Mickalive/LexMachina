#!/usr/bin/env python3
"""Contract tests for evaluation/multilingual_counter_probe_validity.py.

Pins the freeze-first and reuse-first properties of the run 48445475600
benchmark-validity check. These tests do NOT edit any frozen bar/rubric and do
NOT write claim-bearing records (the real measurement is executed by the
instrument with explicit --out-dir/--report-dir).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from evaluation import multilingual_counter_probe_validity as V  # noqa: E402

HYP = REPO / V.HYPOTHESIS_RELPATH
FREEZE = REPO / V.FREEZE_RELPATH
MOUNT = Path("/tmp/lex_accepted/product")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_freeze_pins_hypothesis_digest():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert freeze["hypothesis_sha256_at_freeze"] == sha(HYP)
    assert freeze["hypothesis_file"] == V.HYPOTHESIS_RELPATH
    assert hyp["github_run"] == 48445475600
    assert hyp["direction_version"] == 68


def test_frozen_inputs_are_the_accepted_predicates():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    pins = hyp["frozen_inputs_REPORTED_ONLY"]
    assert pins["evaluation/counter_evidence_quality_benchmark.py"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
    assert pins["evaluation/frozen_bars/RULES_LABEL.json"] == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    for rel, expected in pins.items():
        if rel.startswith("mount:"):
            continue
        p = REPO / rel
        assert p.is_file(), rel
        assert sha(p) == expected, rel


def test_declared_query_language_map_is_reproduced():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    # deterministic classifier must reproduce the frozen declared language on
    # representative queries (no product data needed).
    samples = {
        "Sous quelles conditions un bailleur peut-il résilier un bail d'habitation "
        "pour retard dans le paiement du loyer ?": "fr",
        "Kündigung Mietvertrag Mietrecht": "de",
        "Responsabilità del medico per errore terapeutico: quale obbligo di "
        "diligenza e quale nesso causale devono essere dimostrati ?": "it",
    }
    for text, expected in samples.items():
        assert V.classify_query_language(text) == expected, text
    # the declared map itself is a language in the required vocabulary
    for lang in hyp["query_language_FROZEN"]["declared_map_sha256_to_language"].values():
        assert lang in {"de", "fr", "it"}


def test_distinct_ranked_sequence_counter_is_non_vacuous():
    assert V.distinct_ranked_sequences([("a", "b"), ("a", "b"), ("a", "b")]) == 1
    assert V.distinct_ranked_sequences([("a", "b"), ("b", "a")]) == 2
    assert V.distinct_sets([("a", "b"), ("b", "a"), ("a", "b")]) == 1


@pytest.mark.skipif(not MOUNT.is_dir(), reason="accepted product mount not present")
def test_family_collapses_to_two_result_sets_without_italian_query():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    fam = V.family_diversity(hyp, MOUNT)
    assert fam["n_members"] == 15
    assert fam["distinct_ranked_sequences"] == 2
    assert fam["distinct_query_strings"] == 2
    assert fam["query_languages_present"] == ["de", "fr"]
    assert fam["missing_required_query_languages"] == ["it"]
    # the detector must distinguish the two roles
    assert len({r["ranked_sequence_sha256"] for r in fam["rows"]}) == 2


@pytest.mark.skipif(not MOUNT.is_dir(), reason="accepted product mount not present")
def test_packet_is_multilingual_but_counter_vacuous():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    rules = json.loads((REPO / V.RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(rules["rubric"]["scored_statuses"])
    pkt = V.packet_multilingual(hyp, MOUNT, scored)
    assert pkt["root_present"] is True
    assert pkt["n_bundles"] == 3
    assert pkt["query_languages_present"] == ["de", "fr", "it"]
    assert pkt["n_scored_counter_candidates_total"] == 0
    assert pkt["n_counter_evidence_verified_scored_total"] == 0
    assert pkt["verdict"] == "VACUOUS_NO_COUNTER_CANDIDATES"


@pytest.mark.skipif(not MOUNT.is_dir(), reason="accepted product mount not present")
def test_full_evaluation_proves_benchmark_invalidity():
    rec = V.evaluate("48445475600")
    assert rec["verdict"] == "MEASURED", rec["vacuous_reasons"]
    assert rec["result_verdict"] == "MULTILINGUAL_COUNTER_PROBE_INVALID"
    assert rec["falsification_proven"] is True
    for name in ("H1_family_collapses_to_two_result_sets",
                 "H2_family_lacks_italian_query",
                 "H3_packet_multilingual_but_counter_vacuous",
                 "H4_combined_benchmark_validity_invalid"):
        assert rec["hypotheses"][name] is True, name
    assert rec["controls"]["all_hold"] is True
    # claim ceiling: no posture flag may be true
    assert all(v is False for v in rec["posture"].values())


def test_empty_packet_root_is_not_measured_vacuous(tmp_path):
    # minimal synthetic mount with the family absent -> pin/control failure
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    fake = tmp_path
    # no bundles -> verify what we can without the real mount
    fam_ok = True
    try:
        V.family_diversity(hyp, fake)
    except FileNotFoundError:
        fam_ok = False
    assert fam_ok is False
