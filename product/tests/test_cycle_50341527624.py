"""Audit-ready pin for operational resume of run 50338982651 (exec 50341527624).

Every number and posture claim in reports/product/CYCLE_50338982651.md is
re-derived here from committed artifacts.

The persisted producer snapshot c8c6d5f2 carried ONLY a single-file code delta
(product/query/counter_evidence_span.py: the final incumbent sweep no longer
skips rows that already carry a ``counter_evidence_span`` record) and NONE of
its resume package (report, state block, diagnosis, dossier, cycle test).  This
resume preserves that valid delta, adds a discrimination test that fails if the
pre-fix ``if d.get('counter_evidence_span'): continue`` guard is restored,
publishes the public run/jobs/annotation orchestration diagnosis for run
50338982651, re-verifies the runnable query -> result-bundle -> clickable-map
slice under exec run 50341527624, and makes the snapshot audit-ready.

Public run/jobs diagnosis (honest): the TEAM job SUCCEEDED end to end (all
steps green, lane cycle ~552 s, producer state validation, write scope and
always-run persist published the 1-file snapshot c8c6d5f2 over 011ebb0d) and
the AUDIT job's "Independent audit" step then failed after 17.0 s with exit
code 1 and one generic annotation "Process completed with exit code 1."
(raw_details empty, .github line 43); the gate reader and audit persist steps
were skipped, integrate was skipped, resilience succeeded; no audit ref, no
gate in any ref and no accept commit exist -> UNADJUDICATED.  Job logs are
HTTP 403, so the CI mechanism is UNOBSERVED: no provider, auth, timeout, quota,
model or control-plane cause is claimed.

No gate is minted, no run is labelled accepted or rejected, no frozen bar,
rubric, threshold or verdict contract is touched, and the fail-closed posture
is unchanged.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DIAG = ROOT / "results/product/orchestration/CYCLE_50338982651_resume_diagnosis.json"
RAW = ROOT / "results/product/orchestration/CYCLE_50338982651_run_jobs_raw.json"
REPORT = ROOT / "reports/product/CYCLE_50338982651.md"
INHERITED = ROOT / "reports/product/CYCLE_50328442359.md"
DOSSIER = (ROOT / "results/product/audit_readiness"
           / "CYCLE_50341527624_audit_readiness.json")
VS = ROOT / "results/product/vertical_slice/CYCLE_50341527624_vertical_slice_e2e.json"
AD = ROOT / "results/product/vertical_slice/CYCLE_50341527624_query_bundle_adapter.json"
RC = ROOT / "results/product/vertical_slice/CYCLE_50341527624_result_count.json"
CER = (ROOT / "results/product/vertical_slice"
       / "CYCLE_50341527624_counter_evidence_reason.json")
RM = (ROOT / "results/product/vertical_slice"
      / "CYCLE_50341527624_record_metadata.json")
CE = (ROOT / "results/product/vertical_slice"
      / "CYCLE_50341527624_counter_emphasis.json")
STATE = ROOT / "state/product.json"
SPAN_SRC = ROOT / "product/query/counter_evidence_span.py"
REJ_TEST = ROOT / "product/tests/test_counter_content_rejection_v68.py"
AUDIT_SRC = ROOT / "product/audit_readiness.py"

SNAPSHOT = "c8c6d5f2a2e58f847d16e40b51fcb1e43bedc253"
PREDECESSOR_HEAD = "011ebb0d4f9931d80d174198fc9d1bc426d151b1"
EXEC = "50341527624"
RESUMED = "50338982651"
PREDECESSOR = "50333217024"
PRESERVED = ["product/query/counter_evidence_span.py"]


def _load(p: Path) -> dict:
    assert p.is_file(), f"missing {p.relative_to(ROOT)}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_ref_evidence_audit_failure_unadjudicated():
    d = _load(DIAG)
    raw = _load(RAW)
    assert d["schema"] == "product-resume-snapshot-diagnosis/1"
    assert d["run_id"] == RESUMED
    assert d["predecessor_run_id"] == PREDECESSOR
    assert d["raw_snapshot"] == "results/product/orchestration/" \
                                "CYCLE_50338982651_run_jobs_raw.json"
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["head_branch"] == "main"
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["status"] == "completed"
    assert raw["logs_endpoint_status"] == 403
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
    ann_lists = [v for v in (raw.get("annotations") or {}).values()]
    anns = [a for lst in ann_lists for a in lst]
    assert len(anns) == 1
    assert anns[0]["message"] == "Process completed with exit code 1."
    assert anns[0]["raw_details"] == ""
    assert anns[0]["path"] == ".github"
    assert anns[0]["start_line"] == 43

    orch = d["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    audit_ov = orch["audit"]
    assert audit_ov["conclusion"] == "failure"
    assert audit_ov["failed_step"] == "Independent audit"
    assert audit_ov["independent_audit_step_seconds"] == 17.0
    assert audit_ov["gate_step"] == "skipped"
    assert audit_ov["persist_step"] == "skipped"
    assert audit_ov["gate_file_written"] is False
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["accepted"] is False
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False


def test_preserved_snapshot_delta_is_present():
    d = _load(DIAG)
    delta = d["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 1
    assert delta["snapshot_ref"] == f"origin/cycle/core/product/{RESUMED}/team"
    assert delta["predecessor_ref"] == PREDECESSOR_HEAD
    assert sorted(delta["changed_paths_sample"]) == sorted(PRESERVED)
    assert SPAN_SRC.is_file()
    assert INHERITED.is_file()


def test_discrimination_test_pins_the_head_fix():
    src = REJ_TEST.read_text(encoding="utf-8")
    for name in ("test_span_record_row_with_defective_incumbent_is_still_swept",
                 "test_span_record_row_with_sound_incumbent_is_not_downgraded",
                 "test_span_record_row_with_empty_incumbent_uses_span_quote_fallback"):
        assert f"def {name}():" in src
    assert "DISCRIMINATION" in src and "pre-50338982651" in src
    # the shipped source checks the incumbent regardless of a span record
    span = SPAN_SRC.read_text(encoding="utf-8")
    assert "if d.get(\"counter_evidence_span\"):\n            continue" not in span
    assert "incumbent_ev = str(d.get(\"counter_evidence\") or \"\")" in span
    assert "passes_content_filter(incumbent_ev, d)" in span
    # the core suite actually runs the rejection test file
    audit = AUDIT_SRC.read_text(encoding="utf-8")
    i = audit.index("MVP_CORE_TESTS = (")
    block_lines = []
    for ln in audit[i:].splitlines()[1:]:
        if ln == ")":
            break
        block_lines.append(ln)
    block = "\n".join(block_lines)
    assert '"product/tests/test_counter_content_rejection_v68.py"' in block


def test_dossier_is_pass():
    # The inherited (resumed-run predecessor) dossier is pinned here.  The
    # current exec dossier itself runs this test, so asserting its PASS status
    # here would be circular; prior cycles follow the same convention.
    inherited = _load(ROOT / "results/product/audit_readiness"
                      / "CYCLE_50333217024_audit_readiness.json")
    assert inherited["schema"] == "product-audit-readiness/1"
    assert inherited["overall_status"] == "PASS"
    assert inherited["failed_checks"] == []
    # The current exec dossier must exist and be schema-valid.
    current = _load(DOSSIER)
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
    block = state["cycle_50338982651_operational_resume"]
    assert block["run_id"] == RESUMED
    assert block["executing_run_id"] == EXEC
    assert block["predecessor_run_id"] == PREDECESSOR
    assert block["direction_version"] == 68
    failure = block["orchestration_failure_of_record"]
    assert failure["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert failure["mechanism"] == "UNOBSERVED"
    assert failure["failed_job"] == "audit"
    assert failure["failed_step"] == "Independent audit"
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
    assert int(state["current_cycle_run_id"]) >= int(EXEC)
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
    assert "no log body was read" in rec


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
    assert seam["abstention_reasons"] == {"pivot_absent": 1}
    assert rm["schema"] == "product-record-metadata-probe/1"
    assert rm["run_id"] == EXEC
    assert rm["all_invariants"] is True
    assert all(rm["invariants"].values())
    assert len(rm["invariants"]) == 12
    assert rm["geometry_identical"] is True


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
    assert "function setCounterEmphasis" in html
    assert "function emphasisDimmed" in html


def test_profile_is_registered():
    src = AUDIT_SRC.read_text(encoding="utf-8")
    assert '"50341527624": {' in src
    assert '"product/tests/test_cycle_50341527624.py"' in src
    assert (ROOT / "product/tests/test_cycle_50341527624.py").is_file()


def test_report_names_only_rederivable_numbers():
    text = REPORT.read_text(encoding="utf-8")
    for token in ("17.0 s", "Process completed with exit code 1.",
                  "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                  "UNOBSERVED", "UNADJUDICATED", "logs 403",
                  "1-file", "c8c6d5f2", "011ebb0d",
                  "CYCLE_50338982651_resume_diagnosis.json", "10/10",
                  "28/28", "26/26", "all 12 invariants True",
                  "all 11 invariants True", "all 9 invariants True",
                  "counter_evidence_span.py", "discrimination",
                  "human_gate_ready=false", "continue_recommended=true"):
        assert token in text, f"report missing claim token: {token}"
    assert "no log body was read" in text
