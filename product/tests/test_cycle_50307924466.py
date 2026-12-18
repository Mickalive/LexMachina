"""Audit-ready pin for operational resume of run 50304599037 (exec 50307924466).

Every number and posture claim in reports/product/CYCLE_50304599037.md is
re-derived here from committed artifacts.  The public run/jobs diagnosis is
honest (team job SUCCEEDED and published f330ff6f, the audit job's
"Independent audit" step failed after 17 s with only the generic exit-1
annotation, no audit ref, no gate in any ref, no accept commit, logs 403 so
the mechanism is UNOBSERVED), the measured 8-run systemic signature table is
asserted field-for-field, the 14-file predecessor package is preserved, no
gate is minted, the fail-closed posture holds, and the runnable verification
artifacts read PASS — including the counter-evidence provenance disclosure
probe wired into MVP_CORE_TESTS.

No gate is minted, no run is labelled accepted or rejected, no frozen bar,
rubric, threshold or verdict contract is touched.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50304599037_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50304599037_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50304599037.md"
INHERITED = ROOT / "reports/product/CYCLE_50304170537.md"
VS = ROOT / "results/product/vertical_slice/CYCLE_50307924466_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50307924466_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50307924466_result_count.json"
CER = ROOT / "results/product/vertical_slice/CYCLE_50307924466_counter_evidence_reason.json"
DOSSIER = ROOT / "results/product/audit_readiness/CYCLE_50307924466_audit_readiness.json"
STATE = ROOT / "state/product.json"
PRESERVED = [
    "product/audit_readiness.py",
    "product/dom_shim.js",
    "product/result_count_probe.js",
    "product/static/query.html",
    "product/tests/test_cycle_50304170537.py",
    "product/tests/test_result_count.py",
    "reports/product/CYCLE_50304170537.md",
    "results/product/audit_readiness/CYCLE_50304599037_audit_readiness.json",
    "results/product/orchestration/CYCLE_50304170537_resume_diagnosis.json",
    "results/product/orchestration/CYCLE_50304170537_run_jobs_raw.json",
    "results/product/vertical_slice/CYCLE_50304599037_query_bundle_adapter.json",
    "results/product/vertical_slice/CYCLE_50304599037_result_count.json",
    "results/product/vertical_slice/CYCLE_50304599037_vertical_slice_e2e.json",
    "state/product.json",
]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_audit_step_failure_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-diagnosis/1"
    assert d["run_id"] == d["resumed_run_id"] == "50304599037"
    assert d["predecessor_run_id"] == "50304170537"
    assert d["executing_run_id"] == "50307924466"
    assert d["direction_version"] == 68
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == "50304599037"
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_ref_sha"] == (
        "f330ff6f7c62d8f931cf390aca11daf1f95974bc")
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["snapshot_commit_file_count"] == 14
    assert any("exit code 1" in str(a.get("message") or "")
               for a in raw.get("annotations") or [])
    # The PRODUCER side succeeded: every team step is green.
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    assert team["conclusion"] == "success"
    assert all(s["conclusion"] == "success" for s in team["steps"])
    # The AUDIT side failed at the independent-audit agent step.
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    step = next(s for s in audit["steps"] if s["name"] == "Independent audit")
    assert step["conclusion"] == "failure"
    gate = next(s for s in audit["steps"]
                if s["name"] == "Enforce audit scope and read gate")
    assert gate["conclusion"] == "skipped"
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["gate_minted_by_this_resume"] is False
    assert d["adjudication"]["verdict_written_by_this_resume"] is False
    orch = d["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["cause_observed"] is False
    assert mech["logs_read"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    assert mech["exit_code"] == 1
    team_ov = orch["team"]
    assert team_ov["team_job_conclusion"] == "success"
    assert team_ov["failed_step"] is None
    assert team_ov["team_snapshot_present"] is True
    audit_ov = orch["audit"]
    assert audit_ov["failed_step"] == "Independent audit"
    assert audit_ov["independent_audit_step_seconds"] == 17.0
    assert audit_ov["gate_step_conclusion"] == "skipped"
    assert audit_ov["gate_file_written"] is False
    assert audit_ov["audit_ref_present"] is False
    assert audit_ov["integrate_job_conclusion"] == "skipped"


def test_systemic_signature_table_is_measured_not_narrated():
    """The 8-run table is asserted field-for-field from the public API."""
    d = _load(DIAG)
    sp = d["orchestration"]["systemic_pattern"]
    assert sp["evidence_kind"] == "COMPUTED_FROM_PUBLIC_RUN_JOBS_ANNOTATIONS_THIS_CYCLE"
    runs = sp["runs"]
    assert sp["n_runs"] == len(runs) == 8
    assert sp["n_concluded_failure"] == 8
    assert all(r["conclusion"] == "failure" for r in runs)
    # The audit step ran in 5 of 8; every run it ran in failed at 16-17 s
    # with the identical single generic annotation and a skipped gate step.
    ran = [r for r in runs if r["audit_independent_audit_step"]]
    assert sp["n_audit_step_ran"] == len(ran) == 5
    assert sp["audit_step_failure_seconds_range"] == [16.0, 17.0]
    assert sp["audit_step_annotation_identical"] is True
    for r in ran:
        s = r["audit_independent_audit_step"]
        assert s["conclusion"] == "failure"
        assert 16.0 <= s["seconds"] <= 17.0
        assert r["audit_gate_step"] == "skipped"
        assert r["audit_annotations"] == [{
            "message": "Process completed with exit code 1.",
            "raw_details_len": 0,
            "annotation_level": "failure",
        }]
    # The readable-log comparison is a SUPPORTING COMPARISON only.
    cmp_ = sp["signature_comparison"]
    assert cmp_["relation"] == "SUPPORTING_COMPARISON_ONLY"
    assert cmp_["observed_classification"] == (
        "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED")
    assert (ROOT / cmp_["artifact"]).is_file()
    assert (ROOT / cmp_["log_path"]).is_file()
    # Model-health context is context only, healthy pool after the failure.
    mh = sp["model_health_context"]
    assert mh["healthy_model_count"] == 4
    assert mh["status"] == "FREE_MODEL_POOL_ACTIVE"
    assert mh["last_checked_run_id"] == "50308011765"


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    snap = d["observed_snapshot"]
    assert snap["snapshot_head"] == (
        "f330ff6f7c62d8f931cf390aca11daf1f95974bc")
    assert snap["snapshot_parent"] == (
        "d70881938071028c68d7c95354fc26a3c36cd7ec")
    assert snap["commit_message"] == "product cycle 50304599037 repair 0"
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["changed_files"] == 14
    for rel in PRESERVED:
        assert (ROOT / rel).is_file(), f"preserved file missing: {rel}"
    assert sorted(d["durable_delta"]["changed_paths"]) == sorted(PRESERVED)
    assert INHERITED.is_file()


def test_no_gate_file_was_minted_by_this_resume():
    for run in ("50304599037", "50307924466"):
        gate = ROOT / "results/audit/product" / f"CYCLE_{run}_GATE.json"
        report = ROOT / "reports/audit/product" / f"CYCLE_{run}.md"
        assert not gate.exists(), f"a gate file was minted: {gate.relative_to(ROOT)}"
        assert not report.exists(), f"an audit report was minted: {report.relative_to(ROOT)}"


def test_state_block_is_present_and_fail_closed():
    state = _load(STATE)
    block = state["cycle_50304599037_operational_resume"]
    assert block["run_id"] == "50304599037"
    assert block["executing_run_id"] == "50307924466"
    assert block["direction_version"] == 68
    failure = block["orchestration_failure_of_record"]
    assert failure["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert failure["mechanism"] == "UNOBSERVED"
    assert failure["failed_step"] == "Independent audit"
    assert failure["failed_step_seconds"] == 17.0
    assert failure["team_job_conclusion"] == "success"
    assert failure["team_snapshot_present"] is True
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
    assert int(state["current_cycle_run_id"]) >= 50307924466
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    # The accepted pointer must not have moved (requirement 4, both halves).
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    # Next recommendation must not re-ask for the already-landed
    # rejection/incumbent leg.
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
    assert ad["verdict"] == "PASS"
    assert ad["checks_passed"] == ad["checks_total"] == 26
    assert rc["schema"] == "product-result-count-probe/1"
    assert rc["run_id"] == "50307924466"
    assert rc["all_invariants"] is True
    assert all(rc["invariants"].values())
    assert len(rc["invariants"]) == 11
    assert rc["geometry_identical"] is True
    # The new counter-evidence disclosure probe: 9 invariants, real reason
    # row, seam line with the bundle's own numbers, geometry untouched.
    assert cer["schema"] == "product-counter-evidence-reason-probe/1"
    assert cer["run_id"] == "50307924466"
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


def test_counter_evidence_reason_test_is_wired_into_mvp_core():
    src = (ROOT / "product/audit_readiness.py").read_text(encoding="utf-8")
    assert '"product/tests/test_counter_evidence_reason.py"' in src
    i = src.index("MVP_CORE_TESTS = (")
    block_lines = []
    for ln in src[i:].splitlines()[1:]:
        if ln == ")":
            break
        block_lines.append(ln)
    block = "\n".join(block_lines)
    # Later cycles may append new core tests; this snapshot's 14 remain present.
    assert block.count('"product/tests/') >= 14, (
        "MVP core set must carry at least the 14 committed test files")
    assert (ROOT / "product/counter_evidence_reason_probe.js").is_file()
    assert (ROOT / "product/tests/test_counter_evidence_reason.py").is_file()


def test_audit_readiness_dossier_is_this_runs():
    # Identity only; the downstream audit pipeline publishes the verdict.
    dossier = _load(DOSSIER)
    assert dossier["run_id"] == "50307924466"
    assert dossier["resumed_run_id"] == "50304599037"
    assert dossier["direction_version"] == 68


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("200 passed", "28/28", "26/26",
                  "all 9 invariants True", "all 11 invariants True",
                  "UNADJUDICATED",
                  "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                  "50275528910", "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED",
                  "8/8 concluded", "17 s", "logs 403",
                  "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
    # The report must not claim a cause it did not observe.
    assert "mechanism stays **UNOBSERVED**" in text
    assert "supporting comparison only" in text.lower()
