"""Operational resume 52542061167: finish and verify snapshot 52540242012.

Run 52540242012 completed its producer cycle cleanly (team job success: state
validation, write scope, snapshot persist at 3151fff9) and then died in the
independent-audit job: the "Independent audit" step failed after 16.0 s with
exit code 1 before writing any gate.  The logs endpoint answered 403, the only
public annotation says "Process completed with exit code 1.", and no work
quantum expired - so the classification is
``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE`` with an UNOBSERVED
mechanism, not a product defect and not a verdict.

This resume does not restart the work.  The test locks:

* the diagnosis and its raw public run/jobs snapshot agree;
* the snapshot carries a real 7-file durable delta over the accepted base
  (``origin/lab/product`` 35ebf5cc, cycle 52431781119), is UNADJUDICATED, and
  no audit ref/gate/accept commit exists for it;
* the snapshot's counter-authority emphasis toggle reproduces on the current
  tree (probe invariants, page contract 91 assertions, snapshot module 8
  passed, fresh probe output identical to the committed artifact);
* ``product/audit_readiness.py`` models this failure shape as the fifth
  mechanism kind ``unobserved_raw`` and emits a bounded dossier that passes
  every check, with a discrimination control proving the validation is not
  vacuous;
* state attribution names the executing run while the accepted pointer stays
  ``CYCLE_40284658455 / 7be4480e`` and posture stays fail-closed;
* the report of record and the state block exist and no auditor-namespace
  gate was minted.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52542061167"
RESUMED_RUN_ID = "52540242012"
PREDECESSOR_RUN_ID = "52534765952"
SNAPSHOT_HEAD = "3151fff971fdf47f09e7c5718af34b4313185417"
ACCEPTED_BASE_HEAD = "35ebf5ccecab69e54f681d18d72d0ea02ed44f26"

NODE = shutil.which("node")
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_step_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
CYCLE_TEST = ROOT / "product" / "tests" / f"test_cycle_{EXECUTING_RUN_ID}_resume.py"
SNAPSHOT_TEST = ROOT / "product" / "tests" / f"test_counter_emphasis_{RESUMED_RUN_ID}.py"
PROBE = ROOT / "product" / "counter_emphasis_probe.js"
PAGE = ROOT / "product" / "verify_query_page.js"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE_ARTIFACT = (ROOT / "results" / "product" / "counter_emphasis"
                  / f"CYCLE_{RESUMED_RUN_ID}.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_orchestration_diagnosis_and_public_snapshot_agree():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "success"
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_ran"] is True
    assert team["producer_state_validation_step_conclusion"] == "success"
    assert team["write_scope_step_ran"] is True
    assert team["write_scope_step_conclusion"] == "success"
    audit = orch["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert mech["annotations_available"] is True
    assert orch["observed_failure"]["messages"] == [
        "Process completed with exit code 1."
    ]
    assert orch["adjudication"]["product_defect"] is False
    assert orch["adjudication"]["verdict_written"] is False

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert jobs["team"]["conclusion"] == "success"
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert jobs["audit"]["conclusion"] == "failure"
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    ann = raw["annotations"][str(jobs["audit"]["id"])]
    assert [a.get("message") for a in ann] == [
        "Process completed with exit code 1."
    ]
    step_diag = _load(STEP_DIAG)
    assert step_diag["classification"] == orch["classification"]


def test_durable_delta_is_preserved_and_unadjudicated():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 7
    assert set(delta["changed_paths_sample"]) == {
        "product/counter_emphasis_probe.js",
        "product/static/query.html",
        "product/tests/test_counter_emphasis_52540242012.py",
        "product/verify_query_page.js",
        "reports/product/CYCLE_52540242012.md",
        "results/product/counter_emphasis/CYCLE_52540242012.json",
        "state/product.json",
    }
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_ref"] == "origin/lab/product"
    assert delta["predecessor_head"] == ACCEPTED_BASE_HEAD
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_state_attributes_the_executing_run_and_stays_fail_closed():
    from product.state_contract import accepted_pointer_evidence

    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["cycle_status"] not in ("", "INITIALIZED", None)
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["snapshot_run_id"] == int(RESUMED_RUN_ID)
    assert blk["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["status"] == "COMPLETE"
    assert blk["adjudication"].startswith("UNADJUDICATED")
    assert blk["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert blk["durable_delta"]["changed_files"] == 7
    assert blk["orchestration_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert blk["orchestration_of_record"]["audit_exit_code"] == 1
    assert blk["orchestration_of_record"]["audit_failed_step_seconds"] == 16.0
    assert blk["orchestration_of_record"]["logs_endpoint_status"] == 403
    assert blk["orchestration_of_record"]["mechanism"] == "UNOBSERVED"
    for key in ("artifacts",):
        for rel in blk[key].values():
            assert (ROOT / rel).is_file(), rel
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert EXECUTING_RUN_ID in hist
    assert hist[EXECUTING_RUN_ID]["audit_gate"] == "NONE_YET"
    assert "UNADJUDICATED" in hist[EXECUTING_RUN_ID]["summary"]
    assert hist[RESUMED_RUN_ID]["audit_gate"] == "NONE_YET"

    # Accepted pointer still satisfies both halves of factory requirement 4;
    # this resume did not label itself accepted.
    pointer = accepted_pointer_evidence(st, ROOT)
    assert pointer["problems"] == [], pointer
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])
    assert blk["posture"] == {
        "continue_recommended": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "frozen_bars_met": False,
        "external_spend": "zero",
    }


def test_snapshot_deliverable_reproduces_on_the_current_tree(tmp_path: Path):
    assert NODE, "node is required to exercise the shipped page"
    # 1. probe reproduces the committed artifact (modulo the run_id label)
    fresh = tmp_path / "probe.json"
    proc = subprocess.run(
        [NODE, str(PROBE), str(FIXTURE.relative_to(ROOT)),
         "--run-id", "CYCLE_VERIFY",
         "--out", str(fresh)],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    got = _load(fresh)
    committed = _load(PROBE_ARTIFACT)
    assert set(got["invariants"].values()) == {True}
    assert got["failed_invariants"] == []
    assert got["n_decisions"] == 105 and got["n_clusters"] == 8
    assert got["n_targets"] == 3
    assert got["baseline"] == {
        "fills": 105, "dimmed": 0, "full": 105,
        "emphasis_active": False, "aria_pressed": "false",
    }
    assert got["emphasized"]["fills"] == 105
    assert got["emphasized"]["full"] == 3
    assert got["emphasized"]["dimmed"] == 102
    assert got["emphasized"]["aria_pressed"] == "true"
    assert got["emphasized"]["status_mentions_emphasis"] is True
    assert got["cleared"]["dimmed"] == 0 and got["cleared"]["full"] == 105
    assert got["reset_bundle"]["dimmed"] == 0
    assert got["geometry_identical"] is True
    assert {k: v for k, v in got.items() if k != "run_id"} == {
        k: v for k, v in committed.items() if k != "run_id"
    }

    # 2. page contract still passes with 91 assertions
    page = subprocess.run(
        [NODE, str(PAGE), str(FIXTURE.relative_to(ROOT))],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    )
    assert page.returncode == 0, page.stderr
    assert "PASS 91 assertions" in page.stdout

    # 3. the snapshot's own verification module is green
    pytest_run = subprocess.run(
        [sys.executable, "-m", "pytest", str(SNAPSHOT_TEST), "-q"],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    )
    assert pytest_run.returncode == 0, pytest_run.stdout + pytest_run.stderr
    assert "8 passed" in pytest_run.stdout


def test_audit_readiness_models_unobserved_raw_and_dossier_passes(monkeypatch):
    from product import audit_readiness as ar

    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert prof["mechanism_kind"] == "unobserved_raw"
    assert prof["changed_files"] == 7
    assert prof["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}_resume.py"
    )
    assert ar.select_profile(RESUMED_RUN_ID)["resumed_run_id"] == RESUMED_RUN_ID
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")

    # Live checks, run against the pinned profile (no dossier read: the
    # dossier's own cycle_test invocation runs this test, so asserting the
    # dossier's overall status here would be circular).
    monkeypatch.setattr(ar, "PROFILE", dict(prof))
    for fn in (ar.check_state_contract, ar.check_posture,
               ar.check_resumed_diagnosis, ar.check_claim_artifacts,
               ar.check_audit_namespace):
        result = fn(EXECUTING_RUN_ID) if fn is ar.check_audit_namespace else fn()
        assert result["status"] == "PASS", result
    diag_check = ar.check_resumed_diagnosis()
    detail = diag_check["detail"]
    assert detail["problems"] == []
    assert detail["failed_job"] == "audit"
    assert detail["mechanism_kind"] == "unobserved_raw"
    assert detail["delta_kind"] == "committed"
    assert detail["audit_step_seconds"] == 16.0
    assert detail["changed_files"] == 7

    art = _load(DOSSIER)
    assert art["run_id"] == EXECUTING_RUN_ID
    assert art["resumed_run_id"] == RESUMED_RUN_ID
    checks = {c["id"]: c for c in art["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts",
                "progressive_smoke", "mvp_core_tests", "audit_namespace"):
        assert checks[cid]["status"] == "PASS", (cid, checks[cid])
    art_detail = checks["resumed_diagnosis"]["detail"]
    assert art_detail["failed_job"] == "audit"
    assert art_detail["mechanism_kind"] == "unobserved_raw"
    assert art_detail["delta_kind"] == "committed"
    assert art_detail["audit_step_seconds"] == 16.0
    assert art_detail["changed_files"] == 7
    claims = {c["id"]: c for c in art["claims"]}
    assert "16.0 s" in claims["C1"]["claim"]
    assert "UNOBSERVED" in claims["C1"]["claim"]
    assert "403" in claims["C1"]["claim"]
    assert "7-file" in claims["C2"]["claim"]
    assert "origin/lab/product" in claims["C2"]["claim"]
    assert "UNADJUDICATED" in claims["C2"]["claim"]
    assert art["posture"]["human_gate_ready"] is False
    assert art["posture"]["run_label"] == "UNADJUDICATED"


def test_unobserved_raw_validation_is_not_vacuous(monkeypatch):
    from product import audit_readiness as ar

    good = ar.select_profile(EXECUTING_RUN_ID)
    bad = dict(good)
    bad["exit_code"] = 78
    bad["audit_step_seconds"] = 99.0
    bad["raw"] = None
    monkeypatch.setattr(ar, "PROFILE", bad)
    result = ar.check_resumed_diagnosis()
    assert result["status"] == "FAIL"
    problems = result["detail"]["problems"]
    assert "exit_code" in problems
    assert "audit_step_seconds" in problems
    assert "raw_snapshot_missing" in problems


def test_report_and_tree_record_no_self_minted_gate():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert RESUMED_RUN_ID in text
    assert "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE" in text
    assert "16.0 s" in text or "after 16 s" in text
    assert "UNOBSERVED" in text
    assert "UNADJUDICATED" in text
    assert CYCLE_TEST.name in text
    assert SNAPSHOT_REPORT.is_file()
    # No producer-authored audit gate/report exists for the resumed or
    # executing run while it is unadjudicated; if a later independent audit
    # accepts one of them, its gate must be a real PASS/safe gate instead.
    st = _load(STATE)
    acc = str(st.get("accepted_run_id") or "")
    for rid in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        gate = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{rid}_GATE.json")
        if acc.endswith(rid):
            assert gate.is_file(), gate
            rec = _load(gate)
            assert rec["gate"] == "PASS" and rec["safe_to_integrate"] is True
        else:
            assert not gate.exists()
            assert not (ROOT / "reports" / "audit" / "product"
                        / f"CYCLE_{rid}.md").exists()
    assert f"CYCLE_{RESUMED_RUN_ID}_GATE.json" not in json.dumps(st) or (
        acc.endswith(RESUMED_RUN_ID))
    assert f"CYCLE_{EXECUTING_RUN_ID}_GATE.json" not in json.dumps(st) or (
        acc.endswith(EXECUTING_RUN_ID))
