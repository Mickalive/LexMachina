"""Cycle 50444484969 — operational resume of zero-delta run 50443972766.

Run 50443972766 ("Core product dirV68 repair0") failed at the team job's step 6
"Run lane cycle" after 196.0 s with exit code 67 and the explicit public
annotation ``LEX_ZERO_DELTA_REPAIR`` (repair round, HEAD unchanged, clean
worktree): the workflow's own zero-delta guard fired because the producer found
nothing to do.  State validation and write scope were skipped, the always-run
persist step published the UNCHANGED predecessor tree ``ab18126b`` (ZERO
durable delta over 50439894983), and audit/integrate were skipped: no gate, no
audit ref, no accept commit -> UNADJUDICATED.

This cycle delivers a NEW runnable product delta on top of that persisted
snapshot: the sourced answer now discloses counter-authorities (QUERY_MAP_MVP
§8) and the shipped page links every disclosed decision id into the same
detail panel.  This test re-derives every number published in
reports/product/CYCLE_50444484969.md from the committed artifacts produced by
fresh executions this cycle: the orchestration diagnosis, the served vertical
slice (including the disclosure), the page probe, the full-family D2/D3/D4
re-probe, the zero-network recorded-cache replay, the MVP core suite count in
the state block, and the lane state/posture.  It mints no gate, labels no run
and touches no frozen input.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "50444484969"
RESUMED = "50443972766"
PREDECESSOR = "50439894983"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_step_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_fast_fail.json"
RESUME_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json"
SLICE = ROOT / f"results/product/server_slice/{RUN}/summary.json"
SERVED_BUNDLE = ROOT / f"results/product/server_slice/{RUN}/served.bundle.json"
PROBE = ROOT / f"results/product/counter_disclosure_probe/CYCLE_{RUN}.json"
FAMILY = ROOT / f"results/product/counter_content_family/CYCLE_{RUN}.json"
REPLAY = ROOT / f"results/product/live_cache_replay/CYCLE_{RUN}/summary.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
STATE = ROOT / "state/product.json"
PROFILE_RUN = RESUMED
DOSSIER = (ROOT / "results/product/audit_readiness"
           / f"CYCLE_{PROFILE_RUN}_audit_readiness.json")
PREV_TEST = ROOT / "product/tests/test_cycle_50439894983.py"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_orchestration_failure_of_resumed_run_is_rederived_from_public_snapshot():
    raw, step, fast = load(RAW), load(STEP_DIAG), load(FAST)
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403
    assert raw.get("capture", {}).get("source") == \
        "github_actions_jobs_api+check_run_annotations"

    assert step["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = step["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 196.0
    assert team["producer_state_validation_ran"] is False
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_ran"] is False
    assert team["write_scope_step_conclusion"] == "skipped"
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert step["audit"]["conclusion"] == "skipped"
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"

    # The base classifier stays UNOBSERVED without the explicit promotion flag.
    mech = step["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 67
    assert mech["annotations_available"] is True
    assert mech["logs_available"] is False
    assert "no provider, auth, timeout or token mechanism is claimed" in mech["claim"]
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False

    # Raw teams step conclusions agree with the diagnosis (no narration).
    raw_team = [j for j in raw["jobs"] if j["name"] == "team"][0]
    steps = {s["name"]: s["conclusion"] for s in raw_team["steps"]}
    assert raw_team["conclusion"] == "failure"
    assert steps["Run lane cycle"] == "failure"
    assert steps["Persist team snapshot"] == "success"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"

    assert fast["run_id"] == RESUMED
    assert fast["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert fast["fast_fail"] is False
    assert fast["exit_code"] == 67
    assert fast["gate_file_written"] is False
    assert fast["independent_audit_step_seconds"] is None
    rec = fast["recurrence"]
    assert rec["snapshots_classified"] >= 64
    assert rec["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert rec["streak_length"] == 1
    assert rec["streak_run_ids"] == [RESUMED]
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    assert fast["wrapper_retry_contract"]["auth_class_retried"] is False


def test_persisted_snapshot_is_zero_durable_delta_and_unadjudicated():
    resume = load(RESUME_DIAG)
    assert resume["run_id"] == RESUMED
    assert resume["predecessor_run_id"] == PREDECESSOR
    delta = resume["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == delta["predecessor_head"]
    assert delta["snapshot_head"].startswith("ab18126b")
    assert delta["snapshot_ref"] == \
        f"origin/cycle/core/product/{RESUMED}/team"
    assert delta["predecessor_ref"] == \
        f"origin/cycle/core/product/{PREDECESSOR}/team"
    adj = resume["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["audit"]["audit_ref_present"] is False
    # The flag-gated promotion classifies the explicit rc-67 public marker.
    mech = resume["orchestration"]["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert mech["exit_code"] == 67
    assert "LEX_ZERO_DELTA_REPAIR" in mech["annotation_messages"]
    assert "Process completed with exit code 67." in mech["annotation_messages"]
    assert mech["logs_available"] is False
    assert "no provider/auth/token cause is claimed" in mech["claim"]
    assert resume["orchestration"]["adjudication"]["product_defect"] is False
    assert resume["orchestration"]["adjudication"]["verdict_written"] is False
    # No audit gate exists for the failed run in the lane's tree.
    assert not (ROOT / f"results/audit/product/CYCLE_{RESUMED}_GATE.json").exists()
    assert PREV_TEST.is_file()


def test_fresh_served_slice_passes_and_carries_counter_disclosure():
    s = load(SLICE)
    assert s["verdict"] == "PASS"
    assert len(s["checks"]) == 10
    assert all(c["status"] == "PASS" for c in s["checks"])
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

    bundle = load(SERVED_BUNDLE)
    answer = bundle["answer"]
    disclosure = answer["counter_authority_disclosure"]
    assert disclosure["schema"] == "product-answer-counter-disclosure/1"
    assert disclosure["applied"] is True
    assert disclosure["attached_to_prose"] is True
    assert disclosure["language"] == "de"
    assert disclosure["verbatim_only"] is True
    assert disclosure["n_counter_rows"] == 1
    assert disclosure["n_evidenced"] == 0
    assert disclosure["n_unevidenced"] == 1
    assert disclosure["decision_ids"] == ["bge_BGE_121_III_260"]
    assert disclosure["unevidenced"][0]["reason_code"] == "no_intent_marker"
    assert disclosure["decision_ids"][0] in answer["prose"]
    assert disclosure["section"] in answer["prose"]
    assert "Gegenautoritäten und Ausnahmen" in answer["prose"]
    # The disclosure is not a citation and does not disturb cited_decision_ids.
    assert answer["cited_decision_ids"] == [
        "bge_BGE_123_III_124", "sz_gerichte_ZK1_2023_26"]
    prov = bundle["provenance"]["answer_counter_disclosure"]
    assert prov["applied"] is True
    assert prov["decision_ids"] == ["bge_BGE_121_III_260"]
    assert len(prov["section_sha256"]) == 64


def test_served_page_links_disclosed_counter_authority_and_opens_detail():
    p = load(PROBE)
    assert p["schema"] == "product-counter-disclosure-probe/1"
    assert p["run_id"] == RUN
    assert p["all_invariants"] is True
    assert p["geometry_identical"] is True
    inv = p["invariants"]
    assert inv["disclosure_present"] is True
    assert inv["has_disclosed_decision_ids"] is True
    assert inv["prose_mentions_disclosed_ids"] is True
    assert inv["every_disclosed_id_is_linked"] is True
    assert inv["cited_ids_stay_linked"] is True
    assert inv["open_cited_opens_the_decision"] is True
    assert p["observed"]["detail_opened"] is True
    assert p["expected"]["disclosed"] == ["bge_BGE_121_III_260"]
    assert p["expected"]["cited"] == [
        "bge_BGE_123_III_124", "sz_gerichte_ZK1_2023_26"]


def test_fresh_full_family_probe_and_recorded_cache_replay():
    cf = load(FAMILY)
    assert cf["run_id"] == RUN
    assert cf["direction_version"] == 68
    fp = cf["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 78
    assert fp["n_decisions"] == 7800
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
    allc = cf["all_committed"]["totals"]
    assert allc["n_bundles"] == 177
    assert allc["defect_histogram"]["D2_letterhead_zone"] == 44
    assert allc["defect_histogram"]["D3_markup_residue"] == 31
    assert allc["defect_histogram"]["D4_language_marker_mismatch"] == 7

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


def test_state_block_report_posture_and_ledger_entries():
    state = load(STATE)
    assert str(state["current_cycle_run_id"]) == RUN
    assert state["report_of_record"] == f"reports/product/CYCLE_{RUN}.md"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    assert state["capabilities"]["sourced_counter_disclosure"] is True
    assert state["last_product_cycle"]["resumed_run_id"] == RESUMED
    assert state["last_product_cycle"]["classification"] == \
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"

    block = state[f"cycle_{RUN}_operational_resume"]
    assert block["run_id"] == RUN
    assert block["predecessor_run_id"] == RESUMED
    of = block["orchestration_failure"]
    assert of["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert of["exit_code"] == 67
    assert of["durable_delta"] == "ZERO_DURABLE_DELTA"
    assert of["changed_files"] == 0
    assert of["gate_file_written"] is False
    assert of["audit_ref_present"] is False
    assert of["accept_commit"] is None
    assert of["team_snapshot_persisted_after_failed_team_job"] is True
    assert "LEX_ZERO_DELTA_REPAIR" in of["annotations"]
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

    hist = {str(e.get("run_id")): e for e in state["run_history"]
            if isinstance(e, dict)}
    assert RESUMED in hist and RUN in hist
    assert hist[RESUMED]["status"] == "UNADJUDICATED"
    assert hist[RUN]["status"] == "UNADJUDICATED"

    report = REPORT.read_text(encoding="utf-8")
    assert "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE" in report
    assert "LEX_ZERO_DELTA_REPAIR" in report
    assert "ZERO_DURABLE_DELTA" in report
    assert "UNADJUDICATED" in report
    assert "322 passed" in report
    assert "no legal-usefulness" in report or "No legal-usefulness" in report
    assert "counter-authority disclosure" in report or \
        "counter-authority-disclosure" in report or \
        "counter-authority disclosure" in report.lower()
    assert not (ROOT / f"results/audit/product/CYCLE_{RUN}_GATE.json").exists()


def test_audit_readiness_dossier_is_pass_when_present():
    if not DOSSIER.is_file():
        # During the dossier's own first publication run the output file is
        # written only after this test executes; subsequent runs re-derive it.
        return
    d = load(DOSSIER)
    assert d["run_id"] == PROFILE_RUN
    assert d["schema"].startswith("product-audit-readiness")
    by_name = {c["id"]: c for c in d["checks"]}
    for required in ("runtime_preflight", "state_contract", "posture",
                     "resumed_diagnosis", "claim_artifacts", "cycle_test",
                     "progressive_smoke", "mvp_core_tests", "audit_namespace"):
        assert required in by_name, required
        assert by_name[required]["status"] == "PASS", required
    assert d["overall_status"] == "PASS"
    assert d["failed_checks"] == []
