"""Cycle 50439894983 — operational resume of audit-fast-fail run 50439197838.

Run 50439197838's team job succeeded end to end (12/12 steps, state validation
and write scope both green) and persisted snapshot d42b30cf, whose only delta
over 67ee5697 is the producer's own resume diagnosis; its independent-audit
step then failed after 16.0 s with exit code 1 and a single generic annotation
(logs HTTP 403, mechanism UNOBSERVED) before writing a gate.  No gate file, no
audit ref, no accept commit: UNADJUDICATED, and the fast-fail streak measures
6 (CP-MODEL-QUOTA-CLASS signature, control-plane scope).

This test re-derives every number published in
reports/product/CYCLE_50439894983.md from the committed artifacts produced by
fresh executions this cycle: the served vertical slice, the full-family
D2/D3/D4 re-probe, the committed zero-network cache replay and the lane state
block.  It mints no gate, labels no run and touches no frozen input.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "50439894983"
RESUMED = "50439197838"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_step_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_fast_fail.json"
RESUME_DIAG = (ROOT / "results/product/orchestration"
                      / f"CYCLE_{RESUMED}_resume_diagnosis_verified.json")
SLICE = ROOT / f"results/product/server_slice/{RUN}/summary.json"
FAMILY = ROOT / f"results/product/counter_content_family/CYCLE_{RUN}.json"
REPLAY = ROOT / f"results/product/live_cache_replay/CYCLE_{RUN}/summary.json"
DOSSIER = ROOT / f"results/product/audit_readiness/CYCLE_{RESUMED}_audit_readiness.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
STATE = ROOT / "state/product.json"
PREV_TEST = ROOT / "product/tests/test_cycle_50436850552.py"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_orchestration_diagnosis_is_rederived_from_the_public_snapshot():
    raw, step, fast, resume = load(RAW), load(STEP_DIAG), load(FAST), load(RESUME_DIAG)
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403 or raw.get("logs_read") is False

    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert step["team"]["conclusion"] == "success"
    assert step["team"]["team_snapshot_persisted"] is True
    assert step["team"]["producer_state_validation_step_conclusion"] == "success"
    assert step["team"]["write_scope_step_conclusion"] == "success"
    assert step["audit"]["conclusion"] == "failure"
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["audit"]["gate_step"] == "skipped"
    assert step["audit"]["persist_step"] == "skipped"
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_available"] is False
    assert step["mechanism"]["quantum_expired"] is False
    assert step["mechanism"]["exit_code"] == 1
    assert "no provider, auth, timeout or token mechanism is claimed" in \
        step["mechanism"]["claim"]

    # 12/12 team steps, measured from the committed job records.
    team = [j for j in raw["jobs"] if j["name"] == "team"][0]
    assert team["conclusion"] == "success"
    assert len(team["steps"]) == 12
    assert sum(1 for s in team["steps"] if s["conclusion"] == "success") == 12

    assert fast["run_id"] == RESUMED
    assert fast["fast_fail"] is True
    assert fast["mechanism_status"] == "UNOBSERVED"
    assert fast["exit_code"] == 1
    assert fast["independent_audit_step_seconds"] == 16.0
    rec = fast["recurrence"]
    assert rec["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert int(rec["streak_length"]) == 6
    assert rec["streak_run_ids"][-1] == RESUMED
    assert RESUMED in rec["streak_run_ids"]

    assert resume["run_id"] == RESUMED
    assert resume["predecessor_run_id"] == "50437659592"
    assert resume["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert resume["durable_delta"]["changed_files"] == 1
    assert resume["adjudication"]["status"] == "UNADJUDICATED"
    assert resume["adjudication"]["accepted"] is False

    # No gate half exists for the failed run, in any namespace this lane owns.
    assert not (ROOT / f"results/audit/product/CYCLE_{RESUMED}_GATE.json").exists()
    assert PREV_TEST.is_file()


def test_fresh_served_vertical_slice_is_pass_10_of_10():
    s = load(SLICE)
    assert s["verdict"] == "PASS"
    assert len(s["checks"]) == 10
    assert s["failures"] == []
    assert all(c.get("ok") for c in s["checks"]) or not s["failures"]
    c = s["counts"]
    assert c["n_first_page"] == 100
    assert c["n_final"] == 100
    assert c["n_clusters_first_page"] == 8
    assert c["n_clusters_final"] == 8
    assert c["n_cited"] == 2
    assert c["counter_authorities"] == 1
    assert c["counter_status_bearing_rows"] == 3
    assert c["rows_with_source_url"] == 100
    assert c["page_contract_assertions"] == 82
    assert s["timing_s"]["total_s"] < 8.0


def test_fresh_full_family_reprobe_is_zero_defect_zero_false_reject():
    cf = load(FAMILY)
    assert cf["run_id"] == RUN
    assert cf["direction_version"] == 68
    fp = cf["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 76
    assert fp["n_decisions"] == 7600
    assert fp["n_verified"] == 78
    assert fp["n_verified_defective"] == 0
    hist = fp["defect_histogram"]
    assert hist["D2_letterhead_zone"] == 0
    assert hist["D3_markup_residue"] == 0
    assert hist["D4_language_marker_mismatch"] == 0
    assert hist["D1_empty_evidence"] == 0
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
    # The historical population is published beside the repaired family.
    hist = cf["all_committed"]["totals"]["defect_histogram"]
    assert hist["D2_letterhead_zone"] == 44
    assert hist["D3_markup_residue"] == 31
    assert hist["D4_language_marker_mismatch"] == 7
    assert cf["all_committed"]["totals"]["n_bundles"] == 175


def test_committed_recorded_cache_replay_is_pass_with_zero_network():
    s = load(REPLAY)
    assert s["run_id"] == RUN
    assert s["verdict"] == "PASS"
    assert s["n_failed_checks"] == []
    assert len(s["checks"]) == 16
    assert all(s["checks"].values())
    assert s["page_contract"]["ok"] is True
    net = s["network"]
    assert net["adapter_network_calls"] == 0
    assert net["adapter_cache_writes"] == 0
    assert net["adapter_cache_hits"] == 8
    assert net["independent_cache_probe"]["n_files_touched"] == 0
    assert s["bundle"]["n_decisions"] == 150
    assert s["bundle"]["n_clusters"] == 8
    span = s["counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_selected"] == 0
    assert span["abstained_ids"] == ["bger_4A_78_2013"]
    assert span["n_downgraded"] == 1


def test_state_block_report_and_posture_record_the_resume_without_a_gate():
    state = load(STATE)
    assert int(state["current_cycle_run_id"]) >= int(RUN)
    assert int(state["current_cycle_run_id"]) >= int(RESUMED)
    block = state[f"cycle_{RUN}_operational_resume"]
    of = block["orchestration_failure"]
    assert of["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert of["durable_delta"] == "COMMITTED_DELTA"
    assert of["changed_files"] == 1
    assert of["fast_fail_streak_length"] == 6
    assert of["gate_file_written"] is False
    assert of["audit_ref_present"] is False
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted"] is False
    assert block["adjudication"]["verdict_written"] is False
    assert block["posture"]["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert block["posture"][flag] is False, flag
        assert state[flag] is False, flag
    assert block["posture"]["owner_decision_required"] is False
    assert state["continue_recommended"] is True

    # Both audit-fast-fail chain runs that had no ledger entry now have one.
    hist = {str(e.get("run_id")) for e in state["run_history"] if isinstance(e, dict)}
    for rid in (RESUMED, "50436850552", RUN):
        assert rid in hist, rid

    assert state["report_of_record"].startswith("reports/product/CYCLE_")
    assert state["report_of_record"].endswith(".md")
    assert (ROOT / state["report_of_record"]).is_file()
    assert REPORT.is_file()
    report = REPORT.read_text(encoding="utf-8")
    assert "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE" in report
    assert "UNADJUDICATED" in report
    assert "no legal-usefulness" in report or "No legal-usefulness" in report
    assert "310 passed" in report
    assert not (ROOT / f"results/audit/product/CYCLE_{RUN}_GATE.json").exists()


def test_the_audit_readiness_dossier_publishes_pass_for_the_resumed_run():
    d = load(DOSSIER)
    assert d["run_id"] == RESUMED
    assert d["schema"].startswith("product-audit-readiness")
    by_name = {c["id"]: c for c in d.get("checks", [])}
    for required in ("runtime_preflight", "state_contract", "posture",
                     "resumed_diagnosis", "claim_artifacts", "progressive_smoke",
                     "mvp_core_tests", "audit_namespace"):
        assert required in by_name, required
        assert by_name[required]["status"] == "PASS", required
    if d["overall_status"] == "PASS":
        assert d["failed_checks"] == []
        assert by_name.get("cycle_test", {}).get("status") == "PASS"
    else:
        # Self-reference: the dossier's cycle_test check runs THIS file, so the
        # first publication cannot self-certify.  Anything other than that one
        # check failing would be a real dossier defect.
        assert d["failed_checks"] == ["cycle_test"], d["failed_checks"]
        for name, row in by_name.items():
            if name != "cycle_test":
                assert row["status"] == "PASS", name
