#!/usr/bin/env python3
"""Regression tests for the run-51881282084 operational resume artifacts.

Run 51880814588 resumed producer snapshot 8b78f421 (already complete) and its
team job exited 67 with ``##[error]LEX_ZERO_DELTA_REPAIR``: the control-plane
wrapper's delta guard fired because HEAD and the working tree were unchanged.
Run 51879788899 -- the run that COMMITTED that snapshot with a successful team
job -- lost its independent audit leg to the provider free-usage limit
(``rc=1``, unclassified by AUTH_RE/NETWORK_RE), which is why the snapshot is
still unaudited.  Run 51881282084 diagnoses both legs and re-verifies the
deliverable without re-deriving any measurement.

These tests pin the committed machine artifacts, the append-only state
bookkeeping, and the fail-closed posture so a later cycle cannot silently
declare acceptance or lose the preserved prior resumes.

Run: python3 tests/evaluation/test_operational_resume_51881282084.py
  or python3 -m pytest tests/evaluation/test_operational_resume_51881282084.py -q
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51881282084
RESUMED = 51880814588
AUDIT_FAILED = 51879788899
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
        f"{RUN}_run_{AUDIT_FAILED}.json",
        f"{RUN}_run_{RUN}.json",
        f"{RUN}_jobs_{RESUMED}.json",
        f"{RUN}_jobs_{AUDIT_FAILED}.json",
        f"{RUN}_team_step_raw_{RESUMED}.json",
        f"{RUN}_audit_step_raw_{AUDIT_FAILED}.json",
        f"{RUN}_resilience_raw_{RESUMED}.json",
    ):
        rec = _load(ORCH / name)
        assert rec.get("source", "").startswith("GET "), name
        assert rec.get("fetched_at_utc"), name


def test_team_log_excerpt_shows_zero_delta_guard_exit_67() -> None:
    rec = _load(ORCH / f"{RUN}_team_step_raw_{RESUMED}.json")
    assert len(rec["log_sha256"]) == 64
    assert rec["log_bytes"] > 0
    assert rec["needle_offset"] > 0
    assert rec["needle"] == "##[error]LEX_ZERO_DELTA_REPAIR"
    cleaned = _clean(rec["excerpt"])
    assert "LEX_ZERO_DELTA_REPAIR" in cleaned
    joined = cleaned + "\n" + "\n".join(_clean(x) for x in rec["matching_lines"])
    assert "Process completed with exit code 67" in joined
    assert "nothing to commit, working tree clean" in joined


def test_jobs_record_has_skipped_guards_and_audit() -> None:
    rec = _load(ORCH / f"{RUN}_jobs_{RESUMED}.json")
    by_name = {j["name"]: j for j in rec["jobs"]}
    team = by_name["team"]
    assert team["conclusion"] == "failure"
    failed = [s["name"] for s in team["steps"] if s["conclusion"] == "failure"]
    assert failed == ["Run lane cycle"]
    skipped = {s["name"] for s in team["steps"] if s["conclusion"] == "skipped"}
    assert "Validate active MVP producer state" in skipped
    assert "Enforce lane write scope" in skipped
    assert by_name["audit"]["conclusion"] == "skipped"
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"


def test_coupled_audit_leg_failure_is_evidenced() -> None:
    rec = _load(ORCH / f"{RUN}_jobs_{AUDIT_FAILED}.json")
    by_name = {j["name"]: j for j in rec["jobs"]}
    assert by_name["team"]["conclusion"] == "success"      # producer was fine
    assert by_name["audit"]["conclusion"] == "failure"
    failed = [s["name"] for s in by_name["audit"]["steps"]
              if s["conclusion"] == "failure"]
    assert failed == ["Independent audit"]
    raw = _load(ORCH / f"{RUN}_audit_step_raw_{AUDIT_FAILED}.json")
    lines = [_clean(x) for x in raw["matching_lines"]]
    assert any("Free usage limit reached" in x for x in lines)
    assert any("OpenCode failed without transient/auth signature (rc=1)" in x
               for x in lines)


def test_wrapper_regexes_do_not_cover_the_quota_error() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    a3 = next(c for c in rec["checks"] if c["id"] == "A3_wrapper_regexes_do_not_classify_the_quota_error")
    assert a3["pass"] is True
    detail = a3["detail"]
    assert detail["auth_re_matches"] is False
    assert detail["network_re_matches"] is False
    assert "control_plane_scope" in detail     # recorded, never edited


def test_resilience_record_dispatched_resume_from_snapshot() -> None:
    rec = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    lines = [_clean(ln) for ln in rec["matching_lines"]]
    assert (f"Operational recovery dispatched from snapshot "
            f"cycle/core/evaluation/{RESUMED}/team") in lines


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 32
    assert rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == "ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE"
    assert rec["failure_class"]["coupled_leg"]["run_id"] == AUDIT_FAILED
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True


def test_state_is_append_only_and_preserves_prior_resumes() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    # both prior resume blocks untouched
    for prior_run in (51874691823, AUDIT_FAILED):
        prior = state.get(f"operational_resume_{prior_run}")
        assert prior and prior.get("run_id") == prior_run, prior_run
        assert prior.get("accepted_as_evidence") is False, prior_run
    cur = state.get("operational_resume_51881282084")
    assert cur and cur["run_id"] == RUN
    assert cur["resumed_run_id"] == RESUMED
    assert cur["status"] == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur["accepted_as_evidence"] is False
    assert cur["diagnosis"]["coupled_leg"]["run_id"] == AUDIT_FAILED
    # superseded recommendation preserved verbatim, not overwritten
    assert "prior_next_recommendation_before_51881282084" in state
    # the archived recommendation is the one written by the run this resume
    # follows (51879788899, itself describing the 51874691823 resume) - it must
    # be preserved verbatim, not rewritten to mention this run.
    archived = state["prior_next_recommendation_before_51881282084"]
    assert str(AUDIT_FAILED) in archived and str(51874691823) in archived
    assert str(RESUMED) not in archived
    assert str(RUN) in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane["operational_resume_51881282084"]["run_id"] == RUN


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
    for run in (RESUMED, RUN, AUDIT_FAILED):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
            "results/evaluation/retrieval_counter_authority_benchmark/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)


def test_prior_resume_artifacts_remain_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{AUDIT_FAILED}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 25 and prior["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51874691823_AUDIT_READY.md"
    assert report.is_file() and report.stat().st_size > 0


def test_this_cycle_lane_suite_and_integrity_gate_pass() -> None:
    suite = _load(REPO / "results" / "evaluation" / "lane_suite" / f"{RUN}.json")
    assert suite["overall_pass"] is True and suite["n_failed"] == 0
    assert suite["n_passed"] == 88
    gate = _load(REPO / "results" / "evaluation" / "state_integrity_gate" / f"{RUN}.json")
    assert gate["verdict"] == "ALL_CHECKS_PASS" and gate["n_failed"] == 0
    nested = _load(ORCH / f"{RUN}_nested_evidence_refs.json")
    assert nested["verdict"] == "NESTED_REFS_RESOLVED"
    assert nested["n_unresolved"] == 0 and nested["n_top_level_unresolved"] == 0
    pre = _load(ORCH / f"{RUN}_preflight_live.json")
    assert pre["verdict"] == "SCOPE_CLEAN" and pre["n_violations"] == 0


def test_ci_pytest_list_probe_discloses_pre_existing_failures() -> None:
    """The temporarily-installed pytest revealed 6 failures; all 6 must be
    proven pre-existing on the snapshot and the environment must be restored."""
    rec = _load(ORCH / "51881282084_ci_pytest_list_probe.json")
    assert rec["pytest_temporarily_installed"] is True
    assert "uninstall" in rec["environment_restored_after_probe"]
    live = rec["live_worktree_result"]
    assert len(live["failed_tests"]) == 6
    assert live["returncode"] != 0
    assert "291 passed" in live["summary"]
    repro = rec["pristine_snapshot_reproduction"]
    assert repro["executed"] is True
    assert repro["worktree_head"] == "8b78f4216b4c02d244e02a1004c6f1334d198936"
    assert repro["classification"] == "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
    assert repro["result"]["failed_tests"] == live["failed_tests"]
    assert rec["product_measurement"] is False
    # pytest must be absent again so lane_suite behaves as contracted
    import importlib.util
    assert importlib.util.find_spec("pytest") is None
    # the resume instrument pins the same conclusion as check N3
    resume = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    n3 = next(c for c in resume["checks"]
              if c["id"] == "N3_ci_pytest_list_failures_are_pre_existing_and_environment_restored")
    assert n3["pass"] is True
    assert n3["detail"]["classification"] == "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
    assert n3["detail"]["pytest_absent_after_restore"] is True


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51880814588_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert "51881282084" in text
    assert "LEX_ZERO_DELTA_REPAIR" in text
    assert "Free usage limit reached" in text
    assert "Claim ceiling" in text
    assert "PENDING_INDEPENDENT_AUDIT" in text


def test_quarantined_pair_preserved_and_not_cited_as_audit_gate() -> None:
    for rel in ("results/audit/evaluation/CYCLE_51873947997_GATE.json",
                "reports/audit/evaluation/CYCLE_51873947997.md"):
        assert (REPO / rel).is_file(), rel
    state = _load(REPO / "state" / "evaluation.json")
    assert "results/audit/evaluation/CYCLE_51873947997_GATE.json" not in state["evidence_refs"]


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
