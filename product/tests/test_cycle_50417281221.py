"""Audit-ready pin for the operational resume of run 50416648708 (exec 50417281221).

Run 50416648708 was dispatched as a repair round over the already audit-ready
snapshot 50413625675 (commit ``38a59913``).  Its producer lane-cycle step
failed after 182.0 s with exit code 67 and the explicit public check-run
annotation ``LEX_ZERO_DELTA_REPAIR``: the workflow's zero-delta guard fired
because the producer found nothing to do (HEAD unchanged, clean worktree).
This is an OBSERVED control-plane outcome, NOT a product, evidence or
human-gate defect.  The always-run persist step published the unchanged tree,
so the team ref carries ZERO durable delta; state validation, write scope,
audit and integrate were skipped, and no audit ref, gate or accept commit
exists -> UNADJUDICATED.

No product deliverable changed.  The deliverable remains the audit-ready
50404982698 snapshot whose committed audit-readiness dossier is PASS (10/10)
and whose served slice / content family / abstention scan are preserved
byte-for-byte.  This cycle ADDS: a committed public run/jobs snapshot, an
observed-zero-delta resume diagnosis (via an additive, flag-gated promotion of
the shared classifier), an accurate audit-fast-fail record, fresh full-family /
abstention / served-slice / progressive-smoke re-verification, a fail-closed
state disclosure and an audit-readiness profile.

No gate is minted, no run is accepted or rejected, no frozen rubric, threshold,
bar or verdict contract is read or edited, and ``results/audit/**`` /
``reports/audit/**`` are never written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_readiness as ar                  # noqa: E402
from product import audit_step_diagnosis as asd            # noqa: E402
from product import resume_snapshot_diagnosis as rsd       # noqa: E402

RUN_ID = "50417281221"            # executing (resume) run
RESUMED_RUN_ID = "50416648708"    # failed producer snapshot (zero durable delta)
PREDECESSOR_RUN_ID = "50413625675"
DELIVERABLE_RUN_ID = "50404982698"

SNAPSHOT_HEAD = "38a5991313cc107b83df98be8b868482fb885528"
DISPATCH_HEAD = "7bbe7588aeccc79b8cb870ae1c4de1cf2a058d96"

RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
FAST_FAIL = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_fast_fail.json"
# The actual deliverable is the 50404982698 snapshot (unchanged by this resume).
DELIVERABLE_DOSSIER = RESULTS / "audit_readiness" / f"CYCLE_{DELIVERABLE_RUN_ID}_audit_readiness.json"
DELIVERABLE_REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{DELIVERABLE_RUN_ID}.md"
FRESH_PROBE = RESULTS / "counter_content_family" / f"CYCLE_{RUN_ID}.json"
FRESH_ABST = RESULTS / "abstention_invariant" / f"CYCLE_{RUN_ID}.json"
FRESH_SERVED = RESULTS / "server_slice" / RUN_ID / "summary.json"
FRESH_SMOKE = RESULTS / "progressive_smoke" / f"CYCLE_{RUN_ID}_progressive_smoke.json"
STATE = REPO_ROOT / "state" / "product.json"
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_diagnosis_records_observed_zero_delta_without_cause() -> None:
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert str(diag["run_id"]) == RESUMED_RUN_ID
    assert str(diag["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 182.0
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_ran"] is False
    assert team["write_scope_step_ran"] is False
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 67
    assert mech["annotations_available"] is True
    assert "LEX_ZERO_DELTA_REPAIR" in mech["annotation_messages"]
    # no invented log-level cause: logs are 403, no provider/auth/token claim
    assert mech["logs_available"] is False
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == SNAPSHOT_HEAD
    assert delta["changed_files"] == 0
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False


def test_raw_snapshot_matches_diagnosis() -> None:
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RESUMED_RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == DISPATCH_HEAD
    assert raw["logs_endpoint_status"] == 403
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert "Process completed with exit code 67." in msgs
    assert "LEX_ZERO_DELTA_REPAIR" in msgs
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs)
    # default classify stays UNOBSERVED; promotion is opt-in
    d = asd.classify(raw)
    assert d["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert d["mechanism"]["status"] == "UNOBSERVED"
    assert d["audit"]["gate_file_written"] is False


def test_zero_delta_promotion_is_additive_and_flag_gated() -> None:
    raw = _load(RAW)
    base = asd.classify(raw)
    assert base["mechanism"]["status"] == "UNOBSERVED"
    promoted = rsd.promote_zero_delta(base, raw)
    assert promoted["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    # classification and every other block are untouched
    assert promoted["classification"] == base["classification"]
    assert promoted["team"] == base["team"]
    assert promoted["audit"] == base["audit"]
    # promotion is a no-op without the explicit rc-67 marker
    no_marker = json.loads(json.dumps(raw))
    no_marker["annotations"] = {}
    assert rsd.promote_zero_delta(base, no_marker) == base


def test_fast_fail_record_is_consistent() -> None:
    ff = _load(FAST_FAIL)
    assert ff["schema"] == "product-audit-fast-fail/1"
    assert str(ff["run_id"]) == RESUMED_RUN_ID
    assert ff["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert ff["fast_fail"] is False
    assert ff["exit_code"] == 67
    assert ff["gate_file_written"] is False
    assert ff["integration"]["conclusion"] == "skipped"
    # claim names the TEAM job, not a fabricated audit-step death
    assert "TEAM job" in ff["claim"]
    assert "LEX_ZERO_DELTA_REPAIR" in ff["claim"]
    assert "not a product defect" in ff["claim"]


def test_deliverable_snapshot_remains_audit_ready() -> None:
    dossier = _load(DELIVERABLE_DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    ids = {c["id"] for c in dossier["checks"]}
    assert {"state_contract", "posture", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"}.issubset(ids)
    served = _load(RESULTS / "server_slice" / DELIVERABLE_RUN_ID / "summary.json")
    assert served["verdict"] == "PASS"
    assert all(c.get("status") == "PASS" for c in served.get("checks", []))
    assert DELIVERABLE_REPORT.is_file()


def test_fresh_probes_are_clean() -> None:
    probe = _load(FRESH_PROBE)
    fp = probe["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 72
    assert fp["n_decisions"] == 7200
    assert fp["n_verified"] == 78
    assert fp["n_verified_defective"] == 0
    assert fp["defect_histogram"] == {
        "D1_empty_evidence": 0, "D2_letterhead_zone": 0,
        "D3_markup_residue": 0, "D4_language_marker_mismatch": 0}
    assert probe["false_reject_count"] == 0
    assert (probe["ordered_work_2_success_rule"] or {}).get("met") is True
    served = _load(FRESH_SERVED)
    assert served["verdict"] == "PASS"
    assert all(c.get("status") == "PASS" for c in served.get("checks", []))
    abst = _load(FRESH_ABST)
    assert abst["totals"]["n_post_filter_verified_defective"] == 0
    assert abst["totals"]["n_post_filter_abstained_verified_defective"] == 0
    smoke = _load(FRESH_SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"]


def test_state_block_and_posture_are_fail_closed() -> None:
    state = _load(STATE)
    assert str(state["direction_version"]) == "68"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "ready_for_owner_session", "packet_admitted",
                 "owner_decision_required"):
        assert state.get(flag) in (None, False)
    assert str(state.get("current_cycle_run_id", "")) >= RUN_ID
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["run_id"] == RUN_ID
    assert block["resumed_run_id"] == RESUMED_RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert block["direction_version"] == 68
    fo = block["orchestration_failure_of_record"]
    assert fo["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert fo["mechanism"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert fo["exit_code"] == 67
    assert fo["gate_file_written"] is False
    assert fo["audit_ref_present"] is False
    assert block["adjudication"]["product_defect"] is False
    assert block["adjudication"]["verdict_written"] is False
    assert block["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert block["durable_delta"]["changed_files"] == 0
    assert block["deliverable"]["snapshot_run_id"] == DELIVERABLE_RUN_ID
    assert block["deliverable"]["audit_readiness_overall_status"] == "PASS"


def test_no_producer_minted_audit_gate() -> None:
    for rid in (RUN_ID, RESUMED_RUN_ID):
        gate = REPO_ROOT / "results" / "audit" / "product" / f"CYCLE_{rid}_GATE.json"
        assert not gate.exists()
        report = REPO_ROOT / "reports" / "audit" / "product" / f"CYCLE_{rid}.md"
        assert not report.exists()


def test_audit_readiness_profile_resolves() -> None:
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed_zero_delta"
    assert prof["delta_kind"] == "zero"
    assert prof["exit_code"] == 67
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
