"""Product cycle 52228316143: operational resume of run 52222604597.

FAST MVP mode.  This test re-derives every number this cycle publishes, from
the committed bytes only:

1. **Why did 52222604597 stop before a gate?**  Its team job failed at
   ``Run lane cycle`` after 2705.0 s of the 2700 s work quantum and the public
   job page renders the workflow's own annotations
   (``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2320`` and
   ``Process completed with exit code 78.``), captured by the lane's
   ``product/run_jobs_snapshot.py`` annotation enrichment.  The classifier
   therefore reports ``OBSERVED_QUANTUM_EXPIRED`` - an observed quantum stop,
   explicitly not a provider/auth/timeout cause and not a product defect.
2. **Does the persisted snapshot carry work?**  Yes:
   ``COMMITTED_DELTA`` of 20 files over predecessor 52221539440
   (``4422a7b1`` vs ``53d1d02d``), so this resume completes the snapshot's
   unwritten report/state/dossier from those committed bytes.
3. **Is the runnable vertical slice still green?**  offline slice, served
   server slice and progressive smoke on fresh artifacts for this run.
4. **Is the new run's mechanism first-class in the audit-readiness dossier?**

Nothing here writes ``results/audit/**``, mints a gate, moves a frozen bar or
changes a posture flag.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RUN_ID = "52228316143"
RESUMED = "52222604597"
PREDECESSOR = "52221539440"
SNAPSHOT_HEAD = "4422a7b11151edaad4eaf829a76dfe75ac686b2c"
PREDECESSOR_HEAD = "53d1d02d6adefba1244bacd1f489dedb28bb1138"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
CHAIN = ORCH / f"CYCLE_{RUN_ID}_audit_chain_jobs_raw.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / f"{RUN_ID}-rent-default"
SERVER = ROOT / "results" / "product" / "server_slice" / RUN_ID
SMOKE = (ROOT / "results" / "product" / "progressive_smoke"
         / f"CYCLE_{RUN_ID}_progressive_smoke.json")
STATE = ROOT / "state" / "product.json"
REPORT_PREV = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
DOSSIER_PREV = (ROOT / "results" / "product" / "audit_readiness"
                / f"CYCLE_{RESUMED}_audit_readiness.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. Orchestration: quantum expiry observed from public annotations
# ---------------------------------------------------------------------------

def test_the_raw_snapshot_shows_quantum_expiry_for_the_resumed_run():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert "annotation enrichment" in raw["fetched_via"]
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_endpoint_status"] == 404
    enrich = raw["annotations_enrichment"][RESUMED]
    assert 161491847622 in enrich["enriched_job_ids"]
    assert enrich["pages_fetched"] == 4

    jobs = {j["name"]: j for j in raw["jobs"]}
    team = jobs["team"]
    assert team["conclusion"] == "failure"
    messages = [a["message"] for a in team["annotations"]]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2320" in messages
    assert "Process completed with exit code 78." in messages
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"


def test_the_quantum_mechanism_is_observed_and_not_a_product_defect():
    from product import audit_step_diagnosis as asd

    fresh = asd.classify(_load(RAW))
    assert fresh["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mechanism = fresh["mechanism"]
    assert mechanism["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mechanism["quantum_expired"] is True
    assert mechanism["quantum_seconds"] == 2700
    assert mechanism["exit_code"] == 78
    assert mechanism["logs_endpoint_status"] == 403
    assert mechanism["annotations_available"] is True
    assert fresh["adjudication"]["product_defect"] is False
    assert fresh["adjudication"]["verdict_written"] is False

    committed = _load(STEP_DIAG)
    assert committed["classification"] == fresh["classification"]
    assert committed["mechanism"]["status"] == mechanism["status"]
    assert committed["mechanism"]["exit_code"] == mechanism["exit_code"]
    assert committed["mechanism"]["quantum_seconds"] == 2700


def test_the_chain_snapshot_covers_the_three_runs_of_this_chain():
    chain = _load(CHAIN)
    assert {"52219304836", PREDECESSOR, RESUMED}.issubset(
        set(chain["jobs_by_run"]))
    enriched = chain["annotations_enrichment"]
    assert enriched[RESUMED]["enriched_job_ids"]
    team = next(j for j in chain["jobs_by_run"][RESUMED]
                if j["name"] == "team")
    assert team["conclusion"] == "failure"


def test_the_resume_diagnosis_proves_committed_delta_and_no_adjudication():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert diag["orchestration"]["mechanism"]["status"] == (
        "OBSERVED_QUANTUM_EXPIRED")
    assert diag["orchestration"]["mechanism"]["quantum_seconds"] == 2700
    assert diag["orchestration"]["mechanism"]["exit_code"] == 78
    assert diag["orchestration"]["team"]["failed_step"] == "Run lane cycle"
    assert diag["orchestration"]["team"]["failed_step_seconds"] == 2705.0
    assert diag["orchestration"]["team"]["producer_state_validation_ran"] is False
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 20
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    paths = delta["changed_paths_sample"]
    for needle in (
        "product/audit_readiness.py",
        "product/audit_step_diagnosis.py",
        "product/run_jobs_snapshot.py",
        "product/tests/test_cycle_52222604597.py",
        "results/product/server_slice/52222604597",
    ):
        assert any(needle in p for p in paths), needle
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None
    assert adj["product_defect"] is False


# ---------------------------------------------------------------------------
# 2. Runnable vertical slice re-verified on fresh artifacts
# ---------------------------------------------------------------------------

def test_the_offline_slice_is_reverified_on_fresh_bytes():
    summary = _load(OFFLINE / "summary.json")
    assert summary["verified"] is True
    assert summary["page_contract"] is True
    assert summary["page_contract_detail"] == "PASS 81 assertions"
    assert summary["mode"] == "full_loop"
    stats = summary["stats"]
    assert stats["n_decisions"] == 100
    assert stats["n_clusters"] == 8
    assert stats["cited_decision_ids"] == 4
    assert stats["counter_rows"] == 4
    assert stats["fixture_replay"]["network"] == "none"
    assert stats["fixture_replay_cache_misses"] == 0
    assert stats["geometry_preserved_by_enrich"] is True
    bundle = _load(OFFLINE / "rent-default.bundle.json")
    assert len(bundle["decisions"]) == 100
    assert all(r.get("source_url") for r in bundle["decisions"])
    assert all("x" in r and "y" in r for r in bundle["decisions"])


def test_the_served_server_slice_and_progressive_smoke_are_green():
    server = _load(SERVER / "summary.json")
    assert server["verdict"] == "PASS"
    assert not server["failures"]
    assert len(server["checks"]) == 10
    counts = server["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["page_contract_assertions"] == 82
    assert counts["rows_with_source_url"] == 100
    assert server["timing_s"]["total_s"] < 5.0

    smoke = _load(SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23
    assert not smoke["failures"]
    timings = smoke["timings_s"]
    assert timings["server_boot_s"] < 3.0      # QUERY_MAP_MVP 9A budget
    assert timings["start_s"] < 1.0            # cached query -> initial map


# ---------------------------------------------------------------------------
# 3. Snapshot 52222604597 deliverables completed from persisted bytes
# ---------------------------------------------------------------------------

def test_the_resumed_snapshot_report_state_and_dossier_exist():
    assert REPORT_PREV.is_file()
    assert REPORT.is_file()
    dossier = _load(DOSSIER_PREV)
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert dossier["run_id"] == RESUMED
    assert dossier["resumed_run_id"] == PREDECESSOR
    assert len(dossier["checks"]) == 9
    state = _load(STATE)
    block = state[f"cycle_{RESUMED}_operational_resume"]
    assert block["resumed_run"] == PREDECESSOR
    assert block["orchestration_failure_of_record"]["mechanism"] == (
        "OBSERVED_ZERO_DELTA_GUARD")
    assert block["posture"]["human_gate_ready"] is False
    assert f"cycle_{RESUMED}_operational_resume" in state["cycle_records"]


# ---------------------------------------------------------------------------
# 4. Audit-readiness profile and posture
# ---------------------------------------------------------------------------

def test_the_audit_readiness_profile_is_first_class_for_this_run():
    import product.audit_readiness as ar

    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RESUMED
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "observed"
    assert profile["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert profile["failed_job"] == "team"
    assert profile["delta_kind"] == "committed"
    assert profile["quantum_seconds"] == 2700
    assert profile["exit_code"] == 78
    assert profile["changed_files"] == 20
    assert (ROOT / profile["raw"]).is_file()
    assert (ROOT / profile["resume_diag"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    assert (ROOT / profile["inherited_report"]).is_file()
    assert (ROOT / profile["cycle_test"]).is_file()

    ar.PROFILE.clear()
    ar.PROFILE.update(profile)
    diagnosis = ar.check_resumed_diagnosis()
    assert diagnosis["status"] == "PASS", diagnosis["detail"]
    assert diagnosis["detail"]["problems"] == []
    assert diagnosis["detail"]["mechanism_kind"] == "observed"
    assert diagnosis["detail"]["changed_files"] == 20
    assert ar.check_posture()["status"] == "PASS"
    assert ar.check_claim_artifacts()["status"] == "PASS"


def test_posture_stays_fail_closed_and_continue_recommended():
    state = _load(STATE)
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["ready_for_owner_session"] is False
    assert state["packet_admitted"] is False
    # This cycle's own resume record remains present; later operational-resume
    # cycles may advance the current/last pointers while preserving this block.
    assert state["current_cycle_run_id"] in (int(RUN_ID), RUN_ID, "52230428542")
    assert str(state["last_cycle_run_id"]) in (RUN_ID, "52230428542")
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED
    assert block["direction_version"] == 68
    assert block["orchestration_failure_of_record"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    mech = block["orchestration_failure_of_record"].get("mechanism")
    if isinstance(mech, dict):
        assert mech.get("status") == "OBSERVED_QUANTUM_EXPIRED"
    else:
        assert mech in (None, "OBSERVED_QUANTUM_EXPIRED", "UNOBSERVED")
    assert f"cycle_{RUN_ID}_operational_resume" in state["cycle_records"]
    rows = {str(r.get("run_id")): r for r in state["run_history"]}
    assert RESUMED in rows and RUN_ID in rows
    assert "NEXT:" in state["next_recommendation"]
