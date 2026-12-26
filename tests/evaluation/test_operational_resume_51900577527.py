#!/usr/bin/env python3
"""Regression tests for the run-51900577527 operational resume artifacts.

Run 51899528771 resumed snapshot ee100c41 and committed 538af278 (team snapshot
ref exists) with exactly three new in-scope files: a new entry point
evaluation/minimal_falsifier_v68.py (reusing accepted mapping_free_recall_falsifier
functions unchanged) plus results/evaluation/minimal_falsifier_v68/
test_51897611594.{json,md}, a same-question repeat of the already-closed minimal
mapping-free retrieval/counter-authority measurement (run_id test_51897611594,
PRODUCT_FALSIFIED, 11 passed / 4 failed / 3 reported of 18 gates, normalized
identical to the accepted record 3950000001.json). Its team job succeeded
(validation, cleanup, write-scope and persist all passed) and its audit job
failed only at Independent audit with the provider's "Free usage limit reached."
message followed by unclassified rc=1; no audit gate/ref/promotion is observable
for it. Run 51900577527 was dispatched as the operational resume from that
snapshot and confirms the diagnosis from committed platform log bytes while
disclosing the three benchmark artifacts as OPERATIONAL_ONLY / NON_CLAIM_BEARING
(direction v68 ordered item 5) and preserving all prior work.

These tests pin the committed machine artifacts, append-only state bookkeeping
and fail-closed posture. No network, no measurement rerun.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51900577527
RESUMED = 51899528771
PRIOR_RESUME = 51897611594
PRIOR_OBSERVABLE = 51895751749
PRIOR_AUDIT_LEG = 51894140315
ORCH = REPO / "results" / "evaluation" / "orchestration"
NEW_INSTRUMENT = "evaluation/minimal_falsifier_v68.py"
NEW_JSON = "results/evaluation/minimal_falsifier_v68/test_51897611594.json"
NEW_MD = "results/evaluation/minimal_falsifier_v68/test_51897611594.md"
NEW_SHAS = {
    NEW_INSTRUMENT: "3e29f652517f5aa332afecd132b6257e94919c8a6d52b05b407d86741141fc30",
    NEW_JSON: "6bd0a11472e3159a2877b25f8c023f080e6234194beaccdd50dc64d5fe75834b",
    NEW_MD: "d9c54a55e54ede261ce5a253845f3399c85e86c79b4ded012b91ad388d0d837e",
}
ACCEPTED_RECORD = "results/evaluation/minimal_rc_benchmark/3950000001.json"
ACCEPTED_RECORD_SHA = "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40104007478_GATE.json"
ACCEPTED_GATE_SHA = "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"
NORMALIZED_DROP = (
    "claim_ceiling", "direction_version", "entry_point", "generated_at_utc",
    "instrument", "numeric_environment", "product_mount_head", "run_id", "schema",
)

PINS = {
    "results/evaluation/v68_correction_of_record/51871290330.json":
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
    "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md":
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
    "results/evaluation/v68_item2_precondition_gate/50370939399.json":
        "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json":
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
    ACCEPTED_RECORD: ACCEPTED_RECORD_SHA,
    ACCEPTED_GATE: ACCEPTED_GATE_SHA,
}


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 31
    assert rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert rec["failure_class"]["platform_logs_available"] is True
    assert rec["resumed_run_id"] == RESUMED
    assert rec["schema"] == "lex-evaluation-operational-resume/1"
    assert rec["direction_version"] == 68
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True
    assert rec["resumed_producer_reexecuted_closed_benchmark"] is True
    assert rec["resumed_producer_repeat_classification"] == (
        "OPERATIONAL_ONLY_NON_CLAIM_BEARING")
    assert rec["falsifier_reexecuted_by_this_resume"] is False
    snap = rec["resumed_snapshot"]
    assert snap["commit"] == "538af2788bf69852c3bbf54bb1e8954f5ea0ed5f"
    assert snap["parent_snapshot"] == "ee100c41d135fd18e59ffa71e7221c215eb7f524"
    assert snap["accepted_base"] == "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
    assert snap["classification"] == "OPERATIONAL_ONLY_NON_CLAIM_BEARING_ZERO_DELTA_REPEAT"
    assert snap["delta_paths"] == sorted([NEW_INSTRUMENT, NEW_JSON, NEW_MD])
    assert snap["normalized_identical_to_accepted_record"] is True
    assert snap["new_instrument_added"] is True
    assert snap["instrument_reuses_accepted_measurement_unchanged"] is True
    assert snap["accepted_record"] == ACCEPTED_RECORD
    assert snap["accepted_audit_gate"] == ACCEPTED_GATE
    assert "non-claim-bearing" in snap["disclosure"].lower()


def test_platform_evidence_checks_hold() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    assert len(by_id) == 31
    for cid in (
        "D1_team_job_succeeded_all_steps_including_validation_and_scope",
        "D2_audit_job_failed_at_independent_audit_only",
        "D3_audit_scope_and_persist_steps_skipped_and_integrate_skipped",
        "D4_audit_log_shows_free_usage_limit_and_unclassified_rc1",
        "D5_no_audit_gate_file_or_audit_ref_for_failed_run",
        "D6_persist_step_committed_snapshot_head_of_this_worktree",
        "D7_resilience_dispatched_this_resume_from_the_snapshot",
        "D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
        "D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
        "C1_prior_resume_records_complete",
        "C2_prior_report_of_record_complete_with_claim_ceiling",
        "C3_resumed_snapshot_new_artifacts_disclosed_operational_only_zero_delta_repeat",
        "C4_canonical_correction_of_record_remains_51871290330_not_superseded",
        "C5_prior_snapshot_validation_artifacts_intact",
        "C6_resumed_producer_run_did_not_mutate_state_or_add_tests",
        "A1_prior_audit_leg_failure_still_evidenced_from_committed_bytes",
        "A2_no_gate_file_and_no_audit_ref_for_the_unpromoted_runs",
        "A3_accepted_branch_unmoved_no_promotion_happened",
        "Q1_state_does_not_cite_minted_gate_as_audit",
        "Q2_state_is_fail_closed_and_prior_resume_block_present",
        "V1_pinned_deliverable_artifacts_unchanged",
        "V2_item1_correction_verdict_still_confirmed",
        "V3_item2_gate_carried_forward_on_unchanged_mount",
        "V4_no_new_claim_bearing_probe_or_falsifier_measurement_by_these_cycles",
        "V5_item4_three_non_blocking_fixes_recoverable",
        "V6_state_does_not_cite_bypass_or_new_benchmark_artifact_as_canonical",
        "P1_live_write_scope_preflight_clean",
        "P2_state_satisfies_the_workflow_validate_predicate",
        "N1_this_resume_produced_a_durable_in_scope_delta",
        "N2_prior_ci_pytest_list_disclosure_reused_and_environment_restored",
        "N3_failure_class_recorded_and_scoped_to_control_plane",
    ):
        assert by_id[cid]["pass"] is True, cid


def test_platform_log_evidence_committed_with_expected_signals() -> None:
    raw = _load(ORCH / f"{RUN}_audit_step_raw_{RESUMED}.json")
    joined = "\n".join(raw.get("matching_lines", []))
    assert "Free usage limit reached" in joined
    assert "OpenCode failed without transient/auth signature (rc=1)" in joined
    assert "Process completed with exit code 1" in joined
    assert "selected=opencode/nemotron-3.5-lightning-free" in joined
    assert "requested=opencode/x-preview-f-free" in joined
    assert raw["needle_offset"] >= 0 and raw["log_bytes"] > 0
    assert f"/actions/runs/{RESUMED}/logs" in raw["source"]
    resil = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    rjoined = "\n".join(resil.get("matching_lines", []))
    assert "Operational recovery dispatched from snapshot cycle/core/evaluation/" \
           f"{RESUMED}/team" in rjoined
    assert "Core finalizer: team=success audit=failure integrate=skipped" in rjoined
    assert f"https://github.com/Mickalive/LexMachina/actions/runs/{RUN}" in rjoined
    jobs = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s["conclusion"] for s in by_name["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"


def test_resumed_benchmark_artifacts_operational_only_and_disclosed() -> None:
    for rel, want in NEW_SHAS.items():
        p = REPO / rel
        assert p.is_file(), rel
        assert hashlib.sha256(p.read_bytes()).hexdigest() == want, rel
    instrument_text = (REPO / NEW_INSTRUMENT).read_text(encoding="utf-8")
    assert "from evaluation import mapping_free_recall_falsifier as M" in instrument_text
    assert "M.measure(" in instrument_text
    new = _load(REPO / NEW_JSON)
    assert new["schema"] == "lex-evaluation-minimal-falsifier-v68/1"
    assert new["run_id"] == "test_51897611594"
    assert new["verdict"] == "PRODUCT_FALSIFIED"
    assert new["exit_code"] == 1
    assert new["falsification_proven"] is True
    assert new["n_questions_measured"] == 3
    assert new["n_gates"] == 18
    assert new["n_passed"] == 11
    assert new["n_failed"] == 4
    assert new["n_reported"] == 3
    assert new["non_vacuity"]["all_hold"] is True
    assert new["no_new_thresholds"] is True
    assert new["no_174k_benchmark_rerun"] is True
    assert new["entry_point"] == "python -m evaluation.minimal_falsifier_v68"
    assert new["instrument"] == {
        "path": NEW_INSTRUMENT, "sha256": NEW_SHAS[NEW_INSTRUMENT]}
    assert new["reused_measurement_module"]["sha256"] == (
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302")
    assert sorted(new["reused_measurement_module"]["functions_reused"]) == sorted([
        "admissibility", "counter_authority_surface", "measure", "non_vacuity",
        "verdict_of"])
    assert new["product_mount_head"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
    assert new["direction_version"] == 68
    assert new["packets_measured"] == ["39319405429"]
    assert new["packet_json_sha256"] == {
        "39319405429":
            "32ac812626e679c357822543d0b2e78e62c0e95a9a1b233d1ec89d7cb7b6ac70"}
    assert sorted(g["gate"] for g in new["failed_gates"]) == sorted([
        "mf::concept_coverage::39319405429::de-kapitalverletzung",
        "mf::counter_authority_surface::39319405429::de-kapitalverletzung",
        "mf::counter_authority_surface::39319405429::fr-bail-entretien",
        "mf::counter_authority_surface::39319405429::it-responsabilita-medica",
    ])
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session", "owner_decision_required"):
        assert new[key] is False, key
    old = _load(REPO / ACCEPTED_RECORD)
    a = json.loads(json.dumps(old))
    b = json.loads(json.dumps(new))
    for k in NORMALIZED_DROP:
        a.pop(k, None)
        b.pop(k, None)
    assert a == b
    assert hashlib.sha256((REPO / ACCEPTED_RECORD).read_bytes()).hexdigest() == (
        ACCEPTED_RECORD_SHA)
    gate = _load(REPO / ACCEPTED_GATE)
    assert gate["gate"] == "PASS" and gate["safe_to_integrate"] is True
    md_text = (REPO / NEW_MD).read_text(encoding="utf-8")
    assert "PRODUCT_FALSIFIED" in md_text
    assert "Claim ceiling" in md_text
    assert "minimal_falsifier_v68" in md_text
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert "OPERATIONAL_ONLY_NON_CLAIM_BEARING" in json.dumps(rec)


def test_prior_deliverable_and_prior_snapshot_validation_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{PRIOR_RESUME}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 31 and prior["n_failed"] == 0
    obs = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{PRIOR_OBSERVABLE}.json")
    assert obs["n_checks"] == 29 and obs["n_failed"] == 0
    prior_leg = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{PRIOR_AUDIT_LEG}.json")
    assert prior_leg["n_checks"] == 30 and prior_leg["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51897005683_AUDIT_READY.md"
    assert report.is_file() and "PENDING_INDEPENDENT_AUDIT" in report.read_text()
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{PRIOR_RESUME}.json")
    assert gate["verdict"] == "ALL_CHECKS_PASS" and gate["n_failed"] == 0
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{PRIOR_RESUME}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    nested = _load(ORCH / f"{PRIOR_RESUME}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"


def test_state_append_only_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    assert state["continue_recommended"] is False
    assert state["packet_admitted"] is False
    assert state["machine_gate_ready"] is False
    assert state["human_gate_ready"] is False
    assert state["owner_decision_required"] is False
    for prior_run in (51871290330, 51874691823, 51879788899, 51881282084,
                      51886336530, 51889945393, 51891621989, PRIOR_AUDIT_LEG,
                      PRIOR_RESUME):
        block = state.get(f"operational_resume_{prior_run}")
        assert block and block.get("run_id") == prior_run, prior_run
        assert block.get("accepted_as_evidence") is False, prior_run
    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN and cur["resumed_run_id"] == RESUMED
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert cur["diagnosis"]["failure_class"] == (
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED")
    assert cur["diagnosis"]["platform_logs_available"] is True
    assert cur["diagnosis"]["model_pool_selected"] == "opencode/nemotron-3.5-lightning-free"
    disc = cur["resumed_snapshot_disclosure"]
    assert disc["classification"] == "OPERATIONAL_ONLY_NON_CLAIM_BEARING_ZERO_DELTA_REPEAT"
    assert disc["cited_in_evidence_refs"] is False
    assert disc["supersedes_benchmark_of_record"] is False
    assert disc["normalized_identical_to_accepted_record"] is True
    assert sorted(disc["new_artifacts"]) == sorted([NEW_INSTRUMENT, NEW_JSON, NEW_MD])
    assert f"prior_next_recommendation_before_{RUN}" in state
    assert str(RUN) in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    for rel in (NEW_INSTRUMENT, NEW_JSON, NEW_MD):
        assert rel not in state["evidence_refs"], rel
    upd = state.get(f"state_update_{RUN}")
    assert upd and upd["operational_only"] is True
    assert upd["accepted_as_evidence"] is False
    assert upd["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert upd["accepted_run_id_unchanged"] == 40258497460


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane[f"operational_resume_{RUN}"]["run_id"] == RUN
    assert root[f"operational_resume_{RUN}"] == lane[f"operational_resume_{RUN}"]


def test_deliverable_pins_unchanged() -> None:
    for rel, want in PINS.items():
        got = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        assert got == want, rel


def test_no_measurement_rerun_for_these_runs() -> None:
    for run in (PRIOR_RESUME, RESUMED, RUN):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)
    mf_dir = REPO / "results" / "evaluation" / "minimal_falsifier_v68"
    assert sorted(p.name for p in mf_dir.glob("*") if p.is_file()) == [
        "test_51897611594.json", "test_51897611594.md"]
    state = _load(REPO / "state" / "evaluation.json")
    for rel in (NEW_JSON, NEW_MD):
        assert rel not in state["evidence_refs"], rel


def test_no_audit_artifacts_for_resumed_run() -> None:
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md").exists()


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51899528771_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "Claim ceiling" in text
    assert NEW_JSON in text
    assert NEW_INSTRUMENT in text
    assert "OPERATIONAL_ONLY" in text
    assert "non-claim-bearing" in text.lower()
    assert "51871290330" in text
    assert "31/31 checks" in text
