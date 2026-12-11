"""Operational resume 48764263992: audit-quantum diagnosis + audit readiness.

Run 48753712030's TEAM job succeeded and persisted a real 9-file delta (the
point-hover evidence preview and keyboard map traversal).  Its INDEPENDENT AUDIT
job then reached ``LEX_WORK_QUANTUM_EXPIRED seconds=2700`` and exited 78 before
writing a gate, so audit/integrate were skipped and no acceptance exists.

This test pins the resume fail-closed:

* the failure is diagnosed as an AUDIT work-quantum expiry (exit 78, no gate),
  sourced from public GitHub check-run annotations - never attributed to the
  successful team job;
* the snapshot's hover/keyboard delta is preserved (files, probes, artifacts
  and the 77-assertion page contract) and the probes still reproduce on the
  fixture bundle when node is available;
* ``state/product.json`` attributes the executing run 48764263992, keeps the
  resumed run's block unchanged, and records both runs in run_history;
* the audit-readiness instrument models this failure mode as a profile and
  still fails closed on unknown run ids;
* posture stays fail-closed and the accepted pointer still satisfies both
  halves of requirement 4.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "48764263992"
RESUMED_RUN_ID = "48753712030"
PREDECESSOR_RUN_ID = "47963798138"
SNAPSHOT_HEAD = "076e60eea5c4f82aa6f49f7efa85dd7034e35640"
PREDECESSOR_HEAD = "de704d48d7235736b17e4d50f6e6617c3c0459c8"

STATE = ROOT / "state" / "product.json"
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
EVIDENCE = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_github_run_evidence.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
DOSSIER = ROOT / "results" / "product" / "audit_readiness" / (
    f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
HOVER_PROBE = ROOT / "product" / "hover_preview_probe.js"
KEYBOARD_PROBE = ROOT / "product" / "map_keyboard_probe.js"
HOVER_ARTIFACT = ROOT / "results" / "product" / "hover_preview" / (
    f"CYCLE_{RESUMED_RUN_ID}.json")
KEYBOARD_ARTIFACT = ROOT / "results" / "product" / "map_keyboard" / (
    f"CYCLE_{RESUMED_RUN_ID}.json")
PAGE_CONTRACT = ROOT / "product" / "verify_query_page.js"

CHANGED_FILES = (
    "product/hover_preview_probe.js",
    "product/map_keyboard_probe.js",
    "product/static/query.html",
    "product/tests/test_hover_preview_48753712030.py",
    "product/tests/test_map_keyboard_48753712030.py",
    "reports/product/CYCLE_48753712030.md",
    f"results/product/hover_preview/CYCLE_{RESUMED_RUN_ID}.json",
    f"results/product/map_keyboard/CYCLE_{RESUMED_RUN_ID}.json",
    "state/product.json",
)

NODE = shutil.which("node")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=False).stdout.strip()


def test_diagnosis_is_an_audit_quantum_expiry_not_a_team_failure():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["generated_by_run"] == int(EXECUTING_RUN_ID)
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["failed_job"] == "audit"
    assert orch["failed_step"] == "Independent audit"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in a
               for a in mech["annotations"])
    # The team job succeeded; the failure may never be re-attributed to it.
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["lane_cycle_step_conclusion"] == "success"
    assert orch["team"]["snapshot_persisted"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False

    ev = _load(EVIDENCE)
    assert str(ev["run_id"]) == RESUMED_RUN_ID
    assert ev["run"]["conclusion"] == "failure"
    assert ev["run"]["status"] == "completed"
    jobs = {j["name"]: j for j in ev["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    messages = [a["message"] for a in ev["audit_annotations"]]
    assert any("exit code 78" in m for m in messages)
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in messages)


def test_snapshot_delta_and_measurement_artifacts_are_preserved():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 9
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    for rel in CHANGED_FILES:
        assert rel in delta["changed_paths_sample"], rel
        assert (ROOT / rel).is_file(), rel
    subjects = {c["subject"] for c in delta["commits"]}
    assert any("point-hover evidence preview" in s for s in subjects)
    assert any("keyboard traversal" in s for s in subjects)

    hover = _load(HOVER_ARTIFACT)
    assert hover["run_id"] == f"CYCLE_{RESUMED_RUN_ID}"
    assert hover["n_decisions"] == 105
    assert all(hover["invariants"].values()), hover["invariants"]
    assert hover["geometry_identical"] is True

    keyboard = _load(KEYBOARD_ARTIFACT)
    assert keyboard["run_id"] == f"CYCLE_{RESUMED_RUN_ID}"
    assert keyboard["n_decisions"] == 105
    assert all(keyboard["invariants"].values()), keyboard["invariants"]
    assert keyboard["geometry_identical"] is True


@pytest.mark.skipif(
    NODE is None or not HOVER_PROBE.is_file() or not KEYBOARD_PROBE.is_file(),
    reason="node runtime or map probe unavailable",
)
def test_shipped_map_probes_reproduce_this_cycle():
    for probe, artifact in ((HOVER_PROBE, HOVER_ARTIFACT),
                            (KEYBOARD_PROBE, KEYBOARD_ARTIFACT)):
        proc = subprocess.run(
            [NODE, str(probe), str(BUNDLE)],
            capture_output=True, text=True, cwd=str(ROOT), timeout=180)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        fresh = json.loads(proc.stdout)
        committed = _load(artifact)
        assert all(fresh["invariants"].values()), fresh["invariants"]
        assert fresh["invariants"] == committed["invariants"]
        assert fresh["geometry_identical"] is True

    page = subprocess.run(
        [NODE, str(PAGE_CONTRACT), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    assert page.returncode == 0, page.stdout + page.stderr
    assert "PASS 77 assertions" in page.stdout


def test_state_attributes_the_executing_run_and_preserves_the_snapshot_block():
    st = _load(STATE)
    assert st["current_cycle_run_id"] == int(EXECUTING_RUN_ID)
    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert blk["resumed_snapshot"]["team_job"] == "success"
    assert "QUANTUM" in blk["resumed_snapshot"]["failure"].upper()
    assert (ROOT / blk["diagnosis"]).is_file()
    assert (ROOT / blk["github_evidence"]).is_file()
    assert blk["bundle_bytes_written"] is False
    assert blk["frozen_bar_scored"] is False
    # The resumed snapshot's own block is preserved unchanged.
    snap = st[f"cycle_{RESUMED_RUN_ID}_hover_preview"]
    assert snap["run_id"] == int(RESUMED_RUN_ID)
    assert snap["adjudication"].startswith("UNADJUDICATED")
    # Both runs are in run_history with their observed mechanism.
    hist = {str(h["run_id"]): h for h in st["run_history"]}
    assert "AUDIT_QUANTUM" in hist[RESUMED_RUN_ID]["status"]
    assert hist[RESUMED_RUN_ID]["audit_gate"] == "NONE"
    assert "OPERATIONAL_RESUME" in hist[EXECUTING_RUN_ID]["status"]
    assert "UNADJUDICATED" in hist[EXECUTING_RUN_ID]["summary"]


def test_posture_stays_fail_closed_and_accepted_pointer_keeps_both_halves():
    st = _load(STATE)
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
        ("direction_version", 68),
    ):
        assert st[key] is expected or st[key] == expected, (key, st[key])
    acc_run = str(st["accepted_run_id"]).replace("CYCLE_", "")
    gate = _load(ROOT / "results" / "audit" / "product"
                 / f"CYCLE_{acc_run}_GATE.json")
    assert gate["gate"] == "PASS" and gate["safe_to_integrate"] is True
    assert gate.get("required_fixes", []) == []
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", st["accepted_commit"], "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True)
    assert ancestor.returncode == 0, (
        st["accepted_commit"], ancestor.stdout, ancestor.stderr)


def test_audit_readiness_instrument_models_this_failure_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["cycle_test"] == "product/tests/test_cycle_48764263992.py"
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")


def test_report_of_record_names_the_resume_and_does_not_claim_acceptance():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert RESUMED_RUN_ID in text
    assert "LEX_WORK_QUANTUM_EXPIRED" in text
    assert "UNADJUDICATED" in text
    assert "no accept commit" in text.lower() or "no accept" in text.lower()
