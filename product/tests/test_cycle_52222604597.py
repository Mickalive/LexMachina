"""Product cycle 52222604597: operational resume of run 52221539440.

FAST MVP mode.  This test re-derives every number this cycle publishes, from
the committed bytes only:

1. **Why did 52221539440 stop before a gate?**  Its team job failed at
   ``Run lane cycle`` and the public job page renders the workflow wrapper's
   own delta-guard annotations (``LEX_ZERO_DELTA_REPAIR`` +
   ``Process completed with exit code 67.``), captured by the lane's
   ``product/run_jobs_snapshot.py`` annotation enrichment.  The classifier
   therefore reports ``OBSERVED_ZERO_DELTA_GUARD`` - an observed "the producer
   found nothing to commit", explicitly NOT a provider/auth/timeout cause and
   NOT a product defect.
2. **Does the persisted snapshot carry work?**  No:
   ``ZERO_DURABLE_DELTA`` (team ref byte-identical to its predecessor's), so
   what this resume consumes is the predecessor's committed tree.
3. **Is the runnable vertical slice still green?**  offline slice, served
   server slice and progressive smoke on fresh artifacts.
4. **Is the disclosed stale-expectation residue cleared?**  the two historical
   cycle tests that failed at base commit ``b65c553a`` now pass through their
   documented amendments.
5. **Is the new mechanism kind first-class in the audit-readiness dossier?**

Nothing here writes ``results/audit/**``, mints a gate, moves a frozen bar or
changes a posture flag.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RUN_ID = "52222604597"
RESUMED = "52221539440"
PREDECESSOR = "52219304836"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
CHAIN = ORCH / f"CYCLE_{RUN_ID}_audit_chain_jobs_raw.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / "20261228T043706Z"
SERVER = ROOT / "results" / "product" / "server_slice" / RUN_ID
SMOKE = (ROOT / "results" / "product" / "progressive_smoke"
         / f"CYCLE_{RUN_ID}_progressive_smoke.json")
STATE = ROOT / "state" / "product.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. Orchestration: annotation enrichment + an OBSERVED mechanism
# ---------------------------------------------------------------------------

def test_the_public_annotation_enrichment_is_committed_for_the_resumed_run():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    # REST answered for this run, so the capture is not an HTML fallback and
    # the enrichment is what carried the annotation text over.
    assert "public GitHub Actions HTML-page fallback" not in raw["fetched_via"]
    assert "annotation enrichment" in raw["fetched_via"]
    enrich = raw["annotations_enrichment"][RESUMED]
    assert enrich["pages_fetched"] == 4
    assert len(enrich["enriched_job_ids"]) == 1

    jobs = {j["name"]: j for j in raw["jobs"]}
    team = jobs["team"]
    assert team["conclusion"] == "failure"
    assert team["annotations_source"] == "public_job_page_html"
    messages = [a["message"] for a in team["annotations"]]
    assert "LEX_ZERO_DELTA_REPAIR" in messages
    assert "Process completed with exit code 67." in messages
    # A job that already carries annotations is never re-fetched or rewritten.
    assert all(j.get("annotations_source") == "public_job_page_html"
               for j in raw["jobs"] if j.get("annotations"))
    # The REST step facts survived enrichment untouched.
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert raw["logs_endpoint_status"] == 403
    assert raw["annotations_endpoint_status"] == 404


def test_the_zero_delta_mechanism_is_observed_and_not_a_product_defect():
    from product import audit_step_diagnosis as asd

    fresh = asd.classify(_load(RAW))
    assert fresh["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mechanism = fresh["mechanism"]
    assert mechanism["status"] == "OBSERVED_ZERO_DELTA_GUARD"
    assert mechanism["exit_code"] == 67
    assert mechanism["quantum_expired"] is False
    assert mechanism["logs_endpoint_status"] == 403
    assert mechanism["annotations_available"] is True
    assert "NOT a provider, auth, timeout or token failure" in mechanism["claim"]
    assert "NOT a product defect" in mechanism["claim"]
    assert "no delta" in mechanism["claim"] or "nothing to commit" in (
        mechanism["claim"])
    assert fresh["adjudication"]["product_defect"] is False
    assert fresh["adjudication"]["verdict_written"] is False
    assert "rc-67 zero-delta guard" in fresh["adjudication"]["next_action"]

    committed = _load(STEP_DIAG)
    assert committed["classification"] == fresh["classification"]
    assert committed["mechanism"]["status"] == mechanism["status"]
    assert committed["mechanism"]["exit_code"] == mechanism["exit_code"]


def test_the_chain_snapshot_covers_the_three_runs_of_this_chain():
    chain = _load(CHAIN)
    assert set(chain["jobs_by_run"]) == {"52216657654", "52219304836", RESUMED}
    enriched = chain["annotations_enrichment"]
    assert enriched[RESUMED]["enriched_job_ids"]
    # The preceding run's independent-audit step failure is still visible.
    audit = next(j for j in chain["jobs_by_run"]["52219304836"]
                 if j["name"] == "audit")
    assert audit["conclusion"] == "failure"
    assert any("exit code 1" in a["message"] for a in audit["annotations"])


def test_the_resume_diagnosis_proves_zero_durable_delta_and_no_adjudication():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert diag["orchestration"]["mechanism"]["status"] == (
        "OBSERVED_ZERO_DELTA_GUARD")
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == delta["predecessor_head"]
    assert delta["snapshot_head"].startswith("53d1d02d")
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
    bundle = _load(OFFLINE / "rent-default.bundle.json")
    assert len(bundle["decisions"]) == 100
    assert all(r.get("source_url") for r in bundle["decisions"])
    assert all("x" in r and "y" in r for r in bundle["decisions"])


def test_the_served_server_slice_and_progressive_smoke_are_green():
    server = _load(SERVER / "summary.json")
    assert server["verdict"] == "PASS"
    assert not server["failures"]
    assert len(server["checks"]) == 10
    assert server["counts"]["n_first_page"] == 100
    assert server["counts"]["n_final"] == 100
    assert server["counts"]["n_clusters_final"] == 8
    assert server["counts"]["page_contract_assertions"] == 82
    assert server["timing_s"]["total_s"] < 5.0

    smoke = _load(SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23
    assert not smoke["failures"]
    timings = smoke["timings_s"]
    assert timings["server_boot_s"] < 3.0      # QUERY_MAP_MVP 9A budget
    assert timings["start_s"] < 1.0            # cached query -> initial map


# ---------------------------------------------------------------------------
# 3. The disclosed stale-expectation residue is cleared
# ---------------------------------------------------------------------------

def test_the_two_stale_historical_cycle_tests_now_pass():
    """Both files failed at base commit b65c553a and stayed byte-identical
    through five resumes, recorded as `known_residue_..._52208209799` with
    one-line fixes pending approval.  This cycle applies exactly those
    documented amendments (skip-set growth; >= pointer convention plus the
    both-halves accepted-pointer check) and keeps the historical expectation
    in each file as a comment, so nothing is deleted."""
    targets = [
        "product/tests/test_cycle_40200882831.py",
        "product/tests/test_cycle_40259640985_resume.py",
    ]
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *targets, "-q"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    text = proc.stdout + proc.stderr
    assert proc.returncode == 0, text[-4000:]
    assert "failed" not in text.split("short test summary")[-1]


def test_the_run_history_schema_carries_a_canonical_run_id_on_every_row():
    state = _load(STATE)
    rows = state["run_history"]
    assert rows, "run_history must not be empty"
    missing = [i for i, row in enumerate(rows) if "run_id" not in row]
    assert not missing, f"run_history rows without run_id: {missing}"
    row = next(r for r in rows if str(r.get("cycle_run_id")) == "52196918291")
    # The disclosed schema repair is additive: the historical key and value
    # are untouched and the canonical key agrees with it.
    assert row["run_id"] == row["cycle_run_id"] == "52196918291"


# ---------------------------------------------------------------------------
# 4. Audit-readiness profile and posture
# ---------------------------------------------------------------------------

def test_the_audit_readiness_profile_is_first_class_for_this_run():
    import product.audit_readiness as ar

    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RESUMED
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "observed_zero_delta"
    assert profile["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert profile["delta_kind"] == "zero"
    assert profile["exit_code"] == 67
    assert (ROOT / profile["raw"]).is_file()
    assert (ROOT / profile["resume_diag"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    assert (ROOT / profile["cycle_test"]).is_file()

    ar.PROFILE.clear()
    ar.PROFILE.update(profile)
    diagnosis = ar.check_resumed_diagnosis()
    assert diagnosis["status"] == "PASS", diagnosis["detail"]
    assert diagnosis["detail"]["problems"] == []
    assert diagnosis["detail"]["mechanism_kind"] == "observed_zero_delta"
    assert diagnosis["detail"]["changed_files"] == 0
    assert ar.check_posture()["status"] == "PASS"
    assert ar.check_claim_artifacts()["status"] == "PASS"


def test_posture_stays_fail_closed_and_continue_recommended():
    state = _load(STATE)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["ready_for_owner_session"] is False
    assert state["packet_admitted"] is False
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED
    assert block["direction_version"] == 68
    assert block["orchestration_failure_of_record"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert block["orchestration_failure_of_record"]["mechanism"] == (
        "OBSERVED_ZERO_DELTA_GUARD")
    assert block["posture"]["human_gate_ready"] is False
