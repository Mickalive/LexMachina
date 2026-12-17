"""Cycle 50159545593 - operational resume of the 50159545593 producer snapshot.

Pinned facts (see reports/product/CYCLE_50159545593.md):

1. Run 50159545593 (Core product dirV68 repair0) concluded failure. The team
   job succeeded and persisted a committed 9-file delta (team head 3e342da9
   over predecessor 40503623 = 50155721607 snapshot). The independent-audit
   agent step then failed after 16 s with exit code 1 and only the generic
   annotation "Process completed with exit code 1." No quantum-expiry marker,
   no model-health marker, no provider/auth cause is observable. The gate
   reader and audit-persist steps were skipped, no audit ref exists, integrate
   was skipped, and the resilience job woke the supervisor.
2. The durable delta is the 50155721607 audit-readiness/dossier package itself
   (audit_readiness profile + cycle test + report + content-family probe +
   orchestration diagnosis artifacts + state update). No product code or frozen
   artifact was changed by the snapshot.
3. This resume captures the public run/jobs snapshot, classifies the failure as
   AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE with UNOBSERVED mechanism,
   proves the committed delta from git refs, and registers a bounded
   audit-readiness dossier profile for run 50159545593. It makes no gate, no
   serve verdict and no acceptance claim.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "50159545593"
PREDECESSOR = "50155721607"
SNAPSHOT_HEAD = "3e342da9ae154ee12724e0a0c680532324a8b4ff"
PREDECESSOR_HEAD = "40503623982207c98b22da36f1b4b594de120aac"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_captures_the_audit_step_failure():
    raw = _load(RAW)
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"]["conclusion"] == "failure"
    assert steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    # Only generic annotation observed; no quantum/model-health marker.
    msgs = [a["message"] for a in raw["annotations"].get("154694039356", [])]
    assert any("exit code 1" in m.lower() for m in msgs)
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    assert not any("LEX_NO_HEALTHY_FREE_TOOL_MODEL" in m for m in msgs)


def test_audit_step_diagnosis_is_unobserved_no_cause():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["gate_file_written"] is False
    mech = diag["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_records_committed_delta_and_no_adjudication():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 9
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert "product/audit_readiness.py" in delta["changed_paths_sample"]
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
    assert profile["mechanism_kind"] == "unobserved_audit_step"
    assert profile["delta_kind"] == "committed"
    assert profile["failed_job"] == "audit"
    assert profile["exit_code"] == 1
    assert profile["quantum_seconds"] is None
    assert profile["changed_files"] == 9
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


def test_report_exists_and_states_no_gate_no_cause():
    text = REPORT.read_text(encoding="utf-8")
    assert "50159545593" in text
    assert "UNADJUDICATED" in text
    assert "UNOBSERVED" in text
    assert "no gate" in text.lower() or "No gate" in text
    assert "do not restart" in text.lower() or "did not restart" in text.lower()
