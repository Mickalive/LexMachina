"""Cycle 50226453430 - operational resume of persisted producer snapshot 50226453430.

Pinned facts (see reports/product/CYCLE_50226453430.md):

1. Snapshot 7fe4f1f7 ("product cycle 50226453430 repair 0") is a 54-file
   committed delta over predecessor 50223668766's 3a4d0d1d: 23 added + 31
   modified OpenCaseLaw query-cache envelopes under results/product/query_cache/,
   all status 200 (27 body changes, 4 fetched_at-only).
2. Run 50226453430's TEAM job succeeded end to end; its AUDIT job failed at
   "Independent audit" after 16.0 s with exit code 1, gate/persist steps were
   skipped, integrate was skipped, resilience succeeded.  No audit ref, gate
   file or accept commit exists: UNADJUDICATED.
3. The job-log endpoint answered HTTP 200 to resuming run 50228393036's token:
   the committed audit log observes the OpenCode CLI free usage limit on the
   pool-selected slot model opencode/deepseek-v4.1-flash-free (requested
   opencode/x-preview-f-free, attempt 1/8) and the wrapper's non-retryable
   rc=1 fall-through.  No quantum expired and no model-health gate fired.
4. Executing run 50228393036 preserved the snapshot's 54 cache files
   byte-for-byte, added the audit-readiness surfaces (profile 50226453430 with
   alias 50228393036, report, state block, cycle test, dossier) and re-verified
   the slice and v68 claim artifacts.  No frozen artifact or bar was edited and
   no gate was minted.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_job_log_evidence as ajle  # noqa: E402
from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50226453430"
EXECUTING_RUN_ID = "50228393036"
PREDECESSOR = "50223668766"
SNAPSHOT_HEAD = "7fe4f1f782f4ca3f1b9568eeabee80c6ccdb4e25"
PREDECESSOR_HEAD = "3a4d0d1da7163537096c8e0f9c56f2ef0fb62294"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
EVIDENCE = ORCH / f"CYCLE_{RUN_ID}_audit_job_log_evidence.json"
STEP_LOGS = ORCH / f"CYCLE_{RUN_ID}_step_logs"
AUDIT_LOG = STEP_LOGS / f"{RUN_ID}_audit.log"
TEAM_LOG = STEP_LOGS / f"{RUN_ID}_team.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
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

# First two changed cache envelopes of snapshot 7fe4f1f7 (preserved bytes).
CACHE_SAMPLE = {
    "results/product/query_cache/00/"
    "00a796d96bfd84fd3bc184d9c9ea24f59790fe97fabff6b446c3753af02b4c15.json":
        "81185a639641da5bf7bc927d40643592498e8dd932ec242971428b8e7634301d",
    "results/product/query_cache/07/"
    "07c43db83a683544243807755753c817074306e621f991b5932cce5c6c0fd6d2.json":
        "3520bf510842138a23d28291ba4170e20b3fa0ff4ecd1e1f5d42edea8946fea3",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot ------------------------------------------- #

def test_raw_snapshot_shows_green_team_and_failed_audit_step():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    audit_ann = raw["annotations"].get(str(jobs["audit"]["id"]), [])
    assert any("exit code 1" in (a.get("message") or "") for a in audit_ann)


# --- 2. resume diagnosis ------------------------------------------------- #

def test_resume_diagnosis_classification_and_delta():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RUN_ID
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
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["team"]["conclusion"] == "success"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 54
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert len(sample) == 20
    assert all(p.startswith("results/product/query_cache/") for p in sample)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


# --- 3. observed audit-job log evidence ---------------------------------- #

def test_audit_job_log_evidence_observes_the_free_usage_limit():
    ev = _load(EVIDENCE)
    assert ev["schema"] == "product-audit-job-log-evidence/1"
    assert ev["run_id"] == RUN_ID
    assert ev["executing_run_id"] == EXECUTING_RUN_ID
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
    assert ev["selected_model"] == "opencode/deepseek-v4.1-flash-free"
    assert ev["slot"] == RUN_ID
    wrapper = ev["wrapper"]
    assert wrapper["wrapper_reported_rc"] == 1
    assert wrapper["would_retry"] is False
    assert wrapper["fallthrough_line"].startswith("OpenCode failed without")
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

def test_profile_registered_and_executing_alias_resolves():
    assert RUN_ID in ar.PROFILES and "alias_of" not in ar.PROFILES[RUN_ID]
    # The snapshot's own executing run 50228393036 has since become a resumed
    # snapshot in its own right (operational resume run 50231558548), so it
    # now carries its own real profile instead of aliasing this one; a dossier
    # keyed 50228393036 must describe 50228393036's snapshot, not this run's.
    assert "alias_of" not in ar.PROFILES[EXECUTING_RUN_ID]
    # Run 50231558548 has since become a resumed snapshot in its own right
    # (operational resume run 50237163143), so it now carries its own real
    # profile rather than aliasing this one.
    assert "alias_of" not in ar.PROFILES["50231558548"]
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["changed_files"] == 54
    assert prof["changed_paths_include"] == ("results/product/query_cache/",)
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert Path(prof["audit_job_log_evidence"]) == EVIDENCE
    assert prof["audit_job_log_model"] == "opencode/deepseek-v4.1-flash-free"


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
    assert blk["resumed_run_id"] == RUN_ID
    assert blk["predecessor_run_id"] == PREDECESSOR
    assert blk["executing_run_id"] == EXECUTING_RUN_ID
    assert blk["direction_version"] == 68
    assert blk["durable_delta"]["changed_files"] == 54
    assert blk["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert blk["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert blk["orchestration_failure_of_record"]["adjudication"] == (
        "UNADJUDICATED")
    assert blk["orchestration_failure_of_record"]["verdict_written"] is False
    assert blk["orchestration_failure_of_record"]["gate_file_written"] is False
    # current_cycle_run_id names the executing cycle and advances on later
    # runs; this snapshot's cycle must not regress below its own run id.
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68


# --- 5. report, dossier, preserved delta, claim artifacts --------------- #

def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN_ID, EXECUTING_RUN_ID, PREDECESSOR, "UNADJUDICATED",
                   "Free usage limit", "16.0 s"):
        assert needle in text


def test_preserved_cache_delta_bytes_unchanged():
    for rel, expected in CACHE_SAMPLE.items():
        path = ROOT / rel
        assert path.is_file()
        blob = path.read_bytes()
        assert hashlib.sha256(blob).hexdigest() == expected
        envelope = json.loads(blob.decode("utf-8"))
        assert envelope.get("status") == 200


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file()
    doc = _load(DOSSIER)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RUN_ID
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["resumed_run"]["mechanism"] == (
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM")
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    # Self-referential bootstrap: generating the dossier runs the cycle test,
    # which reads the committed dossier.  During bootstrap only cycle_test may
    # be non-PASS; every other check must be PASS and nothing skipped.  The
    # committed dossier of record is fully green.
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


def test_no_gate_minted_for_any_involved_run():
    for run in (PREDECESSOR, RUN_ID, EXECUTING_RUN_ID):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run}_GATE.json"
        assert not gate.exists()
        rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{run}.md"
        assert not rep.exists()
