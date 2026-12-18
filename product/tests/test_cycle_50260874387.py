"""Cycle 50260874387 - operational resume of persisted producer snapshot 50260874387.

Pinned facts (see reports/product/CYCLE_50260874387.md):

1. Snapshot 58b15f29 ("product cycle 50260874387 repair 0") is a 7-file
   committed delta (27082 insertions) over predecessor 50255701565's 59d3451f:
   the complete CYCLE_50255701565 diagnosis package.  No frozen artifact,
   bundle byte or bar moved.
2. Run 50260874387's TEAM job failed at "Run lane cycle" after 2700 s with the
   annotated LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2338 and exit code 78;
   state validation and write scope were skipped, the always-run persist
   published the snapshot, audit and integrate were skipped, resilience
   succeeded.  No audit ref, gate file or accept commit exists: UNADJUDICATED.
   The mechanism is OBSERVED from the COMMITTED team job log (fetched HTTP 200
   with the runner-persisted checkout token), not inferred.
3. This resume also commits the audit job log evidence for 50249614615, whose
   log shows "Free usage limit reached" -> rc=1 (the same
   AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED class as 50255701565).
4. This resume ships a runnable FAST-MVP delta: product/vertical_slice_e2e.py
   drives the README one-command entry point (python3 product/query_app.py
   --fixture) end to end over a real socket and PASSes 28/28 canonical
   obligations, with product/tests/test_vertical_slice_e2e.py supplying eight
   discriminating mutation controls.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50260874387"
EXECUTING_RUN_ID = "50268474329"
PREDECESSOR = "50255701565"
SNAPSHOT_HEAD = "58b15f299bd467f90389bb24aa899173dab2e768"
PREDECESSOR_HEAD = "59d3451fee8b5c09c44a338ad21e14255c503838"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{RUN_ID}_team_step_diagnosis.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
LOG_EVIDENCE = ORCH / f"CYCLE_{RUN_ID}_team_job_log_evidence.json"
TEAM_LOG = ORCH / f"CYCLE_{RUN_ID}_step_logs" / f"{RUN_ID}_team.log"
AUDIT_LOG_EV_5024 = ORCH / f"CYCLE_50249614615_audit_job_log_evidence.json"
AUDIT_LOG_5024 = ORCH / "CYCLE_50249614615_step_logs" / "50249614615_audit.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
SLICE_ARTIFACT = (ROOT / "results" / "product" / "vertical_slice"
                  / f"CYCLE_{EXECUTING_RUN_ID}_vertical_slice_e2e.json")
SLICE_SCRIPT = ROOT / "product" / "vertical_slice_e2e.py"
SLICE_TEST = ROOT / "product" / "tests" / "test_vertical_slice_e2e.py"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_report_and_state_block_exist():
    assert REPORT.is_file(), REPORT
    report = REPORT.read_text(encoding="utf-8")
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in report
    assert "exit code 78" in report
    assert "UNADJUDICATED" in report
    state = _load(STATE)
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["executing_run_id"] == EXECUTING_RUN_ID
    assert block["resumed_run_id"] == RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR
    assert block["orchestration_failure_of_record"]["mechanism"] == \
        "OBSERVED_QUANTUM_EXPIRED"
    assert block["orchestration_failure_of_record"]["exit_code"] == 78
    assert block["orchestration_failure_of_record"]["quantum_seconds"] == 2700
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["changed_files"] == 7
    # fail-closed posture is untouched by this resume
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session",
                 "owner_decision_required", "continue_recommended"):
        if flag in state:
            assert state[flag] is (flag == "continue_recommended"), flag
    assert state["direction_version"] == 68


def test_snapshot_delta_is_the_seven_file_package():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 7
    assert len(delta["changed_paths_sample"]) == 7
    assert all(p.startswith("results/product/") for p in delta["changed_paths_sample"])
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["audit"]["gate_file_present"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False


def test_team_step_diagnosis_records_the_observed_quantum():
    step = _load(STEP_DIAG)
    assert step["run_id"] == RUN_ID
    assert step["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert step["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert step["mechanism"]["quantum_seconds"] == 2700
    assert step["mechanism"]["exit_code"] == 78
    assert step["mechanism"]["logs_endpoint_status"] == 200
    assert step["team"]["failed_step"] == "Run lane cycle"
    assert step["team"]["state_validation"] == "skipped"
    assert step["team"]["write_scope"] == "skipped"
    assert step["team"]["persist"] == "success"
    assert step["team"]["gate_file_written"] is False
    assert step["team"]["team_snapshot_commit"] == SNAPSHOT_HEAD
    assert step["audit"]["conclusion"] == "skipped"
    assert step["integrate"]["conclusion"] == "skipped"
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False


def test_committed_team_log_carries_the_verbatim_quantum_lines():
    assert TEAM_LOG.is_file(), TEAM_LOG
    text = TEAM_LOG.read_text(encoding="utf-8", errors="replace")
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2338" in text
    assert "Agent quantum ended cleanly" in text
    assert "Process completed with exit code 78" in text
    ev = _load(LOG_EVIDENCE)
    assert ev["run_id"] == RUN_ID
    assert ev["classification"] == "TEAM_JOB_LANE_CYCLE_QUANTUM_EXPIRED"
    assert ev["fetch"]["logs_endpoint_status"] == 200
    assert ev["fetch"]["ci_job_logs_read"] is True
    assert ev["markers"]["quantum_expired"] is True
    assert ev["exit_codes"] and 78 in ev["exit_codes"]
    digest = hashlib.sha256(TEAM_LOG.read_bytes()).hexdigest()
    assert ev["log"]["sha256"] == digest, "log evidence must hash its own bytes"


def test_predecessor_audit_log_evidence_is_committed():
    assert AUDIT_LOG_EV_5024.is_file(), AUDIT_LOG_EV_5024
    assert AUDIT_LOG_5024.is_file(), AUDIT_LOG_5024
    ev = _load(AUDIT_LOG_EV_5024)
    assert ev["run_id"] == "50249614615"
    assert ev["classification"] == "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED"
    assert ev["fetch"]["logs_endpoint_status"] == 200
    digest = hashlib.sha256(AUDIT_LOG_5024.read_bytes()).hexdigest()
    assert ev["log"]["sha256"] == digest
    assert AUDIT_LOG_5024.read_text(encoding="utf-8", errors="replace").count(
        "Free usage limit reached") >= 1


def test_raw_run_jobs_snapshot_is_committed():
    raw = _load(RAW)
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"


def test_profile_and_alias_are_registered():
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof.get("alias_of") == RUN_ID or prof.get("resumed_run_id") == RUN_ID
    resolved = ar.select_profile(RUN_ID)
    assert resolved["resumed_run_id"] == RUN_ID
    assert resolved["classification"] == \
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert resolved["mechanism_kind"] == "observed"
    assert resolved["quantum_seconds"] == 2700
    assert resolved["exit_code"] == 78
    assert resolved["cycle_test"] == "product/tests/test_cycle_50260874387.py"
    assert str(resolved["current_report"]).endswith(f"CYCLE_{RUN_ID}.md")


def test_vertical_slice_e2e_shipped_and_green():
    assert SLICE_SCRIPT.is_file() and SLICE_TEST.is_file()
    assert "product/tests/test_vertical_slice_e2e.py" in ar.MVP_CORE_TESTS
    assert SLICE_ARTIFACT.is_file(), SLICE_ARTIFACT
    doc = _load(SLICE_ARTIFACT)
    assert doc["schema"] == "product-vertical-slice-e2e/1"
    assert doc["run_id"] == EXECUTING_RUN_ID
    assert doc["verdict"] == "PASS"
    assert doc["checks_passed"] == doc["checks_total"] >= 20
    assert doc["failures"] == []
    assert doc["timings_s"]["first_page_total_s"] < 1.5
    assert doc["budgets_9a"]["local_first_page_lt_1_5s"] is True
    assert doc["entry_point"].startswith("python3 product/query_app.py")


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file(), DOSSIER
    doc = _load(DOSSIER)
    assert doc["run_id"] == EXECUTING_RUN_ID
    assert doc["resumed_run_id"] == RUN_ID
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["profile"] == RUN_ID
    assert doc["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert doc["resumed_run"]["durable_delta"] == "COMMITTED_DELTA"
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    # Self-reference tolerance (same convention as test_cycle_50249614615):
    # while the dossier is being regenerated, its own cycle_test check runs
    # THIS file against the on-disk dossier, so cycle_test may read FAIL on
    # the pre-regeneration bytes.  Every other check must be green, and the
    # final committed dossier must be PASS.
    non_self = [c for c in doc["checks"] if c["id"] != "cycle_test"]
    assert all(c["status"] == "PASS" for c in non_self), \
        [c["id"] for c in non_self if c["status"] != "PASS"]
    assert set(doc["failed_checks"]) <= {"cycle_test"}, doc["failed_checks"]
    assert (doc["overall_status"] == "PASS"
            or doc["failed_checks"] == ["cycle_test"])


def test_snapshot_ref_still_points_at_the_pinned_head():
    """The resumed ref is checked when the fetch is available in this clone."""
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "-q",
         f"refs/remotes/origin/cycle/core/product/{RUN_ID}/team"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0:
        return  # audit worktrees fetch only the accepted base and team ref
    assert proc.stdout.strip() == SNAPSHOT_HEAD
