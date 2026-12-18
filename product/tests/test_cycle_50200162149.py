"""Cycle 50200162149 - operational resume of audit-step failure on run 50200162149.

Pinned facts (see reports/product/CYCLE_50200162149.md):

1. Run 50200162149 (Core product dirV68 repair0) concluded failure. The team
   job SUCCEEDED and persisted snapshot 6ee1f0f8 (commit "product cycle
   50200162149 repair 0", origin/cycle/core/product/50200162149/team) carrying
   the 50198913839 operational-resume package (7 files over predecessor
   126ffa39). The independent-audit agent step then failed after 17 s with exit
   code 1 and only the generic annotation "Process completed with exit code 1."
   No quantum-expiry marker, no model-health marker, no provider/auth cause is
   observable. Gate reader and audit-persist steps were skipped, no audit ref
   exists, integrate was skipped, resilience woke the supervisor.
2. The durable delta is the 50198913839 resume/diagnosis/dossier/state-contract
   package. No product code or frozen artifact was changed.
3. This resume captures the public run/jobs snapshot, classifies the failure as
   AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE with UNOBSERVED mechanism,
   preserves the committed delta mapping, and registers a bounded audit-readiness
   profile for run 50200162149. It makes no gate, no serve verdict and no
   acceptance claim.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50200162149"
PREDECESSOR = "50198913839"
SNAPSHOT_HEAD = "6ee1f0f80dd5a82265d62b40dc6a89612f959d98"
PREDECESSOR_HEAD = "126ffa3989fd4022df2ffe643c6a591f01cb746b"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
PREDECESSOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 1. the orchestration failure, observed
# --------------------------------------------------------------------------- #

def test_raw_snapshot_captures_team_success_audit_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    msgs = [a["message"] for a in raw["annotations"].get("audit", [])]
    assert any("exit code 1" in m.lower() for m in msgs)
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    assert not any("LEX_NO_HEALTHY_FREE_TOOL_MODEL" in m for m in msgs)
    assert not any("LEX_ZERO_DELTA_REPAIR" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_resume_diagnosis_is_unobserved_no_cause_no_gate():
    diag = _load(DIAG)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_read_step_ran"] is False
    assert orch["audit"]["persist_step_ran"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    assert any("exit code 1" in m.lower() for m in mech["annotation_messages"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["gate_minted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_committed_delta_mapping_is_explicit():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 7
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_snapshot_head"] == PREDECESSOR_HEAD
    assert "product/audit_readiness.py" in delta["files"]
    assert "state/product.json" in delta["files"]
    assert "reports/product/CYCLE_50198913839.md" in delta["files"]
    # the artifact names are 50198913839 while the commit is 50200162149; mapping recorded
    assert "50198913839" in delta["note"] and "50200162149" in delta["note"]


# --------------------------------------------------------------------------- #
# 2. preserved predecessor evidence remains readable
# --------------------------------------------------------------------------- #

def test_predecessor_report_and_diagnosis_preserved():
    assert PREDECESSOR_REPORT.is_file()
    pred = _load(ORCH / f"CYCLE_{PREDECESSOR}_resume_diagnosis.json")
    assert pred["adjudication"]["status"] == "UNADJUDICATED"
    assert pred["adjudication"]["product_defect"] is False
    assert pred["orchestration"]["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"


def test_predecessor_audit_ready_dossier_still_readable():
    # The predecessor 50191816347 dossier artifact remains present and was PASS.
    dossier = _load(ROOT / "results/product/audit_readiness/CYCLE_50191816347_audit_readiness.json")
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []


# --------------------------------------------------------------------------- #
# 3. audit-readiness profile registered and bounded
# --------------------------------------------------------------------------- #

def test_profile_registered_and_fail_closed():
    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "unobserved_audit_step"
    assert profile["delta_kind"] == "committed"
    assert profile["failed_job"] == "audit"
    assert profile["exit_code"] == 1
    assert profile["quantum_seconds"] is None
    assert profile["changed_files"] == 7
    assert profile["content_family"].name == "CYCLE_50155721607.json"
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    # fail-closed for unknown run
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover
        raise AssertionError("unknown run id must not inherit a profile")


def test_audit_readiness_profile_core_checks_pass():
    ar.PROFILE = ar.select_profile(RUN_ID)
    for name in ("check_state_contract", "check_posture", "check_resumed_diagnosis", "check_claim_artifacts"):
        r = getattr(ar, name)()
        assert r["status"] == "PASS", (name, r)


# --------------------------------------------------------------------------- #
# 4. state + scope honesty
# --------------------------------------------------------------------------- #

def test_state_block_records_unadjudicated_no_posture_change():
    state = _load(STATE)
    block = state["cycle_50200162149_operational_resume"]
    assert block["adjudication"] == "UNADJUDICATED"
    assert block["product_defect"] is False
    assert block["mechanism"]["status"] == "UNOBSERVED"
    assert block["mechanism"]["failed_job"] == "audit"
    assert block["mechanism"]["exit_code"] == 1
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    # no posture change
    assert state["continue_recommended"] is True
    assert state.get("human_gate_ready") is not True


def test_no_audit_namespace_files_written_by_this_producer():
    # producer must not write results/audit/product/* or reports/audit/product/*
    audit_results = list((ROOT / "results" / "audit" / "product").glob(f"*{RUN_ID}*"))
    audit_reports = list((ROOT / "reports" / "audit" / "product").glob(f"*{RUN_ID}*"))
    assert audit_results == []
    assert audit_reports == []


def test_report_claim_ceiling_is_non_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    lower = text.lower()
    assert "unadjudicated" in lower
    assert "no acceptance" in lower or "no gate" in lower
    assert "human-gate readiness" in lower or "human gate readiness" in lower
    # must not assert acceptance / serve readiness
    for forbidden in ["ready_for_owner_session=true", "human_gate_ready=true", "serve_recommendation: allow"]:
        assert forbidden.lower() not in lower
