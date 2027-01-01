"""Operational resume 53113911531 of persisted producer snapshot 53113911531.

Snapshot run 53113911531 failed at its own "Run lane cycle" step with the
lane wrapper's zero-delta guard (``LEX_ZERO_DELTA_REPAIR``, exit 67) and
published a tree byte-identical to predecessor 53112548707.  This test locks
the resume's diagnosis, the new independent-audit startup measurement, the
profile registration and the unchanged fail-closed posture.
"""
from __future__ import annotations

import json
from pathlib import Path

from product import audit_readiness as ar
from product import audit_startup_probe as asp
from product import audit_step_diagnosis as asd

ROOT = Path(__file__).resolve().parents[2]
ORCH = ROOT / "results" / "product" / "orchestration"
STARTUP = ROOT / "results" / "product" / "audit_startup"
RUN = "53113911531"
PREDECESSOR = "53112548707"

#: The five product runs whose independent-audit step failed at startup.
CHAIN_RUNS = (53075608384, 53096190917, 53099281010, 53106669795,
              53112548707)


def _load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. The raw snapshot names the guard that fired
# ---------------------------------------------------------------------------

def test_raw_snapshot_observes_the_zero_delta_guard():
    raw = _load(ORCH / f"CYCLE_{RUN}_run_jobs_raw.json")
    assert raw["run"]["id"] == int(RUN)
    assert raw["logs_endpoint_status"] == 403
    out = asd.classify(raw)
    assert out["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = out["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_GUARD"
    assert mech["exit_code"] == 67
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["logs_available"] is False
    # The guard is named by the public annotation, not inferred from a log.
    assert "LEX_ZERO_DELTA_REPAIR" in " ".join(out["observed_failure"]["messages"])
    assert out["observed_failure"]["job"] == "team"
    assert out["team"]["failed_step"] == "Run lane cycle"
    assert out["team"]["failed_step_seconds"] == 242.0
    assert out["team"]["team_snapshot_persisted"] is True
    assert out["audit"]["conclusion"] == "skipped"
    assert out["audit"]["gate_file_written"] is False
    assert out["adjudication"]["product_defect"] is False
    assert "zero-delta guard" in out["adjudication"]["control_plane_attention"]


def test_zero_delta_guard_branch_does_not_touch_older_snapshots():
    """A 403 snapshot without the marker must still classify UNOBSERVED.

    The new mechanism kind is keyed on the annotation itself; without it the
    instrument's historical behaviour must be byte-for-byte unchanged.
    """
    base = {
        "run": {"id": 1, "name": "x", "conclusion": "failure"},
        "jobs": [
            {"name": "team", "conclusion": "failure",
             "steps": [
                 {"name": "Run lane cycle", "conclusion": "failure",
                  "started_at": "2026-10-26T03:20:49Z",
                  "completed_at": "2026-10-26T03:21:05Z"},
                 {"name": "Persist team snapshot", "conclusion": "success"},
             ]},
            {"name": "audit", "conclusion": "skipped", "steps": []},
            {"name": "integrate", "conclusion": "skipped", "steps": []},
        ],
        "logs_endpoint_status": 403,
    }
    rec = asd.classify(base)
    assert rec["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert rec["mechanism"]["status"] == "UNOBSERVED"
    # No guard marker means no guard claim, and the claim text is unchanged.
    assert "not downloadable" in rec["mechanism"]["claim"]


# ---------------------------------------------------------------------------
# 2. The resume diagnosis proves zero durable delta and no adjudication half
# ---------------------------------------------------------------------------

def test_resume_diagnosis_proves_zero_durable_delta_unadjudicated():
    diag = _load(ORCH / f"CYCLE_{RUN}_resume_diagnosis.json")
    assert diag["run_id"] == RUN
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == delta["predecessor_head"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["product_defect"] is False
    assert diag["validation_findings"]["missing_claimed_cycle_tests"] == []


# ---------------------------------------------------------------------------
# 3. The independent-audit startup measurement
# ---------------------------------------------------------------------------

def test_audit_startup_chain_evidence_covers_the_six_recent_runs():
    chain = _load(STARTUP / f"CYCLE_{RUN}_chain_raw.json")
    assert chain["schema"] == "product-audit-startup-chain/1"
    assert chain["logs_endpoint_status"] == 403
    ids = [e["run"]["id"] for e in chain["runs"]]
    assert ids == [*CHAIN_RUNS, int(RUN)]


def test_audit_startup_measurement_names_a_chain_that_never_started():
    rec = _load(STARTUP / f"CYCLE_{RUN}_audit_startup.json")
    assert rec["schema"] == "product-audit-startup-probe/1"
    assert rec["n_runs"] == 6
    assert rec["n_audit_step_reached"] == 5
    assert rec["n_audit_step_startup_failure"] == 5
    assert rec["n_audit_step_not_reached"] == 1
    assert rec["startup_duration_stats"]["min"] == 16.0
    assert rec["startup_duration_stats"]["max"] == 17.0
    assert rec["chain_classification"] == (
        "CHAIN_INDEPENDENT_AUDIT_NEVER_STARTED")
    # Every reached run failed; the resumed run never reached the step at all.
    by_id = {r["run_id"]: r["classification"] for r in rec["per_run"]}
    assert all(by_id[r] == "AUDIT_STEP_STARTUP_FAILURE" for r in CHAIN_RUNS)
    assert by_id[int(RUN)] == "AUDIT_STEP_NOT_REACHED"
    # Read-only control-plane observation that explains the rc-67 dispatch.
    cp = rec["control_plane"]
    assert cp["available"] is True
    assert cp["product_lanes_always_export_lex_require_delta"] is True
    assert "control-plane scope" in cp["scope_note"]
    assert "never edited" in cp["scope_note"]
    assert "no provider" in rec["claim_ceiling"]


def test_startup_probe_discriminates_startup_from_real_audit_work():
    """Synthetic controls: the threshold must separate the two shapes."""
    from datetime import datetime, timedelta, timezone

    def entry(seconds, step_conclusion="failure", job_conclusion="failure",
              run_id=1):
        start = datetime(2027, 1, 1, tzinfo=timezone.utc)
        end = (start + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {
            "run": {"id": run_id, "conclusion": "failure"},
            "jobs": [{
                "id": 10, "name": "audit", "conclusion": job_conclusion,
                "steps": [
                    {"number": 1, "name": "Set up job",
                     "conclusion": "success"},
                    {"number": 2, "name": "Run actions/checkout@v6",
                     "conclusion": "success"},
                    {"number": 3, "name": "Independent audit",
                     "conclusion": step_conclusion,
                     "started_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "completed_at": end},
                    {"number": 4, "name": "Enforce audit scope and read gate",
                     "conclusion": "skipped"},
                ],
            }],
            "annotations": {},
        }

    # Inside the window, with all preceding steps successful: startup failure.
    assert asp.classify_run(entry(16))["classification"] == (
        "AUDIT_STEP_STARTUP_FAILURE")
    # Exactly at the boundary is still a startup failure.
    assert asp.classify_run(entry(60))["classification"] == (
        "AUDIT_STEP_STARTUP_FAILURE")
    # One second past the window is NOT called a startup failure.
    assert asp.classify_run(entry(61))["classification"] == (
        "AUDIT_STEP_FAILED_AFTER_START")
    # Completed audits are never startup failures.
    assert asp.classify_run(
        entry(300, step_conclusion="success"))["classification"] == (
        "AUDIT_STEP_COMPLETED")
    # A skipped audit job never reached the step at all.
    assert asp.classify_run(entry(0, job_conclusion="skipped"))[
        "classification"] == "AUDIT_STEP_NOT_REACHED"
    # A failure whose preceding step also failed is plumbing, not startup:
    # the discriminator must not claim "the agent never started" there.
    plumbing = entry(16)
    plumbing["jobs"][0]["steps"][1]["conclusion"] = "failure"
    assert asp.classify_run(plumbing)["classification"] == (
        "AUDIT_STEP_PLUMBING_FAILURE")


def test_startup_probe_refuses_to_read_an_invalid_chain(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"schema": "x"}', encoding="utf-8")
    assert asp.main(["--chain", str(bad), "--out",
                     str(tmp_path / "out.json")]) == 2
    assert not (tmp_path / "out.json").exists()


# ---------------------------------------------------------------------------
# 4. Profile, report, state and posture
# ---------------------------------------------------------------------------

def test_resume_profile_resolves_and_points_at_real_artifacts():
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == RUN
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed_zero_delta_guard"
    assert prof["exit_code"] == 67
    assert prof["failed_step"] == "Run lane cycle"
    assert prof["failed_step_seconds"] == 242.0
    assert prof["delta_kind"] == "zero"
    for key in ("raw", "resume_diag", "cycle_test", "current_report",
                "inherited_report", "audit_startup"):
        assert (ROOT / prof[key]).is_file(), key
    assert prof["state_block"] in _load(ROOT / "state" / "product.json")


def test_state_attribution_and_posture_fail_closed():
    state = _load(ROOT / "state" / "product.json")
    # current_cycle_run_id names the *executing* cycle and advances on every
    # later run (established by the cycle-47617844948/40284658455 tests), so
    # this historical cycle pins it monotonically rather than by equality.
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["current_cycle_run_id"] >= int(RUN), (
        "current_cycle_run_id regressed below this cycle's executing run",
        state["current_cycle_run_id"], RUN)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    for key in ("human_gate_ready", "machine_gate_ready",
                "packet_admitted", "ready_for_owner_session"):
        assert state[key] is False, key
    # An unadjudicated resume must not move the accepted pointer.
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    block = state["cycle_53113911531_operational_resume"]
    assert block["run_id"] == 53113911531
    assert block["predecessor_run_id"] == 53112548707
    assert block["report"] == "reports/product/CYCLE_53113911531.md"
    assert (ROOT / block["report"]).is_file()
    assert (ROOT / block["cycle_test"]).is_file()


def test_producer_wrote_no_audit_namespace_path():
    for rid in (PREDECESSOR, RUN):
        assert not (
            ROOT / "results" / "audit" / "product"
            / f"CYCLE_{rid}_GATE.json").exists()
        assert not (
            ROOT / "reports" / "audit" / "product"
            / f"CYCLE_{rid}.md").exists()


def test_report_states_the_observed_mechanism_and_the_claim_ceiling():
    text = (ROOT / "reports" / "product" / f"CYCLE_{RUN}.md").read_text(
        encoding="utf-8")
    for needle in ("LEX_ZERO_DELTA_REPAIR", "exit code 67",
                   "ZERO_DURABLE_DELTA", "UNADJUDICATED",
                   "CHAIN_INDEPENDENT_AUDIT_NEVER_STARTED",
                   "human_gate_ready: false"):
        assert needle in text, needle
