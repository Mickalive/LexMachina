"""Cycle 50173304527 - operational resume of failed run 50168530808.

Pinned facts (see reports/product/CYCLE_50173304527.md):

1. Run 50168530808's TEAM job SUCCEEDED and persisted a committed 8-file
   delta (d6a1c605), but its AUDIT job failed at the "Independent audit"
   step after 17 s with exit code 1, only the generic annotation
   "Process completed with exit code 1.", gate/persist skipped, no gate
   file, no audit ref -> classification
   AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE, adjudication
   UNADJUDICATED.  CI job logs are HTTP 403 unauthenticated, so the
   CI-side mechanism stays UNOBSERVED.
2. This cycle committed a LOCAL reproduction of the identical audit
   command: same wrapper (origin/main copy via the bootstrap re-exec),
   same slot key (GITHUB_RUN_ID=50168530808 -> pool index 1 ->
   opencode/nemotron-3.5-lightning-free), same prompt, same lab/product
   base, same mounted team worktree.  It exited rc=1 in 16 s with
   "Free usage limit reached" and the wrapper's non-retryable fall-through
   "OpenCode failed without transient/auth signature (rc=1)" - matching
   every computed CI field (exit code, single attempt, no LEX_* marker,
   gate/persist skipped, 17 s vs 16 s).
3. The reproduction is an INFERENCE about the CI runs, never an
   observation of them: ci_job_logs_read must stay False and the dossier's
   reproduced_audit_step kind must fail closed if the artifact or its
   signature match disappears.
4. No .github/** file is edited, no gate is minted, no run is labelled
   accepted or rejected, posture flags stay FALSE.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50173304527"          # this (resuming) run
RESUMED = "50168530808"         # snapshot under audit
PREDECESSOR = "50168044333"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
REPRO_JSON = ORCH / f"CYCLE_{RUN_ID}_audit_step_reproduction.json"
REPRO_LOG = ORCH / f"CYCLE_{RUN_ID}_audit_step_reproduction.log"
REPRO_LOG_MIMO = ORCH / f"CYCLE_{RUN_ID}_audit_step_reproduction_mimo.log"
CONTROL_LOG = ORCH / f"CYCLE_{RUN_ID}_audit_step_control_trivial_ok.log"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. committed CI snapshot ------------------------------------------

def test_raw_snapshot_captures_the_audit_step_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    failed = steps["Independent audit"]
    assert failed["conclusion"] == "failure"
    assert failed["started_at"] == "2026-12-17T22:29:07Z"
    assert failed["completed_at"] == "2026-12-17T22:29:24Z"
    assert steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert steps["Persist audit snapshot"]["conclusion"] == "skipped"
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert msgs == ["Process completed with exit code 1."]
    assert not any("LEX_" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_resume_diagnosis_classifies_no_gate_committed_delta():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 17.0
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"      # CI logs never read
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["logs_endpoint_status"] == 403
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 8
    assert delta["snapshot_head"] != delta["predecessor_head"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False


# --- 2. local reproduction ---------------------------------------------

def test_reproduction_artifact_matches_ci_signature():
    repro = _load(REPRO_JSON)
    assert repro["schema"] == "product-free-usage-limit-reproduction/1"
    assert repro["run_id"] == RUN_ID
    assert repro["resumed_run_id"] == RESUMED
    match = repro["signature_match"]
    assert match["all_equal"] is True
    assert match["exit_code_equal"] is True
    assert match["single_attempt_locally"] is True
    assert match["no_error_annotation_locally"] is True
    assert match["no_lex_marker_in_ci_annotations"] is True
    assert match["gate_persist_skipped_in_ci"] is True
    assert match["quota_error_line_present_locally"] is True
    band = match["duration_band"]
    assert band["ci_seconds"] == 17.0
    assert band["local_seconds"] == 16.0
    assert band["same_order_of_magnitude"] is True
    ci = repro["ci_cross_check"]
    assert ci["annotation_exit_codes"] == [1]
    assert ci["lex_markers_in_annotations"] == []
    assert ci["logs_endpoint_status"] == 403
    assert ci["audit_job"]["gate_step_conclusion"] == "skipped"
    assert ci["audit_job"]["persist_step_conclusion"] == "skipped"


def test_reproduction_used_the_ci_exact_wrapper_path_and_model():
    repro = _load(REPRO_JSON)
    faithful = repro["reproduction_runs"]["faithful_ci"]
    assert faithful["log_path"] == (
        f"results/product/orchestration/CYCLE_{RUN_ID}"
        "_audit_step_reproduction.log")
    assert faithful["executed_wrapper"] == "origin_main_copy"
    assert faithful["wrapper_reported_rc"] == 1
    assert faithful["attempts"] == 1
    assert faithful["max_attempts"] == 8
    assert faithful["error_annotations_in_log"] == 0
    assert faithful["elapsed_seconds"] == 16.0
    assert faithful["selected_model"] == "opencode/nemotron-3.5-lightning-free"
    # The audit job exports no LEX_MODEL_SLOT, so the wrapper hashes
    # GITHUB_RUN_ID; recompute the selection from the committed pool.
    pool = (repro["model_selection_analysis"]["pool_provenance"]
            ["pool"])
    assert pool, "model pool provenance must be recorded"
    digest = hashlib.sha256(RESUMED.encode()).hexdigest()[:8]
    assert faithful["model_selection_key"] == RESUMED
    assert faithful["selected_model"] == pool[int(digest, 16) % len(pool)]
    # The error must be non-retryable under the wrapper's OWN patterns.
    cls = repro["error_line_classification"]
    assert cls["origin_main_copy"]["would_retry"] is False
    assert cls["origin_main_copy"]["NETWORK_RE"]["matched"] is False
    assert cls["origin_main_copy"]["AUTH_RE"]["matched"] is False
    # Both wrapper copies exit 1 with no annotation path.
    for variant in repro["wrapper_source"]["variants"]:
        assert variant["exit_1_has_annotation"] is False
    assert repro["wrapper_source"]["exit_1_is_annotated_in_either_copy"] is False


def test_reproduction_log_is_the_committed_evidence():
    log = REPRO_LOG.read_text(encoding="utf-8", errors="replace")
    assert "Free usage limit reached" in log
    assert "OpenCode failed without transient/auth signature (rc=1)" in log
    assert "LEX_OX_ATTEMPT=1/8" in log
    assert "slot=50168530808" in log
    assert "selected=opencode/nemotron-3.5-lightning-free" in log
    assert "::error::" not in log
    # Control: the same wrapper + model answers a trivial prompt (rc=0),
    # so the failure is workload-level, not a broken wrapper path.
    control = CONTROL_LOG.read_text(encoding="utf-8", errors="replace")
    assert "REPRO_MAIN_OK" in control
    assert "Free usage limit reached" not in control
    mimo = REPRO_LOG_MIMO.read_text(encoding="utf-8", errors="replace")
    assert "Free usage limit reached" in mimo


def test_reproduction_keeps_the_claim_ceiling():
    repro = _load(REPRO_JSON)
    inference = repro["inference"]
    assert inference["kind"] == "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION"
    assert inference["ci_job_logs_read"] is False
    assert "403" in inference["ci_logs_endpoint_status"]
    ceiling = repro["claim_ceiling"]
    assert "does NOT claim to have read the CI job logs" in ceiling
    assert "no acceptance, gate, product or serve claim" in ceiling
    scope = repro["scope"]
    assert scope["github_workflows_edited"] is False
    assert scope["gate_minted"] is False
    assert scope["run_labelled"] is False
    assert scope["frozen_artifacts_touched"] is False


# --- 3. dossier integration --------------------------------------------

def test_profile_is_registered_for_this_run():
    prof = ar.select_profile(RUN_ID)
    assert prof["mechanism_kind"] == "reproduced_audit_step"
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["run_id"] == RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 8
    assert prof["cycle_test"] == (
        "product/tests/test_cycle_50173304527.py")
    # Alias still resolves to the older profile.
    assert ar.select_profile(RESUMED)["mechanism_kind"] == (
        "unobserved_team_step")


def test_dossier_check_passes_and_fails_closed_on_tampering():
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RUN_ID))
    ok = ar.check_resumed_diagnosis()
    assert ok["status"] == "PASS", ok
    assert ok["detail"]["problems"] == []
    assert ok["detail"]["mechanism_kind"] == "reproduced_audit_step"
    assert any("audit_step_reproduction.json" in e for e in ok["evidence"])
    # Adversarial: a tampered reproduction (CI logs "read", broken signature)
    # must fail the check, not slide through.
    tampered = copy.deepcopy(_load(REPRO_JSON))
    tampered["inference"]["ci_job_logs_read"] = True
    tampered["signature_match"]["all_equal"] = False
    tmp = ORCH / f"CYCLE_{RUN_ID}_tampered_probe.json"
    tmp.write_text(json.dumps(tampered), encoding="utf-8")
    try:
        ar.PROFILE["audit_step_reproduction"] = tmp
        bad = ar.check_resumed_diagnosis()
        assert bad["status"] == "FAIL", bad
        problems = bad["detail"]["problems"]
        assert "reproduction_signature_match" in problems
        assert "reproduction_ci_logs_overclaim" in problems
    finally:
        ar.PROFILE["audit_step_reproduction"] = REPRO_JSON
        tmp.unlink(missing_ok=True)
        ar.PROFILE.clear()
        ar.PROFILE.update(ar.select_profile(RUN_ID))


def test_report_exists_and_states_no_gate_no_claim():
    assert REPORT.is_file(), "cycle report must be committed"
    text = REPORT.read_text(encoding="utf-8")
    assert "50173304527" in text
    assert "UNADJUDICATED" in text
    assert "Free usage limit reached" in text
    assert "ci_job_logs_read" in text or "logs endpoint" in text.lower()
