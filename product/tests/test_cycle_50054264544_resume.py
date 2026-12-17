"""Operational resume 50054264544: verify snapshot 50041980429 and repair audit-readiness.

The snapshot committed real v68 evidence (per-row rejection/incumbent before/after,
5-bundle histogram, 4 fresh offline bundles, a served slice) but the independent
audit agent's work quantum expired at 2700 s before a gate was written.  This
resume:

* diagnoses the stop from the committed public run/jobs + check-run annotations;
* preserves every historical artifact and report body (append-only addendum);
* regenerates the full-family probe under the executing run id because the
  snapshot's own probe was taken *before* its 5 fresh bundles were written;
* fixes state pointer hygiene (int executing run id, NEXT/DEFERRED/UNADJUDICATED);
* wires an audit-readiness dossier to the snapshot, not to a stale run.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import state_contract as sc  # noqa: E402

RUN_ID = "50054264544"
SNAPSHOT = "50041980429"
PREDECESSOR = "48906470695"
SNAPSHOT_HEAD = "1a49161dccc40a0e3206d0fd63c482613db0b62a"
PREDECESSOR_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{SNAPSHOT}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{SNAPSHOT}_resume_diagnosis.json"
FAMILY = ROOT / "results" / "product" / "counter_content_family"
STALE_FAMILY = FAMILY / f"CYCLE_{SNAPSHOT}.json"
FRESH_FAMILY = FAMILY / f"CYCLE_{RUN_ID}.json"
V68 = ROOT / "results" / "product" / "v68_rejection_incumbent"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{SNAPSHOT}.md"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
TEST_PATH = ROOT / "product" / "tests" / f"test_cycle_{RUN_ID}_resume.py"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_carries_public_quantum_annotations():
    raw = _load(RAW)
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == int(SNAPSHOT)
    assert raw["run"]["conclusion"] == "failure"
    names = {j["name"] for j in raw["jobs"]}
    assert {"team", "audit", "resilience", "integrate"} <= names
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    ann = raw["annotations"][str(audit["id"])]
    messages = [a["message"] for a in ann]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2838" in messages
    assert "Process completed with exit code 78." in messages
    assert any("snapshot and resume" in m for m in messages)


def test_audit_step_diagnosis_is_quantum_expiry_with_no_gate():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    mech = diag["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["logs_endpoint_status"] == 403
    assert mech["logs_available"] is False
    assert diag["observed_failure"]["source"] == "github_actions_check_run_annotations"
    assert diag["observed_failure"]["annotations_available"] is True
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["independent_audit_step_seconds"] == 2705.0
    assert diag["audit"]["gate_step"] == "skipped"
    assert diag["audit"]["persist_step"] == "skipped"
    assert diag["audit"]["gate_file_written"] is False
    assert diag["team"]["conclusion"] == "success"
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["team"]["producer_state_validation_step_conclusion"] == "success"
    assert diag["team"]["write_scope_step_conclusion"] == "success"
    assert diag["integrate"]["conclusion"] == "skipped"
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_shows_committed_delta_and_unadjudicated_status():
    diag = _load(RESUME_DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert diag["orchestration"]["mechanism"]["status"] == (
        "OBSERVED_QUANTUM_EXPIRED")
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 16
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert "results/product/v68_rejection_incumbent/CYCLE_50041980429.json" in (
        delta["changed_paths_sample"])
    assert "state/product.json" in delta["changed_paths_sample"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert "requirement 4" in adj["why_not_accepted"]


def test_fresh_family_probe_corrects_stale_snapshot_counts_without_changing_conclusion():
    stale = _load(STALE_FAMILY)
    fresh = _load(FRESH_FAMILY)
    # The historical snapshot artifact is preserved unmodified (pre-bundle tree).
    stale_tot = stale["fixed_path_family"]["totals"]
    assert (stale_tot["n_bundles"], stale_tot["n_decisions"],
            stale_tot["n_verified"], stale_tot["n_verified_defective"]) == (
        52, 5200, 64, 0)
    # Fresh probe under the executing run id sees the 5 fresh bundles.
    assert fresh["run_id"] == RUN_ID
    assert fresh["direction_version"] == 68
    tot = fresh["fixed_path_family"]["totals"]
    assert (tot["n_bundles"], tot["n_decisions"],
            tot["n_verified"], tot["n_verified_defective"]) == (57, 5700, 73, 0)
    assert all(v == 0 for v in tot["defect_histogram"].values())
    assert fresh["false_reject_count"] == 0
    assert fresh["confirmed_set"]["still_verified"] is True
    assert fresh["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert fresh["ordered_work_2_success_rule"]["met"] is True
    assert fresh["ordered_work_2_full_success_rule"]["met"] is True
    # Historical population is preserved and isolated from current-head defects.
    hist = fresh["historical_population"]["totals"]
    assert (hist["n_bundles"], hist["n_verified_defective"]) == (99, 75)
    assert hist["defect_histogram"] == {
        "D1_empty_evidence": 0,
        "D2_letterhead_zone": 44,
        "D3_markup_residue": 31,
        "D4_language_marker_mismatch": 7,
    }
    # Per-row: all four named defective rows flipped; sound row retained.
    ba = fresh["before_after"]["per_row"]
    assert ba["all_four_present"] is True
    assert ba["all_four_before_verified"] is True
    assert ba["all_four_after_unevidenced"] is True
    assert ba["false_reject_count"] == 0
    assert len(ba["downgrades"]) == 47
    assert ba["sound_row"]["decision_id"] == "bstger_SK.2023.49"
    assert ba["sound_row"]["still_verified"] is True
    # The five fresh bundle paths are the difference.
    old_paths = {b["path"] for b in stale["fixed_path_family"]["bundles"]}
    new_paths = {b["path"] for b in fresh["fixed_path_family"]["bundles"]}
    added = new_paths - old_paths
    assert added == {
        "results/product/offline_slice/20261217T114224Z/rent-default.bundle.json",
        "results/product/offline_slice/20261217T114225Z/corporate-criminal-liability.bundle.json",
        "results/product/offline_slice/20261217T114225Z/petty-theft-dismissal.bundle.json",
        "results/product/offline_slice/20261217T114226Z/business-judgment-rule.bundle.json",
        "results/product/server_slice/50041980429/served.bundle.json",
    }


def test_snapshot_named_row_and_histogram_artifacts_are_preserved():
    rows = _load(V68 / f"CYCLE_{SNAPSHOT}.json")
    assert rows["schema"] == "product-v68-p0-rejection-incumbent-per-row/1"
    hist = _load(V68 / f"CYCLE_{SNAPSHOT}_before_after_histogram.json")
    assert hist["schema"]
    diag = _load(V68 / f"CYCLE_{SNAPSHOT}_diagnosis.json")
    assert diag["schema"]
    # Both reports coexist; the snapshot report keeps its body plus addendum.
    snap_text = SNAPSHOT_REPORT.read_text(encoding="utf-8")
    assert "Correction addendum (operational resume run 50054264544" in snap_text
    assert "Full fixed-path family probe" in snap_text
    assert "52 bundles, 5200 decisions, 64 verified rows" in snap_text
    assert "57 bundles / 5700 decisions / 73 verified" in snap_text


def test_state_pointer_hygiene_and_fail_closed_posture():
    st = _load(STATE)
    assert st["current_cycle_run_id"] == int(RUN_ID)
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert st[flag] is False, flag
    assert st["continue_recommended"] is True
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    rec = st["next_recommendation"]
    assert "NEXT:" in rec
    assert "DEFERRED" in rec
    assert "UNADJUDICATED" in rec
    assert "40284658455" in rec
    block = st[f"cycle_{RUN_ID}_operational_resume"]
    assert int(block["run_id"]) == int(RUN_ID)
    assert int(block["resumed_snapshot"]["run_id"]) == int(SNAPSHOT)
    assert block["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert block["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR)
    assert block["resumed_snapshot"]["changed_files"] == 16
    assert block["ordinary_orchestration"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert block["ordinary_orchestration"]["gate_file_written"] is False
    assert "UNADJUDICATED" in block["adjudication"]
    assert block["accepted_pointer"]["accepted_run_id"] == "CYCLE_40284658455"
    assert block["posture"]["human_gate_ready"] is False
    assert block["validation_repairs"]["cycle_test_added"] is True
    assert block["validation_repairs"]["gate_minted"] is False
    history = {str(r["run_id"]): r for r in st["run_history"]}
    assert history[SNAPSHOT]["status"] == "COMMITTED_DELTA_NO_AUDIT"
    assert history[RUN_ID]["status"] == "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR"
    # Both halves of requirement 4 still verify for the accepted pointer.
    ev = sc.accepted_pointer_evidence(st, ROOT)
    assert ev["problems"] == []
    assert ev["gate_ok"] is True
    assert ev["accept_commit_present"] is True


def test_producer_wrote_no_auditor_namespace_and_minted_no_gate():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{SNAPSHOT}_GATE.json"
    report = ROOT / "reports" / "audit" / "product" / f"CYCLE_{SNAPSHOT}.md"
    assert gate.exists() is False
    assert report.exists() is False
    violations = sc.audit_artifact_violations([
        f"results/audit/product/CYCLE_{RUN_ID}_GATE.json",
        f"CYCLE_{SNAPSHOT}_GATE.json",
    ])
    assert len(violations) == 1
    # No producer-created gate under either run id in this resume.
    assert (ROOT / "results" / "audit" / "product"
            / f"CYCLE_{RUN_ID}_GATE.json").exists() is False


def test_audit_readiness_profile_and_full_dossier_target_the_snapshot():
    spec = importlib.util.spec_from_file_location(
        "audit_readiness_cycle", ROOT / "product" / "audit_readiness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key in (RUN_ID, SNAPSHOT):
        profile = module.select_profile(key)
        assert profile["resumed_run_id"] == SNAPSHOT
        assert profile["predecessor_run_id"] == PREDECESSOR
        assert Path(profile["raw"]).resolve() == RAW.resolve()
        assert Path(profile["resume_diag"]).resolve() == RESUME_DIAG.resolve()
        assert Path(profile["content_family"]).resolve() == FRESH_FAMILY.resolve()
        assert profile["changed_files"] == 16
        assert (ROOT / profile["cycle_test"]).is_file()
        assert (ROOT / profile["current_report"]).is_file()
        assert profile["content_family_expected"] == {
            "n_bundles": 57, "n_decisions": 5700, "n_verified": 73,
            "n_verified_defective": 0, "false_reject_count": 0,
        }
    assert DOSSIER.is_file(), "full audit-readiness dossier must be committed"
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == SNAPSHOT
    assert dossier["resumed_run"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert TEST_PATH.is_file()
    assert REPORT.is_file()
