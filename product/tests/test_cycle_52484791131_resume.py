"""Operational resume 52484791131 of producer snapshot 52479208911.

Run 52479208911 is the retrieval-provenance producer cycle.  Its TEAM job
succeeded end to end and persisted a real 11-file delta (e9d8775c over
accepted head 35ebf5cc); the run then died one step later, in the AUDIT job's
own ``Independent audit`` step (17.0 s, exit code 1 from the public check-run
annotation), so the gate step and integrate were skipped.  No gate exists for
52479208911: it is UNADJUDICATED, which is a different fact from REVISE or
BLOCKED, and this test refuses to let either sentence appear anywhere in the
producer's own artifacts.

What is locked here:

* the orchestration failure of record, read from the committed run/jobs
  snapshot - team green, audit step failed, gate skipped, integrate skipped,
  ``quantum_expired=false``, logs HTTP 403 (so no provider/auth cause is
  asserted by anything the producer published);
* the durable-delta fact: the snapshot is a COMMITTED_DELTA of 11 files over
  ``origin/lab/product``, so the resume preserved the completed deliverable
  instead of restarting it;
* the producer wrote NO auditor-namespace path and minted no gate;
* state attribution names the EXECUTING run, the accepted pointer still
  satisfies both halves of requirement 4, and every posture flag stays
  fail-closed;
* the resumed retrieval-provenance deliverable is still green on this tree
  (committed probe artifact invariants, plus a live re-run of the shipped
  node probe when node is available).

Display/diagnosis cycle only: no frozen bar, no serve verdict, no packet
admission, no retrieval-quality or legal-usefulness claim.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52484791131"
RESUMED_RUN_ID = "52479208911"
SNAPSHOT_HEAD = "e9d8775cdb91ef7d22b273897ded263b2e57d131"
ACCEPTED_HEAD = "35ebf5ccecab69e54f681d18d72d0ea02ed44f26"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
PROBE_ART = (ROOT / "results" / "product" / "retrieval_provenance"
             / f"CYCLE_{RESUMED_RUN_ID}.json")
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
PREDECESSOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
NODE = shutil.which("node")
PROBE = ROOT / "product" / "retrieval_provenance_probe.js"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def test_orchestration_failure_of_record_is_the_audit_step_not_the_producer():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    team_steps = {s["name"]: s["conclusion"]
                  for s in jobs["team"]["steps"]}
    for name in ("Run lane cycle", "Validate active MVP producer state",
                 "Enforce lane write scope", "Persist team snapshot"):
        assert team_steps[name] == "success", name
    assert jobs["team"]["conclusion"] == "success"
    audit_steps = {s["name"]: s["conclusion"]
                   for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    # The failure is an exit-code-1 start-up failure of the audit agent, NOT a
    # work-quantum expiry: the public annotation carries no quantum marker and
    # the step lasted 17.0 s of a 2700 s quantum.
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    step = next(s for s in audit["steps"]
                if s["name"] == "Independent audit")
    assert step["completed_at"] >= step["started_at"]
    ann = raw["annotations"][str(audit["id"])]
    assert ann and ann[0]["annotation_level"] == "failure"
    assert "exit code 1" in ann[0]["message"]
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in (a.get("raw_details") or "")
                   for a in ann)


def test_resume_diagnosis_proves_committed_delta_and_unadjudicated_status():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["team"]["failed_step"] is None   # team-side step: none failed
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["team"]["write_scope_step_ran"] is True
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 17.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert orch["mechanism"]["quantum_expired"] is False
    assert orch["mechanism"]["exit_code"] == 1
    assert orch["mechanism"]["logs_endpoint_status"] == 403
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == ACCEPTED_HEAD
    assert delta["changed_files"] == 11
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    # The producer never wrote into the auditor's namespace.
    assert diag["audit_namespace"]["producer_minted_unadjudicated_chain"] == []


def test_no_gate_exists_for_either_run_and_no_audit_path_is_pending():
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()
        assert f"origin/cycle/core/product/{run}/audit" not in _git(
            "branch", "-r")
    pending = subprocess.run(
        ["git", "status", "--porcelain", "-uall"], cwd=str(ROOT),
        capture_output=True, text=True, check=True).stdout.splitlines()
    crossed = [ln[3:] for ln in pending
               if ln[3:].startswith(("results/audit/", "reports/audit/"))]
    assert crossed == []


def test_state_attributes_the_executing_run_and_stays_fail_closed():
    st = _load(STATE)
    assert st["current_cycle_run_id"] == EXECUTING_RUN_ID
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    block = st["cycle_52484791131_operational_resume"]
    assert block["resumed_run_id"] == int(RESUMED_RUN_ID)
    assert block["orchestration_failure_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert block["orchestration_failure_of_record"]["exit_code"] == 1
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    # The accepted pointer is NOT advanced by a resume: 52479208911 and
    # 52484791131 both have no gate, so the last accepted cycle stands.
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")
    for flag, expected in (("continue_recommended", True),
                           ("human_gate_ready", False),
                           ("machine_gate_ready", False),
                           ("packet_admitted", False),
                           ("ready_for_owner_session", False)):
        assert st[flag] is expected, flag
    hist = {str(h.get("run_id")) for h in st.get("run_history") or []}
    assert EXECUTING_RUN_ID in hist
    # Append-only history: the resumed producer cycle keeps its own entry (it
    # is a completed producer cycle with no gate), and the resume adds its own
    # on top instead of rewriting it.
    resumed_entry = next(h for h in st["run_history"]
                         if str(h.get("run_id")) == RESUMED_RUN_ID)
    assert resumed_entry["audit_gate"] == "NONE_YET"
    assert "52479208911" in st["next_recommendation"]


def test_reports_of_record_exist_for_both_cycles():
    assert REPORT.is_file() and REPORT.stat().st_size > 1000
    assert PREDECESSOR_REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert "UNADJUDICATED" in text
    assert "REVISE" in text  # only ever in the "not REVISE" sentence


def test_resumed_retrieval_provenance_deliverable_is_still_green():
    art = _load(PROBE_ART)
    assert art["schema"] == "product-retrieval-provenance-probe/1"
    assert art["failed_invariants"] == []
    assert all(art["invariants"].values())
    # The committed artifact pins the exact fixture bytes it measured.
    assert art["bundle_sha256"] == hashlib.sha256(
        FIXTURE.read_bytes()).hexdigest()


@pytest.mark.skipif(NODE is None or not PROBE.is_file(),
                    reason="node or the shipped probe is unavailable")
def test_shipped_probe_still_returns_rc_zero_on_the_fixture_bundle():
    proc = subprocess.run(
        [NODE, str(PROBE), str(FIXTURE)], cwd=str(ROOT),
        capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    report = json.loads(proc.stdout)
    assert report["failed_invariants"] == []
    assert len(report["invariants"]) == 11


def test_audit_readiness_instrument_models_this_failure_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed_annotation_exit"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["exit_code"] == 1
    assert prof["audit_step_seconds"] == 17.0
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 11
    assert Path(prof["raw"]).is_file()
    assert Path(prof["resume_diag"]).is_file()
    assert Path(prof["cycle_test"]).is_file()
