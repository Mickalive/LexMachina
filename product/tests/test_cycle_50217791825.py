"""Cycle 50217791825 - operational resume of persisted producer snapshot 50215773229.

Pinned facts (see reports/product/CYCLE_50217791825.md):

1. Snapshot a753d536 ("product cycle 50215773229 repair 0") carries a 9-file
   delta over predecessor 50213336481 (7b6b97ef).  origin/cycle/core/product/
   50215773229/team and /team-attempt-1 both point at a753d536.
2. Run 50215773229's TEAM job succeeded end to end (Run lane cycle, producer
   state validation and write scope all green, always-run persist published
   the delta); its AUDIT job failed at the "Independent audit" agent step
   after 17.0 s with exit code 1, the gate reader and audit persist steps were
   skipped, no /audit ref exists, no CYCLE_50215773229_GATE.json exists in any
   ref and no accept commit exists on origin/lab/product (head fe3e1030):
   UNADJUDICATED, verdict_written=false.
3. NEW EVIDENCE CLASS: the job-logs endpoint answered HTTP 200 to this
   resuming run's persisted token, so the CI log BODY is committed and read.
   The log shows the OpenCode CLI printing "Free usage limit reached ..." on
   slot 50215773229 -> opencode/big-pickle (requested opencode/x-preview-f-free,
   attempt 1/8) and the wrapper's own non-retryable fall-through
   "OpenCode failed without transient/auth signature (rc=1)" producing the one
   generic annotation.  mechanism_kind="observed_audit_log" therefore records
   an OBSERVED log-level cause (OBSERVED_LOGS_AVAILABLE_NO_QUANTUM) instead of
   the UNOBSERVED / local-reproduction INFERENCE ceilings earlier audit-step
   failures had to publish.  No gate was minted, no frozen artifact or bar was
   edited, and no posture flag was raised.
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
from product import audit_job_log_evidence as ajle  # noqa: E402

RUN_ID = "50217791825"
RESUMED = "50215773229"
PREDECESSOR = "50213336481"
SNAPSHOT_HEAD = "a753d53652ad8296e9d40f3ff689689ff384757e"
PREDECESSOR_HEAD = "7b6b97efa15d8071a499ec765276a1e47f23526c"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
EVIDENCE = ORCH / f"CYCLE_{RESUMED}_audit_job_log_evidence.json"
STEP_LOGS = ORCH / f"CYCLE_{RESUMED}_step_logs"
AUDIT_LOG = STEP_LOGS / f"{RESUMED}_audit.log"
TEAM_LOG = STEP_LOGS / f"{RESUMED}_team.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
# The fixed-path family measurement is cycle 50209752502's artifact (58 bundles
# / 5800 decisions / 76 verified / 0 verified-defective / 0 false rejects);
# predecessor 50213336481 was an operational-resume cycle that added no new
# content-family measurement, so f"CYCLE_{PREDECESSOR}.json" pointed at a path
# that never existed.  Corrected by resume cycle 50223668766 to the artifact
# the 50217791825 profile itself pins.
FAMILY_MEASUREMENT_RUN_ID = "50209752502"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / f"CYCLE_{FAMILY_MEASUREMENT_RUN_ID}.json")
ABSTENTION = (ROOT / "results" / "product" / "abstention_invariant"
              / f"CYCLE_{FAMILY_MEASUREMENT_RUN_ID}.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice" / "20261024T142517Z"
          / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice" / "20261025T070356Z"
         / "rent-default.bundle.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot ------------------------------------------- #

def test_raw_snapshot_shows_green_team_and_failed_audit_step():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    # measured authenticated inside the resuming run, not assumed
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"] == "failure"
    assert steps["Enforce audit scope and read gate"] == "skipped"
    assert steps["Persist audit snapshot"] == "skipped"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    ann = [a for rows in raw["annotations"].values() for a in rows]
    assert any("exit code 1" in (a.get("message") or "") for a in ann)


# --- 2. resume diagnosis ------------------------------------------------- #

def test_resume_diagnosis_classification_and_delta():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["team"]["conclusion"] == "success"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 9
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["verdict_written"] is False


# --- 3. observed audit-job log evidence ---------------------------------- #

def test_audit_job_log_evidence_observes_the_free_usage_limit():
    ev = _load(EVIDENCE)
    assert ev["schema"] == "product-audit-job-log-evidence/1"
    assert ev["run_id"] == RESUMED
    assert ev["executing_run_id"] == RUN_ID
    assert ev["classification"] == "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED"
    assert ev["fetch"]["logs_endpoint_status"] == 200
    assert ev["fetch"]["ci_job_logs_read"] is True
    assert ev["exit_codes"] == [1]
    markers = ev["markers"]
    assert markers["quantum_expired"] is False
    assert markers["model_health_gate"] is False
    assert markers["free_usage_limit_line_present"] is True
    assert markers["wrapper_non_transient_rc1"] is True
    assert markers["agent_started"] is True
    assert "Free usage limit reached" in ev["upstream_error"]["detail"]
    assert ev["selected_model"] == "opencode/big-pickle"
    assert ev["slot"] == RESUMED
    wrapper = ev["wrapper"]
    assert wrapper["wrapper_reported_rc"] == 1
    assert wrapper["would_retry"] is False
    assert wrapper["fallthrough_line"].startswith("OpenCode failed without")
    # the evidence names the committed log and its bytes still hash the same
    log_path = ROOT / ev["log"]["path"]
    assert log_path == AUDIT_LOG
    assert log_path.is_file()
    assert TEAM_LOG.is_file()
    blob = log_path.read_bytes()
    assert len(blob) == ev["log"]["bytes"]
    assert hashlib.sha256(blob).hexdigest() == ev["log"]["sha256"]


def test_pure_parser_reproduces_the_classification_from_committed_bytes():
    text = AUDIT_LOG.read_text(encoding="utf-8", errors="replace")
    parsed = ajle.parse_audit_job_log(text)
    ev = _load(EVIDENCE)
    assert parsed["classification"] == ev["classification"]
    assert parsed["exit_codes"] == ev["exit_codes"]
    assert parsed["selected_model"] == ev["selected_model"]
    assert parsed["slot"] == ev["slot"]
    assert parsed["wrapper"]["wrapper_reported_rc"] == 1
    assert parsed["wrapper"]["would_retry"] is False
    assert parsed["markers"]["quantum_expired"] is False


# --- 4. profile + state --------------------------------------------------- #

def test_profile_registered_and_alias_untouched():
    assert RUN_ID in ar.PROFILES
    # the previous cycle's alias assertion must still hold byte-for-byte
    assert ar.PROFILES["50215773229"]["alias_of"] == "50213336481"
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["changed_files"] == 9
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert Path(prof["audit_job_log_evidence"]) == EVIDENCE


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
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68


def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert RUN_ID in text
    assert RESUMED in text
    assert "UNADJUDICATED" in text
    assert "Free usage limit" in text


# --- 5. no gate, no frozen-artifact claim -------------------------------- #

def test_no_gate_minted_for_resumed_or_executing_run():
    for run in (RESUMED, RUN_ID):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run}_GATE.json"
        assert not gate.exists()
        rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{run}.md"
        assert not rep.exists()


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file()
    doc = _load(DOSSIER)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RESUMED
    assert doc["resumed_run"]["mechanism"] == (
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM")
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    # Self-referential bootstrap: the dossier's own cycle_test check runs THIS
    # file, which reads the committed dossier.  A dossier generated while the
    # committed copy is missing or stale can therefore fail ONLY on cycle_test;
    # every other check must be PASS and nothing may be skipped.  The committed
    # dossier of record is fully green (overall_status PASS, failed_checks []).
    non_self = [c for c in doc["checks"] if c["id"] != "cycle_test"]
    assert all(c["status"] == "PASS" for c in non_self)
    assert doc["skipped_checks"] == []
    assert set(doc["failed_checks"]) <= {"cycle_test"}
    assert (doc["overall_status"] == "PASS"
            or doc["failed_checks"] == ["cycle_test"])
    c1 = next(c for c in doc["claims"] if c["id"] == "C1")
    assert "OBSERVED" in c1["claim"]
    assert "Free usage limit reached" in c1["claim"]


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
