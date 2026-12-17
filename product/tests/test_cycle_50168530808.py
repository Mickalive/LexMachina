"""Cycle 50168530808 - operational resume of failed run 50168044333.

Pinned facts (see reports/product/CYCLE_50168530808.md):

1. Run 50168044333 (Core product dirV68 repair0) concluded failure. The team
   job failed at "Run lane cycle" after 16 s with exit code 1 and only the
   generic annotation "Process completed with exit code 1." No quantum-expiry
   marker, no model-health marker, no provider/auth cause is observable.
   The producer-state-validation, write-scope and gate steps were skipped;
   the audit and integrate jobs were skipped; the resilience job woke the
   supervisor.
2. The workflow's if:always() persist step concluded success and published the
   team ref, but the ref is byte-identical to the 50164366553/50159545593
   snapshot (f9f553e4) — ZERO durable delta over the accepted/predecessor
   baseline. No product code or frozen artifact changed.
3. This resume captures the public run/jobs snapshot, classifies the failure
   as TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE with UNOBSERVED mechanism,
   proves the zero-delta fact from git refs, and registers a bounded
   audit-readiness dossier profile for run 50168044333. It makes no gate, no
   serve verdict and no acceptance claim.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "50168044333"
PREDECESSOR = "50159545593"
SNAPSHOT_HEAD = "f9f553e49e18ba731d5c7b2d0cb4850c70406a94"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_50168530808.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_captures_the_team_step_failure():
    raw = _load(RAW)
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    msgs = [a["message"] for a in raw["annotations"].get("154708424843", [])]
    assert any("exit code 1" in m.lower() for m in msgs)
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    assert not any("LEX_NO_HEALTHY_FREE_TOOL_MODEL" in m for m in msgs)


def test_audit_step_diagnosis_is_unobserved_no_cause():
    diag = _load(AUDIT_DIAG) if AUDIT_DIAG.exists() else _load(RESUME_DIAG)["orchestration"]
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert diag["team"]["failed_step"] == "Run lane cycle"
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["team"]["team_snapshot_persisted_after_failed_team_job"] is True
    assert diag["audit"]["gate_file_written"] is False
    mech = diag["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_records_zero_delta_and_no_adjudication():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["snapshot_head"] == delta["predecessor_head"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None
    assert adj["product_defect"] is False


def test_profile_is_registered_for_this_run():
    from product import audit_readiness as ar
    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "unobserved_team_step"
    assert profile["delta_kind"] == "zero"
    assert profile["failed_job"] == "team"
    assert profile["exit_code"] == 1
    assert profile["quantum_seconds"] is None
    assert profile["changed_files"] == 0
    assert profile["content_family"].name == "CYCLE_50155721607.json"
    assert (ROOT / profile["cycle_test"]).is_file()
    # alias
    alias = ar.select_profile("50168530808")
    assert alias["resumed_run_id"] == RUN_ID
    # fail-closed for unknown run
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover
        raise AssertionError("unknown run id must not inherit a profile")


def test_report_exists_and_states_no_gate_no_claim():
    text = REPORT.read_text(encoding="utf-8")
    for needle in [
        "50168044333",
        "ZERO durable delta",
        "UNOBSERVED",
        "no gate",
        "no serve verdict",
        "UNADJUDICATED",
        "CYCLE_40284658455",
        "7be4480e",
    ]:
        assert needle.lower() in text.lower(), needle
