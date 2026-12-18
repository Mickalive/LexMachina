"""Contract tests for operational resume 50198420080 (resumed snapshot 50196463343).

These tests validate the committed verification record and state bookkeeping of
this resume pack. They never execute a benchmark, falsifier, probe or any
network call.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN_DIR = REPO / "results/evaluation/operational_resume_50196463343"
VERIF = RUN_DIR / "verification.json"
HYP = REPO / "evaluation/OPERATIONAL_RESUME_50198420080_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_50198420080_FREEZE_V1.json"
INSTR = REPO / "evaluation/operational_resume_50196463343.py"
STATE_UPDATE = REPO / "evaluation/state_update_50198420080.py"
REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_50196463343_AUDIT_READY.md"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def test_freeze_pins_match_hypothesis_instrument_and_test():
    freeze = _load(FREEZE)
    assert freeze["frozen_before_execution"] is True
    assert freeze["hypothesis"]["sha256"] == _sha(HYP)
    assert freeze["instrument"]["sha256"] == _sha(INSTR)
    assert freeze["test"]["sha256"] == _sha(
        REPO / "tests/evaluation/test_operational_resume_50196463343.py")


def test_hypothesis_expected_pins_match_committed_files():
    hyp = _load(HYP)
    pins = hyp["expected_pins"]
    assert pins["snapshot_head"] == "8f47ad5cdd090ec205753f5b26e7248e7561395f"
    assert pins["lab_evaluation_head"] == "84ad0cee2119a6f8f287efd4e1f76849000eead6"
    assert _sha(REPO / "results/evaluation/operational_resume_50195507027/verification.json") \
        == pins["prior_50195507027_verification_sha256"]
    assert _sha(REPO / "reports/evaluation/OPERATIONAL_RESUME_50195507027_AUDIT_READY.md") \
        == pins["prior_50195507027_report_sha256"]
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") \
        == pins["correction_note_sha256"]
    assert _sha(REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json") \
        == pins["falsifier_40105794124_sha256"]


def test_verification_verdict_and_core_sections_pass():
    v = _load(VERIF)
    assert v["schema"] == "lex-evaluation-operational-resume/1"
    assert v["run_id"] == "50198420080"
    assert v["resumed_run_id"] == "50196463343"
    assert v["snapshot_head"] == "8f47ad5cdd090ec205753f5b26e7248e7561395f"
    assert v["verdict"] == "SNAPSHOT_50196463343_VERIFIED_AUDIT_READY"
    assert v["exit_code"] == 0
    assert v["failed_controls"] == []
    assert v["H1_snapshot_git_facts"]["all_pass"] is True
    assert v["H2_prior_verification_and_correction_deliverable"]["all_pass"] is True
    assert v["H3_preserved_artifacts"]["all_pass"] is True
    for name, ctrl in v["controls"].items():
        assert ctrl["holds"] is True, name


def test_snapshot_defects_and_item2_disposition_recorded():
    v = _load(VERIF)
    defects = v["H1_snapshot_git_facts"]["snapshot_state_defects"]
    assert defects["evidence_refs_n_mismatch_in_both_files"] is True
    assert defects["run_id_stamp_not_advanced_in_both_files"] is True
    assert v["item2_status"] == "NOT_YET_DISCRIMINATING"
    h4 = v["H4_precondition_on_current_mount"]
    if not h4.get("skipped"):
        assert h4["preconditions"] == {
            "P1_rejection_incumbent_leg_landed": True,
            "P2_full_flagship_family_regenerated": False,
            "P3_packet_of_record_non_vacuous": False,
        }
    assert v["v68_item1_deliverable_verified"] is True


def test_orchestration_capture_checks_all_true():
    o5 = _load(VERIF)["O5_orchestration_evidence_reported_only"]
    assert o5["n_checks_true"] == o5["n_checks"]
    assert all(x is True for x in o5["checks"].values())
    assert o5["job_logs_http_status"] == {"audit": "403", "team": "403"}


def test_no_rerun_flags_and_posture():
    v = _load(VERIF)
    assert v["falsifier_reexecuted"] is False
    assert v["d2_path_scope_probe_reexecuted"] is False
    assert v["universal_174k_benchmark_rerun"] is False
    assert v["network_calls"] == 0
    assert v["frozen_bar_moved"] is False
    assert v["frozen_edit"] is False
    assert v["serve_verdict_issued"] is False
    assert all(v["posture"][k] is False for k in v["posture"])


def test_state_files_synced_and_integrity_gate_passes():
    s1 = _load(REPO / "state/evaluation.json")
    s2 = _load(REPO / "evaluation/state/evaluation.json")
    assert s1 == s2
    for s in (s1, s2):
        assert s["direction_version"] == 68
        assert s["cycle_status"] == "COMPLETE"
        assert s["accepted_run_id"] == 40258497460
        assert s["proposed_run_id"] == 50198420080
        assert s["github_run"] == 50198420080
        assert s["resumed_run_id"] == 50196463343
        assert s["operational_resume_of"] == 50196463343
        assert s["continue_recommended"] is False
        refs = s["evidence_refs"]
        assert s["evidence_refs_n"] == len(refs) == len(set(refs))
        assert all((REPO / r).is_file() for r in refs)
        for flag in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                     "owner_decision_required", "ready_for_owner_session"):
            assert s[flag] is False
    r = subprocess.run([sys.executable, "-m", "evaluation.state_integrity_gate"],
                       cwd=str(REPO), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["exit_code"] == 0


def test_report_and_state_update_present():
    assert REPORT.is_file()
    assert STATE_UPDATE.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for phrase in ("SNAPSHOT_50196463343_VERIFIED_AUDIT_READY",
                   "NOT_YET_DISCRIMINATING", "40258497460",
                   "50198420080", "50196463343",
                   "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"):
        assert phrase in text, phrase
