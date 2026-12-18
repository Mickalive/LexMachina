"""Cycle 50207346275 - operational resume of audit-step failure on run 50207346275.

Pinned facts (see reports/product/CYCLE_50207346275.md):

1. Run 50207346275 (Core product dirV68 repair0) concluded failure. The team
   job SUCCEEDED end to end and persisted snapshot ff33524d
   ("product cycle 50207346275 repair 0",
   origin/cycle/core/product/50207346275/team) carrying the committed
   50203914755 operational-resume package (6 files over predecessor snapshot
   68344cbb). The independent-audit agent step then failed after 16.0 s with
   exit code 1 and only the generic annotation
   "Process completed with exit code 1."  No quantum-expiry, model-health,
   provider/auth or retry marker is observable.  Gate reader and audit-persist
   steps were skipped, no audit ref exists, integrate was skipped, resilience
   woke the supervisor.
2. CI job logs remain unread (logs endpoint HTTP 403): mechanism is UNOBSERVED.
   Computed from committed bytes against the committed local reproduction
   (INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION, never an observation of the CI
   log): wrapper exit-1 fall-through, slot-model selections and 16.0 s duration
   match.
3. This resume captures the public run/jobs snapshot, the diagnosis/signature
   artifacts, preserves the committed delta mapping, fresh-reverifies the v68
   content-family and abstention invariants from committed bytes, and registers
   a bounded audit-readiness profile for run 50207346275 (alias 50209752502).
   It makes no gate, no serve verdict and no acceptance claim.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50207346275"
PREDECESSOR = "50203914755"
EXECRUN = "50209752502"
SNAPSHOT_HEAD = "ff33524d7f010c8c0eab20f6d3fcec048305fbeb"
PREDECESSOR_HEAD = "68344cbb60496414ffad96401dc083d49fc19acd"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
SIGNATURE = ORCH / f"CYCLE_{RUN_ID}_audit_step_signature.json"
CONTENT_FAMILY = ROOT / "results" / "product" / "counter_content_family" / f"CYCLE_{EXECRUN}.json"
ABSTENTION = ROOT / "results" / "product" / "abstention_invariant" / f"CYCLE_{EXECRUN}.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
PREDECESSOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 1. the orchestration failure, observed
# --------------------------------------------------------------------------- #

def test_raw_snapshot_captures_team_success_audit_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert team_steps["Validate active MVP producer state"]["conclusion"] == "success"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    anns = []
    for entries in raw["annotations"].values():
        anns.extend(entries)
    msgs = [a["message"] for a in anns]
    assert any("exit code 1" in m.lower() for m in msgs)
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    assert not any("LEX_NO_HEALTHY_FREE_TOOL_MODEL" in m for m in msgs)
    assert not any("LEX_ZERO_DELTA_REPAIR" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_audit_step_diagnosis_is_unobserved_no_gate():
    diag = _load(STEP_DIAG)
    assert diag["schema"] == "product-audit-step-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert diag["team"]["conclusion"] == "success"
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["audit"]["conclusion"] == "failure"
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["gate_file_written"] is False
    assert diag["audit"]["gate_step"] == "skipped"
    assert diag["audit"]["persist_step"] == "skipped"
    mech = diag["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    assert mech["logs_endpoint_status"] == 403
    assert diag["observed_failure"]["messages"] == ["Process completed with exit code 1."]
    adj = diag["adjudication"]
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["team_work_preserved"] is True


def test_resume_diagnosis_is_unadjudicated_no_gate():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    assert mech["logs_endpoint_status"] == 403
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


def test_committed_delta_mapping_is_explicit():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 6
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert "product/audit_readiness.py" in delta["changed_paths_sample"]
    assert "state/product.json" in delta["changed_paths_sample"]
    assert "reports/product/CYCLE_50203914755.md" in delta["changed_paths_sample"]
    # the package inside is 50203914755 while the commit names 50207346275; mapping recorded
    assert "50203914755" in delta["meaning"] and "50207346275" in delta["meaning"]


def test_signature_artifact_computes_wrapper_slots_and_duration():
    sig = _load(SIGNATURE)
    assert sig["schema"] == "product-audit-step-signature/1"
    assert sig["run_id"] == RUN_ID
    assert sig["raw_snapshot"] == f"results/product/orchestration/CYCLE_{RUN_ID}_run_jobs_raw.json"
    assert sig["formula_validation"]["status"] == "REPRODUCED"
    wrapper = sig["wrapper_at_run_head"]
    assert wrapper["exit_1_has_annotation"] is False
    assert wrapper["fallthrough"]["line"] == 248
    assert any(p["exit_code"] == 75 and p["annotation_in_preceding_window"] is False
               for p in wrapper["exit_paths"])
    slots = sig["slot_selections"]
    assert slots["audit_job_key"]["slot"] == RUN_ID
    assert slots["audit_job_key"]["model"]
    assert slots["team_job_key"]["slot"] == f"core:product:v68:{RUN_ID}"
    assert slots["team_job_key"]["model"]
    contract = sig["workflow_slot_contract"]
    assert contract["audit_step_exports_slot"] is False
    assert contract["team_step_exports_slot"] is True
    ann = sig["annotation_signature"]
    assert ann["exit_codes"] == [1]
    assert not ann.get("lex_markers_in_annotations")
    assert sig["duration_match"]["this_run_ci_step_seconds"] == 16.0
    assert sig["duration_match"]["local_reproduction_seconds"] == 16.0
    assert sig["inference"]["kind"] == "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION"
    cross = sig["committed_reproduction_cross_check"]
    assert cross["ci_job_logs_read"] is False
    assert cross["ci_logs_endpoint_status"] == 403
    assert cross["quota_error_against_wrapper_patterns"]["NETWORK_RE"]["matched"] is False
    assert cross["quota_error_against_wrapper_patterns"]["AUTH_RE"]["matched"] is False


# --------------------------------------------------------------------------- #
# 2. preserved predecessor evidence and fresh v68 re-verification
# --------------------------------------------------------------------------- #

def test_predecessor_report_and_diagnosis_preserved():
    assert PREDECESSOR_REPORT.is_file()
    pred = _load(ORCH / f"CYCLE_{PREDECESSOR}_resume_diagnosis.json")
    assert pred["adjudication"]["status"] == "UNADJUDICATED"
    assert pred["adjudication"]["product_defect"] is False
    assert pred["orchestration"]["mechanism"]["status"] == "UNOBSERVED"


def test_predecessor_audit_ready_dossier_still_readable():
    dossier = _load(ROOT / "results/product/audit_readiness/CYCLE_50191816347_audit_readiness.json")
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []


def test_fresh_content_family_reverification():
    cf = _load(CONTENT_FAMILY)
    family = cf["fixed_path_family"]
    totals = family["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert totals["defect_histogram"] == {
        "D1_empty_evidence": 0,
        "D2_letterhead_zone": 0,
        "D3_markup_residue": 0,
        "D4_language_marker_mismatch": 0,
    }
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
    assert cf["frozen_predicate_provenance"] is not None


def test_fresh_abstention_invariant_reverification():
    ab = _load(ABSTENTION)
    assert ab["schema"] == "product-abstention-invariant-scan/2"
    totals = ab["totals"]
    assert totals["n_bundles_scanned"] == 157
    assert totals["n_post_filter_bundles"] == 58
    assert ab["post_filter_verified_defective"] == []
    assert ab["post_filter_abstained_verified_defective"] == []
    assert len(ab["pre_filter_residue"]) == 75
    relations = ab["set_relations"]
    assert relations["content_violating_post_filter"] == []
    assert relations["abstention_violating_not_pinned"] == []
    assert relations["abstention_pinned_not_violating"] == []
    assert relations["abstained_sound_pinned_not_found"] == []
    assert any("bstger_SK.2023.49" in str(n)
               for n in (ab.get("abstained_sound_retained") or []))


# --------------------------------------------------------------------------- #
# 3. audit-readiness profile registered and bounded
# --------------------------------------------------------------------------- #

def test_profile_registered_and_fail_closed():
    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert profile["mechanism_kind"] == "signature_audit_step"
    assert profile["failed_job"] == "audit"
    assert profile["delta_kind"] == "committed"
    assert profile["exit_code"] == 1
    assert profile["quantum_seconds"] is None
    assert profile["changed_files"] == 6
    assert profile["content_family"].name == f"CYCLE_{EXECRUN}.json"
    assert profile["content_family"].is_file()
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    assert Path(profile["audit_step_signature"]).is_file()
    assert Path(profile["abstention_invariant_artifact"]).is_file()
    # executing run alias resolves to this same profile
    alias = ar.select_profile(EXECRUN)
    assert alias["resumed_run_id"] == RUN_ID
    assert alias["predecessor_run_id"] == PREDECESSOR
    # fail-closed for unknown run
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover
        raise AssertionError("unknown run id must not inherit a profile")


def test_audit_readiness_profile_core_checks_pass():
    ar.PROFILE = ar.select_profile(RUN_ID)
    for name in ("check_state_contract", "check_posture", "check_resumed_diagnosis",
                 "check_abstention_invariant", "check_claim_artifacts"):
        r = getattr(ar, name)()
        assert r["status"] == "PASS", (name, r)


# --------------------------------------------------------------------------- #
# 4. state + scope honesty
# --------------------------------------------------------------------------- #

def test_state_block_records_unadjudicated_no_posture_change():
    state = _load(STATE)
    block = state["cycle_50207346275_operational_resume"]
    assert block["adjudication"] == "UNADJUDICATED"
    assert block["product_defect"] is False
    assert block["mechanism"]["status"] == "UNOBSERVED"
    assert block["mechanism"]["failed_job"] == "audit"
    assert block["mechanism"]["exit_code"] == 1
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    # no posture change
    assert state["continue_recommended"] is True
    assert state.get("human_gate_ready") is False
    assert state.get("machine_gate_ready") is False
    assert state.get("packet_admitted") is False
    assert state.get("ready_for_owner_session") is False


def test_no_audit_namespace_files_written_by_this_producer():
    audit_results = list((ROOT / "results" / "audit" / "product").glob(f"*{RUN_ID}*"))
    audit_reports = list((ROOT / "reports" / "audit" / "product").glob(f"*{RUN_ID}*"))
    assert audit_results == []
    assert audit_reports == []


def test_report_claim_ceiling_is_non_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    lower = text.lower()
    assert "unadjudicated" in lower
    assert "unobserved" in lower
    assert "no acceptance" in lower or "no gate" in lower
    assert "human-gate readiness" in lower or "human gate readiness" in lower
    for forbidden in ["ready_for_owner_session=true", "human_gate_ready=true", "serve_recommendation: allow"]:
        assert forbidden.lower() not in lower
