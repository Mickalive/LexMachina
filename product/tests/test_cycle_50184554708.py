"""Cycle 50184554708 - operational resume of persisted producer snapshot 50181613221.

Pinned facts (see reports/product/CYCLE_50184554708.md):

1. Run 50181613221's TEAM job SUCCEEDED end to end (lane cycle 828 s,
   producer state validation and lane write scope both green, always-run
   persist published the committed 10-file delta 7f9f2d7e over 0efd1253) and
   the snapshot completed its own report, state block and dossier.  The
   AUDIT job's "Independent audit" agent step then failed after 16.0 s with
   exit code 1 and exactly one generic annotation; the gate reader and audit
   persist steps were skipped, no audit ref exists, integrate was skipped,
   and the run is UNADJUDICATED.  CI job logs remain unread (endpoint 403),
   so the mechanism status stays UNOBSERVED.
2. This resume captures the public run/jobs snapshot for 50181613221,
   classifies the audit-step failure, computes the wrapper exit path, the
   slot model each job hashed and the duration match from committed bytes
   (INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION, never an observation of the
   CI log), registers audit-readiness profile 50184554708 and re-verifies
   the v68 rejection/incumbent deliverable.
3. No gate is minted, no audit-namespace path written, no frozen artifact
   edited, and no acceptance/serve/human-gate claim is made.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50184554708"
RESUMED = "50181613221"
PREDECESSOR = "50173304527"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
SIGNATURE = ORCH / f"CYCLE_{RESUMED}_audit_step_signature.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
REPORT_OLD = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
DOSSIER_OLD = (ROOT / "results" / "product" / "audit_readiness"
               / f"CYCLE_{RESUMED}_audit_readiness.json")
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_50155721607.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_captures_team_success_and_audit_step_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert team_steps["Validate active MVP producer state"]["conclusion"] == "success"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert msgs == ["Process completed with exit code 1."]
    assert not any("LEX_" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_audit_step_diagnosis_observes_no_quantum_no_gate():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["independent_audit_step_seconds"] == 16.0
    assert diag["audit"]["gate_step"] == "skipped"
    assert diag["audit"]["persist_step"] == "skipped"
    assert diag["audit"]["gate_file_written"] is False
    mech = diag["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["exit_code"] == 1
    assert mech["logs_endpoint_status"] == 403
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_records_committed_delta():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 10
    assert delta["snapshot_head"].startswith("7f9f2d7e")
    assert delta["predecessor_head"].startswith("0efd1253")
    for needle in ("product/audit_readiness.py",
                   "product/tests/test_cycle_50181613221.py",
                   "state/product.json"):
        assert any(needle in p for p in delta["changed_paths_sample"]), needle
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_audit_step_signature_computes_exit_path_and_slot_models():
    sig = _load(SIGNATURE)
    assert sig["schema"] == "product-audit-step-signature/1"
    assert str(sig["run_id"]) == RESUMED
    wrapper = sig["wrapper_at_run_head"]
    assert wrapper["available"] is True
    assert wrapper["exit_1_has_annotation"] is False
    assert wrapper["fallthrough"]["line"] == 248
    contract = sig["workflow_slot_contract"]
    assert contract["audit_step_exports_slot"] is False
    assert contract["audit_slot_key"] == RESUMED
    assert contract["team_slot_key"] == f"core:product:v68:{RESUMED}"
    formula = sig["formula_validation"]
    assert formula["status"] == "REPRODUCED"
    assert formula["recorded_index"] == formula["computed_index"] == 1
    slots = sig["slot_selections"]
    assert slots["audit_job_key"]["model"] == "opencode/mimo-v2.6-flash-free"
    assert slots["audit_job_key"]["index"] == 0
    assert slots["team_job_key"]["model"] == "opencode/deepseek-v4.1-flash-free"
    assert slots["team_job_key"]["index"] == 3
    ann = sig["annotation_signature"]
    assert ann["exit_codes"] == [1]
    assert ann["lex_markers_in_annotations"] == []
    assert ann["auth_or_rotation_branch_annotated"] is False
    assert ann["transient_retry_branch_annotated"] is False
    assert ann["quantum_branch_annotated"] is False
    dur = sig["duration_match"]
    assert dur["this_run_ci_step_seconds"] == 16.0
    assert dur["local_reproduction_seconds"] == 16.0
    xcheck = sig["committed_reproduction_cross_check"]
    assert xcheck["ci_job_logs_read"] is False
    assert xcheck["ci_logs_endpoint_status"] == 403
    assert xcheck["quota_error_against_wrapper_patterns"]["would_retry"] is False
    inference = sig["inference"]
    assert inference["kind"] == "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION"
    assert "CI error line" in " ".join(inference["not_observed"])


def test_profile_is_registered_for_this_run():
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "signature_audit_step"
    assert prof["failed_job"] == "audit"
    assert prof["quantum_seconds"] is None
    assert prof["exit_code"] == 1
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 10
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert (ROOT / prof["cycle_test"]).is_file()
    assert Path(prof["audit_step_signature"]).is_file()
    # The resumed snapshot keeps its own profile for the 50173304527 diagnosis.
    old = ar.select_profile(RESUMED)
    assert old["resumed_run_id"] == PREDECESSOR
    assert old["mechanism_kind"] == "observed"
    assert old["quantum_seconds"] == 2700


def test_snapshot_report_and_state_blocks_exist():
    assert REPORT_OLD.is_file()
    old_text = REPORT_OLD.read_text(encoding="utf-8")
    for needle in ("50181613221", "UNADJUDICATED", "Free usage limit reached",
                   "ci_job_logs_read"):
        assert needle in old_text, needle
    assert REPORT.is_file()
    new_text = REPORT.read_text(encoding="utf-8")
    for needle in ("50184554708", "50181613221",
                   "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                   "UNOBSERVED", "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION",
                   "no gate", "no serve verdict",
                   "UNADJUDICATED", "CYCLE_40284658455", "7be4480e"):
        assert needle.lower() in new_text.lower(), needle
    state = _load(STATE)
    assert "cycle_50181613221_operational_resume" in state
    assert "cycle_50184554708_operational_resume" in state
    assert state["direction_version"] == 68
    assert state["cycle_status"] != "INITIALIZED"
    # POINTER-PIN AMENDMENT (product cycle 50191816347), following the
    # amendment recorded in ``test_cycle_40263666190_resume.py``: later cycles
    # legitimately advance ``current_cycle_run_id`` past this cycle's era, so
    # pinning it to 50184554708 breaks the moment the next operational resume
    # writes its own state (the exact failure this amendment exists for).
    # What survives is stronger: the pointer must never REGRESS below this
    # cycle's executing run, and every other assertion below still pins this
    # cycle's block and the fail-closed posture verbatim.
    assert state["current_cycle_run_id"] >= int(RUN_ID), (
        "current_cycle_run_id regressed below this cycle's executing run",
        state["current_cycle_run_id"], RUN_ID)
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    block = state["cycle_50184554708_operational_resume"]
    assert block["mechanism"]["status"] == "UNOBSERVED"
    assert block["signature_computation"]["ci_job_logs_read"] is False
    assert block["validation_repairs"]["gate_minted"] is False
    assert block["validation_repairs"]["audit_namespace_written"] is False


def test_snapshot_dossier_passes():
    dossier = _load(DOSSIER_OLD)
    assert dossier["run_id"] == RESUMED
    assert dossier["resumed_run_id"] == PREDECESSOR
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []


def test_current_dossier_is_bounded_and_independent_checks_pass():
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == RESUMED
    assert dossier["predecessor_run_id"] == PREDECESSOR
    assert dossier["direction_version"] == 68
    assert dossier["resumed_run"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "UNOBSERVED"
    assert dossier["resumed_run"]["failed_job"] == "audit"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    # The dossier generator runs this very cycle test; asserting its own
    # overall verdict here would be circular (the generator's check_cycle_test
    # proves this test is green). Pin the independent checks instead.
    by_id = {c["id"]: c["status"] for c in dossier["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "progressive_smoke",
                "mvp_core_tests", "audit_namespace"):
        assert by_id.get(cid) == "PASS", cid
    assert dossier["budget"]["budget_ok"] is True


def test_v68_deliverable_pins_unchanged():
    cf = _load(CONTENT_FAMILY)
    fp = cf["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 58
    assert fp["n_decisions"] == 5800
    assert fp["n_verified"] == 76
    assert fp["n_verified_defective"] == 0
    assert all(v == 0 for v in fp["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"]
    assert cf["ordered_work_2_success_rule"]["met"] is True


def test_no_gate_minted_for_resumed_or_current_run():
    for run_id in (RESUMED, RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run_id}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run_id}.md").exists()
