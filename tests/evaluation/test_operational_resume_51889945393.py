#!/usr/bin/env python3
"""Regression tests for the run-51889945393 operational resume artifacts.

Run 51886336530 completed the whole v68 operational-resume deliverable and its team
job exited SUCCESS with every step success, including ``Validate active MVP producer
state``, ``Enforce lane write scope`` and ``Persist team snapshot`` (committing the
deliverable as 9123e6c0).  Its audit job then FAILED at ``Independent audit`` with
the provider message ``Error: Free usage limit reached`` followed by ``OpenCode
failed without transient/auth signature (rc=1)`` and exit code 1, so the audit
scope/persist steps and integrate were skipped and nothing was promoted.  This run
resumes that snapshot, diagnoses the audit-leg failure and re-verifies the
deliverable without re-deriving any measurement.

These tests pin the committed machine artifacts, the append-only state bookkeeping
and the fail-closed posture so a later cycle cannot silently declare acceptance or
lose the preserved prior resumes.

Run: python3 tests/evaluation/test_operational_resume_51889945393.py
  or python3 -m pytest tests/evaluation/test_operational_resume_51889945393.py -q
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51889945393
RESUMED = 51886336530
PRIOR_RESUME = 51881282084
PRIOR_AUDIT_LEG = 51879788899
ORCH = REPO / "results" / "evaluation" / "orchestration"

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s*")


def _clean(text: str) -> str:
    return "\n".join(_TS.sub("", _ANSI.sub("", ln)).strip()
                     for ln in text.splitlines())


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_platform_evidence_commit_exists_for_this_run() -> None:
    for name in (
        f"{RUN}_run_{RESUMED}.json",
        f"{RUN}_run_{RUN}.json",
        f"{RUN}_jobs_{RESUMED}.json",
        f"{RUN}_audit_step_raw_{RESUMED}.json",
        f"{RUN}_resilience_raw_{RESUMED}.json",
    ):
        rec = _load(ORCH / name)
        assert rec.get("source", "").startswith("GET "), name
        assert rec.get("fetched_at_utc"), name


def test_audit_log_shows_free_usage_limit_and_unclassified_rc1() -> None:
    rec = _load(ORCH / f"{RUN}_audit_step_raw_{RESUMED}.json")
    assert len(rec["log_sha256"]) == 64
    assert rec["log_bytes"] > 0
    assert rec["needle_offset"] > 0
    assert rec["needle"] == "Free usage limit reached"
    assert f"/actions/runs/{RESUMED}/logs" in rec["source"]
    cleaned = _clean(rec["excerpt"])
    joined = cleaned + "\n" + "\n".join(_clean(x) for x in rec["matching_lines"])
    assert "Free usage limit reached" in joined
    assert "OpenCode failed without transient/auth signature (rc=1)" in joined
    assert "Process completed with exit code 1" in joined
    assert "selected=opencode/mimo-v2.6-flash-free" in joined
    assert "requested=opencode/x-preview-f-free" in joined


def test_jobs_record_team_success_audit_failed_scope_steps_skipped() -> None:
    rec = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in rec["jobs"]}
    team = by_name["team"]
    assert team["conclusion"] == "success"
    concl = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert concl["Run lane cycle"] == "success"
    assert concl["Validate active MVP producer state"] == "success"
    assert concl["Enforce lane write scope"] == "success"
    assert concl["Persist team snapshot"] == "success"
    audit = by_name["audit"]
    assert audit["conclusion"] == "failure"
    failed = [s["name"] for s in audit["steps"] if s["conclusion"] == "failure"]
    assert failed == ["Independent audit"]
    skipped = {s["name"] for s in audit["steps"] if s["conclusion"] == "skipped"}
    assert "Enforce audit scope and read gate" in skipped
    assert "Persist audit snapshot" in skipped
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"


def test_resilience_record_dispatched_resume_from_snapshot() -> None:
    rec = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    lines = [_clean(ln) for ln in rec["matching_lines"]]
    assert (f"Operational recovery dispatched from snapshot "
            f"cycle/core/evaluation/{RESUMED}/team") in lines
    assert "Core finalizer: team=success audit=failure integrate=skipped" in lines


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 30
    assert rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == \
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
    assert rec["resumed_run_id"] == RESUMED
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True


def test_snapshot_completeness_checks_all_hold() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    by_id = {c["id"]: c for c in rec["checks"]}
    for cid in (
        "C1_resumed_deliverable_resume_record_complete",
        "C2_resumed_report_of_record_complete_with_claim_ceiling",
        "C3_resumed_state_integrity_gate_passed",
        "C4_resumed_lane_suite_passed",
        "C5_resumed_nested_refs_guard_resolved",
        "C6_resumed_write_scope_preflight_clean",
        "D1_team_job_succeeded_all_steps_including_validation_and_scope",
        "D2_audit_job_failed_at_independent_audit_only",
        "D4_audit_log_shows_free_usage_limit_and_unclassified_rc1",
        "D6_persist_step_committed_snapshot_head_of_this_worktree",
        "P1_live_write_scope_preflight_clean",
        "P2_state_satisfies_the_workflow_validate_predicate",
    ):
        assert by_id[cid]["pass"] is True, cid


def test_state_is_append_only_and_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    assert state["continue_recommended"] is False
    for prior_run in (51874691823, PRIOR_AUDIT_LEG, PRIOR_RESUME, RESUMED):
        prior = state.get(f"operational_resume_{prior_run}")
        assert prior and prior.get("run_id") == prior_run, prior_run
        assert prior.get("accepted_as_evidence") is False, prior_run
    cur = state.get(f"operational_resume_{RUN}")
    assert cur and cur["run_id"] == RUN
    assert cur["resumed_run_id"] == RESUMED
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["diagnosis"]["failure_class"] == \
        "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
    assert cur["diagnosis"]["prior_audit_leg"]["run_id"] == PRIOR_AUDIT_LEG
    # superseded recommendation preserved verbatim, not overwritten
    assert f"prior_next_recommendation_before_{RUN}" in state
    archived = state[f"prior_next_recommendation_before_{RUN}"]
    assert str(RESUMED) in archived and str(PRIOR_RESUME) in archived
    assert str(RUN) not in archived
    assert str(RUN) in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane[f"operational_resume_{RUN}"]["run_id"] == RUN


def test_deliverable_pins_unchanged() -> None:
    import hashlib
    pins = {
        "results/evaluation/v68_correction_of_record/51871290330.json":
            "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
        "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md":
            "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86",
        "results/evaluation/v68_item2_precondition_gate/50370939399.json":
            "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7",
        "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json":
            "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592",
    }
    for rel, want in pins.items():
        got = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        assert got == want, rel


def test_no_measurement_rerun_for_these_runs() -> None:
    for run in (PRIOR_AUDIT_LEG, 51880814588, PRIOR_RESUME, RESUMED, RUN):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
            "results/evaluation/post_repair_family_ca_falsifier/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)


def test_prior_resume_artifacts_remain_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RESUMED}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 30 and prior["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51881282084_AUDIT_READY.md"
    assert report.is_file() and report.stat().st_size > 0


def test_this_cycle_lane_suite_and_integrity_gate_pass() -> None:
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RUN}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    assert suite["n_passed"] == 88
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{RUN}.json")
    assert gate["verdict"] == "ALL_CHECKS_PASS" and gate["n_failed"] == 0
    neg = _load(REPO / "results" / "evaluation" / "state_integrity_gate" /
                f"{RUN}_selfref_negative.json")
    assert neg["verdict"] == "AT_LEAST_ONE_CHECK_FAILED" and neg["n_failed"] == 2
    nested = _load(ORCH / f"{RUN}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"
    assert nested["n_unresolved"] == 0 and nested["n_top_level_unresolved"] == 0
    for name in (f"{RUN}_preflight_live.json", f"{RUN}_preflight_final.json"):
        pre = _load(ORCH / name)
        assert pre["verdict"] == "SCOPE_CLEAN" and pre["n_violations"] == 0, name


def test_pytest_environment_disclosure_is_reused_not_rerun() -> None:
    rec = _load(ORCH / f"{PRIOR_RESUME}_ci_pytest_list_probe.json")
    assert rec["pytest_temporarily_installed"] is True
    assert len(rec["live_worktree_result"]["failed_tests"]) == 6
    assert rec["pristine_snapshot_reproduction"]["classification"] == \
        "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
    import importlib.util
    assert importlib.util.find_spec("pytest") is None, \
        "this cycle must not reinstall pytest; the probe is reused, not re-run"
    resume = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    n2 = next(c for c in resume["checks"]
              if c["id"] == "N2_prior_ci_pytest_list_disclosure_reused_and_environment_restored")
    assert n2["pass"] is True
    assert n2["detail"]["pytest_absent_in_this_cycle"] is True


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51886336530_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert str(RESUMED) in text and str(RUN) in text
    assert "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED" in text
    assert "Free usage limit reached" in text
    assert "Claim ceiling" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text
    assert "no product/corpus network use" in text


def test_quarantined_pair_preserved_and_not_cited_as_audit_gate() -> None:
    for rel in ("results/audit/evaluation/CYCLE_51873947997_GATE.json",
                "reports/audit/evaluation/CYCLE_51873947997.md"):
        assert (REPO / rel).is_file(), rel
    state = _load(REPO / "state" / "evaluation.json")
    assert "results/audit/evaluation/CYCLE_51873947997_GATE.json" not in state["evidence_refs"]
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    q1 = next(c for c in rec["checks"] if c["id"] == "Q1_state_does_not_cite_minted_gate_as_audit")
    assert q1["pass"] is True


if __name__ == "__main__":  # pragma: no cover - direct execution fallback
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"[PASS] {name}")
            except AssertionError as exc:
                failures += 1
                print(f"[FAIL] {name}: {exc}")
    raise SystemExit(1 if failures else 0)
