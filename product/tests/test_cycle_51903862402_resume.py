"""Executable re-derivation of product cycle 51903862402's operational resume.

Run 51902163671 (an operational resume of snapshot 51900407849 / ``bde85ce0``)
finished its team job successfully and committed ``c6f2fb7c``: an 11-file
audit-readiness delta (9 added, 2 modified) adding the observed_audit_log
mechanism kind, profile 51900407849 + alias 51902163671, a cycle test, report,
dossier, orchestration evidence, served fixture slice and state update.  Its
independent-audit job then failed inside ``Independent audit`` after 16 s on
selected free model ``opencode/big-pickle`` with ``FREE_USAGE_LIMIT_REACHED``
in the HTTP-200 job log; no gate file exists and integrate was skipped.
Resilience dispatched this resume (51903862402).

This test pins the resume's claims fail-closed:

* 51902163671's failure is an observed audit-job provider-quota failure, NOT
  a work quantum, NOT a product defect, NOT an audit verdict;
* the snapshot's claim-bearing artifacts are preserved byte-for-byte;
* the classifier ignores indented/quoted prior-log prose rather than reading
  a successful team log as a failure, without regressing historical failures;
* audit-readiness profile 51902163671 (51903862402 was its alias until the
  successor resume promoted it to first-class with alias 51905646307) and its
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

EXECUTING_RUN_ID = "51903862402"
RESUMED_RUN_ID = "51902163671"
PREDECESSOR_RUN_ID = "51900407849"
SNAPSHOT_HEAD = "c6f2fb7cc3dd0c2ca9371e62fd40a35ff514a651"
PREDECESSOR_HEAD = "bde85ce00aa89eb876bcc18e26d82b45044b34e4"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
LOGS = ORCH / f"CYCLE_{RESUMED_RUN_ID}_job_logs.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json")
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
    assert "AUDIT_READINESS" in hist[EXECUTING_RUN_ID]["status"]
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
    blk = st["cycle_51903862402_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_head"] == PREDECESSOR_HEAD
    assert blk["resumed_snapshot"]["delta_files"] == 11
    assert blk["orchestration_of_record"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert blk["orchestration_of_record"]["mechanism"] == (
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM")
    assert blk["orchestration_of_record"]["log_cause"] == (
        "FREE_USAGE_LIMIT_REACHED")
    assert blk["orchestration_of_record"]["adjudication"] == "UNADJUDICATED"
    assert (ROOT / blk["diagnosis"]).is_file()
    assert (ROOT / blk["raw_snapshot"]).is_file()
    assert (ROOT / blk["job_logs"]).is_file()
    assert (ROOT / blk["report"]).is_file()
    assert (ROOT / blk["cycle_test"]).is_file()
    assert (ROOT / blk["audit_readiness_dossier"]).is_file()
    assert (ROOT / blk["server_slice"]).is_file()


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
    assert orch["team"]["team_snapshot_persisted_after_failed_team_job"] is False
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_ran"] is True
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["exit_code"] == 1
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 11
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    for needle in ("product/audit_readiness.py",
                   "product/tests/test_cycle_51902163671_resume.py",
                   "reports/product/CYCLE_51900407849.md",
                   "results/product/orchestration/",
                   "state/product.json"):
        assert any(needle in p for p in delta["changed_paths_sample"]), needle
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["product_defect"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["audit"]["gate_file_present"] is False

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["id"] == 160467936584
    assert jobs["team"]["conclusion"] == "success"
    steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["id"] == 160472629037
    assert jobs["audit"]["conclusion"] == "failure"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert steps["Run lane cycle"] == "success"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["id"] == 160473272971
    assert jobs["resilience"]["conclusion"] == "success"
    anns = raw["annotations"][str(jobs["audit"]["id"])]
    assert [a["message"] for a in anns] == [
        "Process completed with exit code 1."]


def test_job_log_evidence_names_audit_provider_quota_not_team():
    rec = _load(LOGS)
    assert rec["schema"] == "product-job-log-evidence/1"
    assert rec["run_id"] == int(RESUMED_RUN_ID)
    inner = rec["innermost_cause"]
    assert inner["name"] == "FREE_USAGE_LIMIT_REACHED"
    assert inner["job"] == "audit"
    assert inner["job_conclusion"] == "failure"
    assert "Free usage limit reached" in inner["evidence"]
    assert inner.get("log_sha256")
    jobs = {j["job"]: j for j in rec["collection"]["jobs"]}
    assert jobs["team"]["job_conclusion"] == "success"
    assert (jobs["team"].get("classification") or {}).get("innermost_cause") is None
    assert jobs["audit"]["job_conclusion"] == "failure"
    cls = jobs["audit"]["classification"]
    assert cls["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert [s["name"] for s in cls["signatures"]] == [
        "FREE_USAGE_LIMIT_REACHED", "OPENCODE_PASSTHROUGH_FAILURE"]
    contexts = {c["name"]: c["groups"] for c in cls["context"]}
    assert contexts["MODEL_POOL_SELECTION"]["selected"] == "opencode/big-pickle"
    assert contexts["EXIT_CODE_ANNOTATION"]["rc"] == "1"
    assert jobs["integrate"]["job_conclusion"] == "skipped"
    assert "integrate" in rec["jobs_without_logs"]
    # The evidence record must never carry the runner token itself.
    text = LOGS.read_text(encoding="utf-8")
    assert "AUTHORIZATION: basic" not in text
    assert "ghs_" not in text and "ghp_" not in text


def test_classifier_ignores_indented_quoted_prior_log_prose():
    from product import job_log_evidence as jle

    # 51902163671's successful team log quoted a docstring line indented by
    # four spaces and agent prose containing the phrase; neither is a failure.
    quoted_only = (
        "2026-12-26T05:23:52.0443875Z     "
        "Error: Free usage limit reached. Connect a provider or subscribe to ...\n"
        "2026-12-26T05:22:09.3555620Z "
        "its job log (HTTP 200) carries `Error: Free usage limit reached` (provider quota)\n"
        "2026-12-26T05:19:44.3913624Z 211:2026-12-26T05:19:44.3913624Z "
        "Error: Free usage limit reached. Connect a provider.\n"
        "2026-12-26T05:15:00.0000000Z ##[warning]LEX_WORK_QUANTUM_EXPIRED "
        "seconds=2700 pid=2397`), with the exit-code-78 context,\n"
    )
    verdict = jle.classify_log(quoted_only)
    assert verdict["matched_any"] is False
    assert verdict["innermost_cause"] is None

    # Real runner-emitted lines at column 0 still classify.
    quota = (
        "2026-12-26T05:36:01.4525912Z \x1b[91m\x1b[1mError: \x1b[0m"
        "Free usage limit reached. Connect a provider or subscribe.\n"
    )
    assert jle.classify_log(quota)["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"
    quantum = (
        "2026-12-26T04:46:16.0323237Z ##[warning]"
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397\n"
    )
    assert jle.classify_log(quantum)["innermost_cause"] == "WORK_QUANTUM_EXPIRED"


def test_audit_readiness_profile_and_dossier_fail_closed():
    from product import audit_readiness as ar
    prof = ar.select_profile(RESUMED_RUN_ID)
    # This profile is no longer an alias: the successor resume promoted
    # 51903862402 to first-class and added its own alias (51905646307), so
    # the link is asserted through predecessor ids rather than equality.
    successor = ar.select_profile(EXECUTING_RUN_ID)
    assert successor["resumed_run_id"] == EXECUTING_RUN_ID
    assert successor["predecessor_run_id"] == RESUMED_RUN_ID
    assert successor["mechanism_kind"] == "observed_audit_log"
    assert successor["changed_files"] == 13
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["log_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert prof["failed_job"] == "audit"
    assert prof["quantum_seconds"] is None
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 11
    assert prof["cycle_test"] == (
        "product/tests/test_cycle_51903862402_resume.py")
    assert prof["state_block"] == "cycle_51903862402_operational_resume"
    assert Path(prof["inherited_report"]).is_file()
    assert Path(prof["current_report"]).is_file()
    assert Path(prof["job_logs"]).is_file()
    assert prof["content_family_expected"] == {
        "n_bundles": 49, "n_decisions": 4900, "n_verified": 55,
        "n_verified_defective": 0, "false_reject_count": 0,
    }
    # The predecessor profile remains intact for its own dossier.
    prior = ar.select_profile(PREDECESSOR_RUN_ID)
    assert prior["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert prior["predecessor_run_id"] == "51898676904"
    assert prior["changed_files"] == 50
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
    assert chk["detail"]["changed_files"] == 11

    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RESUMED_RUN_ID
    assert dossier["resumed_run_id"] == RESUMED_RUN_ID
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert dossier["profile"] == RESUMED_RUN_ID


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
    resumed = st["cycle_51902163671_operational_resume"]
    assert resumed["run_id"] == 51902163671
    assert resumed["resumed_snapshot"]["run_id"] == 51900407849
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
    assert "opencode/big-pickle" in text
    assert "audit_readiness" in text
    assert "39891382087" in text
    assert "51892089881" in text and "51893700230" in text


def test_preserved_snapshot_delta_bytes_are_intact():
    head = _git("rev-parse", SNAPSHOT_HEAD)
    assert head == SNAPSHOT_HEAD
    predecessor = _git("rev-parse", PREDECESSOR_HEAD)
    assert predecessor == PREDECESSOR_HEAD
    status = _git("diff", "--name-status", PREDECESSOR_HEAD, SNAPSHOT_HEAD)
    rows = [line.split("\t") for line in status.splitlines()]
    assert len(rows) == 11
    assert sum(1 for code, _ in rows if code == "A") == 9
    assert sum(1 for code, _ in rows if code == "M") == 2
    changed = {path for _, path in rows}
    assert {
        "product/audit_readiness.py",
        "product/tests/test_cycle_51902163671_resume.py",
        "reports/product/CYCLE_51900407849.md",
        "results/product/audit_readiness/CYCLE_51900407849_audit_readiness.json",
        "results/product/orchestration/CYCLE_51900407849_job_logs.json",
        "results/product/orchestration/CYCLE_51900407849_resume_diagnosis.json",
        "results/product/orchestration/CYCLE_51900407849_team_step_raw.json",
        "results/product/server_slice/51900407849/first_page.bundle.json",
        "results/product/server_slice/51900407849/served.bundle.json",
        "results/product/server_slice/51900407849/summary.json",
        "state/product.json",
    } == changed

    # Claim-bearing snapshot artifacts are byte-identical to the snapshot
    # commit; only append-only registries were extended.
    protected = [
        "reports/product/CYCLE_51900407849.md",
        "results/product/audit_readiness/CYCLE_51900407849_audit_readiness.json",
        "results/product/orchestration/CYCLE_51900407849_job_logs.json",
        "results/product/orchestration/CYCLE_51900407849_resume_diagnosis.json",
        "results/product/orchestration/CYCLE_51900407849_team_step_raw.json",
        "results/product/server_slice/51900407849/first_page.bundle.json",
        "results/product/server_slice/51900407849/served.bundle.json",
        "results/product/server_slice/51900407849/summary.json",
    ]
    assert _git("diff", "--name-only", SNAPSHOT_HEAD, "--", *protected) == ""
    assert _git("diff", "--name-only", SNAPSHOT_HEAD, "--",
                "results/product/query_cache") == ""

    summary = _load(SERVER_SUMMARY)
    assert summary["verdict"] == "PASS"
    checks = {c["claim"]: c for c in summary["checks"]}
    assert all(c["status"] == "PASS" for c in summary["checks"])
    counts = summary["counts"]
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] == 2
    assert counts["counter_authorities"] == 1
    assert counts["rows_with_source_url"] == 100
    assert counts["page_contract_assertions"] == 82
    first = next(c for c in checks.values()
                 if c["claim"].startswith("the first page is a valid"))
    assert first["observed"]["n_decisions"] == 100
