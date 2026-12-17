"""Contract tests for the operational-resume verification instrument (50157230929).

These exercise pure helpers and committed-artifact integrity only; they run
no benchmark and touch no product code.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import operational_resume_50157230929 as R
from evaluation import v68_item2_precondition_gate as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_deficit_is_not_masked_by_totals():
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}


def test_marker_detector_absent_token():
    assert G.marker_lines("alpha\nbeta\n", "TOKEN_ABSENT_50157230929") == []


def test_hypothesis_and_instrument_exist_with_freeze_pins():
    hyp = REPO / R.HYP_REL
    freeze = REPO / R.FREEZE_REL
    assert hyp.is_file() and freeze.is_file()
    fdoc = json.loads(freeze.read_text(encoding="utf-8"))
    assert fdoc["hypothesis"]["sha256"] == hashlib.sha256(hyp.read_bytes()).hexdigest()
    inst = REPO / "evaluation/operational_resume_50157230929.py"
    amend_path = REPO / R.AMEND_REL
    if amend_path.is_file():
        adoc = json.loads(amend_path.read_text(encoding="utf-8"))
        assert adoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    else:
        assert fdoc["instrument"]["sha256"] == hashlib.sha256(inst.read_bytes()).hexdigest()
    runner = REPO / "evaluation/run_reused_multiling_prov_tests_50157230929.py"
    assert fdoc["runner"]["sha256"] == hashlib.sha256(runner.read_bytes()).hexdigest()


def test_state_files_posture_and_refs_contract():
    res = R.h3_state_integrity()
    assert res["all_pass"] is True
    for rel, block in res["files"].items():
        assert block["checks"]["all_evidence_refs_resolve_to_files"] is True, rel
        assert block["checks"]["evidence_refs_n_matches_len"] is True, rel


def test_prior_pack_replication_and_report_sha():
    h2 = R.h2_pack_integrity()
    assert h2["checks"]["replication_identical_excl_ts_elapsed"] is True
    assert h2["checks"]["report_verification_sha_prefix_matches"] is True
    assert h2["checks"]["reused_totals_match_report_claim"] is True


def test_snapshot_git_facts_durable_delta_no_promotion():
    h1 = R.h1_snapshot_facts()
    assert h1["checks"]["team_ref_equals_snapshot_head_5040c294"] is True
    assert h1["checks"]["lab_evaluation_unmoved_at_predecessor_head"] is True
    assert h1["checks"]["no_local_audit_ref"] is True
    assert h1["durable_delta_persisted"] is True
    assert h1["promotion_landed"] is False
