#!/usr/bin/env python3
"""Contract tests for evaluation/post_repair_ordered_gate_48223360405.py.

These tests pin the freeze-first and reuse-first properties of the item-(2)
gate + packet-of-record leg cycle. They do NOT edit any frozen bar/rubric and
do NOT write claim-bearing records (the real measurement is executed by the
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

from evaluation import post_repair_ordered_gate_48223360405 as G  # noqa: E402
from evaluation import counter_evidence_quality_benchmark as CQ  # noqa: E402

HYP = REPO / G.HYPOTHESIS_RELPATH
FREEZE = REPO / G.FREEZE_RELPATH
MOUNT = Path("/tmp/lex_accepted/product")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_freeze_pins_hypothesis_digest():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert freeze["hypothesis_sha256_at_freeze"] == sha(HYP)
    assert freeze["hypothesis_file"] == G.HYPOTHESIS_RELPATH
    assert hyp["run_id"] == 48223360405
    assert hyp["direction_version"] == 68


def test_frozen_inputs_are_the_accepted_predicates():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    pins = hyp["frozen_inputs_REPORTED_ONLY"]
    # the D1-D4 predicate instrument is the accepted aac86527 build
    assert pins["evaluation/counter_evidence_quality_benchmark.py"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
    assert sha(Path(CQ.__file__)) == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
    # every repo-relative pin that exists locally must match
    for rel, expected in pins.items():
        if rel.startswith("mount:"):
            continue
        p = REPO / rel
        assert p.is_file(), rel
        assert sha(p) == expected, rel


def test_content_leg_citation_is_by_hash_not_rederived():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    cit = hyp["content_leg_citation_FROZEN"]
    assert cit["path"] == (
        "results/evaluation/post_repair_family_ca_falsifier/47970439386.json")
    assert cit["sha256"] == sha(REPO / cit["path"])
    assert "PENDING_INDEPENDENT_AUDIT" in cit["status"]


def test_packet_leg_vacuous_on_empty_root(tmp_path):
    (tmp_path / "questions").mkdir()
    hyp = {"packet_of_record_FROZEN": {
        "run_id": "SYNTHETIC",
        "mount_relative_root": "questions",
        "vacuity_rule": "synthetic",
    }}
    out = G.packet_leg(hyp, tmp_path, ["candidate-limiting", "limiting"])
    assert out["verdict"] == "VACUOUS_NO_COUNTER_CANDIDATES"
    assert out["n_scored_counter_candidates_total"] == 0


def test_packet_leg_non_vacuous_on_planted_candidate(tmp_path):
    q = tmp_path / "questions"
    q.mkdir()
    clean = ("Considérant que la résiliation du bail suppose le respect de "
             "l'art. 257d CO ; la jurisprudence limite cette règle.")
    bundle = {"decisions": [
        {"decision_id": "SYNTHETIC_CANDIDATE", "counter_status": "limiting",
         "counter_evidence": clean, "full_text": ("x" * 1000) + clean,
         "language": "fr", "counter_evidence_verified": True},
    ]}
    (q / "syn.bundle.json").write_text(json.dumps(bundle), encoding="utf-8")
    hyp = {"packet_of_record_FROZEN": {
        "run_id": "SYNTHETIC", "mount_relative_root": "questions",
        "vacuity_rule": "synthetic"}}
    out = G.packet_leg(hyp, tmp_path, ["candidate-limiting", "limiting"])
    assert out["verdict"] == "NON_VACUOUS_MEASURED"
    assert out["n_scored_counter_candidates_total"] == 1
    assert out["n_counter_evidence_verified_scored_total"] == 1
    assert out["n_defective_verified_scored_total"] == 0


def test_controls_hold_with_frozen_predicate_sha():
    ctrl = G.FAS.controls(
        ["candidate-limiting", "candidate-contrary",
         "contrary_or_exception", "limiting"],
        sha(Path(CQ.__file__)))
    assert ctrl["all_hold"] is True
    names = [c["control"] for c in ctrl["battery"]]
    assert names == [
        "C1_frozen_predicate_instrument_sha",
        "C2_clean_synthetic_row_must_pass",
        "C3_blanked_synthetic_row_must_fail",
        "C4_empty_bundle_must_have_zero_issued",
    ]


@pytest.mark.skipif(not MOUNT.is_dir(), reason="accepted product mount not present")
def test_real_measurement_is_measured_gate_not_yet_and_packet_vacuous():
    rec = G.evaluate("TEST_48223360405")
    assert rec["verdict"] == "MEASURED"
    assert rec["controls"]["all_hold"] is True
    # strict frozen 15-member family is still short of member-for-member parity
    assert rec["precondition_gate"]["H1_precondition_leg_landed"] is True
    assert rec["precondition_gate"][
        "H2_precondition_full_family_regenerated"] is False
    assert "NOT_YET_DISCRIMINATING" in rec["item_2_status"]
    # the named packet carries no scored counter-authority candidate at all
    assert rec["packet_of_record_leg"]["verdict"] == (
        "VACUOUS_NO_COUNTER_CANDIDATES")
    assert rec["packet_of_record_leg"][
        "n_scored_counter_candidates_total"] == 0
    # the standing benchmark of record is untouched and not re-run
    assert rec["no_standing_falsification_rerun"] is True
    assert rec["benchmark_of_record_untouched"] is True
    assert rec["packet_admitted"] is False
    assert rec["human_gate_ready"] is False
