"""Contract tests for FAST-MVP CA falsifier run 46326385589.

Pins freeze-first contract, pin integrity, reuse of frozen predicates, and
the committed result's internal consistency. Does not re-run measurement into
committed paths and does not touch frozen rubrics/thresholds.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from evaluation import fast_mvp_ca_falsifier_46326385589 as F  # noqa: E402

RUN_ID = "46326385589"
REC_PATH = _REPO_ROOT / "results/evaluation/fast_mvp_ca_falsifier/46326385589.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rec() -> dict:
    return json.loads(REC_PATH.read_text(encoding="utf-8"))


def test_hypothesis_and_freeze_digest_bound():
    hyp = json.loads((_REPO_ROOT / F.HYPOTHESIS_RELPATH).read_text(encoding="utf-8"))
    freeze = json.loads((_REPO_ROOT / F.FREEZE_RELPATH).read_text(encoding="utf-8"))
    assert hyp["frozen_before_execution"] is True
    assert hyp["run_id"] == RUN_ID
    assert freeze["hypothesis_sha256_at_freeze"] == _sha(_REPO_ROOT / F.HYPOTHESIS_RELPATH)
    rec = _rec()
    assert rec["hypothesis"]["sha256"] == freeze["hypothesis_sha256_at_freeze"]


def test_repo_and_mount_pins_present_in_freeze():
    freeze = json.loads((_REPO_ROOT / F.FREEZE_RELPATH).read_text(encoding="utf-8"))
    repo = freeze["expected_repo_pins_before_execution"]
    mount = freeze["expected_mount_pins_before_execution"]
    assert repo["evaluation/counter_evidence_quality_benchmark.py"] == "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
    assert repo["evaluation/mapping_free_recall_falsifier.py"] == "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302"
    assert repo["evaluation/frozen_bars/RULES_LABEL.json"] == "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
    assert mount["mount:/tmp/lex_accepted/product @ head"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert len([k for k in mount if k.endswith('.bundle.json')]) == 6


def test_instrument_reuses_frozen_predicates_no_reimplementation():
    src = Path(F.__file__).read_text(encoding="utf-8")
    assert "from evaluation import counter_evidence_quality_benchmark as CQ" in src
    assert "from evaluation import mapping_free_recall_falsifier as MF" in src
    assert "CQ.classify_verified_row" in src
    assert "MF.counter_authority_surface" in src
    assert "def classify_verified_row" not in src
    assert "def counter_authority_surface" not in src


def test_record_pins_controls_and_posture():
    rec = _rec()
    assert rec["frozen_input_rehash"]["before"]["all_match"] is True
    assert rec["frozen_input_rehash"]["after"]["all_match"] is True
    assert rec["controls"]["all_hold"] is True
    assert rec["product_mount_head"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert rec["packet_admitted"] is False
    assert rec["machine_gate_ready"] is False
    assert rec["human_gate_ready"] is False
    assert rec["ready_for_owner_session"] is False
    assert rec["owner_decision_required"] is False
    assert rec["no_new_thresholds"] is True
    assert rec["no_174k_benchmark_rerun"] is True
    assert rec["benchmark_of_record_untouched"] is True
    assert rec["packet_of_record_39319405429_untouched"] is True


def test_record_verdict_consistent_with_aggregate():
    rec = _rec()
    agg = rec["aggregate"]
    assert rec["verdict"] == "SOUND_COUNTER_ROW_PRESENT"
    assert rec["exit_code"] == 0
    assert agg["n_defective_verified_scored_rows_total"] == 0
    assert agg["n_enriched_with_sound_counter_row"] >= 1
    # every verified scored row must be defect-free
    for b in rec["bundles"]:
        for r in b["verified_scored_rows"]:
            assert r["defects"] == []
            assert r["class"] == "COUNTER_REASONING"


def test_population_has_expected_shape():
    rec = _rec()
    assert rec["aggregate"]["n_bundles"] == 6
    assert rec["aggregate"]["n_enriched"] == 5
    labels = {b["label"] for b in rec["bundles"]}
    assert "server_first_page_40247189361" in labels
    first = next(b for b in rec["bundles"] if b["label"] == "server_first_page_40247189361")
    assert first["enriched"] is False
    assert first["frozen_surface_gate"]["n_issued"] == 0
