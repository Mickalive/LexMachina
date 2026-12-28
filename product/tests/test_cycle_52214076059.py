"""Operational resume 52214076059 of snapshot 52208209799 (FAST MVP slice).

This cycle answered three concrete questions with executable evidence:

1. **Why did run 52208209799 stop before a gate?**  Its PUBLIC run/jobs snapshot
   (``product/run_jobs_snapshot.py``) shows the team job green end to end and
   the ``Independent audit`` step failing after 17.0 s with the gate and
   persist steps skipped; logs 403 / annotations 404, so the mechanism stays
   UNOBSERVED.  The 6-run chain proves the same signature on every run since
   52200744387.
2. **Is the runnable query -> result-bundle -> clickable-map slice still
   green?**  Offline slice (81 page assertions), served-server slice (10/10,
   82 assertions) and the progressive smoke (23/23) were re-run on fresh
   artifacts for this run.
3. **Is the snapshot audit-ready?**  ``product/audit_readiness.py`` gained the
   committed profile ``52214076059`` (mechanism_kind ``observed_steps``) and
   this cycle's dossier is re-derivable from the committed tree.

Nothing here touches a frozen bar, rubric, threshold or verdict; no gate is
minted; the posture stays fail-closed.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52214076059"
RESUMED_RUN_ID = "52208209799"
PREDECESSOR_RUN_ID = "52206511268"
CHAIN = ("52200744387", "52202392712", "52203788424", "52204904901",
         "52206511268", "52208209799")
AUDIT_STEP_FAILURE_S = (16.0, 16.0, 17.0, None, 16.0, 17.0)

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
CHAIN_RAW = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_audit_chain_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / "20261228T031038Z"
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
# 1. the 52208209799 public run/jobs snapshot and 6-run chain
# --------------------------------------------------------------------------

def test_raw_snapshot_shape_and_observed_step_facts():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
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
    audit_step = next(s for s in jobs["audit"]["steps"]
                      if s["name"] == "Independent audit")
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    secs = (datetime.strptime(audit_step["completed_at"], fmt)
            - datetime.strptime(audit_step["started_at"], fmt)).total_seconds()
    assert secs == 17.0
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_endpoint_status"] == 404


def test_captured_snapshot_is_readable_by_the_preexisting_classifier():
    import product.run_jobs_snapshot as rjs
    from product import audit_step_diagnosis as asd

    raw = _load(RAW)
    normalized = rjs._job(next(j for j in raw["jobs"] if j["name"] == "audit"))
    step = next(s for s in normalized["steps"]
                if s["name"] == "Independent audit")
    assert {"name", "conclusion", "started_at", "completed_at"} <= set(step)

    classified = asd.classify(raw)
    assert classified["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert classified["audit"]["failed_step"] == "Independent audit"
    assert classified["audit"]["independent_audit_step_seconds"] == 17.0
    assert classified["audit"]["gate_file_written"] is False
    assert classified["team"]["team_snapshot_persisted"] is True


def test_chain_raw_covers_six_consecutive_runs_with_one_signature():
    chain = _load(CHAIN_RAW)
    assert chain["schema"] == "github-actions-run-jobs-snapshot/1"
    assert list(chain["runs"]) == list(CHAIN)
    for idx, run_id in enumerate(CHAIN):
        jobs = {j["name"]: j for j in chain["jobs_by_run"][run_id]}
        assert chain["runs"][run_id]["conclusion"] == "failure"
        assert chain["logs_endpoint_status"][run_id] == 403
        audit_steps = {s["name"]: s["conclusion"]
                       for s in jobs["audit"]["steps"]}
        if run_id == "52204904901":
            team_steps = {s["name"]: s["conclusion"]
                          for s in jobs["team"]["steps"]}
            assert jobs["team"]["conclusion"] == "failure"
            assert team_steps["Run lane cycle"] == "failure"
            assert jobs["audit"]["conclusion"] == "skipped"
        else:
            assert jobs["team"]["conclusion"] == "success"
            assert audit_steps["Independent audit"] == "failure"
            assert audit_steps["Enforce audit scope and read gate"] == "skipped"
        want = AUDIT_STEP_FAILURE_S[idx]
        if want is not None:
            step = next(s for s in jobs["audit"]["steps"]
                        if s["name"] == "Independent audit")
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            secs = (datetime.strptime(step["completed_at"], fmt)
                    - datetime.strptime(step["started_at"], fmt)).total_seconds()
            assert secs == want


# --------------------------------------------------------------------------
# 2. the resume diagnosis: classification without a fabricated mechanism
# --------------------------------------------------------------------------

def test_resume_diagnosis_classification_and_mechanism_ceiling():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 17.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] is None
    assert "no provider, auth, timeout or token mechanism is claimed" in (
        mech["claim"])


def test_resume_diagnosis_delta_and_adjudication_are_fail_closed():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 15
    assert delta["snapshot_head"].startswith("b7ff1b9a")
    assert delta["predecessor_head"].startswith("b65c553a")
    assert any("product/run_jobs_snapshot.py" in p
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
    assert bundle.get("provenance", {}).get("counter_evidence_span", {}).get(
        "applied") is True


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
    """The dossier is the LAST artifact of the cycle.

    On the first generation pass inside ``audit_readiness.py --run-id ...`` it
    does not exist yet, so this test asserts only that no gate was minted; the
    committed tree then carries the PASS dossier on every later run.
    """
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
    assert resumed["durable_delta"] == "COMMITTED_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    resume_check = next(c for c in dossier["checks"]
                        if c["id"] == "resumed_diagnosis")
    assert resume_check["detail"]["mechanism_kind"] == "observed_steps"
    assert resume_check["detail"]["audit_step_seconds"] == 17.0
    assert resume_check["detail"]["changed_files"] == 15


def test_posture_stays_fail_closed_and_pointer_advanced():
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
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert int(state["last_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert "NEXT:" in state["next_recommendation"]
    block = state[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED_RUN_ID
    assert block["resumed_snapshot_head"].startswith("b7ff1b9a")
    assert block["orchestration_failure_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["orchestration_failure_of_record"]["product_defect"] is False
    assert block["continue_recommended"] is True
    assert f"cycle_{EXECUTING_RUN_ID}_operational_resume" in state[
        "cycle_records"]
    refs = state["evidence_refs"]
    for ref in (
        f"results/product/server_slice/{EXECUTING_RUN_ID}/summary.json",
        f"results/product/audit_readiness/"
        f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py",
    ):
        assert any(ref in e for e in refs), ref


def test_producer_minted_no_audit_artifact():
    assert not MINTED_GATE.exists(), "producer must never mint a gate"
    assert not MINTED_REPORT.exists(), "producer must never write an audit report"


def test_report_and_inherited_work_preserved():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "17.0 s", "UNOBSERVED", "UNADJUDICATED", "DO-NOT-SERVE",
        "81 assertions", "PASS 10/10", "PASS 23/23", "15 files",
        "fe3e1030",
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
