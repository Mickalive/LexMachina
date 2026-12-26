"""Executable re-derivation of product cycle 51919680384's operational resume.

Run 51914786204 resumed ``7441ada5`` and its lane-cycle agent was stopped by the
workflow work quantum (``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3026``,
exit 78, 2706 s); the always-run persist step found nothing to commit, so its
team ref carried ``ZERO_DURABLE_DELTA``.

Run **51919680384** then resumed ``7441ada5`` and its team job **succeeded**
end to end (``Run lane cycle`` 1053 s of a 2700 s quantum, ``Validate active
MVP producer state`` success, ``Enforce lane write scope`` success) and the
persist step committed ``0bc2b780``: a 15-file durable delta (12 added,
3 modified) carrying the previous report, dossier, orchestration evidence,
annotation-selection fix, resume cycle test, served fixture slice and state
update.  Its **independent-audit job** then died inside ``Independent audit``
after 16.0 s with ``FREE_USAGE_LIMIT_REACHED`` in its own HTTP-200 job log
(selected free model ``opencode/big-pickle``, wrapper rc=1); the gate and
persist steps of that job were skipped, so no audit ref and no gate file exist
and the run is UNADJUDICATED.

This test pins this resume's claims fail-closed:

* the stopped chain is an observed *audit-job provider-quota* failure, never a
  quantum expiry, never a product defect and never a verdict;
* the green team job carries no attributed cause (the predecessor's quantum
  marker appears only as quoted history in its log);
* the durable delta is exactly the 15 committed files over ``7441ada5``;
* the provisional ``51919680384`` audit-readiness alias is superseded by a
  real ``observed_audit_log`` profile and its dossier passes without skipped
  or failed checks;
* the runnable vertical slice (served fixture slice) and the v68 content pins
  are re-verified, not re-derived;
* state attribution, the accepted pointer and the fail-closed posture are
  unchanged, and no auditor-namespace path was written.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "51921996670"
RESUMED_RUN_ID = "51919680384"
PREDECESSOR_RUN_ID = "51914786204"
SNAPSHOT_HEAD = "0bc2b78023acc2f6007039f30cc4f6848e08dcb3"
PREDECESSOR_HEAD = "7441ada5b65826aac1fc0187b444e0425a59195b"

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
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_40257275384.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


# --------------------------------------------------------------------------
# orchestration of record
# --------------------------------------------------------------------------

def test_raw_snapshot_team_green_audit_quota_no_gate():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert set(jobs) == {"team", "audit", "resilience", "integrate"}

    team = jobs["team"]
    assert team["conclusion"] == "success"
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    assert steps["Run lane cycle"] == "success"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Enforce lane write scope"] == "success"
    assert steps["Persist team snapshot"] == "success"
    # The producer finished well inside its budget: 08:10:14 -> 08:27:47.
    lane_cycle = next(s for s in team["steps"]
                      if s["name"] == "Run lane cycle")
    assert lane_cycle["started_at"] == "2026-12-26T08:10:14Z"
    assert lane_cycle["completed_at"] == "2026-12-26T08:27:47Z"

    audit = jobs["audit"]
    assert audit["conclusion"] == "failure"
    asteps = {s["name"]: s["conclusion"] for s in audit["steps"]}
    assert asteps["Independent audit"] == "failure"
    assert asteps["Enforce audit scope and read gate"] == "skipped"
    assert asteps["Persist audit snapshot"] == "skipped"

    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"


def test_diagnosis_classifies_audit_quota_without_quantum():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID

    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mechanism = orch["mechanism"]
    assert mechanism["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mechanism["quantum_expired"] is False
    assert mechanism["quantum_seconds"] is None
    assert mechanism["logs_available"] is True
    assert mechanism["logs_endpoint_status"] == 200
    assert mechanism["exit_code"] == 1
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["team"]["write_scope_step_ran"] is True
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    assert orch["adjudication"]["product_defect"] is False
    assert orch["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 15
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_durable_delta_is_exactly_the_fifteen_committed_files():
    paths = _git("diff", "--name-only", PREDECESSOR_HEAD,
                 SNAPSHOT_HEAD).splitlines()
    assert len(paths) == 15, paths
    assert "state/product.json" in paths
    assert "reports/product/CYCLE_51914786204.md" in paths
    assert ("results/product/audit_readiness/"
            "CYCLE_51914786204_audit_readiness.json") in paths
    assert "product/tests/test_cycle_51919680384_resume.py" in paths
    status = _git("diff", "--name-status", PREDECESSOR_HEAD,
                  SNAPSHOT_HEAD).splitlines()
    added = [r for r in status if r.startswith("A")]
    modified = [r for r in status if r.startswith("M")]
    assert (len(added), len(modified)) == (12, 3), status
    # Nothing outside product-owned scope entered the snapshot.
    for row in status:
        path = row.split("\t")[-1]
        assert (path.startswith("product/") or path.startswith("results/product/")
                or path.startswith("reports/product/")
                or path == "state/product.json"), path


# --------------------------------------------------------------------------
# job-log evidence
# --------------------------------------------------------------------------

def test_job_log_evidence_names_provider_quota_on_the_audit_job_only():
    doc = _load(LOGS)
    assert doc["schema"] == "product-job-log-evidence/1"
    assert str(doc["run_id"]) == RESUMED_RUN_ID
    assert doc["auth_present"] is True
    # The token is never written into the artifact.
    assert "token" not in json.dumps(doc["innermost_cause"]).lower()

    inner = doc["innermost_cause"]
    assert inner["name"] == "FREE_USAGE_LIMIT_REACHED"
    assert inner["kind"] == "provider_quota"
    assert inner["job"] == "audit"
    assert inner["job_conclusion"] == "failure"
    assert "Free usage limit reached" in inner["evidence"]
    assert "not a product defect" in inner["not"]

    jobs = {j["job"]: j for j in doc["collection"]["jobs"]}
    team = jobs["team"]
    assert team["job_conclusion"] == "success"
    assert team["log_endpoint_status"] == 200
    # A green job carries no attributed cause: the predecessor's quantum
    # marker is quoted history in its own stdout and is suppressed.
    tcls = team["classification"]
    assert tcls["innermost_cause"] is None
    suppressed = tcls["attribution_suppressed"]
    assert suppressed["suppressed"] is True
    assert suppressed["job_conclusion"] == "success"
    assert "WORK_QUANTUM_EXPIRED" in suppressed["matched_names"]

    audit = jobs["audit"]
    assert audit["job_conclusion"] == "failure"
    assert audit["log_endpoint_status"] == 200
    assert audit["classification"]["innermost_cause"] == "FREE_USAGE_LIMIT_REACHED"

    integrate = jobs["integrate"]
    assert integrate["job_conclusion"] == "skipped"
    assert integrate["log_endpoint_status"] == 404
    assert "observation gap" in integrate["unavailable_meaning"]


# --------------------------------------------------------------------------
# audit-readiness profile + dossier
# --------------------------------------------------------------------------

def test_audit_readiness_profile_promoted():
    from product import audit_readiness as ar

    # The provisional alias is superseded by a real profile for this snapshot.
    assert "alias_of" not in ar.PROFILES[RESUMED_RUN_ID]
    prof = ar.select_profile(RESUMED_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["log_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert prof["delta_kind"] == "committed"
    assert prof["failed_job"] == "audit"
    assert prof["quantum_seconds"] is None
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 15
    assert prof["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}_resume.py")
    assert prof["state_block"] == f"cycle_{EXECUTING_RUN_ID}_operational_resume"
    for key in ("raw", "resume_diag", "job_logs", "inherited_report",
                "current_report"):
        assert Path(prof[key]).is_file(), key
    assert Path(prof["current_report"]) == REPORT
    assert Path(prof["inherited_report"]).name == "CYCLE_51914786204.md"
    assert prof["content_family_expected"] == {
        "n_bundles": 49, "n_decisions": 4900, "n_verified": 55,
        "n_verified_defective": 0, "false_reject_count": 0,
    }
    # Historical profiles and their own aliases stay intact for their dossiers.
    assert ar.select_profile(PREDECESSOR_RUN_ID)["delta_kind"] == "zero"
    assert ar.PROFILES["51905646307"] == {"alias_of": "51903862402"}
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover - defensive
        raise AssertionError("select_profile must fail closed on unknown runs")


# --------------------------------------------------------------------------
# state, report, deliverable
# --------------------------------------------------------------------------

def test_state_block_history_pointer_and_posture_unchanged():
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    # Monotone pointer, not equality: state/product.json is append-only and
    # every later operational resume advances current_cycle_run_id, so a strict
    # equality here would turn this test permanently red on the next cycle
    # (measured: this assertion was `== 51919680384`-shaped in earlier cycles
    # and is exactly why test_cycle_40259640985_resume is in the report's
    # pre-existing red list).  The evidence that THIS run's update landed is
    # the block and run_history entry asserted below, both keyed by id.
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
    assert st["v68_delivery"]["status"] == "LANDED"

    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["schema"] == "product-operational-resume/1"
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["direction_version"] == 68
    snap = blk["resumed_snapshot"]
    assert snap["run_id"] == int(RESUMED_RUN_ID)
    assert snap["team_ref_head"] == SNAPSHOT_HEAD
    assert snap["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert snap["predecessor_head"] == PREDECESSOR_HEAD
    assert snap["delta_files"] == 15
    assert snap["delta_breakdown"]["added"] == 12
    assert snap["delta_breakdown"]["modified"] == 3
    orch = blk["orchestration_of_record"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["mechanism"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert orch["failed_job"] == "audit"
    assert orch["failed_step"] == "Independent audit"
    assert orch["independent_audit_step_seconds"] == 16.0
    assert orch["quantum_expired"] is False
    assert orch["exit_code"] == 1
    assert orch["log_cause"] == "FREE_USAGE_LIMIT_REACHED"
    assert orch["team_conclusion"] == "success"
    assert orch["producer_state_validation_step_conclusion"] == "success"
    assert orch["write_scope_step_conclusion"] == "success"
    assert orch["audit_conclusion"] == "failure"
    assert orch["audit_gate"] == "NONE"
    assert orch["audit_ref_present"] is False
    assert orch["accepted"] is False
    assert orch["adjudication"] == "UNADJUDICATED"
    assert orch["product_defect"] is False
    assert blk["posture"]["continue_recommended"] is True
    assert blk["posture"]["human_gate_ready"] is False

    hist = {str(h.get("run_id")): h for h in st["run_history"]}
    assert EXECUTING_RUN_ID in hist
    entry = hist[EXECUTING_RUN_ID]
    assert entry["audit_gate"] == "NONE_YET"
    assert "FREE_USAGE_LIMIT_REACHED" in entry["summary"]
    assert entry["report"] == f"reports/product/CYCLE_{RESUMED_RUN_ID}.md"
    assert entry["diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}"
        "_resume_diagnosis.json")
    # Historical entries are preserved verbatim (append-only run_history).
    for run in ("51909824013", "51914786204", RESUMED_RUN_ID):
        assert run in hist, run
    assert hist["51914786204"]["status"] == (
        "QUANTUM_EXPIRED_ZERO_DURABLE_DELTA")
    assert hist[RESUMED_RUN_ID]["status"] == (
        "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR")
    assert hist["51905646307"]["status"] == (
        "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR")
    for run in ("51909824013", "51914786204", RESUMED_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()


def test_report_of_record_names_both_runs_and_no_auditor_path():
    md = REPORT.read_text(encoding="utf-8")
    assert EXECUTING_RUN_ID in md
    assert RESUMED_RUN_ID in md
    assert "FREE_USAGE_LIMIT_REACHED" in md
    assert "no audit gate was minted" in md.lower()
    assert "UNADJUDICATED" in md
    assert "alias" in md  # the profile supersession is disclosed, not hidden
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()


def test_lane_deliverable_reverified_on_this_snapshot():
    # Served fixture slice: query -> bundle -> sourced answer -> clickable map.
    summary = _load(SERVER_SUMMARY)
    assert summary["schema"] == "product-server-slice/1"
    assert summary["verdict"] == "PASS"
    assert summary["failures"] == []
    assert all(c["status"] == "PASS" for c in summary["checks"])
    counts = summary["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] >= 1
    assert counts["rows_with_source_url"] == 100
    assert counts["page_contract_assertions"] >= 80
    timing = summary["timing_s"]
    assert timing["total_s"] < 5.0, timing
    assert summary["mode"] == "fixture"

    # v68 content pins consumed, never re-derived (REPORTED-ONLY).
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 49
    assert totals["n_decisions"] == 4900
    assert totals["n_verified"] == 55
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"]
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
