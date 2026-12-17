"""Contract tests for the operational-resume verification instrument.

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark and touch no product code.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import operational_resume_50155810858 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50155810858") == []


def test_hypothesis_and_instrument_exist_with_freeze_pins():
    hyp = REPO / R.HYP_REL
    freeze = REPO / R.FREEZE_REL
    assert hyp.is_file() and freeze.is_file()
    fdoc = json.loads(freeze.read_text(encoding="utf-8"))
    assert fdoc["hypothesis"]["sha256"] == hashlib.sha256(hyp.read_bytes()).hexdigest()
    inst = REPO / "evaluation/operational_resume_50155810858.py"
    assert fdoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()


def test_state_files_posture_and_refs_contract():
    res = R.h3_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel


def test_result488_digest_matches_report_claim():
    h2 = R.h2_deliverable_integrity()
    assert h2["checks"]["result_exists"] is True
    assert h2["checks"]["report_claimed_result_sha_prefix_matches"] is True
    assert h2["checks"]["recorded_controls_all_true"] is True
