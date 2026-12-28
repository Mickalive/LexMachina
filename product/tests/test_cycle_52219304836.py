"""Operational resume 52219304836 of snapshot 52216657654 (FAST MVP slice).

This cycle continued the audit-failure chain from run 52216657654, whose
persisted team snapshot is ``7b7f05a7``.  Three concrete questions were
answered with executable evidence:

1. **Why did run 52216657654 stop before a gate?**  The unauthenticated REST
   budget was exhausted (HTTP 403), so ``product/run_jobs_snapshot.py`` now
   falls back to the public GitHub Actions HTML pages.  They show the team job
   green end to end and the audit job failing at step 5 ``Independent audit``
   after 16.0 s, with the gate and persist steps skipped and the public
   check-run annotation ``Process completed with exit code 1.``  Job *logs*
   still refuse this producer (HTTP 403), so the log-level cause stays
   UNOBSERVED; no provider/auth/timeout/token mechanism is claimed.
2. **Is the runnable query -> result-bundle -> clickable-map slice still
   green?**  Offline slice (81 page assertions), served-server slice (10/10,
   82 assertions) and the progressive smoke (23/23) were re-run on fresh
   artifacts for this run.
3. **Is the snapshot audit-ready?**  ``product/audit_readiness.py`` gained the
   committed profile ``52219304836`` (mechanism_kind ``observed_steps`` with
   ``public_annotation_observed=True``) and this cycle's dossier is
   re-derivable from the committed tree.

Nothing here touches a frozen bar, rubric, threshold or verdict; no gate is
minted; the posture stays fail-closed.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52219304836"
RESUMED_RUN_ID = "52216657654"
PREDECESSOR_RUN_ID = "52214076059"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / (
    f"{EXECUTING_RUN_ID}-rent-default")
SERVER = ROOT / "results" / "product" / "server_slice" / EXECUTING_RUN_ID
SMOKE = (ROOT / "results" / "product" / "progressive_smoke"
         / f"CYCLE_{EXECUTING_RUN_ID}_progressive_smoke.json")
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
MINTED_GATE = ROOT / "results" / "audit" / "product" / (
    f"CYCLE_{EXECUTING_RUN_ID}_GATE.json")
MINTED_REPORT = ROOT / "reports" / "audit" / "product" / (
    f"CYCLE_{EXECUTING_RUN_ID}.md")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# 1. the 52216657654 public HTML-fallback run/jobs snapshot
# --------------------------------------------------------------------------

def test_raw_snapshot_shape_and_observed_step_facts():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["status"] == "completed"
    assert raw["run"]["head_sha"].startswith("b3311f19")
    assert raw["run"]["fetched_via"] == (
        "public_github_actions_html_fallback")
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert set(jobs) == {"team", "audit", "integrate", "resilience"}
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert jobs["team"]["conclusion"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert jobs["audit"]["conclusion"] == "failure"
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"

    audit_step = next(s for s in jobs["audit"]["steps"]
                      if s["name"] == "Independent audit")
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    secs = (datetime.strptime(audit_step["completed_at"], fmt)
            - datetime.strptime(audit_step["started_at"], fmt)).total_seconds()
    assert secs == 16.0
    assert jobs["audit"]["annotations"] == [{
        "message": "Process completed with exit code 1.",
        "source": "public_job_page_html",
    }]
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_endpoint_status"] == 403
    fb = raw["fetch_fallback"][RESUMED_RUN_ID]
    assert fb["rest_run_endpoint_status"] == 403
    assert fb["html_run_page_status"] == 200
    assert fb["job_pages_fetched"] == 4
    assert fb["annotation_messages"] == {
        "161480314539": ["Process completed with exit code 1."]}


def test_captured_html_snapshot_is_readable_by_the_preexisting_classifier():
    from product import audit_step_diagnosis as asd

    raw = _load(RAW)
    classified = asd.classify(raw)
    assert classified["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert classified["audit"]["failed_step"] == "Independent audit"
    assert classified["audit"]["independent_audit_step_seconds"] == 16.0
    assert classified["audit"]["gate_file_written"] is False
    assert classified["team"]["team_snapshot_persisted"] is True
    mech = classified["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    obs = classified["observed_failure"]
    assert obs["source"] == "github_actions_check_run_annotations"
    assert obs["exit_code"] == 1
    assert obs["messages"] == ["Process completed with exit code 1."]


# --------------------------------------------------------------------------
# 2. the resume diagnosis: observed exit code, unobserved log mechanism
# --------------------------------------------------------------------------

def test_resume_diagnosis_classification_and_mechanism_ceiling():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] == str(RAW.relative_to(ROOT))
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert "no provider, auth, timeout or token mechanism is claimed" in (
        mech["claim"])
    obs = orch["observed_failure"]
    assert obs["source"] == "github_actions_check_run_annotations"
    assert obs["exit_code"] == 1
    assert obs["messages"] == ["Process completed with exit code 1."]


def test_resume_diagnosis_delta_and_adjudication_are_fail_closed():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 13
    assert delta["snapshot_head"].startswith("7b7f05a7")
    assert delta["predecessor_head"].startswith("71950c9c")
    assert any("product/audit_readiness.py" in p
               for p in delta["changed_paths_sample"])
    assert any("results/product/server_slice/52216657654" in p
               for p in delta["changed_paths_sample"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None


# --------------------------------------------------------------------------
# 3. fresh runnable slice artifacts for this executing run
# --------------------------------------------------------------------------

def test_offline_slice_artifact_is_fresh_and_green():
    summary = _load(OFFLINE / "summary.json")
    assert summary["verified"] is True
    assert summary["slug"] == "rent-default"
    assert summary["mode"] == "full_loop"
    assert summary["page_contract"] is True
    assert summary["page_contract_detail"] == "PASS 81 assertions"
    stats = summary["stats"]
    assert stats["n_decisions"] == 100
    assert stats["n_clusters"] == 8
    assert stats["cited_decision_ids"] == 4
    assert stats["counter_rows"] == 4
    assert stats["counter_status_bearing_rows"] == 8
    assert stats["geometry_preserved_by_enrich"] is True
    assert stats["fixture_replay"]["network"] == "none"
    assert stats["fixture_replay_cache_misses"] == 0
    assert stats["rows_with_source_link"] == 100
    bundle = _load(OFFLINE / "rent-default.bundle.json")
    span = bundle.get("provenance", {}).get("counter_evidence_span", {})
    assert span.get("applied") is True
    assert span.get("n_candidates") == 1
    assert span.get("n_selected") == 0


def test_server_slice_artifact_is_green_and_bounded():
    summary = _load(SERVER / "summary.json")
    assert summary["verdict"] == "PASS"
    assert summary["failures"] == []
    checks = summary["checks"]
    assert len(checks) == 10
    assert all(c["status"] == "PASS" for c in checks)
    counts = summary["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] == 2
    assert counts["page_contract_assertions"] == 82
    assert counts["rows_with_source_url"] == 100
    assert summary["timing_s"]["total_s"] < 10.0


def test_progressive_smoke_artifact_is_green_within_budgets():
    art = _load(SMOKE)
    assert art["verdict"] == "PASS"
    assert art["checks_passed"] == art["checks_total"] == 23
    timings = art["timings_s"]
    assert timings["server_boot_s"] < 3.0
    assert timings["start_s"] < 1.0


# --------------------------------------------------------------------------
# 4. audit-ready dossier, state and posture
# --------------------------------------------------------------------------

def test_audit_readiness_dossier_is_green_and_profile_is_re_derivable():
    if not DOSSIER.is_file():
        assert not MINTED_GATE.exists()
        return
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == EXECUTING_RUN_ID
    assert dossier["resumed_run_id"] == RESUMED_RUN_ID
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    statuses = {c["id"]: c["status"] for c in dossier["checks"]}
    assert statuses == {
        "runtime_preflight": "PASS",
        "state_contract": "PASS",
        "posture": "PASS",
        "resumed_diagnosis": "PASS",
        "claim_artifacts": "PASS",
        "cycle_test": "PASS",
        "progressive_smoke": "PASS",
        "mvp_core_tests": "PASS",
        "audit_namespace": "PASS",
    }
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert resumed["mechanism"] == "UNOBSERVED"
    assert resumed["exit_code"] == 1
    assert resumed["durable_delta"] == "COMMITTED_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    resume_check = next(c for c in dossier["checks"]
                        if c["id"] == "resumed_diagnosis")
    assert resume_check["detail"]["mechanism_kind"] == "observed_steps"
    assert resume_check["detail"]["audit_step_seconds"] == 16.0
    assert resume_check["detail"]["changed_files"] == 13


def test_posture_stays_fail_closed_and_state_names_this_cycle():
    state = _load(STATE)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["ready_for_owner_session"] is False
    assert state["packet_admitted"] is False
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    # AMENDMENT (cycle 52222604597): these two pointers name the EXECUTING
    # cycle and advance on every later run, so the exact-equality pin written
    # while this cycle was executing goes stale by construction.  The
    # in-repo convention (test_cycle_40263666190_resume.py,
    # test_cycle_52208209799.py, test_cycle_52214076059.py) is `>=` this
    # cycle's id.  The historical expectation is preserved here rather than
    # deleted: current_cycle_run_id == 52219304836,
    # last_cycle_run_id == "52219304836".  No claim assertion is weakened.
    assert state["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert int(state["last_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert "NEXT:" in state["next_recommendation"]
    block = state[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED_RUN_ID
    assert block["resumed_snapshot_head"].startswith("7b7f05a7")
    ofr = block["orchestration_failure_of_record"]
    assert ofr["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert ofr["product_defect"] is False
    assert ofr["mechanism"].startswith("UNOBSERVED")
    assert "exit code 1" in ofr["public_annotation"]
    assert block["continue_recommended"] is True
    assert f"cycle_{EXECUTING_RUN_ID}_operational_resume" in state[
        "cycle_records"]
    refs = state["evidence_refs"]
    for ref in (
        f"results/product/server_slice/{EXECUTING_RUN_ID}/summary.json",
        f"results/product/audit_readiness/"
        f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py",
        "product/tests/test_actions_html_snapshot.py",
    ):
        assert any(ref in e for e in refs), ref


def test_producer_minted_no_audit_artifact():
    assert not MINTED_GATE.exists(), "producer must never mint a gate"
    assert not MINTED_REPORT.exists(), "producer must never write an audit report"


def test_report_and_inherited_work_preserved():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "16.0 s", "UNOBSERVED", "UNADJUDICATED", "DO-NOT-SERVE",
        "81 assertions", "PASS 10/10", "PASS 23/23", "13 files",
        "exit code 1", "HTML", "fe3e1030",
    ):
        assert needle in text, f"report is missing {needle!r}"
    assert (ROOT / "results" / "product" / "counter_content_family"
            / "CYCLE_52203788424.json").is_file()
    assert (ROOT / "results" / "product" / "offline_slice"
            / "20261024T142517Z" / "rent-default.bundle.json").is_file()
    assert (ROOT / "results" / "product" / "offline_slice"
            / "20261025T070356Z" / "rent-default.bundle.json").is_file()
    inherited = _load(ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_resume_diagnosis.json")
    assert inherited["run_id"] == PREDECESSOR_RUN_ID
    assert (ROOT / "results" / "product" / "audit_readiness"
            / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json").is_file()
    assert (ROOT / "results" / "product" / "audit_readiness"
            / f"CYCLE_{PREDECESSOR_RUN_ID}_audit_readiness.json").is_file()
