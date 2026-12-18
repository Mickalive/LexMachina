"""Contract tests for the operational resume of snapshot run 50217553813.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest absent
in the producer image) and under pytest where available. Every assertion reads
committed bytes or captured API metadata; no benchmark/falsifier/probe is run.
"""
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50223369084"
RESUMED = "50217553813"
SNAPSHOT_HEAD = "2dd60162e543d6b71ed9b333e0cfd2217b7b28a5"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}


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
    assert _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")["gate"] == "PASS"
    assert _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")["safe_to_integrate"] is True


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
    ann = _load(f"{base}/annotations_team_154876976627.json")
    assert run["id"] == 50217553813
    assert run["conclusion"] == "failure"
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "failure"
    assert by_name["audit"]["conclusion"] == "skipped"
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in by_name["team"]["steps"]}
    failed = [s["name"] for s in by_name["team"]["steps"] if s.get("conclusion") == "failure"]
    assert failed == ["Run lane cycle"]
    assert team_steps.get("Validate active MVP producer state") == "skipped"
    assert team_steps.get("Enforce lane write scope") == "skipped"
    assert team_steps.get("Clean generated junk") == "success"
    assert team_steps.get("Persist team snapshot") == "success"
    msgs = [a.get("message", "") for a in ann]
    assert any("Process completed with exit code 78" in m for m in msgs)
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in msgs)


def test_work_quantum_log_limitation_disclosed():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    h1 = v["H1_orchestration_failure"]
    assert h1["diagnosis"] == "WORK_QUANTUM_EXPIRED_EXIT_78"
    assert h1["diagnosis_confidence"] == "API_AND_ANNOTATION_PROVEN"
    assert len(h1["log_capture_limitation"]) >= 1
    statuses = {int(l["http_status"]) for l in h1["log_capture_limitation"]
                if str(l.get("resource", "")).endswith("/logs")}
    assert statuses and statuses <= {401, 403}
    assert v["failed_hypotheses"] == []
    assert v["verdict"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"


def test_cross_lane_control_sweep_published():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    cs = v["H1_orchestration_failure"]["control_sweep"]
    assert cs["n_rows"] >= 10
    assert cs["class_counts"].get("WORK_QUANTUM_EXPIRED_EXIT_78", 0) >= 3
    assert cs["class_counts"].get("AUDIT_LEG_FAILURE_EXIT_1", 0) >= 1
    assert "50217553813" in cs["work_quantum_rows"]
    assert set(cs["lanes_with_work_quantum"]) >= {"evaluation", "product"}
    assert "NOT a complete census" in cs["scope"]


def test_v68_item1_correction_preserved():
    s = _load("state/evaluation.json")
    p = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    assert p in s["evidence_refs"]
    assert (REPO / p).is_file()
    assert _sha(p) == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"


def test_v68_item2_reported_not_executed():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    h4 = v["H4_item2_precondition_reported_only"]
    assert h4["status"] == "NOT_YET_DISCRIMINATING"
    assert h4["conditional_remeasure_executed"] is False
    assert h4["accepted_product_mount_unchanged"] is True


def test_predecessor_summary_staleness_disclosed_not_edited():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    sc = v["H2_snapshot_deliverable_verifies"]["predecessor_summary_self_hash_check"]
    assert sc["stale_fields"] == [".post_update.sha256", ".state.post_update_gate_sha256"]
    assert sc["matches_expected_staleness"] is True
    assert sc["underlying_records_verify"] is True
    assert _sha("results/evaluation/operational_resume_50214784018/summary_50217553813.json") \
        == "c4fd4bc146c893ec4fe986b66dd689166b47418db79642893047bd7ae6adafe0"


def test_no_snapshot_claim_artifact_mutated_in_tracked_tree():
    out = subprocess.run(["git", "diff", "--name-only", SNAPSHOT_HEAD],
                         cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    illegal = [p for p in out if p.strip() and p not in STATE_FILES]
    assert illegal == [], illegal


def test_freeze_pins_hypothesis_and_predecessor_pins_hold():
    h = (REPO / "evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json").read_bytes()
    f = _load("evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json")
    assert f["hypothesis_sha256"] == hashlib.sha256(h).hexdigest()
    assert f["frozen_before_execution"] is True
    assert f["snapshot_head"] == SNAPSHOT_HEAD
    a = _load("evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_AMENDMENT_V1.json")
    assert a["amends"] == "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json"
    assert a["no_benchmark_rerun"] is True
    assert a["no_frozen_bar_edit"] is True
    assert a["no_posture_flag_change"] is True
    assert a["original_freeze_sha256"] == _sha(
        "evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json")
    # all non-state-twin freeze pins must still match byte-for-byte
    mismatches = []
    for rel, pin in f["pinned_inputs"].items():
        if rel in STATE_FILES:
            continue
        if not (REPO / rel).is_file() or _sha(rel) != pin["sha256"]:
            mismatches.append(rel)
    assert mismatches == [], mismatches


def test_predecessor_records_pass_and_nested_guard_within_baseline():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    h2 = v["H2_snapshot_deliverable_verifies"]
    assert h2["state_integrity_gate"]["verdict"] == "ALL_CHECKS_PASS"
    assert h2["state_integrity_gate"]["n_failed"] == 0
    assert h2["nested_refs_guard"]["n_unresolved"] <= 6
    assert h2["nested_refs_guard"]["n_top_level_unresolved"] == 0
    assert h2["predecessor_verdicts"]["pre_update"] == "SNAPSHOT_50214784018_VERIFIED_AUDIT_READY"
    assert h2["predecessor_verdicts"]["post_update"] == "SNAPSHOT_50214784018_VERIFIED_AUDIT_READY"


def test_both_verification_records_present_and_pass():
    pre = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    assert pre["verdict"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"
    assert pre["exit_code"] == 0
    # the post-update record is produced after the sanctioned state update;
    # assert it strictly once the state carries this run's stamp
    s = _load("state/evaluation.json")
    if s.get("github_run") == int(RUN):
        post = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_post_update_{RUN}.json")
        assert post["verdict"] == "SNAPSHOT_50217553813_VERIFIED_AUDIT_READY"
        assert post["exit_code"] == 0
        assert post["failed_checks"] == []
