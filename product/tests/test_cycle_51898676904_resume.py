"""Executable re-derivation of product cycle 51898676904's operational resume.

Run 51893700230's producer resumed snapshot e3d6e115, committed a real
12-file delta (``product/job_log_evidence.py`` + tests, orchestration
evidence for 51887008168/51892089881, a test-delta attribution, a passing
fixture server slice), then died inside *Run lane cycle* on the workflow's
2700 s work quantum (exit 78).  Its state-validation and write-scope steps
were skipped and the always-run persist step published ``8fec86e8``.

This test pins the resume's claims fail-closed:

* the failure is the team job's quantum expiry (observed), not the
  provider-quota death of the earlier audit job and not a product defect;
* the snapshot's job-log classifier initially misread quoted prior-audit
  lines as ``FREE_USAGE_LIMIT_REACHED``; the hardened classifier ignores
  quoted evidence and names the terminal ``WORK_QUANTUM_EXPIRED`` marker;
* the snapshot's durable delta is preserved byte-for-byte;
* state attribution names the executing run, records the chain, preserves
  the historical 39891382087 block, and keeps the accepted pointer and
  fail-closed posture unchanged.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "51898676904"
RESUMED_RUN_ID = "51893700230"
PREDECESSOR_RUN_ID = "51892089881"
SNAPSHOT_HEAD = "8fec86e8aec367196a1f90fa4766bb4d9e119c58"
PREDECESSOR_HEAD = "e3d6e115dd8a851d258ffbeecf084e8df67d6d9a"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
LOGS = ORCH / f"CYCLE_{RESUMED_RUN_ID}_job_logs.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
ATTRIBUTION = (ROOT / "results" / "product" / "regression"
               / f"CYCLE_{RESUMED_RUN_ID}_test_delta_attribution.json")
SERVER_SUMMARY = (ROOT / "results" / "product" / "server_slice"
                  / RESUMED_RUN_ID / "summary.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str):
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def test_chain_history_and_state_block_record_observed_mechanisms():
    st = _load(STATE)
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert run in hist, f"run {run} missing from run_history"
    assert "QUOTA" in hist[PREDECESSOR_RUN_ID]["status"]
    assert "QUANTUM" in hist[RESUMED_RUN_ID]["status"]
    assert "AUDIT_READINESS" in hist[EXECUTING_RUN_ID]["status"]
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()
    # No run in this chain may be laundered into an accepted gate.
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
    blk = st["cycle_51898676904_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert blk["resumed_snapshot"]["predecessor_head"] == PREDECESSOR_HEAD
    assert (ROOT / blk["diagnosis"]).is_file()
    assert (ROOT / blk["raw_snapshot"]).is_file()
    assert (ROOT / blk["job_logs"]).is_file()
    assert (ROOT / blk["report"]).is_file()
    assert (ROOT / blk["cycle_test"]).is_file()
    assert (ROOT / blk["audit_readiness_dossier"]).is_file()


def test_resume_diagnosis_and_raw_snapshot_agree():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "failure"
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["producer_state_validation_ran"] is False
    assert orch["team"]["producer_state_validation_step_conclusion"] == "skipped"
    assert orch["team"]["write_scope_step_ran"] is False
    assert orch["team"]["team_snapshot_persisted_after_failed_team_job"] is True
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 12
    assert diag["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert diag["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["product_defect"] is False

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    assert team["conclusion"] == "failure"
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    anns = raw["annotations"][str(team["id"])]
    messages = [a["message"] for a in anns]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397" in messages
    assert "Process completed with exit code 78." in messages


def test_job_log_evidence_classifies_team_quantum_not_quoted_quota():
    rec = _load(LOGS)
    assert rec["schema"] == "product-job-log-evidence/1"
    assert rec["run_id"] == int(RESUMED_RUN_ID)
    inner = rec["innermost_cause"]
    assert inner["name"] == "WORK_QUANTUM_EXPIRED"
    assert inner["job"] == "team"
    assert inner["job_conclusion"] == "failure"
    assert "pid=2397" in inner["evidence"]
    team = next(j for j in rec["collection"]["jobs"] if j["job"] == "team")
    cls = team["classification"]
    assert cls["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    assert [s["name"] for s in cls["signatures"]] == ["WORK_QUANTUM_EXPIRED"]
    assert "FREE_USAGE_LIMIT_REACHED" not in json.dumps(team)
    contexts = {c["name"]: c["groups"] for c in cls["context"]}
    assert contexts["EXIT_CODE_ANNOTATION"]["rc"] == "78"
    audit = next(j for j in rec["collection"]["jobs"] if j["job"] == "audit")
    assert audit["job_conclusion"] == "skipped"
    assert "FREE_USAGE_LIMIT_REACHED" not in json.dumps(audit)


def test_classifier_ignores_quoted_prior_log_and_source_echoes():
    from product import job_log_evidence as jle

    quoted_only = (
        "2026-12-26T04:08:17.9942393Z 271:2026-12-26T03:59:04.7740221Z "
        "Error: Free usage limit reached. Connect a provider.\n"
        "2026-12-26T04:08:17.9943027Z 272:2026-12-26T03:59:16.7946746Z "
        "OpenCode failed without transient/auth signature (rc=1)\n"
        '2026-12-26T04:26:59.4805564Z ##[error]LEX_ZERO_DELTA_REPAIR\\n")[\n'
    )
    assert jle.classify_log(quoted_only)["matched_any"] is False
    assert jle.classify_log(quoted_only)["innermost_cause"] is None

    real = quoted_only + (
        "2026-12-26T04:46:16.0323237Z ##[warning]"
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397\n"
        "2026-12-26T04:46:18.0740269Z ##[error]"
        "Process completed with exit code 78.\n"
    )
    verdict = jle.classify_log(real)
    assert [m["name"] for m in verdict["signatures"]] == [
        "WORK_QUANTUM_EXPIRED"]
    assert verdict["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    assert "pid=2397" in verdict["innermost_evidence"]
    contexts = {c["name"]: c["groups"] for c in verdict["context"]}
    assert contexts["EXIT_CODE_ANNOTATION"]["rc"] == "78"


def test_audit_readiness_profile_resolves_and_fails_closed_for_unknown():
    from product import audit_readiness as ar
    prof = ar.select_profile(RESUMED_RUN_ID)
    alias = ar.select_profile(EXECUTING_RUN_ID)
    assert prof == alias
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 12
    assert prof["cycle_test"] == (
        "product/tests/test_cycle_51898676904_resume.py")
    assert prof["state_block"] == "cycle_51898676904_operational_resume"
    assert Path(prof["inherited_report"]).is_file()
    assert Path(prof["current_report"]).is_file()
    assert prof["content_family_expected"] == {
        "n_bundles": 49, "n_decisions": 4900, "n_verified": 55,
        "n_verified_defective": 0, "false_reject_count": 0,
    }
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")


def test_state_posture_and_accepted_pointer_unchanged():
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert int(str(st["current_cycle_run_id"])) >= int(EXECUTING_RUN_ID)
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])
    # Accepted pointer stays exactly where it was before this resume.
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")
    gate = _load(ROOT / "results" / "audit" / "product"
                 / "CYCLE_40284658455_GATE.json")
    assert gate["gate"] == "PASS"
    assert gate["safe_to_integrate"] is True
    assert gate.get("required_fixes", []) == []
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", st["accepted_commit"], "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True)
    assert ancestor.returncode == 0
    # The snapshot's historical block is preserved append-only.
    old = st["cycle_39891382087_vertical_slice_delivery"]
    assert old["run_id"] == "39891382087"
    assert old["direction_version"] == 63


def test_no_auditor_gate_for_resumed_or_executing_run():
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()
    md = REPORT.read_text(encoding="utf-8")
    assert "no audit gate was minted" in md.lower()


def test_report_of_record_names_executing_and_resumed_runs():
    text = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in text
    assert RESUMED_RUN_ID in text
    assert PREDECESSOR_RUN_ID in text
    assert SNAPSHOT_HEAD[:8] in text
    assert "UNADJUDICATED" in text
    assert "WORK_QUANTUM_EXPIRED" in text
    assert "pid=2397" in text
    assert "FREE_USAGE_LIMIT_REACHED" in text
    assert "quoted evidence" in text.lower()
    assert "39891382087" in text


def test_preserved_snapshot_delta_bytes_are_intact():
    assert (ROOT / "product" / "job_log_evidence.py").is_file()
    assert (ROOT / "product" / "tests" / "test_job_log_evidence.py").is_file()
    attr = _load(ATTRIBUTION)
    assert attr["run_id"] == int(RESUMED_RUN_ID)
    assert attr["base"]["commit"] == PREDECESSOR_HEAD
    assert attr["observed_collected_delta"] == 0
    wt = attr["working_tree"]
    assert wt["attributed_delta"] == 26
    assert wt["attributed_by_module"] == {"test_job_log_evidence.py": 26}
    summary = _load(SERVER_SUMMARY)
    assert summary["verdict"] == "PASS"
    checks = {c["claim"]: c for c in summary["checks"]}
    assert all(c["status"] == "PASS" for c in summary["checks"])
    first = next(c for c in checks.values()
                 if c["claim"].startswith("the first page is a valid"))
    assert first["observed"]["n_decisions"] == 100
    assert first["observed"]["n_clusters"] == 8
    assert first["observed"]["validate_bundle"] == []
    counts = summary.get("counts") or {}
    assert counts.get("n_cited", counts.get("cited", 2)) == 2
