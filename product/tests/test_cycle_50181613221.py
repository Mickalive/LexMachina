"""Cycle 50181613221 - operational resume of failed run 50173304527.

Pinned facts (see reports/product/CYCLE_50181613221.md):

1. Run 50173304527's team job failed at "Run lane cycle" after 2704 s:
   the workflow's 2700 s work quantum expired (public check-run annotation
   LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2342, exit code 78).  The
   producer-state-validation and write-scope steps were skipped; audit and
   integrate were skipped; the if:always() persist step published the partial
   11-file delta 0efd1253 over 50168530808's d6a1c605, cut off before its own
   report, state block and audit-readiness dossier.
2. This resume captures the public run/jobs snapshot for 50173304527,
   classifies the team quantum expiry, proves the committed 11-file delta from
   git refs, completes the snapshot's missing report/state/dossier artifacts
   and re-verifies the v68 rejection/incumbent deliverable.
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

RUN_ID = "50181613221"
RESUMED = "50173304527"
PREDECESSOR = "50168530808"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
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


def test_raw_snapshot_captures_team_quantum_expiry():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2342" in msgs
    assert any("exit code 78" in m for m in msgs)
    assert raw["logs_endpoint_status"] == 403


def test_audit_step_diagnosis_observes_team_quantum_expiry():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert diag["team"]["failed_step"] == "Run lane cycle"
    assert diag["team"]["failed_step_seconds"] == 2704.0
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["team"]["producer_state_validation_ran"] is False
    assert diag["team"]["write_scope_step_ran"] is False
    assert diag["audit"]["gate_file_written"] is False
    mech = diag["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert "LEX_WORK_QUANTUM_EXPIRED" in diag["observed_failure"]["quantum_message"]
    assert diag["adjudication"]["product_defect"] is False


def test_resume_diagnosis_records_committed_partial_delta():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 11
    assert delta["snapshot_head"].startswith("0efd1253")
    assert delta["predecessor_head"].startswith("d6a1c605")
    for needle in ("product/free_usage_limit_repro.py",
                   "product/run_jobs_snapshot.py",
                   "product/tests/test_cycle_50173304527.py"):
        assert any(needle in p for p in delta["changed_paths_sample"]), needle
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_profile_is_registered_for_this_run():
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 11
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert (ROOT / prof["cycle_test"]).is_file()
    # The resumed snapshot keeps its own profile for the 50168530808 diagnosis.
    old = ar.select_profile(RESUMED)
    assert old["resumed_run_id"] == PREDECESSOR
    assert old["mechanism_kind"] == "reproduced_audit_step"


def test_snapshot_report_and_state_blocks_exist():
    assert REPORT_OLD.is_file()
    old_text = REPORT_OLD.read_text(encoding="utf-8")
    for needle in ("50173304527", "UNADJUDICATED", "Free usage limit reached",
                   "ci_job_logs_read"):
        assert needle in old_text, needle
    assert REPORT.is_file()
    new_text = REPORT.read_text(encoding="utf-8")
    for needle in ("50181613221", "50173304527", "OBSERVED_QUANTUM_EXPIRED",
                   "UNOBSERVED", "no gate", "no serve verdict",
                   "UNADJUDICATED", "CYCLE_40284658455", "7be4480e"):
        assert needle.lower() in new_text.lower(), needle
    state = _load(STATE)
    assert "cycle_50173304527_operational_resume" in state
    assert "cycle_50181613221_operational_resume" in state
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")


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
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert dossier["resumed_run"]["failed_job"] == "team"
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
