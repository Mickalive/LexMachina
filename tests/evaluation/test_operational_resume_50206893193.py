"""Contract tests for operational resume run 50206893193 (snapshot 50201474292).

These tests validate the committed freeze chain, the provider-quota root-cause
diagnosis, the snapshot-verification record, the preservation invariant and the
state bookkeeping of this resume pack.  They execute no benchmark, no falsifier
and no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN_DIR = REPO / "results/evaluation/operational_resume_50201474292"
VERIF = RUN_DIR / "verification.json"
HYP = REPO / "evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json"
INSTR = REPO / "evaluation/operational_resume_50206893193.py"
CAPTURE = REPO / "results/evaluation/orchestration/50206893193_github_api"
REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_50201474292_AUDIT_READY.md"
SNAP_HEAD = "e63f5d0f17c1acd7086cda1ac2b8c23e4f2e33b9"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_instrument_and_captures():
    freeze = _load(FREEZE)
    amend = _load(REPO / "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json")
    assert freeze["frozen_before_execution"] is True
    assert freeze["run_id"] == "50206893193"
    assert freeze["resumed_snapshot_run_id"] == "50201474292"
    assert freeze["hypothesis"]["sha256"] == _sha(HYP)
    # The instrument and the test pins are superseded exactly once, by the
    # disclosed amendment chain: the freeze pins attempt-1 bytes, the amendment
    # records both shas, and this file + the instrument are the amended bytes.
    assert freeze["instrument"]["sha256"] == amend["superseded_instrument_sha256"]
    assert amend["instrument_sha256_amended"] == _sha(INSTR)
    assert freeze["test"]["sha256"] == amend["superseded_test_sha256"]
    assert amend["test_sha256_amended"] == _sha(Path(__file__))
    assert amend["freeze_sha256_before_amendment"] == _sha(FREEZE)
    assert amend["hypothesis_sha256_unchanged"] == freeze["hypothesis"]["sha256"]
    assert amend["capture_manifest_sha256_unchanged"] == freeze["capture_manifest"]["sha256"]
    assert amend["amendment_kind"] == "INSTRUMENT_IMPLEMENTATION_CORRECTED_AFTER_FIRST_EXECUTION"
    # the amendment adds an assertion; it never removes one
    assert amend["assertions_added"] > 0 and amend["assertions_removed"] == 0
    assert amend["first_execution"]["exit_code"] == 2
    assert amend["first_execution"]["failed_hypotheses"] == ["H3"]
    assert freeze["snapshot_head"] == SNAP_HEAD


def test_hypothesis_pins_match_committed_snapshot_bytes():
    pins = _load(HYP)["expected_pins"]
    assert pins["snapshot_head"] == SNAP_HEAD
    assert _sha(REPO / "reports/evaluation/OPERATIONAL_RESUME_50200808488_AUDIT_READY.md") \
        == pins["prior_report_sha256"]
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") \
        == pins["correction_note_sha256"]
    assert _sha(REPO / "results/evaluation/retrieval_counter_authority_benchmark/"
                       "test_50200808488.json") == pins["benchmark_record_sha256"]
    assert _sha(REPO / "evaluation/frozen_bars/RULES_LABEL.json") \
        == pins["frozen_rules_label_sha256"]


def test_verification_verdict_and_core_sections_pass():
    v = _load(VERIF)
    assert v["schema"] == "lex-evaluation-operational-resume/1"
    assert v["run_id"] == "50206893193"
    assert v["resumed_run_id"] == "50201474292"
    assert v["snapshot_head"] == SNAP_HEAD
    assert v["verdict"] == "SNAPSHOT_50201474292_VERIFIED_AUDIT_READY"
    assert v["exit_code"] == 0
    assert v["failed_hypotheses"] == []
    assert v["failed_controls"] == []
    for name in ("H1_orchestration_root_cause", "H2_snapshot_deliverable_verifies",
                 "H3_preserved_completed_work"):
        assert v[name]["all_pass"] is True, name
    for name, ctrl in v["controls"].items():
        assert ctrl if isinstance(ctrl, bool) else ctrl["holds"], name


def test_root_cause_is_provider_quota_on_the_audit_leg_only():
    v = _load(VERIF)
    h1 = v["H1_orchestration_root_cause"]
    assert h1["all_pass"] is True
    c = h1["checks"]
    assert c["team_success"] is True and c["team_no_failed_steps"] is True
    assert c["team_scope_guard_step_present_and_green"] is True
    assert c["audit_failed_only_independent_audit"] is True
    assert c["audit_log_free_usage_limit"] is True
    assert c["audit_log_rc1_non_transient"] is True
    assert c["no_audit_ref_exists"] is True
    assert c["no_gate_file_in_tree_or_history"] is True
    assert c["scope_guard_did_not_fail_this_time"] is True
    assert "Free usage limit reached" in h1["exact_production_error"]["error_line"]
    assert "not an audit verdict" in h1["classification"]
    assert "provider free-usage quota" in h1["root_cause"]


def test_h2_pins_and_reproduction_equality_hold():
    v = _load(VERIF)
    h2 = v["H2_snapshot_deliverable_verifies"]
    assert h2["all_pass"] is True
    for key, res in h2["pins"].items():
        assert res["match"] is True, key
    assert h2["reproduction_equality"]["top_level"]["verdict"]["equal"] is True
    assert h2["reproduction_equality"]["top_level"]["falsification_proven"]["equal"] is True
    for field in h2["reproduction_equality"]["leg_fields"].values():
        assert field["equal"] is True
    assert h2["fresh_gate_recheck"]["verdict"] == "ALL_CHECKS_PASS"
    assert h2["state_claims_recomputed"]["snapshot_evidence_refs_n_equals_len"] is True


def test_h3_preservation_invariant_holds():
    v = _load(VERIF)
    h3 = v["H3_preserved_completed_work"]
    assert h3["all_pass"] is True
    assert h3["illegal_tracked_changes"] == []
    assert h3["out_of_scope_added"] == []
    assert h3["missing_snapshot_files"] == []
    modified = set(h3["modified_or_deleted_snapshot_files"])
    assert modified <= {"state/evaluation.json", "evaluation/state/evaluation.json"}, modified
    # every path added since the snapshot is this run's own in-scope output
    assert all(p.startswith(("evaluation/", "results/evaluation/", "reports/evaluation/",
                             "tests/evaluation/")) for p in h3["added_by_this_run"])
    assert h3["checks"]["lab_evaluation_head_unchanged"] is True


def test_item2_precondition_recorded_honestly_and_no_bar_moves():
    """H4 is reported-only; the observed facts are asserted exactly as measured."""
    v = _load(VERIF)
    h4 = v["H4_item2_precondition_current_mount"]
    assert h4["reported_only"] is True
    assert h4["gating"].startswith("reported-only")
    pre = h4["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert h4["disposition"] == "NOT_YET_DISCRIMINATING"
    # The frozen gate's own verdict this run: its mount:state/product.json input
    # pin was frozen against an older product mount, so it reports
    # INTEGRITY_FAILURE with exactly that one stale pin while the precondition
    # triple itself still reads P1/P2/P3 = true/false/false.
    assert h4["gate_verdict"] == "INTEGRITY_FAILURE"
    assert h4["failed_controls"] == ["C1_frozen_family_pins_match"]
    state = _load(REPO / "state/evaluation.json")
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["ready_for_owner_session"] is False
    assert state["accepted_run_id"] == 40258497460


def test_state_is_stamped_for_this_run_and_refs_resolve():
    state = _load(REPO / "state/evaluation.json")
    twin = REPO / "evaluation/state/evaluation.json"
    assert twin.read_bytes() == (REPO / "state/evaluation.json").read_bytes()
    assert state["direction_version"] == 68
    assert state["github_run"] == 50206893193
    assert state["proposed_run_id"] == 50206893193
    assert state["resumed_run_id"] == 50201474292
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    missing = [r for r in state["evidence_refs"]
               if not (REPO / r).exists() and r.startswith(("results/", "reports/",
                                                            "tests/", "evaluation/"))]
    assert missing == [], missing[:10]
    assert state["cycle_status"] != "INITIALIZED"
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False if "accepted_as_evidence" in state else True


def test_report_exists_and_discloses_operational_not_evidence_status():
    text = REPORT.read_text(encoding="utf-8")
    for phrase in ("OPERATIONAL", "Free usage limit", "PENDING_INDEPENDENT_AUDIT",
                   "NOT_YET_DISCRIMINATING", "requirement 4", "PROVIDER"):
        assert phrase in text, phrase
    assert "accepted_as_evidence" not in text or "false" in text.lower()


def test_frozen_rules_and_baselines_untouched():
    pins = _load(HYP)["expected_pins"]
    assert _sha(REPO / "evaluation/frozen_bars/RULES_LABEL.json") \
        == "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
    assert _sha(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json") \
        == "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
    assert pins["falsifier_40105794124_sha256"] \
        == _sha(REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json")
    # the standing falsification record of record was NOT re-executed this run
    v = _load(VERIF)
    assert "falsifier" not in json.dumps(v.get("controls", {})).lower()
