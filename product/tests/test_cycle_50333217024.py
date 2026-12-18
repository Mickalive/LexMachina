"""Audit-ready pin for operational resume of run 50328442359 (exec 50333217024).

Every number and posture claim in reports/product/CYCLE_50328442359.md is
re-derived here from committed artifacts.

The public run/jobs diagnosis is honest: the TEAM job SUCCEEDED end to end
(lane cycle 1261 s, producer state validation, write scope and always-run
persist published the 12-file snapshot c5a33eb1 over d7e5acc) and the AUDIT
job's "Independent audit" step then failed after 16.0 s with exit code 1 and
one generic annotation "Process completed with exit code 1." (raw_details
empty, .github line 43); the gate reader and audit persist steps were skipped,
integrate was skipped, resilience succeeded; no audit ref, no gate in any ref
and no accept commit exist -> UNADJUDICATED. Job logs are HTTP 403, so the CI
mechanism is UNOBSERVED: no provider, auth, timeout, quota, model or
control-plane cause is claimed.

The snapshot is complete (its report, state block, PASS dossier, raw snapshot +
diagnosis and cycle test were all written before the team job ended). This
resume preserves it, re-verifies the runnable query -> result-bundle ->
clickable-map slice under exec run 50333217024, adds the counter-authority
emphasis toggle (QUERY_MAP_MVP §9) with its probe/test wired into
MVP_CORE_TESTS (15 -> 16 files) and makes the snapshot audit-ready. No gate is
minted, no run is labelled accepted or rejected, no frozen bar, rubric,
threshold or verdict contract is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50328442359_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50328442359_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50328442359.md"
INHERITED = ROOT / "reports/product/CYCLE_50323971378.md"
DOSSIER = (ROOT / "results/product/audit_readiness"
           / "CYCLE_50328442359_audit_readiness.json")
VS = ROOT / "results/product/vertical_slice/CYCLE_50333217024_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50333217024_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50333217024_result_count.json"
CER = (ROOT / "results/product/vertical_slice"
       / "CYCLE_50333217024_counter_evidence_reason.json")
RM = (ROOT / "results/product/vertical_slice"
      / "CYCLE_50333217024_record_metadata.json")
CE = (ROOT / "results/product/vertical_slice"
      / "CYCLE_50333217024_counter_emphasis.json")
STATE = ROOT / "state/product.json"
SNAPSHOT = "c5a33eb113c9db9873f256fb9f5579d8e30ad211"
PREDECESSOR = "d7e5accd64248c3d14f1be82dedacbaa7d5ebee6"
EXEC = "50333217024"
RESUMED = "50328442359"
PRESERVED = [
    "product/audit_readiness.py",
    "product/tests/test_cycle_50328442359.py",
    "reports/product/CYCLE_50323971378.md",
    "results/product/audit_readiness/CYCLE_50328442359_audit_readiness.json",
    "results/product/orchestration/CYCLE_50323971378_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50323971378_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50328442359_counter_evidence_reason.json",
    "results/product/vertical_slice/CYCLE_50328442359_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50328442359_record_metadata.json",
    "results/product/vertical_slice/CYCLE_50328442359_result_count.json",
    "results/product/vertical_slice/CYCLE_50328442359_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_audit_failure_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == RESUMED
    assert d["predecessor_run_id"] == "50323971378"
    assert d["executing_run_id"] == EXEC
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == RESUMED
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_ref_sha"] == SNAPSHOT
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_available"] is True
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    assert jobs["team"]["annotations"] == []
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
    assert audit_anns[0]["path"] == ".github"
    assert audit_anns[0]["start_line"] == 43
    orch = d["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["cause_observed"] is False
    assert mech["logs_read"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["annotation_messages"] == ["Process completed with exit code 1."]
    assert mech["annotation_raw_details_empty"] is True
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    team_ov = orch["team"]
    assert team_ov["team_job_conclusion"] == "success"
    assert team_ov["failed_step"] is None
    assert team_ov["lane_cycle_step_seconds"] == 1261.0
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
    assert snap["commit_message"] == "product cycle 50328442359 repair 0"
    assert snap["commit_file_count"] == 12
    assert sorted(snap["commit_files"]) == sorted(PRESERVED)
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 12
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert sorted(d["durable_delta"]["changed_paths"]) == sorted(PRESERVED)
    assert INHERITED.is_file()


def test_dossier_is_pass():
    # The inherited (resumed-run) dossier is checked here.  The current exec
    # dossier itself runs this test, so asserting its PASS status here would be
    # circular; prior cycles follow the same inherited-dossier convention.
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RESUMED
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    checks = {c["id"]: c["status"] for c in dossier["checks"]}
    assert len(checks) == 10
    assert all(status == "PASS" for status in checks.values()), checks
    # The current exec dossier must exist and be schema-valid (status is
    # produced by the dossier itself, not asserted by the test it runs).
    current = _load(ROOT / "results/product/audit_readiness"
                    / "CYCLE_50333217024_audit_readiness.json")
    assert current["schema"] == "product-audit-readiness/1"
    assert current["run_id"] == EXEC
    assert len(current["checks"]) == 10


def test_no_gate_file_was_minted_by_this_resume():
    for run in (RESUMED, EXEC):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50328442359_operational_resume"]
    assert block["run_id"] == RESUMED
    assert block["executing_run_id"] == EXEC
    assert block["predecessor_run_id"] == "50323971378"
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
    assert int(state["current_cycle_run_id"]) >= 50333217024
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    # The accepted pointer must not have moved (requirement 4, both halves).
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    rec = state["next_recommendation"]
    assert "do NOT re-land the rejection/incumbent leg" in rec
    assert "already LANDED at e840de1d" in rec
    assert "recordMetaHtml" in rec and "regeste" in rec
    assert "counterEmphasis" in rec and "counter_emphasis_probe.js" in rec


def test_runnable_verification_artifacts_read_pass():
    vs = _load(VS)
    ad = _load(AD)
    rc = _load(RC)
    cer = _load(CER)
    rm = _load(RM)
    assert vs["verdict"] == "PASS"
    assert vs["checks_passed"] == vs["checks_total"] == 28
    assert vs["run_id"] == EXEC
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert ad["run_id"] == EXEC
    assert rc["schema"] == "product-result-count-probe/1"
    assert rc["run_id"] == EXEC
    assert rc["all_invariants"] is True
    assert all(rc["invariants"].values())
    assert len(rc["invariants"]) == 11
    assert rc["geometry_identical"] is True
    assert cer["schema"] == "product-counter-evidence-reason-probe/1"
    assert cer["run_id"] == EXEC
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
    assert seam["n_downgraded"] == 1
    assert seam["abstention_reasons"] == {"pivot_absent": 1}
    assert rm["schema"] == "product-record-metadata-probe/1"
    assert rm["run_id"] == EXEC
    assert rm["all_invariants"] is True
    assert all(rm["invariants"].values())
    assert len(rm["invariants"]) == 12
    assert rm["geometry_identical"] is True
    assert rm["picks"]["regeste_legacy_matches"] == 0
    assert rm["picks"]["title_legacy_matches"] == 0
    assert rm["picks"]["regeste_expected_matches"] >= 1
    assert rm["picks"]["title_expected_matches"] >= 1


def test_counter_emphasis_artifact_and_page_contract():
    ce = _load(CE)
    assert ce["schema"] == "product-counter-emphasis-probe/1"
    assert ce["run_id"] == EXEC
    assert ce["all_invariants"] is True
    assert all(ce["invariants"].values())
    assert len(ce["invariants"]) == 12
    assert ce["geometry_identical"] is True
    assert ce["picks"]["total_decisions"] == 105
    assert ce["picks"]["counter_rows"] == 1
    assert ce["picks"]["noncounter_rows"] == 104
    assert ce["states"]["initial"]["aria_pressed"] == "false"
    assert ce["states"]["active"]["aria_pressed"] == "true"
    assert ce["pixels"]["active"]["dimmed"] == 104
    assert ce["pixels"]["active"]["full"] == 1
    assert ce["pixels"]["active"]["per_row_all_match"] is True
    html = (ROOT / "product/static/query.html").read_text(encoding="utf-8")
    assert 'id="counterEmphasis"' in html
    assert 'aria-pressed="false"' in html
    assert "function setCounterEmphasis" in html
    assert "function emphasisDimmed" in html


def test_profile_and_mvp_core_include_counter_emphasis_test():
    src = (ROOT / "product/audit_readiness.py").read_text(encoding="utf-8")
    assert '"50333217024": {' in src
    assert '"product/tests/test_cycle_50333217024.py"' in src
    assert '"product/tests/test_counter_emphasis.py"' in src
    i = src.index("MVP_CORE_TESTS = (")
    block_lines = []
    for ln in src[i:].splitlines()[1:]:
        if ln == ")":
            break
        block_lines.append(ln)
    block = "\n".join(block_lines)
    assert block.count('"product/tests/') >= 16
    assert '"product/tests/test_record_metadata.py"' in block
    assert '"product/tests/test_counter_emphasis.py"' in block
    assert (ROOT / "product/tests/test_cycle_50333217024.py").is_file()
    assert (ROOT / "product/counter_emphasis_probe.js").is_file()
    assert (ROOT / "product/tests/test_counter_emphasis.py").is_file()


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("16.0 s", "Process completed with exit code 1.",
                  "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                  "UNOBSERVED", "UNADJUDICATED", "logs 403",
                  "1261 s", "12-file", "c5a33eb1", "d7e5acc",
                  "CYCLE_50328442359_resume_diagnosis.json", "10/10",
                  "28/28", "26/26", "all 12 invariants True",
                  "all 11 invariants True", "all 9 invariants True",
                  "counter_emphasis_probe.js",
                  "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
    assert "no log body was read" in text
