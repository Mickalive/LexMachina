"""Product cycle 52241651905: operational resume of run 52239663482.

FAST MVP mode. This test re-derives the published diagnosis and the fresh
runnable vertical-slice numbers from committed bytes:
1. 52239663482's team job completed green (12/12) and persisted snapshot
   d28958ab (15 files over ce1ca56d), but its independent audit job failed at
   "Independent audit" after 16.0 s; gate/persist steps were skipped, so no
   gate file, no audit ref and no accept commit exist (UNADJUDICATED, both
   halves of requirement 4 absent).
2. THE MECHANISM IS OBSERVED, not UNOBSERVED: all twelve audit-job logs of
   chain 52200744387..52239663482 were read with the runner's persisted
   credentials (HTTP 200) and every one ends with OpenCode's
   "Free usage limit reached" and the wrapper's
   "OpenCode failed without transient/auth signature (rc=1)", which matches
   neither AUTH_RE nor NETWORK_RE on origin/main - so no retry, no model
   rotation, and the agent never started.  Recorded as a control-plane item;
   .github/** is never edited from this lane.
3. The resumed snapshot's committed work is preserved (no restart).
4. The runnable fixture-mode vertical slice (offline, server, progressive
   smoke) is green, and the REPORTED-ONLY content-family probe still reads
   zero D1-D4 defects and zero false rejects on the fixed-path family.

No gate is minted, no frozen bar/rubric/threshold/verdict contract is touched.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RUN_ID = "52241651905"
RESUMED = "52239663482"
PREDECESSOR = "52237126237"
SNAPSHOT_HEAD = "d28958ab134133951bdc1f9fc6cc66e2ade3fc3c"
PREDECESSOR_HEAD = "ce1ca56d4921ef114c0787028286aed878c05e01"
CHAIN_RUNS = [
    "52200744387", "52202392712", "52203788424", "52206511268",
    "52208209799", "52214076059", "52216657654", "52219304836",
    "52228316143", "52234403108", "52237126237", "52239663482",
]
FREE_USAGE = "FREE_USAGE_LIMIT_REACHED_NON_RETRYABLE"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
AUDIT_LOGS = ORCH / f"CYCLE_{RUN_ID}_audit_logs"
EVIDENCE = ORCH / f"CYCLE_{RUN_ID}_audit_log_evidence.json"
CHAIN_RAW = ORCH / f"CYCLE_{RUN_ID}_audit_chain_jobs_raw.json"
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
    for name in ("Run lane cycle", "Validate active MVP producer state",
                 "Enforce lane write scope", "Persist team snapshot"):
        assert steps[name] == "success", name
    assert len(steps) == 12, "team job must be 12/12 green"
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


def test_diagnosis_is_committed_delta_and_unadjudicated():
    step = _load(STEP_DIAG)
    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["audit"]["gate_file_written"] is False
    # The PUBLIC snapshot alone still cannot see a cause ...
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_endpoint_status"] == 403
    assert step["mechanism"]["quantum_expired"] is False
    assert step["observed_failure"]["exit_code"] == 1

    d = _load(DIAG)
    assert d["run_id"] == RESUMED
    assert d["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert d["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert d["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert d["durable_delta"]["changed_files"] == 15
    assert "product/audit_readiness.py" in d["durable_delta"]["changed_paths_sample"]
    a = d["adjudication"]
    assert a["status"] == "UNADJUDICATED"
    assert a["product_defect"] is False
    assert a["accepted"] is False
    assert a["audit"]["audit_ref_present"] is False
    assert a["accept"]["accepted_ref_present"] is False


def test_audit_log_evidence_observes_the_mechanism_for_the_whole_chain():
    ev = _load(EVIDENCE)
    assert ev["schema"] == "product-audit-log-evidence/1"
    assert ev["resuming_run_id"] == RUN_ID
    assert ev["n_run_ids"] == 12 and ev["n_logs_present"] == 12
    assert ev["fetch_performed"] is True
    assert ev["logs_endpoint_status"] == 200
    assert ev["classification_counts"] == {FREE_USAGE: 12}
    assert ev["pool_models_selected"] == {
        "opencode/big-pickle": 4,
        "opencode/nemotron-3.5-lightning-free": 3,
        "opencode/mimo-v2.6-flash-free": 3,
        "opencode/deepseek-v4.1-flash-free": 2,
    }, "quota death spans every healthy-pool model, not one bad model"
    assert ev["n_single_attempt_exits"] == 12

    for run_id in CHAIN_RUNS:
        path = AUDIT_LOGS / f"{run_id}_audit.log"
        assert path.is_file(), run_id
        entry = ev["runs"][run_id]
        assert entry["present"] is True, run_id
        assert entry["classification"] == FREE_USAGE, run_id
        assert entry["free_usage_limit_reached"] is True, run_id
        assert entry["matches_wrapper_auth_re"] is False, run_id
        assert entry["matches_wrapper_network_re"] is False, run_id
        assert entry["retry_would_have_fired"] is False, run_id
        assert entry["wrapper_reported_rc"] == 1, run_id
        assert len(entry["attempts"]) == 1, run_id
        assert 16.0 <= entry["audit_step_seconds"] <= 17.0, run_id
        assert entry["pattern_source"] == "origin_main_wrapper_bytes", run_id
        assert entry["agent_displayed"] == "independent_auditor", run_id
        assert any("Free usage limit reached" in e
                   for e in entry["opencode_error_lines"]), run_id

    item = ev["control_plane_item"]
    assert "AUTH_RE" in item["statement"] and "NETWORK_RE" in item["statement"]
    assert ".github" in item["owner"] or "control plane" in item["owner"]
    assert "QUOTA_RE" in item["intended_upstream_fix"]

    # The lane records the gap; it never edits the control plane.
    proc = subprocess.run(["git", "diff", "--name-only", "--", ".github"],
                          capture_output=True, text=True, cwd=ROOT, check=False)
    assert proc.stdout.strip() == "", proc.stdout

    chain = _load(CHAIN_RAW)
    assert str(RESUMED) in chain["jobs_by_run"]
    assert set(chain["logs_endpoint_status"].values()) == {403}, (
        "the public snapshot's own fetch is still refused for every run; only "
        "the runner's credentials can read the logs")


def test_fresh_vertical_slice_artifacts_are_green():
    offline = _load(OFFLINE / "summary.json")
    assert offline["verified"] is True and offline["page_contract"] is True
    assert offline["page_contract_detail"] == "PASS 81 assertions"
    assert offline["degraded"] is False
    stats = offline["stats"]
    assert stats["n_decisions"] == 100 and stats["n_clusters"] == 8
    assert stats["largest_cluster"] == 26
    assert stats["cited_decision_ids"] == 4
    assert stats["counter_rows"] == 4
    assert stats["counter_status_bearing_rows"] == 8
    assert stats["answer_status"] == "ready"
    assert stats["geometry_preserved_by_enrich"] is True
    assert stats["fixture_replay_cache_misses"] == 0
    assert stats["content_coverage"]["n_pointer_only"] == 0

    server = _load(SERVER)
    assert server["verdict"] == "PASS"
    assert len(server.get("failures", [])) == 0
    assert len(server["checks"]) == 10
    assert server["counts"]["n_first_page"] == server["counts"]["n_final"] == 100
    assert server["counts"]["n_clusters_final"] == 8
    assert server["counts"]["n_cited"] == 2
    assert server["counts"]["counter_authorities"] == 1
    assert server["counts"]["counter_status_bearing_rows"] == 3
    assert server["counts"]["rows_with_source_url"] == 100
    assert server["counts"]["page_contract_assertions"] == 82
    assert server["timing_s"]["total_s"] < 3.0

    smoke = _load(SMOKE)
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23
    assert smoke["failures"] == []
    assert smoke["timings_s"]["server_boot_s"] < 3
    assert smoke["timings_s"]["start_s"] < 1
    assert all(smoke["budgets"][k] for k in
               ("server_boot_lt_60s", "start_lt_120s"))


def test_content_family_probe_zero_defects_and_no_false_rejects():
    cf = _load(CONTENT)
    assert cf["run_id"] == RUN_ID
    assert cf["direction_version"] == 68
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 71
    assert totals["n_decisions"] == 7100
    assert totals["n_verified"] == 94
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True
    # Historical defects on other paths are preserved, never deleted.
    hist = cf["all_committed"]["totals"]
    assert hist["n_bundles"] == 178
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44
    assert hist["defect_histogram"]["D3_markup_residue"] == 31
    assert hist["defect_histogram"]["D4_language_marker_mismatch"] == 7


def test_profile_dossier_report_and_fail_closed_posture():
    from product import audit_readiness as ar
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["audit_log_classification"] == FREE_USAGE
    assert prof["audit_log_count"] == 12
    assert prof["audit_logs_endpoint_status"] == 200
    assert prof["audit_step_seconds"] == 16.0
    assert prof["changed_files"] == 15

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == RESUMED
    assert dossier["failed_checks"] in ([], ["cycle_test"])
    assert dossier["posture"]["human_gate_ready"] is False
    assert dossier["posture"]["machine_gate_ready"] is False
    assert dossier["posture"]["gate_minted"] is False
    assert dossier["posture"]["frozen_bar_scored"] is False
    assert dossier["posture"]["serve_verdict_rerun"] is False
    assert dossier["posture"]["run_label"] == "UNADJUDICATED"
    claim = json.dumps(dossier).lower()
    assert "free usage limit reached" in claim, (
        "the dossier must publish the OBSERVED mechanism, not UNOBSERVED")

    state = _load(STATE)
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["cycle_status"] == "COMPLETE"
    assert "NEXT:" in state["next_recommendation"]
    assert "UNADJUDICATED" in state["next_recommendation"]
    assert "DEFERRED" in state["next_recommendation"]
    assert "CYCLE_40284658455" in state["next_recommendation"]

    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_run"] == RESUMED
    assert block["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert block["predecessor_snapshot_head"] == PREDECESSOR_HEAD
    assert block["direction_version"] == 68
    assert block["continue_recommended"] is True
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["do_not_serve"] is True
    orch = block["orchestration_failure_of_record"]
    assert orch["mechanism_classification"] == FREE_USAGE
    assert orch["adjudication"].startswith("UNADJUDICATED")
    assert orch["product_defect"] is False

    cp_ids = [i["id"] for i in state["control_plane_hardening_items"]]
    assert "CP-AUDIT-QUOTA-NONRETRYABLE" in cp_ids
    hist = {str(h.get("run_id")) for h in state["run_history"]}
    assert RUN_ID in hist

    assert REPORT.exists()
    body = REPORT.read_text(encoding="utf-8")
    for needle in ("52239663482", "Free usage limit reached", "UNADJUDICATED",
                   "12 of 12", "CP-AUDIT-QUOTA-NONRETRYABLE", "continue_recommended"):
        assert needle in body, needle
    assert "71 bundles / 7100 decisions / 94 verified" in body
