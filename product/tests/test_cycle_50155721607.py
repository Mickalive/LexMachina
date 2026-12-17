"""Cycle 50155721607 - operational resume after a failed independent audit.

What this cycle actually did, pinned here so the independent auditor does not
have to re-derive it:

1. Captured the public run/jobs snapshot of run 50155721607 (the repair of
   cycle 50155327092) and classified why it stopped before a gate: the
   PRODUCER job succeeded and persisted a committed 10-file delta (team head
   40503623 over 9c4ed31f), then the INDEPENDENT-AUDIT agent step failed after
   16 s with exit code 1.  No annotation names a work quantum, a model-health
   gate or a provider cause, the gate reader and audit persist steps were
   skipped, no audit ref exists, integrate was skipped, and the resilience job
   woke the supervisor.  The mechanism is UNOBSERVED at the log level (the logs
   endpoint requires admin rights); this cycle asserts no cause.
2. Taught the audit-readiness dossier a fifth mechanism kind
   (``unobserved_audit_step``) so a raw snapshot whose audit step failed
   without any observable mechanism is recorded as exactly that, instead of
   being mislabelled as a quantum expiry, a model-health gate or an
   "unavailable snapshot".
3. Re-verified the v68 rejection/incumbent deliverable under this run id with
   the product's own probe (fixed-path family 58 bundles / 5800 decisions /
   76 verified / 0 verified-defective, 0 false rejects) and its offline slice
   (PASS, page contract 81 assertions), writing the slice to a scratch
   directory so the measured family does not grow.
4. Registered a bounded audit-readiness dossier profile for this snapshot so
   the next auditor can spend its 2700 s quantum attacking claims.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "50155721607"
PREDECESSOR = "50155327092"
SNAPSHOT_HEAD = "40503623982207c98b22da36f1b4b594de120aac"
PREDECESSOR_HEAD = "9c4ed31fc4d0932b2c8b0eb5862b9a54875f2e1d"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
FAMILY = (ROOT / "results" / "product" / "counter_content_family"
          / f"CYCLE_{RUN_ID}.json")
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
TEST_PATH = Path(__file__)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. the orchestration diagnosis, captured under this run id ------------

def test_fresh_run_jobs_snapshot_is_committed_for_this_run():
    assert RAW.is_file(), "the public run/jobs snapshot must be committed"
    raw = _load(RAW)
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["capture"]["captured_by"] == f"operational resume run {RUN_ID}"
    assert raw["logs_endpoint_status"] == 403
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert team["conclusion"] == "success"
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    audit_steps = {s["name"]: s["conclusion"] for s in audit["steps"]}
    assert audit["conclusion"] == "failure"
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    integrate = next(j for j in raw["jobs"] if j["name"] == "integrate")
    assert integrate["conclusion"] == "skipped"


def test_the_audit_step_failure_without_a_cause_is_the_observed_record():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    mech = diag["mechanism"]
    # The exit code is annotated; the cause is NOT observable and is not claimed.
    assert mech["status"] == "UNOBSERVED"
    assert mech["annotations_available"] is True
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert "quantum_seconds" in mech and mech["quantum_seconds"] is None
    assert "model_health_gate" not in mech
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["independent_audit_step_seconds"] == 16.0
    assert diag["audit"]["gate_file_written"] is False
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_a_quantum_annotation_still_classifies_as_quantum_expiry():
    """The unobserved record must not shadow an observable mechanism."""
    from product import audit_step_diagnosis as asd

    def step(name, conclusion, start, end):
        return {"name": name, "conclusion": conclusion,
                "started_at": start, "completed_at": end}

    snapshot = {
        "run": {"id": 1, "name": "synthetic", "conclusion": "failure"},
        "logs_endpoint_status": 403,
        "jobs": [
            {"id": 11, "name": "team", "conclusion": "success",
             "steps": [
                 step("Validate active MVP producer state", "success",
                      "2026-01-01T00:00:00Z", "2026-01-01T00:00:01Z"),
                 step("Persist team snapshot", "success",
                      "2026-01-01T00:00:02Z", "2026-01-01T00:00:03Z"),
             ]},
            {"id": 12, "name": "audit", "conclusion": "failure",
             "steps": [
                 step("Independent audit", "failure",
                      "2026-01-01T00:00:04Z", "2026-01-01T00:45:04Z"),
                 step("Enforce audit scope and read gate", "skipped",
                      None, None),
             ]},
            {"id": 13, "name": "integrate", "conclusion": "skipped", "steps": []},
        ],
        "annotations": {"12": [
            {"message": "Process completed with exit code 78."},
            {"message": "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=1"},
        ]},
    }
    rec = asd.classify(snapshot)
    assert rec["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert rec["mechanism"]["quantum_expired"] is True
    assert rec["mechanism"]["quantum_seconds"] == 2700


def test_resume_diagnosis_records_committed_delta_and_no_adjudication():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 10
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["accept"]["accept_commit"] is None


# --- 2. the lane deliverable re-verified under this run id ----------------

def test_full_family_regeneration_has_zero_verified_defective_rows():
    cf = _load(FAMILY)
    assert cf["run_id"] == RUN_ID
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True


# --- 3. the dossier this cycle publishes -----------------------------------

def test_dossier_targets_this_run_and_the_unobserved_audit_mechanism():
    assert DOSSIER.is_file(), "the cycle's dossier must be committed"
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == RUN_ID
    assert dossier["resumed_run"]["mechanism"] == "UNOBSERVED"
    assert dossier["resumed_run"]["exit_code"] == 1
    assert dossier["resumed_run"]["failed_job"] == "audit"
    assert dossier["resumed_run"]["durable_delta"] == "COMMITTED_DELTA"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    # Not the overall verdict: the dossier GENERATOR runs this test.
    budget = dossier["budget"]
    assert budget["audit_work_quantum_seconds"] == 2700
    assert budget["dossier_wall_seconds"] > 0
    assert budget["budget_ok"] == (budget["dossier_wall_seconds"] < 900)
    assert REPORT.is_file()


def test_profile_is_registered_for_this_run():
    from product import audit_readiness as ar
    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "unobserved_audit_step"
    assert profile["delta_kind"] == "committed"
    assert profile["changed_files"] == 10
    assert profile["exit_code"] == 1
    assert profile["content_family"].name == f"CYCLE_{RUN_ID}.json"
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    # An unknown run id must fail closed instead of re-deriving this run's claims.
    try:
        ar.select_profile("1")
    except SystemExit:
        pass
    else:  # pragma: no cover - only on a regression of the fail-closed rule
        raise AssertionError("unknown run id must not inherit a profile")


def test_unobserved_audit_step_branch_discriminates_on_the_committed_record():
    """The dossier check passes on the real record and fails on a wrong cause."""
    from product import audit_readiness as ar
    profile = ar.select_profile(RUN_ID)
    try:
        ar.PROFILE.clear()
        ar.PROFILE.update(profile)
        ok = ar.check_resumed_diagnosis()
        assert ok["status"] == "PASS", ok.get("detail")
        # A quantum mislabel (exit 78) must be rejected: no quantum was observed.
        mislabelled = dict(profile)
        mislabelled["exit_code"] = 78
        ar.PROFILE.clear()
        ar.PROFILE.update(mislabelled)
        bad = ar.check_resumed_diagnosis()
        assert bad["status"] == "FAIL"
        assert "exit_code" in (bad.get("detail") or {}).get("problems", [])
    finally:
        ar.PROFILE.clear()


def test_state_pointer_and_fail_closed_posture_for_this_run():
    state = _load(ROOT / "state" / "product.json")
    assert state["current_cycle_run_id"] == int(RUN_ID)
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert state[flag] is False, f"{flag} must stay fail-closed"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_snapshot_run_id"] == RUN_ID
    assert block["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert block["predecessor_run_id"] == PREDECESSOR
    assert block["predecessor_head"] == PREDECESSOR_HEAD
    assert block["mechanism"] == "UNOBSERVED"
    assert block["durable_delta"].startswith("COMMITTED_DELTA")
    assert block["orchestration_diagnosis"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["orchestration_diagnosis"]["quantum_expired"] is False
    assert block["orchestration_diagnosis"]["gate_written"] is False
    assert any(h["run_id"] == int(RUN_ID) for h in state["run_history"])


def test_no_gate_was_minted_in_the_producer_namespace():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json"
    assert not gate.exists(), "the producer must never mint an audit gate"
    assert TEST_PATH.is_file()
