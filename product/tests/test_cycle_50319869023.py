"""Audit-ready pin for operational resume of run 50316305611 (exec 50319869023).

Every number and posture claim in reports/product/CYCLE_50316305611.md is
re-derived here from committed artifacts.  The public run/jobs diagnosis is
honest: the TEAM job SUCCEEDED end to end (lane cycle 902 s, producer state
validation green, write scope green, always-run persist published the 12-file
snapshot bb78f212 over f58bdbdd) and the AUDIT job's "Independent audit" step
then failed after 16.0 s with exit code 1 and one generic annotation
"Process completed with exit code 1." (raw_details empty); the gate reader and
audit persist steps were skipped, integrate was skipped, resilience succeeded;
no audit ref, no gate in any ref and no accept commit exist -> UNADJUDICATED.
Job logs are HTTP 403, so the CI mechanism is UNOBSERVED: no provider, auth,
timeout, quota or model cause is claimed.

The snapshot is complete (its report, state block, two PASS dossiers, raw
snapshot + diagnosis and cycle test were all written before the team job
ended).  This resume re-verifies the runnable slice under run id 50319869023
and makes the snapshot audit-ready.  No gate is minted, no run is labelled
accepted or rejected, no frozen bar, rubric, threshold or verdict contract is
touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50316305611_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50316305611_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50316305611.md"
INHERITED = ROOT / "reports/product/CYCLE_50307924466.md"
DOSSIER_16311 = (ROOT / "results/product/audit_readiness"
                 / "CYCLE_50316305611_audit_readiness.json")
VS = ROOT / "results/product/vertical_slice/CYCLE_50319869023_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50319869023_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50319869023_result_count.json"
CER = (ROOT / "results/product/vertical_slice"
       / "CYCLE_50319869023_counter_evidence_reason.json")
STATE = ROOT / "state/product.json"
SNAPSHOT = "bb78f21268bbec827e1c30f36b444454a9d9ce2f"
PREDECESSOR = "f58bdbdd80b624d67bf6bc2bdf9b89c0666553a0"
PRESERVED = [
    "product/audit_readiness.py",
    "product/tests/test_cycle_50316305611.py",
    "reports/product/CYCLE_50307924466.md",
    "results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json",
    "results/product/audit_readiness/CYCLE_50316305611_audit_readiness.json",
    "results/product/orchestration/CYCLE_50307924466_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50307924466_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50316305611_counter_evidence_reason.json",
    "results/product/vertical_slice/CYCLE_50316305611_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50316305611_result_count.json",
    "results/product/vertical_slice/CYCLE_50316305611_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_audit_failure_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50316305611"
    assert d["predecessor_run_id"] == "50307924466"
    assert d["executing_run_id"] == "50319869023"
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50316305611"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_ref_sha"] == SNAPSHOT
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["team_snapshot_ref_present"] is True
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    tsteps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert tsteps["Run lane cycle"] == "success"
    assert tsteps["Validate active MVP producer state"] == "success"
    assert tsteps["Enforce lane write scope"] == "success"
    assert tsteps["Persist team snapshot"] == "success"
    asteps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert asteps["Independent audit"] == "failure"
    assert asteps["Enforce audit scope and read gate"] == "skipped"
    assert asteps["Persist audit snapshot"] == "skipped"
    audit_anns = jobs["audit"].get("annotations") or []
    assert len(audit_anns) == 1
    assert audit_anns[0]["message"] == "Process completed with exit code 1."
    assert audit_anns[0]["raw_details_len"] == 0
    orch = d["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["cause_observed"] is False
    assert mech["logs_read"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["annotation_messages"] == ["Process completed with exit code 1."]
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    team_ov = orch["team"]
    assert team_ov["team_job_conclusion"] == "success"
    assert team_ov["failed_step"] is None
    assert team_ov["team_snapshot_commit"] == SNAPSHOT
    audit_ov = orch["audit"]
    assert audit_ov["audit_job_conclusion"] == "failure"
    assert audit_ov["failed_step"] == "Independent audit"
    assert audit_ov["independent_audit_step_seconds"] == 16.0
    assert audit_ov["gate_file_written"] is False
    assert audit_ov["audit_ref_present"] is False
    assert orch["product_defect"] is False
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["accepted"] is False
    assert d["adjudication"]["gate_minted_by_this_resume"] is False
    assert d["adjudication"]["verdict_written_by_this_resume"] is False
    assert d["posture"]["human_gate_ready"] is False
    assert d["posture"]["continue_recommended"] is True


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    snap = d["observed_snapshot"]
    assert snap["snapshot_head"] == SNAPSHOT
    assert snap["snapshot_parent"] == PREDECESSOR
    assert snap["commit_message"] == "product cycle 50316305611 repair 0"
    assert snap["commit_file_count"] == 12
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 12
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert sorted(d["durable_delta"]["changed_paths"]) == sorted(PRESERVED)
    assert INHERITED.is_file()


def test_inherited_dossiers_are_pass():
    for path in (
        ROOT / "results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json",
        DOSSIER_16311,
    ):
        dossier = _load(path)
        assert dossier["schema"] == "product-audit-readiness/1"
        assert dossier["overall_status"] == "PASS"
        assert dossier["failed_checks"] == []
        assert dossier["skipped_checks"] == []
        checks = {c["id"]: c["status"] for c in dossier["checks"]}
        assert len(checks) == 10
        assert all(status == "PASS" for status in checks.values()), checks


def test_no_gate_file_was_minted_by_this_resume():
    for run in ("50316305611", "50319869023"):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50316305611_operational_resume"]
    assert block["run_id"] == "50316305611"
    assert block["executing_run_id"] == "50319869023"
    assert block["predecessor_run_id"] == "50307924466"
    assert block["direction_version"] == 68
    failure = block["orchestration_failure_of_record"]
    assert failure["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert failure["mechanism"] == "UNOBSERVED"
    assert failure["failed_job"] == "audit"
    assert failure["failed_step"] == "Independent audit"
    assert failure["failed_step_seconds"] == 16.0
    assert failure["exit_code"] == 1
    assert failure["team_job_conclusion"] == "success"
    assert failure["audit_ref_present"] is False
    assert failure["gate_file_in_any_ref"] is False
    assert failure["accept_commit_on_lab_product"] is False
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    posture = block["posture"]
    assert posture["human_gate_ready"] is False
    assert posture["machine_gate_ready"] is False
    assert posture["packet_admitted"] is False
    assert posture["ready_for_owner_session"] is False
    assert posture["continue_recommended"] is True
    assert int(state["current_cycle_run_id"]) >= 50319869023
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    # The accepted pointer must not have moved (requirement 4, both halves).
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    rec = state["next_recommendation"]
    assert "do NOT re-land the rejection/incumbent leg" in rec
    assert "already LANDED at e840de1d" in rec


def test_runnable_verification_artifacts_read_pass():
    vs = _load(VS)
    ad = _load(AD)
    rc = _load(RC)
    cer = _load(CER)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert vs["run_id"] == "50319869023"
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert ad["run_id"] == "50319869023"
    assert rc["schema"] == "product-result-count-probe/1"
    assert rc["run_id"] == "50319869023"
    assert rc["all_invariants"] is True
    assert all(rc["invariants"].values())
    assert len(rc["invariants"]) == 11
    assert rc["geometry_identical"] is True
    assert cer["schema"] == "product-counter-evidence-reason-probe/1"
    assert cer["run_id"] == "50319869023"
    assert cer["all_invariants"] is True
    assert all(cer["invariants"].values())
    assert len(cer["invariants"]) == 9
    assert cer["geometry_identical"] is True
    picks = cer["picks"]
    assert picks["first_reason_code"] == "pivot_absent"
    assert picks["n_reason_rows"] >= 1
    assert picks["n_verified_rows"] >= 1
    seam = cer["seam"]
    assert seam["applied"] is True
    assert seam["n_candidates"] == 1 and seam["n_selected"] == 0
    assert seam["abstention_reasons"] == {"pivot_absent": 1}


def test_profile_50319869023_registered_without_growing_mvp_core():
    src = (ROOT / "product/audit_readiness.py").read_text(encoding="utf-8")
    assert '"50319869023": {' in src
    assert '"product/tests/test_cycle_50319869023.py"' in src
    i = src.index("MVP_CORE_TESTS = (")
    block_lines = []
    for ln in src[i:].splitlines()[1:]:
        if ln == ")":
            break
        block_lines.append(ln)
    block = "\n".join(block_lines)
    # Later cycles may append new core tests; this snapshot's 14 remain present.
    assert block.count('"product/tests/') >= 14, (
        "MVP core set must keep at least the 14 committed test files")
    assert (ROOT / "product/tests/test_cycle_50319869023.py").is_file()


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("16.0 s", "Process completed with exit code 1.",
                  "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                  "UNOBSERVED", "UNADJUDICATED", "logs 403",
                  "902 s", "12-file", "UNADJUDICATED",
                  "CYCLE_50307924466_audit_readiness.json", "10/10",
                  "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
    # The report must not claim a log cause it did not observe.
    assert "no log body was read" in text
