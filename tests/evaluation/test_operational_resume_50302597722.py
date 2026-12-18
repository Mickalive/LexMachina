#!/usr/bin/env python3
"""Contract tests for operational-resume run 50302597722 (v68 evaluation lane).

Pins the freeze-first, snapshot-preservation, orchestration-diagnosis,
audit-leg-census, deliverable-status, additive-state and no-frozen-edit
properties of the resume of snapshot 50297161508. These tests do NOT edit any
frozen bar/rubric and do NOT write claim-bearing records. They are executed
under evaluation/no_pytest_runner.py because pytest is absent in the producer
image.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50302597722"
SNAP = "50297161508"


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_digest_before_execution():
    freeze = load("evaluation/OPERATIONAL_RESUME_%s_FREEZE_V1.json" % RUN)
    assert freeze["hypothesis"]["path"] == "evaluation/OPERATIONAL_RESUME_%s_HYPOTHESIS_V1.json" % RUN
    assert freeze["hypothesis"]["sha256"] == sha(freeze["hypothesis"]["path"])
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["run_id"] == RUN
    assert freeze["direction_version"] == 68
    assert freeze["mode"] == "OPERATIONAL_RESUME"
    assert freeze["resumed_snapshot_run_id"] == SNAP
    assert freeze["resumed_snapshot_head"] == "5b0aa24141d88e9349ce56f4c5418419a420b007"
    # the pre-freeze REST captures are disclosed as raw evidence, not hidden
    hyp = load(freeze["hypothesis"]["path"])
    disclosed = " ".join(hyp["pre_freeze_probes_disclosed"])
    assert "BEFORE this hypothesis as raw evidence" in disclosed
    assert hyp["out_of_scope"][0].startswith("No frozen bar")


def test_snapshot_of_record_is_preserved_byte_exact():
    rec = load("results/evaluation/operational_resume_%s/snapshot_verification.json" % RUN)
    assert rec["verdict"] == "SNAPSHOT_%s_PRESERVED" % SNAP
    assert rec["n_paths"] == 30
    assert rec["sha_stable_across_two_in_run_recomputations"] is True
    assert rec["matches_freeze_record"] is True
    assert rec["all_in_lane_write_scope"] is True
    assert rec["forbidden_path_violations"] == []
    assert rec["state_keys_removed"] == []
    assert rec["state_evidence_refs_removed"] == []
    # the resumed snapshot's own head is unchanged (nothing rewritten there)
    import subprocess
    head = subprocess.check_output(["git", "ls-remote", "origin",
                                    "refs/heads/cycle/core/evaluation/%s/team" % SNAP],
                                   cwd=REPO, text=True).split()[0]
    assert head == "5b0aa24141d88e9349ce56f4c5418419a420b007"
    assert not (REPO / ("results/audit/evaluation/CYCLE_%s_GATE.json" % SNAP)).exists()


def test_diagnosis_establishes_root_cause_from_captured_log():
    d = load("results/evaluation/operational_resume_%s/diagnosis_%s.json" % (RUN, RUN))
    assert d["diagnosed_run_id"] == SNAP
    assert d["run_record"]["conclusion"] == "failure"
    assert d["jobs"]["team"]["conclusion"] == "success"
    assert d["jobs"]["team"]["all_steps_green"] is True
    assert d["jobs"]["team"]["key_steps_present"] == {
        "Validate active MVP producer state": True,
        "Enforce lane write scope": True,
        "Persist team snapshot": True,
    }
    assert d["jobs"]["audit"]["conclusion"] == "failure"
    ev = d["failing_step_evidence"]
    assert ev["step"]["number"] == 5
    assert ev["step"]["name"] == "Independent audit"
    quotes = ev["log_body_quotes"]
    assert "Free usage limit reached" in quotes["quota_error"]["text"]
    assert "rc=1" in quotes["wrapper_no_retry_line"]["text"]
    assert "exit code 1" in quotes["exit_line"]["text"]
    assert "deepseek-v4.1-flash-free" in quotes["pool_line"]["text"]
    assert ev["root_cause_evidence_class"].startswith("ESTABLISHED")
    assert d["promotion_evidence"]["audit_ref_exists"] is False
    assert d["promotion_evidence"]["audit_gate_exists"] is False
    assert d["promotion_evidence"]["accept_commit_absent"] is True
    assert d["promotion_evidence"]["both_halves_of_requirement_4_satisfied"] is False
    assert "CONTROL-PLANE" in d["defect_class"]
    log = REPO / ("results/evaluation/orchestration/%s_github_api/logs_job_155159375604_audit.txt" % SNAP)
    assert log.is_file() and log.stat().st_size > 10000
    assert "ghs_" not in log.read_text(errors="replace")


def test_audit_leg_census_reproduces_the_selection_rule():
    c = load("results/evaluation/orchestration/%s_audit_leg_census.json" % RUN)
    cen = c["census"]
    assert cen["n_audit_legs"] >= 3
    assert cen["n_selection_rule_reproductions"] == cen["n_audit_legs"]
    assert cen["n_terminated_on_quota_without_retry"] == cen["n_audit_legs"]
    assert len(cen["distinct_models_that_hit_quota"]) >= 3
    rt = c["regex_test_re_executed_this_run"]
    assert rt["AUTH_RE_matches"] is False
    assert rt["NETWORK_RE_matches"] is False
    pred = c["predictions_for_this_run_written_before_the_audit_leg_exists"]
    assert pred["audit_job"]["predicted_index"] == 3
    assert pred["audit_job"]["predicted_model"] == "opencode/deepseek-v4.1-flash-free"
    assert pred["team_job"]["predicted_index"] == 0
    assert pred["team_job"]["predicted_model"] == "opencode/mimo-v2.6-flash-free"
    assert c["control_plane_hardening_item_recorded_not_padded"]["edited_here"] is False
    assert c["frozen_edits"] == [] and c["bars_moved"] == []
    assert c["serve_verdict_issued"] is False


def test_item1_correction_note_preserved_byte_exact():
    assert sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d")
    rec = load("results/evaluation/bypass_clause_correction/40113448025.json")
    assert rec["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert rec["measurement_unchanged"] is True
    assert rec["serve_verdict_issued"] is False
    recheck = load("results/evaluation/operational_resume_%s/item1_claim_recheck.json" % RUN)
    assert recheck["verdict"] == "ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED"
    assert recheck["correction_note"]["byte_exact_unchanged"] is True
    assert recheck["bundle_provenance_recomputed"]["matches_note_line_14"] is True
    assert recheck["bundle_provenance_recomputed"]["all_four_verified"] is True
    assert recheck["falsifier_40105794124_aggregate_recomputed"]["falsifier_reexecuted_by_this_run"] is False
    assert recheck["gap_still_disclosed"]["51d306c_resolvable_in_product_mount"] is False


def test_item2_stays_not_yet_discriminating():
    rec = load("results/evaluation/v68_item2_precondition_gate/%s_recheck.json" % RUN)
    assert rec["verdict"] == "NOT_YET_DISCRIMINATING"
    pre = rec["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert "EXECUTE_ITEM2 iff P1 AND P2 AND P3" in pre["decision_rule"]
    assert rec["falsifier_reexecuted"] is False
    assert rec["d2_path_scope_probe_reexecuted"] is False
    assert rec["universal_174k_benchmark_rerun"] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["failed_controls"] == []
    assert all(v["holds"] for v in rec["controls"].values())


def test_frozen_bars_and_instrument_unchanged():
    assert sha("evaluation/frozen_bars/RULES_LABEL.json") == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    assert sha("evaluation/frozen_bars/VERDICT_CONTRACT.json") == (
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c")
    assert sha("evaluation/v68_item2_precondition_gate_v2.py") == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")


def test_reused_test_files_unchanged():
    assert sha("tests/evaluation/test_multilingual_counter_probe_validity.py") == (
        "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5")
    assert sha("tests/evaluation/test_mount_provenance_gate.py") == (
        "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd")


def test_state_twins_byte_identical_and_posture_fail_closed():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    d = json.loads(a)
    assert d["lane"] == "evaluation"
    assert d["direction_version"] == 68
    assert d["accepted_run_id"] == 40258497460
    assert d["proposed_run_id"] == RUN
    assert d["operational_resume_%s" % RUN]["resumed_snapshot_run_id"] == SNAP
    assert d["operational_resume_%s" % RUN]["freeze_first"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag
