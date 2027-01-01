"""Operational resume 53068903965: validate snapshot 53066626873 audit-ready.

The producer snapshot 53066626873 committed a real 3-file delta (a fixtured
subprocess+HTTP E2E test for the shipped query_app.py slice, its smoke
artifact and report) but its independent audit job died at 'Independent
audit' (exit 1) before a gate could be written.  The job-logs endpoint answers
HTTP 403 without admin rights, so the log-level mechanism is UNOBSERVED while
the orchestration facts (team success, audit failure, skipped gate/persist)
are observed from the public run/jobs snapshot.

This test locks the resume's diagnosis, state hygiene and dossier wiring
fail-closed:

* the committed diagnosis and raw run/jobs snapshot agree with the workflow
  records and never invent a provider/auth/quantum mechanism;
* the snapshot commit 915b850e is an ancestor of HEAD and its own delta over
  its predecessor 1bae5661 is exactly the three claimed files;
* state attribution is repaired: ``current_cycle_run_id`` is the executing
  run (integer 53068903965), not the stale string '52875883417' the failed
  snapshot left behind;
* the accepted pointer still satisfies both halves of requirement 4 and the
  posture stays fail-closed (every gate flag FALSE, continue_recommended
  TRUE) while both frozen bars are unmet;
* no /audit ref or gate exists for the resumed snapshot, and this run mints
  no gate;
* product/audit_readiness.py knows this failure mode as a first-class
  ``unobserved_logs`` kind and selects a profile for this run.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "53068903965"
RESUMED_RUN_ID = "53066626873"
PREDECESSOR_RUN_ID = "52875883417"
SNAPSHOT_COMMIT = "915b850e1e77c5a049c24619c2f91ba062621375"
PREDECESSOR_COMMIT = "1bae56612ae2caf3dcb18bc1c8f90a7bc797042a"
SNAPSHOT_PATHS = {
    "product/tests/test_query_app_e2e_fixture.py",
    "reports/product/CYCLE_53066626873.md",
    "results/product/e2e_smoke/CYCLE_53066626873_query_app_fixture_smoke.json",
}

STATE = ROOT / "state" / "product.json"
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
RAW = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
SNAPSHOT_SMOKE = ROOT / "results" / "product" / "e2e_smoke" / (
    f"CYCLE_{RESUMED_RUN_ID}_query_app_fixture_smoke.json")
DOSSIER = ROOT / "results" / "product" / "audit_readiness" / (
    f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def test_raw_snapshot_and_diagnosis_agree_with_the_observed_workflow():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert "not downloadable" in mech["claim"].lower()
    assert "no provider, auth, timeout or token mechanism" in mech["claim"]

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    for step in ("Run lane cycle", "Validate active MVP producer state",
                 "Enforce lane write scope", "Persist team snapshot"):
        assert team_steps[step] == "success", step
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    audit_ann = raw["annotations"][str(jobs["audit"]["id"])]
    assert any("exit code 1" in str(a.get("message") or "")
               for a in audit_ann)


def test_snapshot_commit_carries_exactly_the_claimed_three_file_delta():
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT_COMMIT, "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True)
    assert ancestor.returncode == 0, (ancestor.stdout, ancestor.stderr)
    parent = _git("rev-parse", f"{SNAPSHOT_COMMIT}^")
    assert parent == PREDECESSOR_COMMIT
    changed = set(_git("diff", "--name-only", parent, SNAPSHOT_COMMIT)
                  .splitlines())
    assert changed == SNAPSHOT_PATHS
    for rel in SNAPSHOT_PATHS:
        assert (ROOT / rel).is_file(), rel

    smoke = _load(SNAPSHOT_SMOKE)
    assert smoke["schema"] == "product-e2e-smoke/1"
    assert smoke["run_id"] == RESUMED_RUN_ID
    assert smoke["observed"]["health_ok"] is True
    assert smoke["observed"]["fixture_mode"] is True
    assert smoke["observed"]["enrich_answer_status"] == "ready"
    assert smoke["tests_added"] == [
        "product/tests/test_query_app_e2e_fixture.py::"
        "test_query_app_fixture_serves_clickable_mvp_slice"]
    assert SNAPSHOT_REPORT.is_file()


def test_snapshot_is_unadjudicated_and_no_gate_exists_for_it():
    diag = _load(DIAG)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    # No auditor gate file and no /audit ref for the resumed snapshot.
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{RESUMED_RUN_ID}_GATE.json").exists()
    assert not (ROOT / "reports" / "audit" / "product" /
                f"CYCLE_{RESUMED_RUN_ID}.md").exists()
    refs = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         f"refs/heads/cycle/core/product/{RESUMED_RUN_ID}/audit"],
        cwd=str(ROOT), capture_output=True, text=True)
    if refs.returncode == 0:
        assert refs.stdout.strip() == ""
    # This run mints no gate either.
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{EXECUTING_RUN_ID}_GATE.json").exists()


def test_state_attributes_the_executing_run_and_stays_fail_closed():
    st = _load(STATE)
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    blk = st["cycle_53068903965_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_COMMIT
    assert blk["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert blk["durable_delta"]["changed_files"] == 3
    assert set(blk["durable_delta"]["changed_paths"]) == SNAPSHOT_PATHS
    assert "UNADJUDICATED" in blk["corrections"][2]
    hist = {str(h.get("run_id")): h for h in st["run_history"]}
    assert "AUDIT_JOB_FAILED" in hist[RESUMED_RUN_ID]["status"]
    assert "UNADJUDICATED" in hist[RESUMED_RUN_ID]["summary"]
    assert hist[EXECUTING_RUN_ID]["status"] == (
        "OPERATIONAL_RESUME_SNAPSHOT_VALIDATION_AUDIT_READINESS")

    # Accepted pointer still satisfies both halves of requirement 4.
    acc_run = str(st["accepted_run_id"]).replace("CYCLE_", "")
    gate_path = (ROOT / "results" / "audit" / "product" /
                 f"CYCLE_{acc_run}_GATE.json")
    assert gate_path.is_file(), gate_path
    gate = _load(gate_path)
    assert gate["gate"] == "PASS" and gate["safe_to_integrate"] is True
    assert gate.get("required_fixes", []) == []
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", st["accepted_commit"], "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True)
    assert ancestor.returncode == 0, (ancestor.stdout, ancestor.stderr)
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected or st[key] == expected, (key, st[key])


def test_audit_readiness_instrument_models_this_failure_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "unobserved_logs"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["changed_files"] == 3
    assert prof["cycle_test"] == "product/tests/test_cycle_53068903965.py"
    # The resumed snapshot id resolves to the same profile.
    alias = ar.select_profile(RESUMED_RUN_ID)
    assert alias["resumed_run_id"] == RESUMED_RUN_ID
    # Unknown run ids must still fail closed (no silent default inheritance).
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")


def test_audit_readiness_dossier_exists_and_passes():
    art = _load(DOSSIER)
    assert art["schema"] == "product-audit-readiness/1"
    assert art["run_id"] == EXECUTING_RUN_ID
    assert art["resumed_run_id"] == RESUMED_RUN_ID
    assert art["direction_version"] == 68
    assert art["overall_status"] == "PASS"
    assert art["failed_checks"] == []
    statuses = {c["id"]: c["status"] for c in art["checks"]}
    assert statuses == {
        "runtime_preflight": "PASS",
        "state_contract": "PASS",
        "posture": "PASS",
        "resumed_diagnosis": "PASS",
        "claim_artifacts": "PASS",
        "cycle_test": "PASS",
        "progressive_smoke": "PASS",
        "mvp_core_tests": "PASS",
        "audit_namespace": "PASS",
    }
    assert art["posture"]["gate_minted"] is False
    assert art["posture"]["run_label"] == "UNADJUDICATED"
    assert art["posture"]["human_gate_ready"] is False
    assert art["resumed_run"]["mechanism"] == "UNOBSERVED"
    assert art["resumed_run"]["durable_delta"] == "COMMITTED_DELTA"
    # The dossier is a dossier, not an audit gate.
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{EXECUTING_RUN_ID}_GATE.json").exists()


def test_report_of_record_names_both_runs_and_the_unobserved_mechanism():
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert RESUMED_RUN_ID in text
    assert "UNOBSERVED" in text.upper()
    assert "403" in text
    assert "UNADJUDICATED" in text.upper()
