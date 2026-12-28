"""Product cycle 52239663482: operational resume of run 52237126237.

FAST MVP mode. This test re-derives the published diagnosis and the fresh
runnable vertical-slice numbers from committed bytes:
1. 52237126237 team job completed green and persisted snapshot ce1ca56d
   (14 files over 938b1102), but its independent audit job failed at
   "Independent audit" after 16.0 s; gate/persist steps were skipped, so no
   gate file, no audit ref and no accept commit exist (UNADJUDICATED, both
   halves of requirement 4 absent).
2. Mechanism is UNOBSERVED (public job logs HTTP 403; the public job page
   renders only "Process completed with exit code 1."); no provider / auth /
   timeout / token cause is claimed.
3. The resumed snapshot's committed work is preserved (no restart).
4. The runnable fixture-mode vertical slice (offline, server, progressive
   smoke) is green, and the REPORTED-ONLY content-family probe still reads
   zero D1-D4 defects and zero false rejects on the fixed-path family.

No gate is minted, no frozen bar/rubric/threshold/verdict contract is touched.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RUN_ID = "52239663482"
RESUMED = "52237126237"
PREDECESSOR = "52234403108"
SNAPSHOT_HEAD = "ce1ca56d4921ef114c0787028286aed878c05e01"
PREDECESSOR_HEAD = "938b11025bd61c109b64a651f0a419da3104ac50"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
OFFLINE = ROOT / "results" / "product" / "offline_slice" / f"{RUN_ID}-rent-default"
SERVER = ROOT / "results" / "product" / "server_slice" / RUN_ID / "summary.json"
SMOKE = ROOT / "results" / "product" / "progressive_smoke" / f"CYCLE_{RUN_ID}_progressive_smoke.json"
CONTENT = ROOT / "results" / "product" / "counter_content_family" / f"CYCLE_{RUN_ID}.json"
DOSSIER = ROOT / "results" / "product" / "audit_readiness" / f"CYCLE_{RUN_ID}_audit_readiness.json"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"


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
    messages = [a.get("message") for a in audit.get("annotations") or []]
    assert any("exit code 1" in str(m) for m in messages)


def test_diagnosis_is_unobserved_and_unadjudicated_not_product_defect():
    step = _load(STEP_DIAG)
    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["audit"]["gate_file_written"] is False
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_endpoint_status"] == 403
    assert step["mechanism"]["quantum_expired"] is False
    assert step["observed_failure"]["exit_code"] == 1

    d = _load(DIAG)
    assert d["run_id"] == RESUMED
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert d["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert d["durable_delta"]["changed_files"] == 14
    assert "reports/product/CYCLE_52237126237.md" in \
        d["durable_delta"]["changed_paths_sample"]
    a = d["adjudication"]
    assert a["status"] == "UNADJUDICATED"
    assert a["product_defect"] is False
    assert a["accepted"] is False
    assert a["audit"]["audit_ref_present"] is False
    assert a["accept"]["accepted_ref_present"] is False


def test_fresh_vertical_slice_artifacts_are_green():
    offline = _load(OFFLINE / "summary.json")
    assert offline["verified"] is True and offline["page_contract"] is True
    stats = offline["stats"]
    assert stats["n_decisions"] == 100 and stats["n_clusters"] == 8
    assert stats["cited_decision_ids"] == 4
    assert stats["counter_rows"] == 4
    assert stats["counter_status_bearing_rows"] == 8
    assert stats["geometry_preserved_by_enrich"] is True
    assert stats["fixture_replay_cache_misses"] == 0

    server = _load(SERVER)
    assert server["verdict"] == "PASS"
    assert len(server.get("failures", [])) == 0
    assert server["counts"]["n_first_page"] == server["counts"]["n_final"] == 100
    assert server["counts"]["n_clusters_final"] == 8
    assert server["counts"]["rows_with_source_url"] == 100
    assert server["counts"]["page_contract_assertions"] == 82

    smoke = _load(SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23
    assert smoke["timings_s"]["server_boot_s"] < 3
    assert smoke["timings_s"]["start_s"] < 1


def test_content_family_probe_zero_defects_and_no_false_rejects():
    cf = _load(CONTENT)
    assert cf["run_id"] == RUN_ID
    assert cf["direction_version"] == 68
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 69
    assert totals["n_decisions"] == 6900
    assert totals["n_verified"] == 91
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True


def test_profile_dossier_report_and_fail_closed_posture():
    from product import audit_readiness as ar
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "observed_steps"
    assert prof["public_annotation_observed"] is True
    assert prof["audit_step_seconds"] == 16.0
    assert prof["changed_files"] == 14

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == RESUMED
    assert dossier["failed_checks"] in ([], ["cycle_test"])  # self-referential on regeneration
    assert dossier["posture"]["human_gate_ready"] is False
    assert dossier["posture"]["machine_gate_ready"] is False
    assert dossier["posture"]["gate_minted"] is False
    assert dossier["posture"]["frozen_bar_scored"] is False
    assert dossier["posture"]["serve_verdict_rerun"] is False
    assert dossier["posture"]["run_label"] == "UNADJUDICATED"

    state = _load(STATE)
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED
    assert block["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert REPORT.exists()
