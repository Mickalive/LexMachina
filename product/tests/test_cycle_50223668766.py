"""Cycle 50223668766 - operational resume of truncated producer snapshot 50217791825.

Pinned facts (see reports/product/CYCLE_50223668766.md):

1. Snapshot 059e57b7 ("product cycle 50217791825 repair 0") is a 9-file
   committed delta over predecessor 50215773229's a753d536.
2. Run 50217791825's TEAM job failed at "Run lane cycle" after 2705.0 s with
   exit code 78: the workflow's own 2700 s work quantum
   (LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323), observed in the public
   check-run annotations and the committed team job log.  State validation and
   write scope were skipped; the always-run persist step published the delta;
   audit and integrate were skipped: UNADJUDICATED.
3. The quantum-killed producer had NOT written reports/product/
   CYCLE_50217791825.md, the state block cycle_50217791825_operational_resume
   or the 50217791825 dossier, and its test pinned two family artifacts to
   CYCLE_50213336481.json instead of CYCLE_50209752502.json: 4 of its 11 tests
   failed on the snapshot.
4. This resume completed those surfaces (50217791825 dossier PASS, 10/10
   checks, 0 skipped), corrected the two dangling constants, and registered
   this run's own profile/state/dossier.  No frozen artifact or bar was edited
   and no gate was minted.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50223668766"
RESUMED = "50217791825"
PREDECESSOR = "50215773229"
SNAPSHOT_HEAD = "059e57b70a72bb33e0ee12dc729b54e954d589e6"
PREDECESSOR_HEAD = "a753d53652ad8296e9d40f3ff689689ff384757e"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
TEAM_LOG = ORCH / f"CYCLE_{RESUMED}_step_logs" / f"{RESUMED}_team.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
RESUMED_DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
                   / f"CYCLE_{RESUMED}_audit_readiness.json")
RESUMED_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_50209752502.json")
ABSTENTION = (ROOT / "results" / "product" / "abstention_invariant"
              / "CYCLE_50209752502.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice" / "20261024T142517Z"
          / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice" / "20261025T070356Z"
         / "rent-default.bundle.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot ------------------------------------------- #

def test_raw_snapshot_shows_quantum_expired_team_job():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    msgs = [a.get("message") or ""
            for a in raw["annotations"].get(str(jobs["team"]["id"]), [])]
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in msgs)
    assert any("exit code 78" in m for m in msgs)


# --- 2. resume diagnosis ------------------------------------------------- #

def test_resume_diagnosis_observed_quantum_expiry():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["failed_step_seconds"] == 2705.0
    assert orch["team"]["team_snapshot_persisted_after_failed_team_job"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["conclusion"] == "skipped"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 9
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False


def test_committed_team_log_shows_quantum_marker_and_hashes():
    diag = _load(DIAG)
    log = TEAM_LOG.read_bytes()
    assert len(log) == diag["orchestration"]["observed_failure"]["log_bytes"]
    assert (hashlib.sha256(log).hexdigest()
            == diag["orchestration"]["observed_failure"]["log_sha256"])
    text = log.decode("utf-8", "replace")
    assert "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323" in text
    assert "##[error]Process completed with exit code 78." in text


# --- 3. profile + state --------------------------------------------------- #

def test_profile_registered_without_alias():
    assert RUN_ID in ar.PROFILES and "alias_of" not in ar.PROFILES[RUN_ID]
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 9
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"


def test_unknown_run_still_fails_closed():
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        return
    raise AssertionError("select_profile must fail closed on unknown runs")


def test_state_block_pinned_and_posture_fail_closed():
    st = _load(STATE)
    blk = st[f"cycle_{RUN_ID}_operational_resume"]
    assert blk["mode"] == "operational_resume"
    assert blk["run_id"] == RUN_ID
    assert blk["resumed_run_id"] == RESUMED
    assert blk["predecessor_run_id"] == PREDECESSOR
    assert blk["executing_run_id"] == RUN_ID
    assert blk["direction_version"] == 68
    assert blk["durable_delta"]["changed_files"] == 9
    assert blk["orchestration_failure_of_record"]["adjudication"] == (
        "UNADJUDICATED")
    assert blk["orchestration_failure_of_record"]["verdict_written"] is False
    assert blk["orchestration_failure_of_record"]["gate_file_written"] is False
    # current_cycle_run_id names the executing cycle and advances on later
    # runs; this snapshot's cycle must not regress below its own run id.
    assert int(st["current_cycle_run_id"]) >= int(RUN_ID)
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68


# --- 4. completed 50217791825 deliverable -------------------------------- #

def test_resumed_snapshot_surfaces_completed_and_pass():
    assert RESUMED_REPORT.is_file()
    text = RESUMED_REPORT.read_text(encoding="utf-8")
    for needle in (RESUMED, PREDECESSOR, "UNADJUDICATED",
                   "Free usage limit"):
        assert needle in text
    st = _load(STATE)
    blk = st[f"cycle_{RESUMED}_operational_resume"]
    assert blk["mode"] == "operational_resume"
    assert blk["resumed_run_id"] == PREDECESSOR
    assert blk["durable_delta"]["changed_files"] == 9
    doc = _load(RESUMED_DOSSIER)
    assert doc["run_id"] == RESUMED
    assert doc["resumed_run_id"] == PREDECESSOR
    assert doc["overall_status"] == "PASS"
    assert doc["failed_checks"] == []
    assert doc["skipped_checks"] == []


def test_dangling_family_artifact_constants_corrected():
    import importlib
    mod = importlib.import_module("product.tests.test_cycle_50217791825")
    assert mod.CONTENT_FAMILY == CONTENT_FAMILY
    assert mod.ABSTENTION == ABSTENTION
    assert mod.CONTENT_FAMILY.is_file() and mod.ABSTENTION.is_file()


# --- 5. claim artifacts, report, no gate -------------------------------- #

def test_claim_artifacts_intact():
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert ABSTENTION.is_file()
    before = _load(BEFORE)
    after = _load(AFTER)
    d2 = "gr_gerichte_ERZ 2010 25"
    brow = next(r for r in before["decisions"] if r["decision_id"] == d2)
    arow = next(r for r in after["decisions"] if r["decision_id"] == d2)
    assert brow["counter_evidence_verified"] is True
    assert arow["counter_evidence_verified"] is False
    assert arow["counter_evidence_unevidenced_reason"] == "pivot_absent"
    assert after["provenance"]["counter_evidence_span"]["applied"] is True


def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN_ID, RESUMED, PREDECESSOR, "UNADJUDICATED", "exit code 78"):
        assert needle in text


def test_no_gate_minted_for_any_involved_run():
    for run in (PREDECESSOR, RESUMED, RUN_ID):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run}_GATE.json"
        assert not gate.exists()
        rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{run}.md"
        assert not rep.exists()
