"""Cycle 50155327092 — operational resume after a model-health dispatch stop.

What this cycle actually did, pinned here so the independent auditor does not
have to re-derive it:

1. Diagnosed, from the run's fresh public run/jobs snapshot and check-run
   annotations, why run 50155327092 stopped before a gate: the workflow refused
   to dispatch agent work because the free tool-model pool had no healthy model
   (``LEX_NO_HEALTHY_FREE_TOOL_MODEL``, exit 76).  The team job failed in
   ~2 s of the lane-cycle step, state validation and write-scope were skipped,
   audit/integrate were skipped, and the always-run persist step published a
   team ref that is byte-identical to its predecessor (ZERO durable delta).
   This is a provider-pool availability fact, NOT a product defect.
2. Taught the diagnosis instrument that mechanism: a model-health annotation is
   public evidence exactly like the quantum marker, so it must classify as
   ``OBSERVED_MODEL_HEALTH_GATE`` instead of falling through to "UNOBSERVED".
3. Re-verified the v68 rejection/incumbent deliverable under this run id with
   the product's own probe (fixed-path family 58 bundles / 5800 decisions /
   76 verified / 0 verified-defective, 0 false rejects) and its offline slice
   (PASS, page contract 81 assertions), writing the slice to a scratch
   directory so the measured family does not grow.
4. Wired a bounded audit-readiness dossier to this snapshot, not to a stale
   run, so the next auditor can spend its 2700 s quantum attacking claims.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "50155327092"
SNAPSHOT = "50155327092"
PREDECESSOR = "50112742427"
SNAPSHOT_HEAD = "9c4ed31fc4d0932b2c8b0eb5862b9a54875f2e1d"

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
    assert raw["capture"]["captured_by"] == (
        f"operational resume run {RUN_ID}")
    assert raw["logs_endpoint_status"] == 403
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"


def test_the_model_health_gate_is_the_observed_mechanism():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = diag["mechanism"]
    assert mech["status"] == "OBSERVED_MODEL_HEALTH_GATE"
    assert mech["model_health_gate"] is True
    assert "LEX_NO_HEALTHY_FREE_TOOL_MODEL" in mech["model_health_message"]
    assert mech["exit_code"] == 76
    # No work quantum was reached; a quantum wording would be false here.
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert diag["audit"]["gate_file_written"] is False
    assert diag["audit"]["conclusion"] == "skipped"
    assert diag["adjudication"]["product_defect"] is False


def test_a_quantum_annotation_still_classifies_as_quantum_expiry():
    """Regression guard: the new mechanism must not shadow the old one."""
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
    # The model-health keys are added only when observed, so historical
    # classification records still reproduce byte-for-byte.
    assert "model_health_gate" not in rec["mechanism"]
    assert "model_health_gate" not in rec["observed_failure"]


def test_a_model_health_annotation_classifies_as_model_health_gate():
    from product import audit_step_diagnosis as asd
    snapshot = {
        "run": {"id": 2, "name": "synthetic", "conclusion": "failure"},
        "logs_endpoint_status": 403,
        "jobs": [
            {"id": 21, "name": "team", "conclusion": "failure",
             "steps": [
                 {"name": "Run lane cycle", "conclusion": "failure",
                  "started_at": "2026-01-01T00:00:00Z",
                  "completed_at": "2026-01-01T00:00:02Z"},
                 {"name": "Persist team snapshot", "conclusion": "success"},
             ]},
            {"id": 22, "name": "audit", "conclusion": "skipped", "steps": []},
            {"id": 23, "name": "integrate", "conclusion": "skipped", "steps": []},
        ],
        "annotations": {"21": [
            {"message": "Process completed with exit code 76."},
            {"message": "LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health "
                        "workflow must pass before agent work is dispatched."},
        ]},
    }
    rec = asd.classify(snapshot)
    mech = rec["mechanism"]
    assert rec["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert mech["status"] == "OBSERVED_MODEL_HEALTH_GATE"
    assert mech["model_health_gate"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 76


def test_resume_diagnosis_records_zero_durable_delta_and_no_adjudication():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == SNAPSHOT
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == delta["predecessor_head"] == SNAPSHOT_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["product_defect"] is False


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

def test_dossier_targets_this_run_and_the_model_health_mechanism():
    assert DOSSIER.is_file(), "the cycle's dossier must be committed"
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == SNAPSHOT
    assert dossier["resumed_run"]["mechanism"] == "OBSERVED_MODEL_HEALTH_GATE"
    assert dossier["resumed_run"]["exit_code"] == 76
    assert dossier["resumed_run"]["durable_delta"] == "ZERO_DURABLE_DELTA"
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
    assert profile["resumed_run_id"] == SNAPSHOT
    assert profile["mechanism_kind"] == "observed_health"
    assert profile["delta_kind"] == "zero"
    assert profile["exit_code"] == 76
    assert profile["content_family"].name == f"CYCLE_{RUN_ID}.json"
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()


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
    assert block["resumed_snapshot_run_id"] == SNAPSHOT
    assert block["mechanism"] == "OBSERVED_MODEL_HEALTH_GATE"
    assert block["durable_delta"] == "ZERO_DURABLE_DELTA"
    assert any(h["run_id"] == int(RUN_ID) for h in state["run_history"])


def test_no_gate_was_minted_in_the_producer_namespace():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json"
    assert not gate.exists(), "the producer must never mint an audit gate"
