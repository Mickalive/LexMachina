"""Cycle 50198913839 - operational resume of zero-delta repair run 50198913839.

Pinned facts (see reports/product/CYCLE_50198913839.md):

1. Run 50198913839's TEAM job failed at "Run lane cycle" after 407.0 s with
   exit code 67 and the explicit control-plane annotation
   LEX_ZERO_DELTA_REPAIR.  Per factory-wide requirement 4 / run-ox-with-retry.sh,
   rc 67 fires only on repair rounds when HEAD is unchanged and `git status
   --porcelain` is empty: it means the producer found nothing to do, NOT a
   product, evidence or human-gate problem.
2. The always-run persist step force-pushed the unchanged tree.  The snapshot
   ref origin/cycle/core/product/50198913839/team resolves to 126ffa39, the
   same commit as the already-audit-ready predecessor snapshot 50191816347.
   There is no new product code/test/state delta.
3. Audit and integrate were skipped, no audit ref exists, no gate was minted,
   and the run is UNADJUDICATED.  The predecessor snapshot 50191816347 remains
   the audit-ready deliverable (its dossier re-derives PASS).
4. No gate is minted, no audit-namespace path written, no frozen artifact
   edited, and no acceptance/serve/human-gate claim is made.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50198913839"
RESUMED = "50198913839"
PREDECESSOR = "50191816347"
PREDECESSOR_HEAD = "126ffa3989fd4022df2ffe643c6a591f01cb746b"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
RESUME_DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
PREDECESSOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 1. the orchestration failure, observed
# --------------------------------------------------------------------------- #

def test_raw_snapshot_observes_zero_delta_repair_and_skipped_audit():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    # The two producer-validation steps never ran: the producer exited rc 67
    # before they could execute.
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert "Process completed with exit code 67." in msgs
    assert "LEX_ZERO_DELTA_REPAIR" in msgs
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_resume_diagnosis_classifies_observed_zero_delta_no_gate():
    diag = _load(RESUME_DIAG)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = diag["orchestration"]["team"]
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 407.0
    assert team["exit_code"] == 67
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_ran"] is False
    assert team["write_scope_step_ran"] is False
    assert diag["orchestration"]["audit"]["conclusion"] == "skipped"
    assert diag["orchestration"]["audit"]["gate_file_written"] is False
    mech = diag["orchestration"]["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 67
    assert mech["annotations_available"] is True
    assert "LEX_ZERO_DELTA_REPAIR" in mech["annotation_messages"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["gate_minted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_zero_durable_delta_snapshot_equals_predecessor():
    diag = _load(RESUME_DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "NO_NEW_DELTA"
    assert delta["changed_files"] == 0
    assert delta["files"] == []
    assert delta["snapshot_head"] == PREDECESSOR_HEAD
    assert delta["predecessor_snapshot_head"] == PREDECESSOR_HEAD
    assert delta["snapshot_ref_resolves_to"] == PREDECESSOR_HEAD


# --------------------------------------------------------------------------- #
# 2. the predecessor deliverable remains audit-ready
# --------------------------------------------------------------------------- #

def test_predecessor_dossier_still_passes_and_report_exists():
    # The predecessor snapshot is the audit-ready deliverable; this run adds
    # no new product delta, so the predecessor's dossier must still re-derive.
    d = _load(ROOT / "results" / "product" / "audit_readiness" / f"CYCLE_{PREDECESSOR}_audit_readiness.json")
    assert d["overall_status"] == "PASS"
    assert d["failed_checks"] == []
    assert PREDECESSOR_REPORT.is_file()
    # The predecessor report carries the real claim ceiling and does not
    # claim acceptance/serve/human-gate readiness.
    txt = PREDECESSOR_REPORT.read_text(encoding="utf-8").lower()
    assert "unadjudicated" in txt
    assert "no human-gate" in txt or "no serve" in txt or "claim ceiling" in txt


def test_current_report_records_zero_delta_and_no_overclaim():
    txt = REPORT.read_text(encoding="utf-8")
    low = txt.lower()
    assert "50198913839" in txt
    assert "zero" in low and "delta" in low
    assert "lex_zero_delta_repair" in low
    assert "unadjudicated" in low
    assert "not a product" in low
    # No acceptance / serve / human-gate claim.
    assert "human_gate_ready=true" not in low.replace(" ", "")
    assert "ready_for_owner_session=true" not in low.replace(" ", "")
    assert "packet_admitted=true" not in low.replace(" ", "")


def test_state_records_resume_block_and_preserves_posture():
    st = _load(STATE)
    b = st["cycle_50198913839_operational_resume"]
    assert b["run_id"] == int(RUN_ID)
    assert b["resumed_run_id"] == RUN_ID
    assert b["predecessor_run_id"] == PREDECESSOR
    assert b["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert b["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert b["mechanism"]["exit_code"] == 67
    assert b["durable_delta"]["classification"] == "NO_NEW_DELTA"
    assert b["durable_delta"]["changed_files"] == 0
    assert b["adjudication"] == "UNADJUDICATED"
    assert b["product_defect"] is False
    # fail-closed posture preserved
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False


def test_no_gate_minted_and_no_audit_namespace_written():
    assert not (ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json").exists()
    assert not (ROOT / "reports" / "audit" / "product" / f"CYCLE_{RUN_ID}.md").exists()


def test_audit_readiness_profile_registered_and_core_checks_pass():
    # Profile is registered and the resumed-diagnosis check re-derives PASS.
    prof = ar.PROFILES[RUN_ID]
    assert prof["mechanism_kind"] == "observed_zero_delta"
    assert prof["delta_kind"] == "zero"
    assert prof["exit_code"] == 67
    # Run the cheap, non-pytest-subprocess checks directly.
    st = ar.check_state_contract()
    assert st["status"] == "PASS", st
    posture = ar.check_posture()
    assert posture["status"] == "PASS", posture
    diag = ar.check_resumed_diagnosis()
    assert diag["status"] == "PASS", diag
