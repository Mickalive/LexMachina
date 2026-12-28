"""Product cycle 52230428542: operational resume of run 52228316143.

FAST MVP mode. This test re-derives the published diagnosis from committed bytes:
1. 52228316143 team job completed green but the independent audit job failed at
   "Independent audit" after 16.0 s; gate/persist steps were skipped, so no gate
   file, no audit ref and no accept commit exist (UNADJUDICATED).
2. The mechanism is UNOBSERVED (job logs 403, no rendered annotation text); only
   the public step facts are asserted. No provider/auth/timeout/token cause.
3. The resumed snapshot (a6e43f4a over 4422a7b1) carries a committed 17-file
   durable delta; preserved work is not restarted.
4. The runnable vertical slice artifacts for 52228316143 remain green.

No gate is minted, no frozen bar/rubric/threshold/verdict contract is touched.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RUN_ID = "52230428542"
RESUMED = "52228316143"
PREDECESSOR = "52222604597"
SNAPSHOT_HEAD = "a6e43f4a794d7e470e093eea3e04e8d538a9d04f"
PREDECESSOR_HEAD = "4422a7b11151edaad4eaf829a76dfe75ac686b2c"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
CHAIN = ORCH / f"CYCLE_{RUN_ID}_audit_chain_jobs_raw.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / f"{RESUMED}-rent-default"
SERVER = ROOT / "results" / "product" / "server_slice" / RESUMED
SMOKE = ROOT / "results" / "product" / "progressive_smoke" / f"CYCLE_{RESUMED}_progressive_smoke.json"
STATE = ROOT / "state" / "product.json"
REPORT_PREV = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
DOSSIER_PREV = ROOT / "results" / "product" / "audit_readiness" / f"CYCLE_{RESUMED}_audit_readiness.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_raw_snapshot_shows_audit_step_failure_after_green_team():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["runs"][RESUMED]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs_by_run"][RESUMED]}
    team = jobs["team"]
    assert team["conclusion"] == "success"
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    audit = jobs["audit"]
    assert audit["conclusion"] == "failure"
    audit_steps = {s["name"]: s["conclusion"] for s in audit["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"


def test_diagnosis_is_unobserved_and_unadjudicated_not_product_defect():
    d = _load(DIAG)
    assert d["run_id"] == RESUMED
    o = d["orchestration"]
    assert o["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert o["audit"]["failed_step"] == "Independent audit"
    assert o["audit"]["independent_audit_step_seconds"] == 16.0
    assert o["audit"]["gate_file_written"] is False
    mech = o["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["claim"]  # present, but no cause invented
    a = d["adjudication"]
    assert a["status"] == "UNADJUDICATED"
    assert a["product_defect"] is False
    assert a["accepted"] is False
    assert a["audit"]["audit_ref_present"] is False
    assert a["accept"]["accepted_ref_present"] is False


def test_chain_snapshot_covers_resumed_and_predecessors():
    chain = _load(CHAIN)
    for rid in (RESUMED, PREDECESSOR, "52221539440"):
        assert rid in chain["jobs_by_run"]
    team = next(j for j in chain["jobs_by_run"][RESUMED] if j["name"] == "team")
    assert team["conclusion"] == "success"


def test_resumed_vertical_slice_artifacts_are_green():
    offline = _load(OFFLINE / "summary.json")
    assert offline["verified"] is True
    assert offline["stats"]["n_decisions"] == 100
    assert offline["stats"]["n_clusters"] == 8
    assert offline["mode"] == "full_loop"
    server = _load(SERVER / "summary.json")
    assert server["verdict"] == "PASS"
    assert len(server.get("failures", [])) == 0
    assert server["counts"]["n_final"] == 100
    smoke = _load(SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23


def test_audit_readiness_profile_for_this_cycle_exists_and_targets_resumed_run():
    from product import audit_readiness as ar
    prof = ar.PROFILES[RUN_ID]
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "observed_steps"
    assert prof["audit_step_seconds"] == 16.0
    assert prof["exit_code"] == 1
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 18
    assert prof["state_block"] == "cycle_52230428542_operational_resume"
    assert prof["current_report"] == ROOT / "reports/product/CYCLE_52230428542.md"


def test_state_and_reports_record_the_resume():
    state = _load(STATE)
    assert state["continue_recommended"] is True
    block = state["cycle_52230428542_operational_resume"]
    assert block["resumed_run"] == RESUMED
    assert block["direction_version"] == 68
    assert block["orchestration_failure_of_record"]["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["orchestration_failure_of_record"]["product_defect"] is False
    rec = state["cycle_records"]["52230428542"]
    assert rec["adjudication"] == "UNADJUDICATED"
    assert rec["product_defect"] is False
    assert REPORT_PREV.exists()
    assert "52228316143" in REPORT_PREV.read_text(encoding="utf-8")


def test_posture_fail_closed_unchanged():
    state = _load(STATE)
    for k in ["human_gate_ready", "machine_gate_ready", "ready_for_owner_session", "packet_admitted"]:
        assert state.get(k) is False
    assert state["continue_recommended"] is True
