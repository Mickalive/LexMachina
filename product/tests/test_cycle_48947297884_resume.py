"""Operational-resume verification for run 48947297884 (audit-readiness pin).

Run 48947297884's producer committed a real family-regeneration delta
(4th fixed-path server/served bundle + the ``family_role_completeness`` block
in ``product/content_family_probe.py``) but the workflow never produced an
audit gate.  This module pins the resume evidence so the snapshot is
audit-ready without re-deriving the producer's measurement:

* the committed orchestration diagnosis says exactly what the public run/jobs
  record and refs prove (``TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE`` /
  ``OBSERVED_QUANTUM_EXPIRED``, ``COMMITTED_DELTA``, ``UNADJUDICATED``, no
  gate), and asserts no cause it could not observe;
* the committed verification record's numbers reproduce from the committed
  family artifact and served-slice summary, and its raw pytest logs hash to
  the committed bytes;
* the producer report exists and states the measured pre-existing failure
  counts (4 in ``test_cycle_40168184617.py`` + 1 in
  ``test_cycle_40182739499.py`` = 5), correcting the prior state's "3".

Reported-only / operational: no frozen bar, rubric, threshold, serve verdict,
packet admission or acceptance is asserted.  Nothing here rewrites a
historical artifact.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "48947297884"
SNAPSHOT_HEAD = "1f6e1a697ed60ebfe15614cc3415a80ed1a7f3ca"
PREDECESSOR_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

RESUME_DIR = ROOT / "results" / "product" / "resume_48947297884"
VERIFICATION = RESUME_DIR / "verification.json"
DIAGNOSIS = (ROOT / "results" / "product" / "orchestration"
             / f"CYCLE_{RUN_ID}_resume_diagnosis.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
FAMILY = (ROOT / "results" / "product" / "counter_content_family"
          / f"CYCLE_{RUN_ID}.json")
SERVED_SUMMARY = ROOT / "results" / "product" / "server_slice" / RUN_ID / "summary.json"

FORBIDDEN_VERDICT_KEYS = (
    "gate", "safe_to_integrate", "human_gate_ready",
    "ready_for_owner_session", "packet_admitted",
)


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing committed artifact: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def verification() -> dict:
    return _load(VERIFICATION)


@pytest.fixture(scope="module")
def diagnosis() -> dict:
    return _load(DIAGNOSIS)


def test_diagnosis_names_only_what_the_refs_prove(diagnosis: dict) -> None:
    assert diagnosis["run_id"] == RUN_ID
    orch = diagnosis["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["failed_step"] == "Run lane cycle"
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in mech["claim"]
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    delta = diagnosis["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    adj = diagnosis["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    # A producer artifact must never mint a verdict.
    for key in FORBIDDEN_VERDICT_KEYS:
        assert key not in diagnosis, key
        assert key not in adj, key


def test_raw_run_jobs_snapshot_records_the_quantum_and_skips() -> None:
    raw = _load(ROOT / "results" / "product" / "orchestration"
                / f"CYCLE_{RUN_ID}_run_jobs_raw.json")
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    jobs = {j["name"]: j for j in raw["jobs"]}
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "failure"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    ann = raw["annotations"][str(jobs["team"]["id"])]
    messages = [a.get("message") for a in ann]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2722" in messages
    assert "Process completed with exit code 78." in messages


def test_changed_file_count_matches_the_committed_snapshot() -> None:
    # The diagnosis measured the snapshot against origin/lab/product at resume
    # time.  Both commits are history, so the 9-file delta is reproducible
    # without depending on which refs the remote still exposes.
    probe = subprocess.run(
        ["git", "diff", "--name-only", PREDECESSOR_HEAD, SNAPSHOT_HEAD],
        cwd=str(ROOT), capture_output=True, text=True,
    )
    if probe.returncode != 0 or not probe.stdout.strip():
        pytest.skip("snapshot commits are not present in this checkout")
    paths = [p for p in probe.stdout.splitlines() if p]
    assert len(paths) == 9, paths
    assert all(
        p.startswith(("product/", "results/product/", "state/product.json"))
        for p in paths
    ), paths


def test_verification_numbers_reproduce_from_committed_artifacts(
        verification: dict) -> None:
    fam = _load(FAMILY)
    summary = _load(SERVED_SUMMARY)
    total = fam["fixed_path_family"]["totals"]
    delivered = verification["deliverable"]

    assert delivered["fixed_path_bundles"] == total["n_bundles"] == 53
    assert delivered["verified_rows"] == total["n_verified"] == 64
    assert delivered["verified_defective_rows"] == 0
    assert delivered["defect_histogram"] == total["defect_histogram"]
    for cls in ("D2_letterhead_zone", "D3_markup_residue",
                "D4_language_marker_mismatch"):
        assert delivered["defect_histogram"][cls] == 0
    assert delivered["false_reject_count"] == fam["false_reject_count"] == 0
    assert delivered["confirmed_sound_row"]["still_verified"] is True
    assert delivered["confirmed_sound_row"]["defects"] == []

    frc = fam["family_role_completeness"]
    assert delivered["family_verdict"] == frc["verdict"] == "FAMILY_REGENERATED"
    assert delivered["family_met"] is True
    assert delivered["family_roles"] == {
        role: {
            "frozen": info["frozen_family_count"],
            "post_repair": info["post_repair_count"],
            "superset": info["superset"],
            "verified": info["n_verified"],
            "defective": info["n_verified_defective"],
        }
        for role, info in frc["roles"].items()
    }
    assert delivered["family_roles"]["server/served"]["post_repair"] == 4
    assert delivered["family_roles"]["offline/rent-default"]["post_repair"] >= 11
    assert fam["ordered_work_2_success_rule"]["met"] is True

    assert delivered["served_verdict"] == summary["verdict"] == "PASS"
    assert delivered["served_checks_passed"] == delivered["served_checks_total"] == 10
    assert delivered["page_contract_assertions"] == 82


def test_verification_raw_logs_hash_and_counts(verification: dict) -> None:
    cmds = verification["commands"]
    for key in ("deliverable_tests", "known_pre_existing_failures",
                "state_register_pre_existing_failures"):
        entry = cmds[key]
        log = ROOT / entry["log"]
        assert log.is_file(), log
        assert entry["log_sha256"] == _sha256(log)
        text = log.read_text(encoding="utf-8", errors="replace")
        if entry["failed"]:
            m = re.search(r"(\d+) failed, (\d+) passed", text)
            assert m, text[-400:]
            assert (int(m.group(1)), int(m.group(2))) == (
                entry["failed"], entry["passed"])
        else:
            assert "failed" not in text.splitlines()[-1]

    other = cmds["state_register_pre_existing_failures"]
    assert other["failed"] == 7 and other["passed"] == 45
    assert "7 failed, 45 passed" in (
        (ROOT / other["log"]).read_text(encoding="utf-8", errors="replace"))
    assert "pre-existing" in other["a_b_baseline"]

    pre = cmds["known_pre_existing_failures"]
    # The state previously said "3" for test_cycle_40168184617.py.  The
    # measured count is 4; the report and artifact must agree with the run.
    assert pre["count_by_file"]["product/tests/test_cycle_40168184617.py"] == 4
    assert pre["count_by_file"]["product/tests/test_cycle_40182739499.py"] == 1
    assert pre["failed"] == 5 and pre["passed"] == 19
    assert len(pre["failing_test_ids"]) == 5
    assert pre["classification"] == (
        "ENVIRONMENTAL_HISTORICAL_NOT_INTRODUCED_BY_THIS_CYCLE")


def test_report_exists_and_publishes_the_measured_failure_counts() -> None:
    assert REPORT.is_file(), REPORT
    text = REPORT.read_text(encoding="utf-8")
    assert RUN_ID in text
    assert f"CYCLE_{RUN_ID}_resume_diagnosis.json" in text
    assert "FAMILY_REGENERATED" in text
    # The corrected per-file counts are visible, not hidden in state prose.
    assert "test_cycle_40168184617.py" in text
    assert "4" in text and "test_cycle_40182739499.py" in text
    assert "5 failed, 19 passed" in text
    # No verdict may be minted by a producer report.
    assert "gate=PASS" not in text or "no gate" in text.lower()


def test_resume_run_record_and_report_are_present_and_fail_closed() -> None:
    """The resuming run (48951438676) discloses itself and mints nothing."""
    resume_run = "48951438676"
    state = _load(ROOT / "state" / "product.json")
    block = state[f"cycle_{resume_run}_operational_resume"]
    assert block["resume_run"] == int(resume_run)
    assert block["resumed_run"] == int(RUN_ID)
    assert block["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert block["durable_delta"]["changed_files"] == 9
    orch = block["orchestration_failure_of_record"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert orch["audit_ref_present"] is False
    assert orch["gate_file_present"] is False
    # Pointer and posture stay exactly where the accepted chain put them.
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert state["current_cycle_run_id"] == RUN_ID
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert state[flag] is False, flag
    assert state["continue_recommended"] is True
    for key in FORBIDDEN_VERDICT_KEYS:
        assert key not in block, key
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["packet_admitted"] is False

    report = ROOT / "reports" / "product" / f"CYCLE_{resume_run}.md"
    assert report.is_file(), report
    text = report.read_text(encoding="utf-8")
    assert resume_run in text and RUN_ID in text
    assert "UNADJUDICATED" in text
    assert "no independent gate" in text
    assert "gate=PASS" not in text
