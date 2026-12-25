"""Operational resume 51781103631: repair of the off-base snapshot chain.

Run 51780985719 (operational resume of 51780859328) failed in the team job at
the "Run lane cycle" step after ~15 s (public annotation: exit code 1).  The
workflow skipped state validation and write-scope enforcement, skipped audit
and integrate, and the ``if: always()`` persist step published the unchanged
team tree.  That tree (head ``8cbf3576``) is additionally **off-base**: its
parent ``a399f228`` is a main control-plane commit, not a descendant of the
accepted ``origin/lab/product`` head ``fe3e1030``.  It carries no canonical
``state/product.json`` (workflow validation would exit 68), replaces the
accepted product package with a small off-base reimplementation, and
modifies the out-of-scope ``results/accepted-state/product.json``.

This test locks the resume's facts and repairs fail-closed:

* run 51780985719's raw run/jobs snapshot and diagnosis agree with
  state/product.json: failed lane-cycle step, skipped validation/scope/
  audit/integrate, UNOBSERVED mechanism (job logs HTTP 403), zero durable
  delta, UNADJUDICATED;
* the snapshot base guard classifies 8cbf3576 as OFF_BASE_MAIN_SNAPSHOT and
  proves that integrating it would overwrite the accepted product tree;
* the executing cycle commits on top of the accepted base, not on the
  off-base snapshot, so its own HEAD descends from ``origin/lab/product``
  whenever that ref is available in the checkout;
* no audit gate or /audit ref exists for the resumed run, the accepted
  pointer still satisfies BOTH halves of requirement 4, and the posture
  stays fail-closed (every gate flag FALSE, continue_recommended TRUE);
* the audit-readiness instrument knows this failure mode as the
  ``observed_step_exit_no_logs`` mechanism kind.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "51781103631"
RESUMED_RUN_ID = "51780985719"
PREDECESSOR_RUN_ID = "51780859328"
CHAIN_ORIGIN_RUN_ID = "51771071246"
SNAPSHOT_HEAD = "8cbf35769b2320b70162c055896c627cc7070a8b"
SNAPSHOT_PARENT = "a399f228bbed63791dd5c3ba8f4948bf6fcccfe7"

STATE = ROOT / "state" / "product.json"
RAW = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json")
STEP_DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_audit_step_diagnosis.json")
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
GUARD = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{EXECUTING_RUN_ID}_snapshot_base_guard.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
CYCLE_TEST = ROOT / "product" / "tests" / f"test_cycle_{EXECUTING_RUN_ID}.py"
GUARD_TEST = ROOT / "product" / "tests" / "test_snapshot_base_guard.py"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str):
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=False,
    )


def test_state_records_the_resume_and_keeps_posture_fail_closed():
    st = _load(STATE)
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    blk = st["cycle_51781103631_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["direction_version"] == 68
    assert blk["adjudication"] == "UNADJUDICATED"
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["snapshot_head"] == SNAPSHOT_HEAD
    assert blk["resumed_snapshot"]["snapshot_parent"] == SNAPSHOT_PARENT
    assert blk["resumed_snapshot"]["classification"] == "OFF_BASE_MAIN_SNAPSHOT"
    assert blk["resumed_snapshot"]["base_ancestry_ok"] is False
    assert blk["resumed_snapshot"]["integrable"] is False
    assert "ZERO_DURABLE_DELTA" in blk["durable_delta"]
    assert blk["mechanism"]["status"] == "UNOBSERVED"
    for ref in (blk["diagnosis"]["raw"], blk["diagnosis"]["audit_step"],
                blk["diagnosis"]["resume"], blk["diagnosis"]["base_guard"],
                blk["report"], blk["cycle_test"]):
        assert (ROOT / ref).is_file(), ref
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected or st[key] == expected, (key, st[key])
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    for run in (CHAIN_ORIGIN_RUN_ID, PREDECESSOR_RUN_ID, RESUMED_RUN_ID,
                EXECUTING_RUN_ID):
        assert run in hist, f"run {run} missing from run_history"
        gate = str(hist[run].get("audit_gate") or "")
        assert "PASS" not in gate.upper(), (run, gate)
    assert "OFF_BASE" in hist[CHAIN_ORIGIN_RUN_ID]["status"]
    assert "LANE_CYCLE_STEP_FAILED" in hist[RESUMED_RUN_ID]["status"]


def test_raw_snapshot_and_diagnosis_agree_with_the_workflow_records():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    assert team["conclusion"] == "failure"
    assert raw["annotations"][str(team["id"])][0]["annotation_level"] == "failure"

    step_diag = _load(STEP_DIAG)
    assert step_diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"

    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    dd = diag["durable_delta"]
    assert dd["classification"] == "ZERO_DURABLE_DELTA"
    assert dd["changed_files"] == 0
    assert dd["snapshot_head"] == dd["predecessor_head"] == SNAPSHOT_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["audit"]["gate_file_present"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_ran"] is False
    assert orch["team"]["write_scope_step_ran"] is False
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1


def test_snapshot_base_guard_proves_the_snapshot_is_off_base():
    assert GUARD.is_file()
    rec = _load(GUARD)
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["executing_run_id"] == EXECUTING_RUN_ID
    ins = rec["inspection"]
    assert ins["snapshot_head"] == SNAPSHOT_HEAD
    assert ins["snapshot_parent"] == SNAPSHOT_PARENT
    assert ins["snapshot_parent_subject"].startswith("control: refresh")
    assert ins["parent_looks_like_main_control_lineage"] is True
    assert ins["base_ancestry_ok"] is False
    assert ins["would_overwrite_accepted_tree"] is True
    assert ins["integrable"] is False
    assert ins["classification"] == "OFF_BASE_MAIN_SNAPSHOT"
    cs = ins["canonical_state"]
    assert cs["present"] is False
    assert cs["workflow_exit_code"] == 68
    assert "state/product.json" in ins["missing_required_paths"]
    assert "product/query/counter_evidence_span.py" in ins["missing_required_paths"]
    assert "product/offline_slice.py" in ins["missing_required_paths"]
    offbase = rec["offbase_delta"]
    assert offbase["n_paths"] > 1000
    assert offbase["status_counts"].get("D", 0) > 2500
    commit_delta = rec["commit_delta"]
    assert commit_delta["n_paths"] == 26
    assert commit_delta["lane_scope_violations"] == [
        "results/accepted-state/product.json"
    ]
    for key in ("gate", "safe_to_integrate", "human_gate_ready",
                "ready_for_owner_session", "packet_admitted"):
        assert key not in rec


def test_executing_head_descends_from_the_accepted_base_when_ref_is_available():
    rev = _git("rev-parse", "--verify", "--quiet", "origin/lab/product")
    if rev.returncode != 0:
        return  # shallow audit checkout without the accepted ref: skip
    from product import snapshot_base_guard as sbg
    rec = sbg.inspect_snapshot(ROOT, "HEAD", "origin/lab/product",
                               "origin/main", 68)
    assert rec["base_ancestry_ok"] is True, rec
    assert rec["classification"] == "ON_ACCEPTED_BASE", rec
    assert rec["integrable"] is True, rec


def test_no_auditor_gate_exists_for_the_resumed_run():
    audit_ref = _git("ls-remote", "--heads", "origin",
                     f"refs/heads/cycle/core/product/{RESUMED_RUN_ID}/audit")
    assert audit_ref.stdout.strip() == "", "unexpected /audit ref for resumed run"
    gate = (ROOT / "results" / "audit" / "product" /
            f"CYCLE_{RESUMED_RUN_ID}_GATE.json")
    assert not gate.exists()
    executing_gate = (ROOT / "results" / "audit" / "product" /
                      f"CYCLE_{EXECUTING_RUN_ID}_GATE.json")
    if executing_gate.exists():
        rec = _load(executing_gate)
        assert rec["gate"] == "PASS" and rec["safe_to_integrate"] is True


def test_accepted_pointer_satisfies_both_halves():
    st = _load(STATE)
    acc_run = str(st["accepted_run_id"]).replace("CYCLE_", "")
    gate_path = (ROOT / "results" / "audit" / "product" /
                 f"CYCLE_{acc_run}_GATE.json")
    assert gate_path.is_file(), gate_path
    gate = _load(gate_path)
    assert gate["gate"] == "PASS" and gate["safe_to_integrate"] is True
    assert gate.get("required_fixes", []) == []


def test_audit_readiness_instrument_models_this_failure_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed_step_exit_no_logs"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["cycle_test"] == f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{EXECUTING_RUN_ID}_operational_resume"
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")


def test_report_and_guard_test_are_committed_with_the_cycle():
    assert REPORT.is_file() and GUARD_TEST.is_file() and CYCLE_TEST.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert RESUMED_RUN_ID in text
    assert "OFF_BASE" in text
    assert "UNOBSERVED" in text
    assert "ZERO_DURABLE_DELTA" in text
