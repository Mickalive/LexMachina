"""Operational resume 52903179149: finish and verify producer snapshot 52897305327.

Run 52897305327 produced a real 7-file delta (the answer <-> counter-authority
audit-linkage panel and the one-click toolbar reset) but its lane-cycle agent
was stopped by the workflow's own work quantum -- public check-run annotations
read ``LEX_WORK_QUANTUM_EXPIRED seconds=2700`` with exit code 78 after 2706 s --
so ``Validate active MVP producer state`` and ``Enforce lane write scope`` were
SKIPPED, ``audit``/``integrate`` were skipped, and the ``if: always()`` persist
step published the tree it had as team ref ``9a1305e7``. The committed report
therefore shipped with an unfilled ``CYCLE_VERIFY_PLACEHOLDER`` in section 3a.

This test locks the resume's work and its evidence:

* the committed public run/jobs snapshot records the quantum expiry from
  annotations, never from a guessed provider cause, and records the persist
  step as successful (the workflow always publishes);
* the resume diagnosis classifies ``TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE`` /
  ``OBSERVED_QUANTUM_EXPIRED`` / ``COMMITTED_DELTA`` / ``UNADJUDICATED`` with
  the 7 changed files, and writes no gate;
* the snapshot's report no longer contains the placeholder and now carries the
  measured one-command ledger;
* the shipped ledger is FAIL (73/78) and lives in the explicit NON-canonical
  directory, because a FAIL verdict is refused from the canonical shipped-ledger
  directory by design;
* the A/B control: the set of red claims at pristine baseline ``1bae5661``
  differs from this tree's red set by exactly one claim -- the counter-
  instability provenance pin, which a targeted fetch repaired -- and nothing
  that was green at baseline turned red here;
* state points at the EXECUTING run, keeps the snapshot's own record and its
  UNADJUDICATED adjudication, and every posture flag stays false.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52903179149"
SNAPSHOT_RUN_ID = "52897305327"
PREDECESSOR_HEAD = "1bae56612ae2caf3dcb18bc1c8f90a7bc797042a"
SNAPSHOT_HEAD = "9a1305e71f833e4bf13184893e4da5f0ff667cb0"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN_ID}_resume_diagnosis.json"
BASELINE_LEDGER = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_baseline_1bae5661_cycle_verify.txt"
LEDGER = (ROOT / "results" / "product" / "cycle_verify" / "diagnostic"
          / f"CYCLE_{SNAPSHOT_RUN_ID}_cycle_verify.json")
CANONICAL_DIR = ROOT / "results" / "product" / "cycle_verify"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{SNAPSHOT_RUN_ID}.md"
RESUME_REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
STATE = ROOT / "state" / "product.json"

# The claims that were already red at the pristine predecessor head. They are
# disclosed, with their cause, in both reports; they are not this delta's.
PRE_EXISTING_CHECKS = {"test_delta", "guards", "handoff"}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _fail_pairs_from_text(text: str) -> set[tuple[str, str]]:
    out = set()
    for line in text.splitlines():
        m = re.match(r"^\[FAIL\] \((\S+)\) (.*)$", line)
        if m:
            out.add((m.group(1), m.group(2)))
    return out


# --------------------------------------------------------------------------
# the raw public snapshot
# --------------------------------------------------------------------------

def test_raw_snapshot_records_the_observed_quantum_not_a_guess():
    snap = _load(RAW)
    assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
    assert snap["logs_endpoint_status"] is None or isinstance(
        snap["logs_endpoint_status"], int)
    team = next(j for j in snap["jobs"] if j["name"] == "team")
    assert team["conclusion"] == "failure"
    steps = {s["name"]: s for s in team["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    # the two validation steps were skipped, never run and passed
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    # the always-run persist step is the fact about the snapshot
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    assert {j["name"]: j["conclusion"] for j in snap["jobs"]}["audit"] == "skipped"
    assert {j["name"]: j["conclusion"] for j in snap["jobs"]}["integrate"] == "skipped"
    messages = [a["message"] for a in snap["annotations"][str(team["id"])]]
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in messages)
    assert any("exit code 78" in m for m in messages)
    # no provider/auth mechanism is smuggled in as a fact
    assert not any(re.search(r"401|auth|token", m, re.I) for m in messages)


# --------------------------------------------------------------------------
# the resume diagnosis
# --------------------------------------------------------------------------

def test_resume_diagnosis_classifies_the_quantum_death_and_the_delta():
    diag = _load(DIAG)
    assert diag["run_id"] == SNAPSHOT_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert orch["mechanism"]["quantum_seconds"] == 2700
    assert orch["mechanism"]["exit_code"] == 78
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["failed_step_seconds"] == 2706.0
    assert orch["team"]["producer_state_validation_ran"] is False
    assert orch["team"]["write_scope_step_ran"] is False
    assert orch["team"]["team_snapshot_persisted_after_failed_team_job"] is True
    assert orch["audit"]["conclusion"] == "skipped"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 7
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    # this instrument never writes a gate and never labels a run accepted
    assert diag["adjudication"]["verdict_written"] is False
    assert diag["adjudication"]["accepted"] is False


def test_resume_diagnosis_reports_no_missing_claimed_test_and_a_healthy_runtime():
    findings = _load(DIAG)["validation_findings"]
    assert findings["missing_claimed_cycle_tests"] == []
    assert findings["dossiers_with_skipped_mandatory_reruns"] == []
    assert findings["runtime_preflight"]["ok"] is True
    assert findings["runtime_preflight"]["missing"] == []


# --------------------------------------------------------------------------
# the unfinished deliverable is now finished
# --------------------------------------------------------------------------

def test_snapshot_report_carries_the_measured_gate_not_the_placeholder():
    text = SNAPSHOT_REPORT.read_text(encoding="utf-8")
    assert "CYCLE_VERIFY_PLACEHOLDER" not in text, "section 3a must be filled"
    assert "Filled by the operational-resume run" in text
    assert "FAIL: 73/78 claims" in text
    assert "CYCLE_52897305327_cycle_verify.json" in text
    # the report names the refusal and the non-canonical location honestly
    assert "refused" in text and "diagnostic" in text
    assert "not an audit verdict" in text


def test_resume_report_exists_and_names_both_halves_of_requirement_4():
    text = RESUME_REPORT.read_text(encoding="utf-8")
    for needle in (EXECUTING_RUN_ID, SNAPSHOT_RUN_ID, SNAPSHOT_HEAD,
                   "LEX_WORK_QUANTUM_EXPIRED seconds=2700",
                   "UNADJUDICATED", "COMMITTED_DELTA",
                   "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"):
        assert needle in text, needle
    # neither half exists for the snapshot, and the report says so
    assert "no `/audit` ref" in text or "no /audit ref" in text
    assert "human_gate_ready" in text


# --------------------------------------------------------------------------
# the ledger and its A/B control
# --------------------------------------------------------------------------

def test_ledger_is_fail_verdict_in_the_non_canonical_directory():
    ledger = _load(LEDGER)
    assert ledger["schema"] == "product-cycle-verify/1"
    assert ledger["run_id"] == int(SNAPSHOT_RUN_ID)
    assert ledger["verdict"] == "FAIL"
    assert ledger["n_failed"] == 5 and ledger["n_claims"] == 78
    # a FAIL ledger must never sit in the canonical shipped-ledger directory
    assert not list(CANONICAL_DIR.glob("CYCLE_*_cycle_verify.json")) or all(
        json.loads(p.read_text(encoding="utf-8"))["verdict"] == "PASS"
        for p in CANONICAL_DIR.glob("CYCLE_*_cycle_verify.json"))
    assert LEDGER.parent.name == "diagnostic"
    # the ceiling keeps the ledger out of the verdict business
    assert "not an audit verdict" in ledger["claim_ceiling"]
    assert "safe_to_integrate" not in ledger


def test_red_set_is_a_subset_of_the_pristine_baseline_red_set():
    """A/B at pristine 1bae5661: nothing green at baseline is red here."""
    baseline = _fail_pairs_from_text(
        BASELINE_LEDGER.read_text(encoding="utf-8"))
    ledger = _load(LEDGER)
    here = {(c["check"], c["claim"]) for c in ledger["claims"]
            if c["status"] != "PASS"}
    assert baseline, "the baseline control must have red claims to compare"
    # nothing new went red
    assert here - baseline == set(), sorted(here - baseline)
    # exactly one old red was repaired (the targeted pin fetch)
    repaired = baseline - here
    assert len(repaired) == 1, sorted(repaired)
    assert repaired.pop()[0] == "counter_instability"
    # everything still red here was red at baseline and is in the disclosed set
    assert {c for c, _ in here} <= PRE_EXISTING_CHECKS, sorted(
        {c for c, _ in here} - PRE_EXISTING_CHECKS)
    assert len(here) == 5


def test_the_two_disclosable_reds_carry_their_own_regenerate_command():
    """The stale-publication reds are disclosed with a fix, not silently."""
    ledger = _load(LEDGER)
    observed = {c["claim"]: c["observed"] for c in ledger["claims"]
                if c["status"] != "PASS"}
    delta = next(o for name, o in observed.items()
                 if name.startswith("the attribution artifact"))
    assert "regenerate" in delta and "test_delta_attribution.py" in delta["regenerate"]
    guards = next(o for name, o in observed.items()
                  if name.startswith("the pinned citation-sweep"))
    assert guards["published_pairs"] < guards["measured_pairs"]
    handoff = next(o for name, o in observed.items()
                   if name.startswith("the accepted Frontier component"))
    assert handoff["mount_present"] is False  # portfolio carries 0 RUN teams


# --------------------------------------------------------------------------
# state: executing pointer, preserved snapshot record, fail-closed posture
# --------------------------------------------------------------------------

def test_state_points_at_the_executing_run_and_preserves_the_snapshot_record():
    state = _load(STATE)
    # the lane contract types this field as an int (isinstance / >= checks);
    # later cycles advance this mutable pointer, so the historical test checks
    # it is at least this run and that this run's own record is preserved.
    assert state["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["direction_version"] == 68
    assert state["cycle_status"] != "INITIALIZED"
    resume = state[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert resume["resumed_snapshot_run_id"] == SNAPSHOT_RUN_ID
    assert resume["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert resume["orchestration"]["quantum_expired"] is True
    assert resume["orchestration"]["exit_code"] == 78
    assert resume["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert resume["adjudication"]["snapshot_status"] == "UNADJUDICATED"
    assert resume["adjudication"]["gate_minted"] is False
    # the snapshot's own record survives untouched and unaccepted
    snap = state[f"cycle_{SNAPSHOT_RUN_ID}_answer_audit_linkage"]
    assert snap["status"] == "COMPLETE"
    assert "UNADJUDICATED" in snap["adjudication"]
    # acceptance was NOT advanced on the strength of a resume
    assert state["accepted_run_id"] == "CYCLE_40284658455"


def test_posture_stays_fail_closed_and_continue_recommended():
    state = _load(STATE)
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["continue_recommended"] is True
    # the current recommendation is written for the latest cycle; the record
    # of this run is what must survive untouched in state.
    assert "52903179149" in json.dumps(
        state["cycle_52903179149_operational_resume"])
    assert "no human gate" in state["next_recommendation"].lower()


def test_no_audit_namespace_path_was_written_by_this_resume():
    """A producer never authors results/audit/**; assert the lane stayed out."""
    import subprocess
    out = subprocess.run(
        ["git", "diff", "--name-only", PREDECESSOR_HEAD, "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    # nothing staged in the auditor namespace by the snapshot either
    snap_files = subprocess.run(
        ["git", "diff", "--name-only", PREDECESSOR_HEAD, SNAPSHOT_HEAD],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    for path in snap_files + out:
        assert not path.startswith("results/audit/"), path
    state = _load(STATE)
    assert state[f"cycle_{EXECUTING_RUN_ID}_operational_resume"][
        "adjudication"]["audit_namespace_written"] is False
