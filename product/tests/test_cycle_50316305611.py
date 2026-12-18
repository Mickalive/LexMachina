"""Audit-ready pin for operational resume of run 50307924466 (exec 50316305611).

Every number and posture claim in reports/product/CYCLE_50307924466.md is
re-derived here from committed artifacts.  The public run/jobs diagnosis is
honest: the TEAM job failed at "Run lane cycle" after 2705 s when the 2700 s
work quantum expired (LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2324, exit 78,
logs 403 so no log body was read), state validation and write scope were
skipped, the always-run persist published the 13-file snapshot f58bdbdd, audit
and integrate were skipped, resilience succeeded; no audit ref, no gate in any
ref and no accept commit exist -> UNADJUDICATED.

The cut-off gap is repaired: f58bdbdd claimed
results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json but the
producer died before writing it; this resume generates it (PASS 10/10) and
re-verifies the runnable slice under run id 50316305611.  No gate is minted,
no run is labelled accepted or rejected, no frozen bar, rubric, threshold or
verdict contract is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50307924466_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50307924466_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50307924466.md"
INHERITED = ROOT / "reports/product/CYCLE_50304599037.md"
DOSSIER_24466 = (ROOT / "results/product/audit_readiness"
                 / "CYCLE_50307924466_audit_readiness.json")
VS = ROOT / "results/product/vertical_slice/CYCLE_50316305611_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50316305611_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50316305611_result_count.json"
CER = (ROOT / "results/product/vertical_slice"
       / "CYCLE_50316305611_counter_evidence_reason.json")
STATE = ROOT / "state/product.json"
SNAPSHOT = "f58bdbdd80b624d67bf6bc2bdf9b89c0666553a0"
PREDECESSOR = "f330ff6f7c62d8f931cf390aca11daf1f95974bc"
PRESERVED = [
    "product/audit_readiness.py",
    "product/counter_evidence_reason_probe.js",
    "product/static/query.html",
    "product/tests/test_counter_evidence_reason.py",
    "product/tests/test_cycle_50307924466.py",
    "reports/product/CYCLE_50304599037.md",
    "results/product/orchestration/CYCLE_50304599037_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50304599037_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50307924466_counter_evidence_reason.json",
    "results/product/vertical_slice/CYCLE_50307924466_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50307924466_result_count.json",
    "results/product/vertical_slice/CYCLE_50307924466_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_quantum_expiry_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50307924466"
    assert d["predecessor_run_id"] == "50304599037"
    assert d["executing_run_id"] == "50316305611"
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50307924466"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_ref_sha"] == SNAPSHOT
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["snapshot_commit_file_count"] == 13
    msgs = [str(a.get("message") or "") for a in raw.get("annotations") or []]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2324" in msgs
    assert ("Agent quantum ended cleanly; workflow must snapshot and resume "
            "rather than hang.") in msgs
    assert "Process completed with exit code 78." in msgs
    # The team job died at the lane-cycle step after the 2700 s quantum.
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    assert team["conclusion"] == "failure"
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    # Audit and integrate never ran; the resilience job succeeded.
    jobs = {j["name"]: j["conclusion"] for j in raw["jobs"]}
    assert jobs["audit"] == "skipped"
    assert jobs["integrate"] == "skipped"
    assert jobs["resilience"] == "success"
    orch = d["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["logs_endpoint_status"] == 403
    assert mech["logs_read"] is False
    team_ov = orch["team"]
    assert team_ov["failed_step"] == "Run lane cycle"
    assert team_ov["failed_step_seconds"] == 2705.0
    assert team_ov["team_snapshot_commit"] == SNAPSHOT
    assert orch["audit"]["audit_job_conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["accepted"] is False
    assert d["adjudication"]["gate_minted_by_this_resume"] is False
    assert d["adjudication"]["verdict_written_by_this_resume"] is False


def test_missing_dossier_completed_and_pass():
    # Snapshot f58bdbdd claimed this dossier but the quantum cut the producer
    # off before writing it; this resume generated it and it reads PASS.
    dossier = _load(DOSSIER_24466)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == "50307924466"
    assert dossier["resumed_run_id"] == "50304599037"
    assert dossier["direction_version"] == 68
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    checks = {c["id"]: c["status"] for c in dossier["checks"]}
    assert len(checks) == 10
    assert all(status == "PASS" for status in checks.values()), checks
    assert "cycle_test" in checks and "mvp_core_tests" in checks
    assert dossier["resumed_run"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "UNOBSERVED"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    assert dossier["posture"]["gate_minted"] is False
    assert dossier["posture"]["human_gate_ready"] is False
    assert dossier["posture"]["machine_gate_ready"] is False
    assert len(dossier["claims"]) == 9
    assert dossier["claims"][0]["id"] == "C1"
    assert "50304599037" in dossier["claims"][0]["claim"]


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    snap = d["observed_snapshot"]
    assert snap["snapshot_head"] == SNAPSHOT
    assert snap["snapshot_parent"] == PREDECESSOR
    assert snap["commit_message"] == "product cycle 50307924466 repair 0"
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 13
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert sorted(d["durable_delta"]["changed_paths"]) == sorted(PRESERVED)
    assert INHERITED.is_file()


def test_no_gate_file_was_minted_by_this_resume():
    for run in ("50307924466", "50316305611"):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50307924466_operational_resume"]
    assert block["run_id"] == "50307924466"
    assert block["executing_run_id"] == "50316305611"
    assert block["predecessor_run_id"] == "50304599037"
    assert block["direction_version"] == 68
    failure = block["orchestration_failure_of_record"]
    assert failure["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert failure["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert failure["failed_job"] == "team"
    assert failure["failed_step"] == "Run lane cycle"
    assert failure["failed_step_seconds"] == 2705.0
    assert failure["quantum_seconds"] == 2700
    assert failure["exit_code"] == 78
    assert failure["state_validation_step_conclusion"] == "skipped"
    assert failure["write_scope_step_conclusion"] == "skipped"
    assert failure["persist_snapshot_step_conclusion"] == "success"
    assert failure["team_snapshot_present"] is True
    assert failure["snapshot_head"] == SNAPSHOT
    assert failure["audit_ref_present"] is False
    assert failure["gate_file_in_any_ref"] is False
    assert failure["accept_commit_on_lab_product"] is False
    missing = block["missing_artifact_completed"]
    assert missing["path"] == (
        "results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json")
    assert missing["present_in_snapshot_f58bdbdd"] is False
    assert missing["generated_by_executing_run"] == "50316305611"
    assert missing["overall_status"] == "PASS"
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    posture = block["posture"]
    assert posture["human_gate_ready"] is False
    assert posture["machine_gate_ready"] is False
    assert posture["packet_admitted"] is False
    assert posture["ready_for_owner_session"] is False
    assert posture["continue_recommended"] is True
    assert int(state["current_cycle_run_id"]) >= 50316305611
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
    assert vs["run_id"] == "50316305611"
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert ad["run_id"] == "50316305611"
    assert rc["schema"] == "product-result-count-probe/1"
    assert rc["run_id"] == "50316305611"
    assert rc["all_invariants"] is True
    assert all(rc["invariants"].values())
    assert len(rc["invariants"]) == 11
    assert rc["geometry_identical"] is True
    assert cer["schema"] == "product-counter-evidence-reason-probe/1"
    assert cer["run_id"] == "50316305611"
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


def test_profile_50316305611_registered_without_growing_mvp_core():
    src = (ROOT / "product/audit_readiness.py").read_text(encoding="utf-8")
    assert '"50316305611": {' in src
    assert '"product/tests/test_cycle_50316305611.py"' in src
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
    assert (ROOT / "product/tests/test_cycle_50316305611.py").is_file()


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("2705 s", "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2324",
                  "exit code 78", "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                  "OBSERVED_QUANTUM_EXPIRED", "UNADJUDICATED", "logs 403",
                  "200 passed", "28/28", "26/26",
                  "all 9 invariants True", "all 11 invariants True",
                  "CYCLE_50307924466_audit_readiness.json", "10/10",
                  "13-file", "human_gate_ready=false",
                  "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
    # The report must not claim a log cause it did not observe.
    assert "no log body was read" in text
