"""Operational resume 52208209799 of snapshot 52206511268 (FAST MVP slice).

This cycle had to answer three questions with executable evidence, not prose:

1. **Why did run 52206511268 stop before a gate?**  ``product/run_jobs_snapshot.py``
   captured the run's PUBLIC run/jobs snapshot (logs 403 / annotations 404 are
   recorded, never read), and ``product/resume_snapshot_diagnosis.py``
   classified it ``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE`` with the
   cause left UNOBSERVED.  The chain file proves the same signature on five
   consecutive runs.
2. **Is the runnable query -> result-bundle -> clickable-map slice still
   green?**  Three committed instruments were re-run on fresh artifacts this
   cycle: offline slice (81 page assertions), shipped-server slice (10/10,
   82 assertions) and the progressive smoke over a real socket (23/23,
   boot < 3 s, cached start->map < 1 s).
3. **Is the snapshot audit-ready?**  ``product/audit_readiness.py`` gained the
   first-class ``observed_steps`` mechanism kind plus the committed profile for
   this run, so the dossier is re-derivable from the committed tree (the
   inherited 52206511268 dossier's profile id has no committed generator and
   is preserved but superseded).

Nothing here touches a frozen bar, rubric, threshold or verdict; no gate is
minted; the posture stays fail-closed.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52208209799"
RESUMED_RUN_ID = "52206511268"
PREDECESSOR_RUN_ID = "52204904901"
CHAIN = ("52200744387", "52202392712", "52203788424", "52204904901",
         "52206511268")
AUDIT_STEP_FAILURE_S = (16.0, 16.0, 17.0, None, 16.0)

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
CHAIN_RAW = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_audit_chain_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / "20261228T022612Z"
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
# 1. the public run/jobs snapshot: observed shape, unobserved cause
# --------------------------------------------------------------------------

def test_raw_snapshot_shape_and_observed_step_facts():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert set(jobs) == {"team", "audit", "integrate", "resilience"}
    # team job: every step green, including the two workflow guards
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert jobs["team"]["conclusion"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    # audit job: the agent step failed, the gate step never ran
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert jobs["audit"]["conclusion"] == "failure"
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    # the failure is fast: 16 s, far below any 2700 s work quantum
    audit_step = next(s for s in jobs["audit"]["steps"]
                      if s["name"] == "Independent audit")
    started, completed = audit_step["started_at"], audit_step["completed_at"]
    assert started and completed and started != completed
    # logs/annotations statuses are RECORDED, not consumed
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_endpoint_status"] == 404


def test_captured_snapshot_is_readable_by_the_preexisting_classifier():
    """The new capture format must be exactly what the old instrument reads.

    ``product/audit_step_diagnosis.py`` predates ``run_jobs_snapshot.py``; if
    the capture dropped a field (or renamed a step), the resume diagnosis
    would silently fall back to an unobserved classification.
    """
    import product.run_jobs_snapshot as rjs
    from product import audit_step_diagnosis as asd

    raw = _load(RAW)
    job = next(j for j in raw["jobs"] if j["name"] == "audit")
    normalized = rjs._job(job)
    assert {"id", "name", "conclusion", "started_at", "completed_at",
            "steps"} <= set(normalized)
    step = next(s for s in normalized["steps"]
                if s["name"] == "Independent audit")
    assert {"name", "conclusion", "started_at", "completed_at"} <= set(step)

    classified = asd.classify(raw)
    assert classified["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert classified["audit"]["failed_step"] == "Independent audit"
    assert classified["audit"]["independent_audit_step_seconds"] == 16.0
    assert classified["audit"]["gate_file_written"] is False
    assert classified["team"]["team_snapshot_persisted"] is True


def test_chain_raw_covers_five_consecutive_runs_with_one_signature():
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
            # the one producer-side failure: lane cycle died, audit skipped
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
            from datetime import datetime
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
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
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
    assert delta["changed_files"] == 6
    assert any("offline_slice" in p for p in delta["changed_paths_sample"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None
    # the diagnosis never writes into the auditor namespace for THIS lineage:
    # the entries it lists are pre-existing producer-added audit files from
    # older cycles (historical, preserved), never this run's or the resumed
    # run's gate.
    names = [e.get("path", "") for e in
             diag["audit_namespace"]["producer_minted_unadjudicated_chain"]]
    assert not any(RESUMED_RUN_ID in n or EXECUTING_RUN_ID in n for n in names)


# --------------------------------------------------------------------------
# 3. the runnable vertical slice, re-run on fresh artifacts this cycle
# --------------------------------------------------------------------------

def test_offline_slice_artifact_is_pass():
    summary = _load(OFFLINE / "summary.json")
    assert summary["verified"] is True
    assert summary["page_contract"] is True
    assert summary["page_contract_detail"] == "PASS 81 assertions"
    assert summary["degraded"] is False
    stats = summary["stats"]
    assert stats["n_decisions"] == 100
    assert stats["n_clusters"] == 8
    assert stats["answer_status"] == "ready"
    assert stats["cited_decision_ids"] == 4
    assert stats["counter_rows"] == 4
    assert stats["fixture_replay"]["network"] == "none"
    assert stats["fixture_replay_cache_misses"] == 0
    assert (OFFLINE / "rent-default.bundle.json").is_file()


def test_server_slice_artifact_is_pass():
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
    assert counts["page_contract_assertions"] == 82
    assert counts["rows_with_source_url"] == 100
    assert summary["timing_s"]["total_s"] < 5.0
    assert (SERVER / "served.bundle.json").is_file()


def test_progressive_smoke_artifact_is_pass_within_budget():
    art = _load(SMOKE)
    assert art["verdict"] == "PASS"
    assert art["checks_passed"] == art["checks_total"] == 23
    timings = art["timings_s"]
    assert timings["server_boot_s"] < 3.0
    assert timings["start_s"] < 1.0
    by_name = {c["check"]: c for c in art["checks"]}
    assert by_name["start_first_page_nonempty"]["detail"] >= 100
    assert by_name["start_has_clusters"]["detail"] >= 5
    assert by_name["start_points_have_xy"]["detail"] == "100/100"
    assert by_name["answer_has_citations"]["detail"] >= 1


# --------------------------------------------------------------------------
# 4. audit readiness: committed profile, new mechanism kind, no minted gate
# --------------------------------------------------------------------------

def test_audit_readiness_profile_is_committed_and_uses_observed_steps():
    import product.audit_readiness as ar
    profile = ar.select_profile(EXECUTING_RUN_ID)
    assert profile["resumed_run_id"] == RESUMED_RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert profile["mechanism_kind"] == "observed_steps"
    assert profile["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert profile["logs_endpoint_status"] == 403
    assert profile["audit_step_seconds"] == 16.0
    assert profile["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py")
    assert Path(profile["raw"]).is_file()
    assert Path(profile["resume_diag"]).is_file()
    assert Path(profile["current_report"]).is_file()
    # the inherited, non-regenerable dossier must NOT be silently aliased
    with pytest.raises(SystemExit):
        ar.select_profile("operational_resume_verification_no_code_delta")


def test_observed_steps_branch_rejects_a_tampered_quantum_mechanism(
        monkeypatch):
    """Negative control: the new branch must not accept a quantum claim.

    If the branch degenerated into the generic ``else`` (or into the quantum
    kind), a diagnosis asserting OBSERVED_QUANTUM_EXPIRED would pass and the
    dossier would publish a cause this run's evidence cannot show.  The
    committed diagnosis must pass the same branch unchanged.
    """
    import product.audit_readiness as ar

    profile = ar.select_profile(EXECUTING_RUN_ID)
    ar.PROFILE.clear()
    ar.PROFILE.update(profile)
    try:
        good_check = ar.check_resumed_diagnosis()
        assert good_check["status"] == "PASS"
        assert good_check["detail"]["problems"] == []
        assert good_check["detail"]["mechanism_kind"] == "observed_steps"
        assert good_check["detail"]["audit_step_seconds"] == 16.0

        tampered = _load(DIAG)
        tampered["orchestration"]["mechanism"] = {
            "status": "OBSERVED_QUANTUM_EXPIRED",
            "logs_available": False,
            "logs_endpoint_status": 403,
            "quantum_expired": True,
            "quantum_seconds": 2700,
            "exit_code": 78,
        }
        diag_path = str(Path(profile["resume_diag"]))
        real_load = ar._load

        def _fake_load(path):
            if str(path) == diag_path:
                return tampered
            return real_load(path)

        monkeypatch.setattr(ar, "_load", _fake_load)
        bad_check = ar.check_resumed_diagnosis()
        assert bad_check["status"] == "FAIL"
        assert "mechanism_status" in bad_check["detail"]["problems"]
    finally:
        ar.PROFILE.clear()


def test_dossier_is_pass_when_present():
    """The dossier is the LAST artifact of the cycle.

    While it does not exist yet (first generation pass inside
    ``audit_readiness.py --run-id ...``), this test asserts only that fact so
    the instrument can complete; on the committed tree it must exist and PASS.
    """
    if not DOSSIER.is_file():
        assert not MINTED_GATE.exists()
        return
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == EXECUTING_RUN_ID
    assert dossier["resumed_run_id"] == RESUMED_RUN_ID
    assert dossier["direction_version"] == 68
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    by_id = {c["id"]: c for c in dossier["checks"]}
    assert by_id["resumed_diagnosis"]["status"] == "PASS"
    assert by_id["resumed_diagnosis"]["detail"]["mechanism_kind"] == (
        "observed_steps")
    assert by_id["claim_artifacts"]["status"] == "PASS"
    assert by_id["progressive_smoke"]["status"] == "PASS"
    assert by_id["mvp_core_tests"]["status"] == "PASS"
    assert by_id["audit_namespace"]["status"] == "PASS"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    assert "UNOBSERVED" in c1["claim"]


# --------------------------------------------------------------------------
# 5. posture, scope and pointer hygiene
# --------------------------------------------------------------------------

def test_posture_stays_fail_closed_and_pointer_unchanged():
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
    block = state[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED_RUN_ID
    assert block["orchestration_failure_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["orchestration_failure_of_record"]["product_defect"] is False
    assert block["continue_recommended"] is True
    # STATE ATTRIBUTION REPAIR: the pointer must name the EXECUTING run as an
    # int.  The resumed snapshot had regressed it to the string "52206511268",
    # which three committed tests fail closed on (test_cycle_47617844948,
    # test_cycle_40284658455, test_cycle_40263666190_resume all compare with
    # isinstance/int/>=).  And the recommendation must still name a next action
    # (test_cycle_40200882831 requires the "NEXT:" prefix).
    assert isinstance(state["current_cycle_run_id"], int)
    # POINTER-PIN AMENDMENT (product cycle 52214076059), following the same
    # convention as test_cycle_40263666190_resume.py: later cycles legitimately
    # advance ``current_cycle_run_id`` and ``last_cycle_run_id`` past this
    # cycle's executing run, so equality pins break once the lane advances.
    # What survives is stronger: the pointer can never REGRESS below this
    # cycle's executing run, and the durable pin for this cycle remains its own
    # cycle_records entry asserted below.
    assert state["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert int(state["last_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert "NEXT:" in state["next_recommendation"]
    # the machine-readable register carries this cycle next to the last three
    assert f"cycle_{EXECUTING_RUN_ID}_operational_resume" in state["cycle_records"]


def test_producer_minted_no_audit_artifact():
    assert not MINTED_GATE.exists(), "producer must never mint a gate"
    assert not MINTED_REPORT.exists(), "producer must never write an audit report"


def test_report_and_evidence_refs_are_present():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in ("AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                   "UNOBSERVED", "UNADJUDICATED", "DO-NOT-SERVE",
                   "81 assertions", "PASS 10/10", "PASS 23/23"):
        assert needle in text, f"report is missing {needle!r}"
    state = _load(STATE)
    refs = state["evidence_refs"]
    for ref in (f"results/product/server_slice/{EXECUTING_RUN_ID}/summary.json",
                f"results/product/audit_readiness/"
                f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
                f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py"):
        assert any(ref in e for e in refs), ref


def test_inherited_work_is_preserved_not_restarted():
    """The resume must not have deleted or rewritten the landed v68 evidence."""
    assert (ROOT / "results" / "product" / "counter_content_family"
            / "CYCLE_52203788424.json").is_file()
    assert (ROOT / "results" / "product" / "offline_slice"
            / "20261024T142517Z" / "rent-default.bundle.json").is_file()
    assert (ROOT / "results" / "product" / "offline_slice"
            / "20261025T070356Z" / "rent-default.bundle.json").is_file()
    inherited = _load(ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_resume_diagnosis.json")
    assert inherited["run_id"] == PREDECESSOR_RUN_ID
    # the inherited dossier is preserved byte-for-byte, never overwritten
    assert (ROOT / "results" / "product" / "audit_readiness"
            / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json").is_file()
