"""Contract tests for the operational resume of snapshot run 50223369084.

Run 50226896931 resumes the persisted producer snapshot of run 50223369084
(team ref 3876d1670ab7c6e38ec7aa57d54c4cd66850b00f), which was left without an
independent audit because the audit job failed at step 'Independent audit'
(exit code 1) after the team job had already succeeded and persisted its snapshot.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest absent
in the producer image) and under pytest where available. Every assertion reads
committed bytes or captured API metadata; no benchmark/falsifier/probe is run.
"""
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50226896931"
RESUMED = "50223369084"
SNAPSHOT_HEAD = "3876d1670ab7c6e38ec7aa57d54c4cd66850b00f"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
PRED_DIR = "results/evaluation/operational_resume_50217553813"


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _sha(rel):
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def test_state_twins_identical_and_counts():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    s = json.loads(a)
    assert s["evidence_refs_n"] == len(s["evidence_refs"])
    assert s["direction_version"] == 68
    assert len(s["evidence_refs"]) == len(set(s["evidence_refs"]))


def test_accepted_run_id_not_advanced():
    s = _load("state/evaluation.json")
    assert s["accepted_run_id"] == 40258497460
    gate = _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")
    assert gate["gate"] == "PASS"
    assert gate["safe_to_integrate"] is True
    assert _sha("results/audit/evaluation/CYCLE_40258497460_GATE.json") == \
        "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"


def test_posture_all_false():
    s = _load("state/evaluation.json")
    for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
              "owner_decision_required", "packet_admitted"):
        assert s.get(k) is False, k
    assert s["continue_recommended"] is False
    assert s["audit_status"] == "PENDING_INDEPENDENT_AUDIT"


def test_orchestration_failure_metadata():
    base = f"results/evaluation/orchestration/{RUN}_github_api"
    run = _load(f"{base}/run_{RESUMED}.json")
    jobs = _load(f"{base}/jobs_{RESUMED}.json")
    audit_ann = _load(f"{base}/annotations_audit_154906921547.json")
    team_ann = _load(f"{base}/annotations_team_154895982205.json")
    assert run["id"] == 50223369084
    assert run["conclusion"] == "failure"
    assert run["run_attempt"] == 1
    assert str(run["head_sha"]).startswith("dad1de9112b1cf232dc7197dce2023bd270eb02e")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["id"] == 154895982205
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["id"] == 154906921547
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["id"] == 154907362095
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["id"] == 154907360470
    assert by_name["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in by_name["team"]["steps"]}
    assert [s["name"] for s in by_name["team"]["steps"]
            if s.get("conclusion") == "failure"] == []
    assert team_steps.get("Validate active MVP producer state") == "success"
    assert team_steps.get("Enforce lane write scope") == "success"
    assert team_steps.get("Clean generated junk") == "success"
    assert team_steps.get("Persist team snapshot") == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in by_name["audit"]["steps"]}
    assert [s["name"] for s in by_name["audit"]["steps"]
            if s.get("conclusion") == "failure"] == ["Independent audit"]
    assert audit_steps.get("Enforce audit scope and read gate") == "skipped"
    assert audit_steps.get("Persist audit snapshot") == "skipped"
    assert team_ann == []
    assert any(a.get("annotation_level") == "failure"
               and a.get("message") == "Process completed with exit code 1."
               for a in audit_ann)


def test_orchestration_diagnosis_and_log_limitation_disclosed():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h1 = v["H1_orchestration_failure"]
    assert h1["diagnosis"] == "AUDIT_LEG_FAILURE_EXIT_1"
    assert h1["diagnosis_confidence"] == "API_AND_ANNOTATION_PROVEN"
    assert h1["audit_job"]["failed_steps"] == ["Independent audit"]
    assert h1["audit_job"]["duration_s"] == 59
    assert h1["audit_job"]["independent_audit_step_duration_s"] == 16
    assert h1["team_job"]["conclusion"] == "success"
    assert h1["team_job"]["duration_s"] == 1607
    assert h1["team_job"]["run_lane_cycle_step_duration_s"] == 1547
    assert h1["no_audit_ref"] is True
    assert h1["no_gate_file"] is True
    assert h1["not_work_quantum_failure"] is True
    assert h1["not_write_scope_failure"] is True
    assert h1["not_mvp_state_validation_failure"] is True
    assert len(h1["log_capture_limitation"]) >= 1
    statuses = {int(l["http_status"]) for l in h1["log_capture_limitation"]
                if str(l.get("resource", "")).endswith("/logs")}
    assert statuses and statuses <= {401, 403}
    assert v["failed_hypotheses"] == []
    assert v["verdict"] == "SNAPSHOT_50223369084_VERIFIED_AUDIT_READY"


def test_cross_lane_control_sweep_published():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h1 = v["H1_orchestration_failure"]
    cs = h1["control_sweep"]
    assert cs["n_rows"] >= 10
    assert cs["class_counts"].get("AUDIT_LEG_FAILURE_EXIT_1", 0) >= 1
    assert cs["class_counts"].get("WORK_QUANTUM_EXPIRED_EXIT_78", 0) >= 1
    assert cs["class_counts"].get("ZERO_DELTA_REPAIR_EXIT_67", 0) >= 1
    assert RESUMED in cs["audit_leg_rows"]
    assert set(cs["lanes_with_audit_leg_failure"]) >= {"evaluation", "product"}
    assert "NOT a complete census" in str(cs["scope"])


def test_v68_item1_correction_preserved():
    s = _load("state/evaluation.json")
    p = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    assert p in s["evidence_refs"]
    assert (REPO / p).is_file()
    assert _sha(p) == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"


def test_v68_item2_reported_not_executed():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h4 = v["H4_item2_precondition_reported_only"]
    assert h4["status"] == "NOT_YET_DISCRIMINATING"
    assert h4["conditional_remeasure_executed"] is False
    assert h4["accepted_product_mount_unchanged"] is True
    assert h4["accepted_product_mount_head"].startswith("fe3e1030")


def test_predecessor_summary_self_hashes_all_match():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    sc = v["H2_snapshot_deliverable_verifies"]["predecessor_summary_self_hash_check"]
    assert sc["stale_fields"] == []
    assert sc["matches_expected_staleness"] is True
    assert sc["all_self_hashes_match"] is True
    assert sc["underlying_records_verify"] is True
    assert _sha(f"{PRED_DIR}/summary_50223369084.json") == \
        "0eee5a7edd54c377ec39d69eff60b9f7d734dba83b8b558790d6c38d5e0fe5f0"
    assert _sha("reports/evaluation/OPERATIONAL_RESUME_50217553813_AUDIT_READY.md") == \
        "baf99e6f6f93190568ea4fcc53a53d2cf9982005b3f90394724f28f9a3994bda"


def test_no_snapshot_claim_artifact_mutated_in_tracked_tree():
    out = subprocess.run(["git", "diff", "--name-only", SNAPSHOT_HEAD],
                         cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    illegal = [p for p in out if p.strip() and p not in STATE_FILES]
    assert illegal == [], illegal


def test_freeze_pins_hypothesis_and_predecessor_pins_hold():
    h = (REPO / "evaluation/OPERATIONAL_RESUME_50226896931_HYPOTHESIS_V1.json").read_bytes()
    f = _load("evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_V1.json")
    assert f["hypothesis_sha256"] == hashlib.sha256(h).hexdigest()
    assert f["frozen_before_execution"] is True
    assert f["snapshot_head"] == SNAPSHOT_HEAD
    a1 = _load("evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_AMENDMENT_V1.json")
    assert a1["amends"] == "evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_V1.json"
    assert a1["attempt1_failure_class"] == "INSTRUMENT_TYPE_BUG_INT_VS_STR_RUN_ID_COMPARISON"
    assert a1["no_success_rule_change"] is True
    assert a1["no_frozen_bar_change"] is True
    assert a1["no_posture_flag_change"] is True
    assert a1["original_freeze_sha256"] == _sha(
        "evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_V1.json")
    assert a1["corrected_instrument_sha256"] == _sha(
        "evaluation/operational_resume_50226896931_v2.py")
    # all non-state-twin freeze pins must still match byte-for-byte
    mismatches = []
    for rel, pin in f["pinned_inputs"].items():
        if rel in STATE_FILES:
            continue
        if not (REPO / rel).is_file() or _sha(rel) != pin["sha256"]:
            mismatches.append(rel)
    assert mismatches == [], mismatches


def test_predecessor_records_pass_and_nested_guard_within_baseline():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h2 = v["H2_snapshot_deliverable_verifies"]
    assert h2["state_integrity_gate"]["verdict"] == "ALL_CHECKS_PASS"
    assert h2["state_integrity_gate"]["n_failed"] == 0
    assert h2["nested_refs_guard"]["n_unresolved"] <= 6
    assert h2["nested_refs_guard"]["n_top_level_unresolved"] == 0
    assert h2["predecessor_verdicts"]["pre_update"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"
    assert h2["predecessor_verdicts"]["post_update"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"
    assert h2["predecessor_verdicts"]["summary"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"


def test_state_additive_stamp_when_updated():
    s = _load("state/evaluation.json")
    if s.get("github_run") != int(RUN):
        return
    assert s.get("proposed_run_id") == int(RUN)
    assert s.get("resumed_run_id") == int(RESUMED)
    assert s.get("accepted_as_evidence") is None
    assert s.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
    assert s.get("operational_resume_of") == int(RESUMED)
    block = s.get(f"operational_resume_{RUN}")
    assert isinstance(block, dict)
    assert block["run_id"] == int(RUN)
    assert block["resumed_snapshot_run_id"] == int(RESUMED)
    assert block["snapshot_head"] == SNAPSHOT_HEAD
    assert block["pending_independent_audit"] is True
    assert block["accepted_as_evidence"] is False
    for r in s.get(f"evidence_refs_added_by_{RUN}") or []:
        assert (REPO / r).is_file(), r


def test_both_verification_records_present_and_pass():
    pre = _load(f"{RUN_DIR}/verification_{RUN}.json")
    assert pre["verdict"] == "SNAPSHOT_50223369084_VERIFIED_AUDIT_READY"
    assert pre["exit_code"] == 0
    # the post-update record is produced after the sanctioned state update;
    # assert it strictly once the state carries this run's stamp
    s = _load("state/evaluation.json")
    if s.get("github_run") == int(RUN):
        post = _load(f"{RUN_DIR}/verification_post_update_{RUN}.json")
        assert post["verdict"] == "SNAPSHOT_50223369084_VERIFIED_AUDIT_READY"
        assert post["exit_code"] == 0
        assert post["failed_checks"] == []
