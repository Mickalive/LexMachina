"""Operational resume 50096781094: verify snapshot 50082822654 and keep audit-ready.

Run 50082822654 persisted a real 9-file producer delta (fresh orchestration
diagnosis artifacts, family probe, audit-readiness profile/dossier, cycle test,
report and state hygiene) but its independent-audit agent hit the 2700 s work
quantum (LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2487, exit 78) after 2705 s
before writing a gate, so audit/integrate produced no audit half.  This resume:

* diagnoses the stop from the fresh public run/jobs snapshot and check-run
  annotations;
* preserves every historical artifact (append-only; nothing overwritten);
* re-verifies the shipped v68 rejection/incumbent deliverable with the
  product's own probe and offline-slice verifier under this run id (writing the
  offline slice to a scratch directory so the measured fixed-path family does
  not grow);
* keeps state pointer hygiene fail-closed and wires a bounded audit-readiness
  dossier to the snapshot, not to a stale run.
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

RUN_ID = "50096781094"
SNAPSHOT = "50082822654"
SNAPSHOT_PREDECESSOR = "50068001072"
SNAPSHOT_HEAD = "bfdce758c50fedd7a665285e0fbdd134b471f286"
SNAPSHOT_PREDECESSOR_HEAD = "5a7b3aa3ef78ba1964687d9381bd4e5d351f31cd"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{SNAPSHOT}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{SNAPSHOT}_resume_diagnosis.json"
FAMILY = ROOT / "results" / "product" / "counter_content_family"
V68 = ROOT / "results" / "product" / "v68_rejection_incumbent"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{SNAPSHOT}.md"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
TEST_PATH = ROOT / "product" / "tests" / f"test_cycle_{RUN_ID}_resume.py"
FRESH_FAMILY = FAMILY / f"CYCLE_{RUN_ID}.json"
PRIOR_FAMILY = FAMILY / f"CYCLE_{SNAPSHOT}.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_public_snapshot_shows_audit_quantum_expiry_for_snapshot():
    raw = _load(RAW)
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == int(SNAPSHOT)
    assert raw["run"]["conclusion"] == "failure"
    names = {j["name"] for j in raw["jobs"]}
    assert {"team", "audit", "resilience", "integrate"} <= names
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    assert team["conclusion"] == "success"
    assert audit["conclusion"] == "failure"
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    asteps = {s["name"]: s["conclusion"] for s in audit["steps"]}
    assert asteps["Independent audit"] == "failure"
    assert asteps["Enforce audit scope and read gate"] == "skipped"
    assert asteps["Persist audit snapshot"] == "skipped"
    messages = [a["message"] for a in raw["annotations"][str(audit["id"])]]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2487" in messages
    assert "Process completed with exit code 78." in messages
    assert any("snapshot and resume" in m for m in messages)


def test_audit_step_diagnosis_is_quantum_expiry_with_no_gate():
    diag = _load(AUDIT_DIAG)
    assert diag["schema"] == "product-audit-step-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT
    assert diag["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = diag["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["logs_endpoint_status"] == 403
    assert mech["logs_available"] is False
    assert "pid=2487" in mech["claim"]
    assert diag["observed_failure"]["source"] == (
        "github_actions_check_run_annotations")
    assert diag["observed_failure"]["annotations_available"] is True
    assert diag["audit"]["failed_step"] == "Independent audit"
    assert diag["audit"]["independent_audit_step_seconds"] == 2705.0
    assert diag["audit"]["gate_step"] == "skipped"
    assert diag["audit"]["persist_step"] == "skipped"
    assert diag["audit"]["gate_file_written"] is False
    assert diag["team"]["conclusion"] == "success"
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["integrate"]["conclusion"] == "skipped"
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["verdict_written"] is False


def test_resume_diagnosis_shows_committed_delta_and_unadjudicated_status():
    diag = _load(RESUME_DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT
    assert diag["predecessor_run_id"] == SNAPSHOT_PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert diag["orchestration"]["mechanism"]["status"] == (
        "OBSERVED_QUANTUM_EXPIRED")
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 9
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == SNAPSHOT_PREDECESSOR_HEAD
    assert "state/product.json" in delta["changed_paths_sample"]
    assert ("results/product/audit_readiness/"
            "CYCLE_50082822654_audit_readiness.json") in (
        delta["changed_paths_sample"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert "requirement 4" in adj["why_not_accepted"]


def test_fresh_family_probe_confirms_v68_success_rule_without_overwriting_history():
    fresh = _load(FRESH_FAMILY)
    prior = _load(PRIOR_FAMILY)
    # Prior snapshot artifact stays verbatim and pinned.
    prior_tot = prior["fixed_path_family"]["totals"]
    assert (prior_tot["n_bundles"], prior_tot["n_decisions"],
            prior_tot["n_verified"], prior_tot["n_verified_defective"]) == (
        58, 5800, 76, 0)
    assert prior["run_id"] == SNAPSHOT
    # Fresh probe under this run id reproduces the same family because the
    # offline-slice verification wrote to a scratch path, not the tracked tree.
    assert fresh["run_id"] == RUN_ID
    assert fresh["direction_version"] == 68
    tot = fresh["fixed_path_family"]["totals"]
    assert (tot["n_bundles"], tot["n_decisions"],
            tot["n_verified"], tot["n_verified_defective"]) == (58, 5800, 76, 0)
    assert tot["defect_histogram"] == {
        "D1_empty_evidence": 0,
        "D2_letterhead_zone": 0,
        "D3_markup_residue": 0,
        "D4_language_marker_mismatch": 0,
    }
    assert fresh["false_reject_count"] == 0
    assert fresh["confirmed_set"]["still_verified"] is True
    assert fresh["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert fresh["ordered_work_2_success_rule"]["met"] is True
    full = fresh["ordered_work_2_full_success_rule"]
    assert full["met"] is True
    assert full["guarded_arm_yield_not_decreased"] is True
    assert full["packet_v3_bytes_unchanged"] is True
    # Historical defects are preserved and isolated from current-head defects.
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
    assert len(ba["downgrades"]) == 48
    assert ba["sound_row"]["decision_id"] == "bstger_SK.2023.49"
    assert ba["sound_row"]["still_verified"] is True


def test_snapshot_and_resumed_artifacts_are_preserved():
    rows = _load(V68 / "CYCLE_50041980429.json")
    assert rows["schema"] == "product-v68-p0-rejection-incumbent-per-row/1"
    hist = _load(V68 / "CYCLE_50041980429_before_after_histogram.json")
    assert hist["schema"]
    diag = _load(V68 / "CYCLE_50041980429_diagnosis.json")
    assert diag["schema"]
    prior = _load(DOSSIER.parent / f"CYCLE_{SNAPSHOT}_audit_readiness.json")
    assert prior["schema"] == "product-audit-readiness/1"
    assert prior["run_id"] == SNAPSHOT
    earlier = _load(DOSSIER.parent / f"CYCLE_{SNAPSHOT_PREDECESSOR}_audit_readiness.json")
    assert earlier["run_id"] == SNAPSHOT_PREDECESSOR
    snap_text = SNAPSHOT_REPORT.read_text(encoding="utf-8")
    assert "content_family_probe.py --run-id 50082822654" in snap_text
    assert "58 bundles / 5800 decisions / 76 verified" in snap_text
    for rid in (SNAPSHOT_PREDECESSOR, SNAPSHOT):
        for name in (f"CYCLE_{rid}_run_jobs_raw.json",
                     f"CYCLE_{rid}_audit_step_diagnosis.json",
                     f"CYCLE_{rid}_resume_diagnosis.json"):
            assert (ORCH / name).is_file(), name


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
    assert int(block["resumed_snapshot"]["predecessor_run_id"]) == (
        int(SNAPSHOT_PREDECESSOR))
    assert block["resumed_snapshot"]["changed_files"] == 9
    assert block["ordinary_orchestration"]["mechanism"] == (
        "OBSERVED_QUANTUM_EXPIRED")
    assert "pid=2487" in block["ordinary_orchestration"]["quantum_message"]
    assert block["ordinary_orchestration"]["gate_file_written"] is False
    assert "UNADJUDICATED" in block["adjudication"]
    assert block["posture"]["human_gate_ready"] is False
    assert block["validation_repairs"]["gate_minted"] is False
    history = {str(r["run_id"]): r for r in st["run_history"]}
    assert history[SNAPSHOT]["status"] == (
        "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR")
    assert history[RUN_ID]["status"] == "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR"
    ev = sc.accepted_pointer_evidence(st, ROOT)
    assert ev["problems"] == []
    assert ev["gate_ok"] is True
    assert ev["accept_commit_present"] is True


def test_producer_wrote_no_auditor_namespace_and_minted_no_gate():
    for rid in (SNAPSHOT, RUN_ID):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{rid}_GATE.json"
        report = ROOT / "reports" / "audit" / "product" / f"CYCLE_{rid}.md"
        assert gate.exists() is False
        assert report.exists() is False
    violations = sc.audit_artifact_violations([
        f"results/audit/product/CYCLE_{RUN_ID}_GATE.json",
        f"CYCLE_{SNAPSHOT}_GATE.json",
    ])
    assert len(violations) == 1


def test_audit_readiness_profile_and_full_dossier_target_the_snapshot():
    spec = importlib.util.spec_from_file_location(
        "audit_readiness_cycle", ROOT / "product" / "audit_readiness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    profile = module.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == SNAPSHOT
    assert profile["predecessor_run_id"] == SNAPSHOT_PREDECESSOR
    assert Path(profile["raw"]).resolve() == RAW.resolve()
    assert Path(profile["resume_diag"]).resolve() == RESUME_DIAG.resolve()
    assert Path(profile["content_family"]).resolve() == FRESH_FAMILY.resolve()
    assert profile["changed_files"] == 9
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    assert profile["content_family_expected"] == {
        "n_bundles": 58, "n_decisions": 5800, "n_verified": 76,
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
    # The dossier GENERATOR runs this very cycle test, so this test must not
    # assert the dossier's own overall verdict (that is circular).  It pins the
    # identity, the direction, and the independent checks; check_cycle_test in
    # audit_readiness.py is what proves this test is green inside the dossier.
    assert dossier["direction_version"] == 68
    by_id = {c["id"]: c["status"] for c in dossier["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "progressive_smoke",
                "mvp_core_tests", "audit_namespace"):
        assert by_id.get(cid) == "PASS", cid
    assert TEST_PATH.is_file()
    assert REPORT.is_file()
