"""Executable re-derivation of product cycle 51914786204's operational resume.

Run 51909824013 resumed snapshot ``b5b44cef`` (51905646307's 13-file
audit-readiness repair) and its team lane-cycle agent hit the workflow work
quantum (``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534``, exit 78, 2705 s);
the always-run persist step committed ``7441ada5``: a 133-file query-cache-only
delta (37 added, 96 modified) with no code, test, report or state update.

Run 51914786204 then resumed ``7441ada5``; its team lane-cycle agent was also
stopped by the work quantum (``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026``,
exit 78, 2706 s), its validation and write-scope steps were skipped, and the
persist step found nothing to commit and republished the unchanged commit
``7441ada5``.  Its team ref therefore carries a ``ZERO_DURABLE_DELTA`` over
51909824013; audit and integrate were skipped and resilience dispatched this
resume (51919680384).

This test pins the resume's claims fail-closed:

* 51914786204's stop is an observed TEAM lane-cycle work-quantum expiry with
  zero durable delta over its predecessor, NOT a product defect and NOT an
  audit verdict;
* the check-run annotation selection prefers the wrapper's own marker
  (pid=3026) over quoted echoes of the predecessor marker (pid=2534), while
  historical classifications stay unchanged;
* the snapshot's content delta is 51909824013's 133 valid-JSON query-cache
  files over ``b5b44cef``, and its claim-bearing artifacts and cache bytes are
  preserved byte-for-byte;
* job-log attribution names WORK_QUANTUM_EXPIRED on the failed team job and
  never attributes a cause to a green job;
* audit-readiness profile ``51914786204`` and the dossier fail closed and
  consume the accepted fixed-path family unchanged (its provisional
  ``51919680384`` alias is superseded by run 51921996670, which promoted that
  run to its own real profile once it had snapshot facts -- see the assertion
  below);
* state attribution names the executing run, preserves historical blocks and
  the accepted pointer, and keeps the fail-closed posture unchanged.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "51919680384"
RESUMED_RUN_ID = "51914786204"
PREDECESSOR_RUN_ID = "51909824013"
PRIOR_REPORT_RUN_ID = "51903862402"
SNAPSHOT_HEAD = "7441ada5b65826aac1fc0187b444e0425a59195b"
PREDECESSOR_HEAD = "7441ada5b65826aac1fc0187b444e0425a59195b"
CACHE_DELTA_BASE_HEAD = "b5b44cef33147543e9a4fa20a35f818ca3586f40"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
LOGS = ORCH / f"CYCLE_{RESUMED_RUN_ID}_job_logs.json"
PREDECESSOR_DIAG = ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_resume_diagnosis.json"
PREDECESSOR_RAW = ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_team_step_raw.json"
PREDECESSOR_LOGS = ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_job_logs.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
INHERITED_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PRIOR_REPORT_RUN_ID}.md"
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
    # Historical entries stay readable and keep their measured statuses.
    for run in ("51905646307", "51903862402", "51902163671"):
        assert "AUDIT_READINESS" in hist[run]["status"]
    assert "QUOTA" in hist["51900407849"]["status"]
    assert hist[PREDECESSOR_RUN_ID]["status"] == (
        "QUANTUM_EXPIRED_AFTER_COMMITTED_CACHE_DELTA")
    assert hist[RESUMED_RUN_ID]["status"] == (
        "QUANTUM_EXPIRED_ZERO_DURABLE_DELTA")
    assert hist[EXECUTING_RUN_ID]["status"] == (
        "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR")
    assert hist[PREDECESSOR_RUN_ID]["diagnosis"] == (
        f"results/product/orchestration/CYCLE_{PREDECESSOR_RUN_ID}"
        "_resume_diagnosis.json")
    assert hist[RESUMED_RUN_ID]["diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}"
        "_resume_diagnosis.json")
    assert hist[EXECUTING_RUN_ID]["report"] == (
        f"reports/product/CYCLE_{RESUMED_RUN_ID}.md")
    for run in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()

    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["schema"] == "product-operational-resume/1"
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    snap = blk["resumed_snapshot"]
    assert snap["run_id"] == int(RESUMED_RUN_ID)
    assert snap["team_ref_head"] == SNAPSHOT_HEAD
    assert snap["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert snap["predecessor_head"] == PREDECESSOR_HEAD
    assert snap["delta_files"] == 0
    assert snap["delta_breakdown"]["added"] == 0
    assert snap["delta_breakdown"]["modified"] == 0
    assert snap["delta_breakdown"]["modified_paths"] == []
    assert snap["snapshot_content_delta"]["base_head"] == CACHE_DELTA_BASE_HEAD
    assert snap["snapshot_content_delta"]["changed_files"] == 133
    assert snap["snapshot_content_delta"]["added"] == 37
    assert snap["snapshot_content_delta"]["modified"] == 96
    assert snap["snapshot_content_delta"]["path_scope"] == (
        "results/product/query_cache/ only; all valid JSON")
    orch = blk["orchestration_of_record"]
    assert orch["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert orch["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert orch["failed_job"] == "team"
    assert orch["failed_step"] == "Run lane cycle"
    assert orch["failed_step_seconds"] == 2706.0
    assert orch["quantum_seconds"] == 2700
    assert orch["exit_code"] == 78
    assert orch["team_conclusion"] == "failure"
    assert orch["team_snapshot_persisted"] is True
    assert orch["producer_state_validation_step_conclusion"] == "skipped"
    assert orch["write_scope_step_conclusion"] == "skipped"
    assert orch["audit_conclusion"] == "skipped"
    assert orch["integrate_conclusion"] == "skipped"
    assert orch["audit_gate"] == "NONE"
    assert orch["audit_ref_present"] is False
    assert orch["accepted"] is False
    assert orch["adjudication"] == "UNADJUDICATED"
    for key in ("diagnosis", "raw_snapshot", "job_logs", "report",
                "cycle_test", "server_slice", "predecessor_diagnosis",
                "predecessor_raw_snapshot", "predecessor_job_logs"):
        assert (ROOT / blk[key]).is_file(), key
    # The dossier for this run is written by the very dossier step that runs
    # this test, so only its path is asserted here.
    assert blk["audit_readiness_dossier"] == (
        f"results/product/audit_readiness/CYCLE_{RESUMED_RUN_ID}"
        "_audit_readiness.json")
    # Historical operational-resume blocks are preserved verbatim.
    prior = st["cycle_51905646307_operational_resume"]
    assert prior["run_id"] == 51905646307
    assert prior["resumed_snapshot"]["run_id"] == 51903862402
    assert st["cycle_51903862402_operational_resume"]["run_id"] == 51903862402
    assert st["cycle_51903862402_operational_resume"][
        "resumed_snapshot"]["run_id"] == 51902163671


def test_resume_diagnosis_and_raw_snapshot_agree():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}"
        "_team_step_raw.json")
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["team_snapshot_persisted"] is True
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 2706.0
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_conclusion"] == "skipped"
    audit = orch["audit"]
    assert audit["conclusion"] == "skipped"
    assert audit["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert "pid=3026" in mech["claim"]
    observed = orch["observed_failure"]
    assert observed["source"] == "github_actions_check_run_annotations"
    assert observed["annotations_available"] is True
    assert observed["exit_code"] == 78
    assert observed["quantum_expired"] is True
    assert observed["quantum_seconds"] == 2700
    # The wrapper's own marker wins over quoted echoes of pid=2534.
    assert observed["quantum_message"] == (
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026")
    assert any("pid=2534" in m for m in observed["messages"])

    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["changed_paths_sample"] == []
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["snapshot_head"] == delta["predecessor_head"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False

    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "failure"
    assert team_steps["Validate active MVP producer state"] == "skipped"
    assert team_steps["Enforce lane write scope"] == "skipped"
    assert team_steps["Persist team snapshot"] == "success"
    anns = raw["annotations"][str(jobs["team"]["id"])]
    messages = [a["message"] for a in anns]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026" in messages
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534" in m
               for m in messages)
    assert "Process completed with exit code 78." in messages

    # Predecessor 51909824013's own evidence records the committed cache delta.
    pdiag = _load(PREDECESSOR_DIAG)
    assert pdiag["run_id"] == PREDECESSOR_RUN_ID
    assert pdiag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert pdiag["orchestration"]["mechanism"]["status"] == (
        "OBSERVED_QUANTUM_EXPIRED")
    assert pdiag["orchestration"]["observed_failure"]["quantum_message"] == (
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534")
    pdelta = pdiag["durable_delta"]
    assert pdelta["classification"] == "COMMITTED_DELTA"
    assert pdelta["changed_files"] == 133
    assert pdelta["snapshot_head"] == SNAPSHOT_HEAD
    assert pdelta["predecessor_head"] == CACHE_DELTA_BASE_HEAD
    assert pdelta["changed_paths_sample"]
    assert all(p.startswith("results/product/query_cache/")
               for p in pdelta["changed_paths_sample"])
    assert _load(PREDECESSOR_RAW)["run"]["id"] == int(PREDECESSOR_RUN_ID)


def test_annotation_selection_prefers_wrapper_marker_over_quoted_echoes():
    from product import audit_step_diagnosis as asd
    snapshot = {
        "annotations": {
            "160508049667": [
                {"message": "Process completed with exit code 78."},
                {"message": "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026"},
                {"message": 'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534",'},
                {"message": 'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534",'},
            ]
        }
    }
    team = {"id": 160508049667}
    observed = asd._failure_annotations(
        snapshot, team, {}, False, {"name": "Run lane cycle"})
    assert observed["quantum_expired"] is True
    assert observed["quantum_seconds"] == 2700
    assert observed["exit_code"] == 78
    assert observed["quantum_message"] == (
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026")

    # When no exact marker exists, the substring fallback still reports what
    # the annotation carried rather than claiming no quantum.
    quoted_only = {
        "annotations": {
            "7": [
                {"message": "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2534\","}
            ]
        }
    }
    fallback = asd._failure_annotations(
        quoted_only, {"id": 7}, {}, False, {"name": "Run lane cycle"})
    assert fallback["quantum_expired"] is True
    assert fallback["quantum_seconds"] == 2700


# --------------------------------------------------------------------------
# job-log attribution
# --------------------------------------------------------------------------

def test_job_log_evidence_names_team_quantum_and_never_attributes_green_jobs():
    rec = _load(LOGS)
    assert rec["schema"] == "product-job-log-evidence/1"
    assert str(rec["run_id"]) == RESUMED_RUN_ID
    inner = rec["innermost_cause"]
    assert inner["name"] == "WORK_QUANTUM_EXPIRED"
    assert inner["job"] == "team"
    assert inner["job_conclusion"] == "failure"
    assert inner["depth"] == 1
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026" in inner["evidence"]
    jobs = {j["job"]: j for j in rec["collection"]["jobs"]}
    assert jobs["team"]["job_conclusion"] == "failure"
    assert jobs["team"]["log_endpoint_status"] == 200
    assert jobs["team"]["classification"]["innermost_cause"] == (
        "WORK_QUANTUM_EXPIRED")
    assert jobs["resilience"]["job_conclusion"] == "success"
    assert jobs["resilience"]["classification"]["innermost_cause"] is None
    for skipped in ("audit", "integrate"):
        assert jobs[skipped]["job_conclusion"] == "skipped"
        assert jobs[skipped]["log_endpoint_status"] == 404
        assert (jobs[skipped].get("classification") or {}).get(
            "innermost_cause") is None

    p_rec = _load(PREDECESSOR_LOGS)
    assert str(p_rec["run_id"]) == PREDECESSOR_RUN_ID
    p_inner = p_rec["innermost_cause"]
    assert p_inner["name"] == "WORK_QUANTUM_EXPIRED"
    assert p_inner["job"] == "team"
    assert p_inner["job_conclusion"] == "failure"
    assert "pid=2534" in p_inner["evidence"]

    # Every committed job-log artifact: a green job never carries a cause.
    files = sorted(ORCH.glob("CYCLE_*_job_logs.json"))
    assert len(files) >= 8, [f.name for f in files]
    for path in files:
        doc = _load(path)
        for row in (doc.get("collection") or {}).get("jobs") or []:
            cls = row.get("classification") or {}
            if row.get("job_conclusion") == "success":
                assert cls.get("innermost_cause") is None, (
                    path.name, row["job"])
        cause = (doc.get("innermost_cause") or {}).get("job_conclusion")
        if cause is not None:
            assert cause == "failure", path.name


# --------------------------------------------------------------------------
# audit-readiness profile + dossier
# --------------------------------------------------------------------------

def test_audit_readiness_profile_and_dossier_fail_closed():
    from product import audit_readiness as ar
    prof = ar.select_profile(RESUMED_RUN_ID)
    assert "alias_of" not in ar.PROFILES[RESUMED_RUN_ID]
    # SUPERSEDED BY RUN 51921996670 (disclosed, not silently rewritten): when
    # this test was written, EXECUTING_RUN_ID (51919680384) had no snapshot
    # facts of its own and was registered as {"alias_of": RESUMED_RUN_ID}.
    # Its team job subsequently succeeded end to end and persisted 0bc2b780,
    # so 51919680384 is now itself a resumed snapshot that needs a dossier
    # carrying ITS OWN observed facts (audit job provider-quota failure, 15
    # committed files).  Publishing that dossier from RESUMED_RUN_ID's profile
    # would label 51914786204's team-quantum claims with 51919680384's id --
    # exactly the wrong-run defect select_profile() fails closed against -- so
    # the alias is replaced by a real profile.  Every measurement claim of this
    # test (quantum expiry, zero durable delta, job-log attribution, dossier
    # content family, posture, accepted pointer) is unchanged.
    assert "alias_of" not in ar.PROFILES[EXECUTING_RUN_ID]
    promoted = ar.select_profile(EXECUTING_RUN_ID)
    assert promoted["resumed_run_id"] == EXECUTING_RUN_ID
    assert promoted["predecessor_run_id"] == RESUMED_RUN_ID
    assert promoted["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert promoted["mechanism_kind"] == "observed_audit_log"
    assert promoted["log_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert promoted["delta_kind"] == "committed"
    assert promoted["changed_files"] == 15
    assert promoted["cycle_test"] == "product/tests/test_cycle_51921996670_resume.py"
    assert prof["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed"
    assert prof["delta_kind"] == "zero"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 0
    assert prof["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}_resume.py")
    assert prof["state_block"] == (
        f"cycle_{EXECUTING_RUN_ID}_operational_resume")
    for key in ("raw", "resume_diag", "job_logs", "inherited_report",
                "current_report"):
        assert Path(prof[key]).is_file(), key
    assert Path(prof["current_report"]) == REPORT
    assert Path(prof["inherited_report"]) == INHERITED_REPORT
    assert prof["content_family_expected"] == {
        "n_bundles": 49, "n_decisions": 4900, "n_verified": 55,
        "n_verified_defective": 0, "false_reject_count": 0,
    }
    # Predecessor / historical profiles remain intact for their own dossiers.
    prior = ar.select_profile("51903862402")
    assert prior["predecessor_run_id"] == "51902163671"
    assert prior["changed_files"] == 13
    assert prior["mechanism_kind"] == "observed_audit_log"
    assert ar.select_profile("51905646307")["resumed_run_id"] == "51903862402"
    older = ar.select_profile("51893700230")
    assert older["changed_files"] == 12
    assert older["quantum_seconds"] == 2700
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")

    # Exercise the mechanism kind directly (never asserting the dossier that
    # this very test run is generating).
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RESUMED_RUN_ID))
    try:
        chk = ar.check_resumed_diagnosis()
    finally:
        ar.PROFILE.clear()
    assert chk["status"] == "PASS", chk["detail"]
    assert chk["detail"]["problems"] == []
    assert chk["detail"]["mechanism_kind"] == "observed"
    assert chk["detail"]["failed_job"] == "team"
    assert chk["detail"]["delta_kind"] == "zero"
    assert chk["detail"]["changed_files"] == 0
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
    assert st["cycle_51905646307_operational_resume"]["run_id"] == 51905646307
    assert st["cycle_51905646307_operational_resume"][
        "resumed_snapshot"]["run_id"] == 51903862402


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
    assert CACHE_DELTA_BASE_HEAD[:8] in text
    assert "UNADJUDICATED" in text
    assert "WORK_QUANTUM_EXPIRED" in text
    assert "2700" in text and "78" in text
    assert "pid=3026" in text and "pid=2534" in text
    assert "133-file" in text and "zero durable delta" in text.lower()
    assert PRIOR_REPORT_RUN_ID in text
    assert "CYCLE_51903862402.md" in text
    assert "audit_readiness" in text
    assert "39891382087" in text
    assert "2706 s" in text
    assert "7441ada5" in text


def test_preserved_snapshot_content_and_query_cache_bytes_are_intact():
    assert _git("rev-parse", SNAPSHOT_HEAD) == SNAPSHOT_HEAD
    assert _git("rev-parse", PREDECESSOR_HEAD) == PREDECESSOR_HEAD
    assert _git("diff", "--name-status", PREDECESSOR_HEAD, SNAPSHOT_HEAD) == ""

    # Snapshot content is 51909824013's query-cache-only delta over b5b44cef.
    rows = [line.split("\t") for line in _git(
        "diff", "--name-status", CACHE_DELTA_BASE_HEAD, SNAPSHOT_HEAD
    ).splitlines()]
    assert len(rows) == 133
    assert sum(1 for code, _ in rows if code == "A") == 37
    assert sum(1 for code, _ in rows if code == "M") == 96
    for _, path in rows:
        assert path.startswith("results/product/query_cache/"), path
        assert path.endswith(".json"), path
        assert isinstance(_load(ROOT / path), dict), path

    # The snapshot's claim-bearing artifacts and cache remain byte-identical
    # to 7441ada5 in this working tree.
    protected = [
        "results/product/query_cache",
        "reports/product/CYCLE_51903862402.md",
        "results/product/audit_readiness/CYCLE_51903862402_audit_readiness.json",
        "results/product/orchestration/CYCLE_51903862402_job_logs.json",
        "results/product/orchestration/CYCLE_51903862402_resume_diagnosis.json",
        "results/product/orchestration/CYCLE_51903862402_team_step_raw.json",
        "results/product/server_slice/51903862402/first_page.bundle.json",
        "results/product/server_slice/51903862402/served.bundle.json",
        "results/product/server_slice/51903862402/summary.json",
        "product/tests/test_cycle_51905646307_resume.py",
    ]
    assert _git("diff", "--name-only", SNAPSHOT_HEAD, "--", *protected) == ""


def test_server_slice_fixture_pass_on_resumed_snapshot():
    summary = _load(SERVER_SUMMARY)
    assert summary["verdict"] == "PASS"
    assert summary["failures"] == []
    assert len(summary["checks"]) == 10
    assert all(c["status"] == "PASS" for c in summary["checks"])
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
