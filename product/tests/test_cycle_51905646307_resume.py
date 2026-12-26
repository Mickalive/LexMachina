"""Executable re-derivation of product cycle 51903862402's operational resume.

Run 51902163671 (an operational resume of snapshot 51900407849 / ``bde85ce0``)
finished its team job successfully and committed ``c6f2fb7c``.  Run
51903862402, resuming that snapshot, finished its team job successfully and
committed ``2d38351f``: a 13-file audit-readiness delta (9 added, 4 modified)
adding the first-class profile ``51902163671`` (alias ``51903862402``),
job-log classifier hardening, a cycle test, report, dossier, orchestration
evidence, served fixture slice and state update.  Its independent-audit job
then failed inside ``Independent audit`` after 16 s with the selected free
model ``opencode/deepseek-v4.1-flash-free`` exhausted (``FREE_USAGE_LIMIT_REACHED``
in the HTTP-200 job log); no gate file exists and integrate was skipped.
Resilience dispatched this resume (51905646307).

This test pins the resume's claims fail-closed:

* 51903862402's failure is an observed audit-job provider-quota failure, NOT
  a work quantum, NOT a product defect, NOT an audit verdict;
* the snapshot's claim-bearing artifacts are preserved byte-for-byte;
* job-log attribution never names a job that concluded ``success`` - the
  measured defect of 51903862402, whose green team log carried re-emitted
  ``##[warning]LEX_WORK_QUANTUM_EXPIRED`` and numbered ``repr()`` echoes -
  while every historical failing job keeps its measured cause;
* audit-readiness profile ``51903862402`` (alias ``51905646307``) and its
  dossier fail closed and consume the accepted fixed-path family unchanged;
* state attribution names the executing run, preserves the historical blocks
  and the resumed snapshot's self-recorded entry, and keeps the accepted
  pointer and fail-closed posture unchanged.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "51905646307"
RESUMED_RUN_ID = "51903862402"
PREDECESSOR_RUN_ID = "51902163671"
SNAPSHOT_HEAD = "2d38351f288cf8dc04eb6be97c11fff6a9e95def"
PREDECESSOR_HEAD = "c6f2fb7cc3dd0c2ca9371e62fd40a35ff514a651"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
LOGS = ORCH / f"CYCLE_{RESUMED_RUN_ID}_job_logs.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
INHERITED_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR_RUN_ID}.md"
PREDECESSOR_DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
                       / f"CYCLE_{PREDECESSOR_RUN_ID}_audit_readiness.json")
SERVER_SUMMARY = (ROOT / "results" / "product" / "server_slice"
                  / RESUMED_RUN_ID / "summary.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str):
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


# --------------------------------------------------------------------------
# orchestration of record
# --------------------------------------------------------------------------

def test_chain_history_and_state_block_record_observed_mechanisms():
    st = _load(STATE)
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert run in hist, f"run {run} missing from run_history"
    assert "AUDIT_READINESS" in hist[PREDECESSOR_RUN_ID]["status"]
    assert "AUDIT_READINESS" in hist[RESUMED_RUN_ID]["status"]
    assert "AUDIT_READINESS" in hist[EXECUTING_RUN_ID]["status"]
    assert "QUOTA" in hist["51900407849"]["status"]
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(
        PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_head"] == PREDECESSOR_HEAD
    assert blk["resumed_snapshot"]["delta_files"] == 13
    assert blk["orchestration_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert blk["orchestration_of_record"]["mechanism"] == (
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM")
    assert blk["orchestration_of_record"]["log_cause"] == (
        "FREE_USAGE_LIMIT_REACHED")
    assert blk["orchestration_of_record"]["adjudication"] == "UNADJUDICATED"
    for key in ("diagnosis", "raw_snapshot", "job_logs", "report",
                "cycle_test", "server_slice"):
        assert (ROOT / blk[key]).is_file(), key
    # The dossier for this run is written by the very dossier step that runs
    # this test, so only its path is asserted here; the predecessor's dossier
    # (committed by the snapshot) is the loadable one and is checked below.
    assert blk["audit_readiness_dossier"] == (
        f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}"
        "_audit_readiness.json")
    # The resumed snapshot's own block is preserved verbatim.
    own = st[f"cycle_{RESUMED_RUN_ID}_operational_resume"]
    assert own["run_id"] == int(RESUMED_RUN_ID)
    assert own["resumed_snapshot"]["run_id"] == int(PREDECESSOR_RUN_ID)


def test_resume_diagnosis_and_raw_snapshot_agree():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["failed_step"] is None
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    audit = orch["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["exit_code"] == 1
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 13
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["audit"]["audit_ref_present"] is False

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    steps = {j["name"]: j for j in raw["jobs"]}
    assert steps["team"]["conclusion"] == "success"
    assert steps["audit"]["conclusion"] == "failure"
    assert steps["integrate"]["conclusion"] == "skipped"
    team_steps = {s["name"]: s["conclusion"] for s in steps["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in steps["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"


# --------------------------------------------------------------------------
# job-log attribution
# --------------------------------------------------------------------------

def test_job_log_evidence_names_audit_quota_and_never_attributes_a_green_job():
    rec = _load(LOGS)
    assert rec["schema"] == "product-job-log-evidence/1"
    assert str(rec["run_id"]) == RESUMED_RUN_ID
    jobs = {j["job"]: j for j in rec["collection"]["jobs"]}
    assert jobs["team"]["job_conclusion"] == "success"
    assert jobs["audit"]["job_conclusion"] == "failure"
    assert jobs["integrate"]["job_conclusion"] == "skipped"
    inner = rec["innermost_cause"]
    assert inner["name"] == "FREE_USAGE_LIMIT_REACHED"
    assert inner["job"] == "audit"
    assert inner["job_conclusion"] == "failure"
    assert inner["depth"] == 0
    assert "Free usage limit reached" in inner["evidence"]
    # The green team job keeps its matches published but unattributed: this is
    # the measured defect of run 51903862402 and the reason the audit-readiness
    # ``job_logs_team_cause`` check now holds.
    team_cls = jobs["team"]["classification"]
    assert team_cls["innermost_cause"] is None
    assert team_cls["matched_any"] is True
    assert team_cls["attribution_suppressed"]["reason"] == "job_conclusion_success"
    names = [m["name"] for m in team_cls["signatures"]]
    assert "OPENCODE_PASSTHROUGH_FAILURE" not in names
    audit_cls = jobs["audit"]["classification"]
    assert audit_cls["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert "attribution_suppressed" not in audit_cls


def test_historical_job_logs_attribute_only_jobs_that_failed():
    """Every committed job-log artifact: a green job never carries a cause."""
    files = sorted(ORCH.glob("CYCLE_*_job_logs.json"))
    assert len(files) >= 6, [f.name for f in files]
    overall = {}
    for path in files:
        doc = _load(path)
        for row in (doc.get("collection") or {}).get("jobs") or []:
            cls = row.get("classification") or {}
            if row.get("job_conclusion") == "success":
                assert cls.get("innermost_cause") is None, (path.name, row["job"])
        cause = (doc.get("innermost_cause") or {}).get("name")
        overall[path.name] = cause
        if doc.get("innermost_cause"):
            assert (doc["innermost_cause"].get("job_conclusion") == "failure"
                    or doc["innermost_cause"].get("job") is None), path.name
    assert overall[f"CYCLE_{RESUMED_RUN_ID}_job_logs.json"] == (
        "FREE_USAGE_LIMIT_REACHED")
    assert overall[f"CYCLE_51892089881_job_logs.json"] == (
        "FREE_USAGE_LIMIT_REACHED")
    assert overall[f"CYCLE_51887008168_job_logs.json"] == (
        "WORK_QUANTUM_EXPIRED")
    assert overall[f"CYCLE_51893700230_job_logs.json"] == (
        "WORK_QUANTUM_EXPIRED")


def test_classifier_filters_numbered_echoes_and_suppresses_green_jobs():
    from product import job_log_evidence as jle
    echo = ("2026-12-26T05:42:55.7061148Z 212 'OpenCode failed without "
            "transient/auth signature (rc=1)'\n")
    assert jle.classify_log(echo)["matched_any"] is False
    assert jle.classify_log(echo)["innermost_cause"] is None
    real = ("2026-12-26T05:42:55.7061148Z OpenCode failed without "
            "transient/auth signature (rc=1)\n")
    assert jle.classify_log(real)["innermost_cause"] == (
        "OPENCODE_PASSTHROUGH_FAILURE")

    quantum = ("2026-12-26T05:43:35.3860732Z ##[warning]LEX_WORK_QUANTUM_EXPIRED "
               "seconds=2700 pid=2397\n")
    green = jle.classify_log(quantum, job_conclusion="success")
    assert green["innermost_cause"] is None
    assert green["matched_any"] is True
    assert green["attribution_suppressed"]["reason"] == "job_conclusion_success"
    failing = jle.classify_log(quantum, job_conclusion="failure")
    assert failing["innermost_cause"] == "WORK_QUANTUM_EXPIRED"
    # An unknown conclusion stays conservative: attribute what matched.
    assert jle.classify_log(quantum)["innermost_cause"] == "WORK_QUANTUM_EXPIRED"


# --------------------------------------------------------------------------
# audit-readiness profile + dossier
# --------------------------------------------------------------------------

def test_audit_readiness_profile_and_dossier_fail_closed():
    from product import audit_readiness as ar
    prof = ar.select_profile(RESUMED_RUN_ID)
    # 51903862402 is FIRST-CLASS now (this resume promoted it); the executing
    # run is its alias and resolves to the same profile, so the link is
    # asserted through ids rather than identity with a further predecessor.
    assert "alias_of" not in ar.PROFILES[RESUMED_RUN_ID]
    assert ar.PROFILES[EXECUTING_RUN_ID] == {"alias_of": RESUMED_RUN_ID}
    alias = ar.select_profile(EXECUTING_RUN_ID)
    assert alias["resumed_run_id"] == RESUMED_RUN_ID
    assert alias["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert alias["cycle_test"] == (
        "product/tests/test_cycle_51905646307_resume.py")
    assert alias["state_block"] == f"cycle_{EXECUTING_RUN_ID}_operational_resume"
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["log_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert prof["failed_job"] == "audit"
    assert prof["quantum_seconds"] is None
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 13
    assert prof["cycle_test"] == f"product/tests/test_cycle_{EXECUTING_RUN_ID}_resume.py"
    assert Path(prof["inherited_report"]).is_file()
    assert Path(prof["current_report"]).is_file()
    assert Path(prof["current_report"]) == REPORT
    assert Path(prof["job_logs"]).is_file()
    assert Path(prof["raw"]).is_file()
    assert Path(prof["resume_diag"]).is_file()
    assert prof["content_family_expected"] == {
        "n_bundles": 49, "n_decisions": 4900, "n_verified": 55,
        "n_verified_defective": 0, "false_reject_count": 0,
    }
    # Predecessor profiles remain intact for their own dossiers.
    for run, head, files in (("51900407849", "51898676904", 50),
                             (PREDECESSOR_RUN_ID, "51900407849", 11)):
        prior = ar.select_profile(run)
        assert prior["resumed_run_id"] == run
        assert prior["predecessor_run_id"] == head
        assert prior["changed_files"] == files
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")

    # Exercise the mechanism kind directly (never through the dossier, which
    # itself runs this test: asserting its overall status here would make the
    # check depend on the file it is about to regenerate).
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RESUMED_RUN_ID))
    try:
        chk = ar.check_resumed_diagnosis()
    finally:
        ar.PROFILE.clear()
    assert chk["status"] == "PASS", chk["detail"]
    assert chk["detail"]["problems"] == []
    assert chk["detail"]["mechanism_kind"] == "observed_audit_log"
    assert chk["detail"]["failed_job"] == "audit"
    assert chk["detail"]["changed_files"] == 13

    # The predecessor's dossier (committed by the snapshot) is the report of
    # record for its own run and stays loadable and self-consistent.
    dossier = _load(PREDECESSOR_DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == PREDECESSOR_RUN_ID
    assert dossier["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert dossier["profile"] == PREDECESSOR_RUN_ID
    assert INHERITED_REPORT.is_file()


# --------------------------------------------------------------------------
# state, gates, report, preserved bytes, served slice
# --------------------------------------------------------------------------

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
    old = st["cycle_39891382087_vertical_slice_delivery"]
    assert old["run_id"] == "39891382087"
    assert old["direction_version"] == 63
    # Both prior operational-resume blocks stay readable and unchanged.
    prior = st["cycle_51898676904_operational_resume"]
    assert prior["run_id"] == 51898676904
    assert prior["resumed_snapshot"]["run_id"] == 51893700230
    resumed = st[f"cycle_{RESUMED_RUN_ID}_operational_resume"]
    assert resumed["run_id"] == int(RESUMED_RUN_ID)
    assert resumed["resumed_snapshot"]["run_id"] == int(PREDECESSOR_RUN_ID)
    assert resumed["resumed_snapshot"]["team_ref_head"] == PREDECESSOR_HEAD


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
    assert PREDECESSOR_HEAD[:8] in text
    assert "UNADJUDICATED" in text
    assert "FREE_USAGE_LIMIT_REACHED" in text
    assert "16 s" in text
    assert "opencode/deepseek-v4.1-flash-free" in text
    assert "audit_readiness" in text
    assert "39891382087" in text
    assert "51892089881" in text and "51893700230" in text
    assert "812 s" in text


def test_preserved_snapshot_delta_bytes_are_intact():
    head = _git("rev-parse", SNAPSHOT_HEAD)
    assert head == SNAPSHOT_HEAD
    predecessor = _git("rev-parse", PREDECESSOR_HEAD)
    assert predecessor == PREDECESSOR_HEAD
    status = _git("diff", "--name-status", PREDECESSOR_HEAD, SNAPSHOT_HEAD)
    rows = [line.split("\t") for line in status.splitlines()]
    assert len(rows) == 13
    assert sum(1 for code, _ in rows if code == "A") == 9
    assert sum(1 for code, _ in rows if code == "M") == 4
    changed = {path for _, path in rows}
    assert {
        "product/audit_readiness.py",
        "product/job_log_evidence.py",
        "product/tests/test_cycle_51902163671_resume.py",
        "product/tests/test_cycle_51903862402_resume.py",
        "reports/product/CYCLE_51902163671.md",
        "results/product/audit_readiness/CYCLE_51902163671_audit_readiness.json",
        "results/product/orchestration/CYCLE_51902163671_job_logs.json",
        "results/product/orchestration/CYCLE_51902163671_resume_diagnosis.json",
        "results/product/orchestration/CYCLE_51902163671_team_step_raw.json",
        "results/product/server_slice/51902163671/first_page.bundle.json",
        "results/product/server_slice/51902163671/served.bundle.json",
        "results/product/server_slice/51902163671/summary.json",
        "state/product.json",
    } == changed

    # Claim-bearing snapshot artifacts are byte-identical to the snapshot
    # commit; only append-only registries and this resume's own files differ.
    protected = [
        "reports/product/CYCLE_51902163671.md",
        "results/product/audit_readiness/CYCLE_51902163671_audit_readiness.json",
        "results/product/orchestration/CYCLE_51902163671_job_logs.json",
        "results/product/orchestration/CYCLE_51902163671_resume_diagnosis.json",
        "results/product/orchestration/CYCLE_51902163671_team_step_raw.json",
        "results/product/server_slice/51902163671/first_page.bundle.json",
        "results/product/server_slice/51902163671/served.bundle.json",
        "results/product/server_slice/51902163671/summary.json",
        "product/tests/test_cycle_51902163671_resume.py",
    ]
    assert _git("diff", "--name-only", SNAPSHOT_HEAD, "--", *protected) == ""


def test_server_slice_fixture_pass_on_resumed_snapshot():
    summary = _load(SERVER_SUMMARY)
    assert summary["verdict"] == "PASS"
    assert all(c["status"] == "PASS" for c in summary["checks"])
    assert summary["failures"] == []
    counts = summary["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] == 2
    assert counts["counter_authorities"] == 1
    assert counts["counter_status_bearing_rows"] == 3
    assert counts["rows_with_source_url"] == 100
    assert counts["page_contract_assertions"] == 82
    assert summary["timing_s"]["total_s"] < 30.0
