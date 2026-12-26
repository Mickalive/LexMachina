#!/usr/bin/env python3
"""Regression tests for the run-51879788899 operational resume artifacts.

Run 51874691823 produced a complete, validated v68 snapshot (71d14f10) but its
team job exited 78 because the control-plane wrapper's 2700-second work quantum
expired (LEX_WORK_QUANTUM_EXPIRED).  Run 51879788899 resumes that snapshot
without re-deriving any measurement.

These tests pin the committed machine artifacts, the append-only state
bookkeeping, and the fail-closed posture so a later cycle cannot silently
declare acceptance or lose the preserved prior resume.

Run: python3 -m pytest tests/evaluation/test_operational_resume_51879788899.py -q
  or python3 tests/evaluation/test_operational_resume_51879788899.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = 51879788899
RESUMED = 51874691823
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
        f"{RUN}_team_step_raw_{RESUMED}.json",
        f"{RUN}_resilience_raw_{RESUMED}.json",
    ):
        rec = _load(ORCH / name)
        assert rec.get("source", "").startswith("GET "), name
        assert rec.get("fetched_at_utc"), name


def test_team_log_excerpt_shows_quantum_expired_exit_78() -> None:
    rec = _load(ORCH / f"{RUN}_team_step_raw_{RESUMED}.json")
    assert len(rec["log_sha256"]) == 64
    assert rec["log_bytes"] > 0
    assert rec["needle_offset"] > 0
    cleaned = _clean(rec["excerpt"])
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2500" in cleaned
    assert "Process completed with exit code 78" in cleaned
    assert "Agent quantum ended cleanly" in cleaned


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


def test_resilience_record_dispatched_resume_from_snapshot() -> None:
    rec = _load(ORCH / f"{RUN}_resilience_raw_{RESUMED}.json")
    lines = [_clean(ln) for ln in rec["matching_lines"]]
    assert (f"Operational recovery dispatched from snapshot "
            f"cycle/core/evaluation/{RESUMED}/team") in lines


def test_resume_record_verdict_and_fail_closed_posture() -> None:
    rec = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RUN}.json")
    assert rec["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert rec["exit_code"] == 0
    assert rec["n_checks"] == rec["n_passed"] == 25
    assert rec["n_failed"] == 0
    assert rec["failure_class"]["name"] == "AGENT_WORK_QUANTUM_EXPIRED_RC78"
    posture = rec["posture"]
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        assert posture[key] is False, key
    assert rec["serve_verdict_issued"] is False
    assert rec["no_frozen_edits"] is True
    assert rec["no_bar_movement"] is True
    assert rec["no_universal_174k_benchmarks"] is True


def test_state_is_append_only_and_preserves_prior_resume() -> None:
    state = _load(REPO / "state" / "evaluation.json")
    assert state["github_run"] == RUN
    assert state["accepted_run_id"] == 40258497460
    assert state["direction_version"] == 68
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert state["accepted_as_evidence"] is False
    # prior resume block untouched
    prior = state.get("operational_resume_51874691823")
    assert prior and prior.get("run_id") == 51874691823
    assert prior.get("accepted_as_evidence") is False
    # this resume block
    cur = state.get("operational_resume_51879788899")
    assert cur and cur.get("run_id") == RUN
    assert cur.get("resumed_run_id") == RESUMED
    assert cur.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
    assert cur.get("accepted_as_evidence") is False
    # superseded recommendation preserved verbatim, not overwritten
    assert "prior_next_recommendation_before_51879788899" in state
    assert "51874691823" in state["prior_next_recommendation_before_51879788899"]
    assert "51879788899" in state["next_recommendation"]
    assert state["evidence_refs_n"] == len(state["evidence_refs"])


def test_root_and_lane_state_parity() -> None:
    root = _load(REPO / "state" / "evaluation.json")
    lane = _load(REPO / "evaluation" / "state" / "evaluation.json")
    for key in ("accepted_run_id", "direction_version", "github_run"):
        assert root[key] == lane[key], key
    assert root["github_run"] == RUN
    assert lane["operational_resume_51879788899"]["run_id"] == RUN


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


def test_no_measurement_rerun_for_either_run() -> None:
    for run in (RESUMED, RUN):
        for tmpl in (
            "results/evaluation/fast_mvp_current_head_ca_falsifier/{}.json",
            "results/evaluation/d2_path_scope_probe/{}.json",
            "results/evaluation/v68_item2_precondition_gate/{}.json",
            "results/evaluation/fast_mvp_retrieval_recall_benchmark/{}.json",
        ):
            assert not (REPO / tmpl.format(run)).exists(), (run, tmpl)


def test_prior_resume_artifacts_remain_intact() -> None:
    prior = _load(REPO / "results" / "evaluation" / "operational_resume" / f"{RESUMED}.json")
    assert prior["verdict"] == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
    assert prior["n_checks"] == 17 and prior["n_failed"] == 0
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51873947997_AUDIT_READY.md"
    assert report.is_file() and report.stat().st_size > 0


def test_report_of_record_exists_with_claim_ceiling() -> None:
    report = REPO / "reports" / "evaluation" / "OPERATIONAL_RESUME_51874691823_AUDIT_READY.md"
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert "51879788899" in text
    assert "LEX_WORK_QUANTUM_EXPIRED" in text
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
