"""Operational resume 53081154635: make the 53079933409 snapshot audit-ready.

Run 53079933409 (team success, persisted 75ad9680) had its audit job die at
'Independent audit' (exit 1, ~16 s) with gate/persist skipped and public logs
HTTP 403 (mechanism UNOBSERVED).  This executing run resumes that snapshot:
it diagnoses the failure from the committed public run/jobs snapshot, preserves
the 75ad9680 delta (which itself validated 53078438680's 66e19088 delta),
and wires audit-readiness for this run id.

Fail-closed: no gate minted, no acceptance claimed, no mechanism invented.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "53081154635"
RESUMED_RUN_ID = "53079933409"
PREDECESSOR_RUN_ID = "53078438680"
SNAPSHOT_COMMIT = "75ad96809f0d656942f5ee27cb073adda091a1d4"
PREDECESSOR_SNAPSHOT_COMMIT = "66e19088d69c61bad109d02e2cf4a5cd79f70ab3"

STATE = ROOT / "state" / "product.json"
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
RAW = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
DOSSIER = ROOT / "results" / "product" / "audit_readiness" / (
    f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_and_diagnosis_agree_observed_workflow():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] is None or mech["exit_code"] == 1
    # no invented cause
    claim = mech["claim"].lower()
    assert "not downloadable" in claim or "no provider" in claim
    assert "no provider, auth, timeout or token mechanism" in claim

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"


def test_snapshot_commit_is_ancestor_and_delta_is_real():
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT_COMMIT, "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True)
    assert ancestor.returncode == 0, (ancestor.stdout, ancestor.stderr)
    # 75ad9680 sits on top of 66e19088
    parent = subprocess.run(
        ["git", "rev-parse", f"{SNAPSHOT_COMMIT}^"], cwd=str(ROOT),
        capture_output=True, text=True, check=True).stdout.strip()
    assert parent == PREDECESSOR_SNAPSHOT_COMMIT
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", parent, SNAPSHOT_COMMIT], cwd=str(ROOT),
        capture_output=True, text=True, check=True).stdout.splitlines())
    assert "product/audit_readiness.py" in changed
    assert "results/product/orchestration/CYCLE_53079933409_run_jobs_raw.json" not in changed
    # the 53079933409 resume delta is 7 files
    assert len(changed) == 7


def test_unadjudicated_no_gate_no_accept():
    diag = _load(DIAG)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{RESUMED_RUN_ID}_GATE.json").exists()
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{EXECUTING_RUN_ID}_GATE.json").exists()


def test_state_fail_closed_and_attributed():
    st = _load(STATE)
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    blk = st["cycle_53081154635_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_COMMIT
    assert blk["adjudication"].startswith("UNADJUDICATED")
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])


def test_audit_readiness_profile_and_dossier():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "unobserved_logs"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    # this run's profile names its own cycle test
    assert prof["cycle_test"] == "product/tests/test_cycle_53081154635.py"

    art = _load(DOSSIER)
    assert art["schema"] == "product-audit-readiness/1"
    assert art["run_id"] == EXECUTING_RUN_ID
    assert art["resumed_run_id"] == RESUMED_RUN_ID
    assert art["overall_status"] == "PASS"
    assert art["failed_checks"] == []
    statuses = {c["id"]: c["status"] for c in art["checks"]}
    for k in ("runtime_preflight","state_contract","posture","resumed_diagnosis",
              "claim_artifacts","cycle_test","progressive_smoke","mvp_core_tests","audit_namespace"):
        assert statuses[k] == "PASS", (k, statuses[k])
    assert art["posture"]["gate_minted"] is False
    assert art["posture"]["run_label"] == "UNADJUDICATED"


def test_report_names_runs_and_unobserved_mechanism():
    text = REPORT.read_text(encoding="utf-8")
    for needle in ("53081154635", "53079933409", "53078438680", "UNADJUDICATED",
                   "UNOBSERVED", "403", "Independent audit", "75ad9680"):
        assert needle in text, needle
    # must not claim acceptance/gate
    lower = text.lower()
    assert "gate=pass" not in lower
    assert "accepted as" not in lower
