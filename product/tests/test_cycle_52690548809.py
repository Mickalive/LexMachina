"""Cycle 52690548809: operational resume of snapshot 52686508363.

Run 52686508363's team job succeeded and persisted a complete deliverable
set (diagnosis, 92/92 cache-integrity validator, live-cache replay PASS
16/16, audit-readiness dossier, cycle test), but its audit job died at the
'Independent audit' step 16 s in - inside the work quantum - with the
gate-read step skipped, no gate file, no /audit ref and no accept commit,
so the run is UNADJUDICATED, not rejected.  The job logs are admin-only
(HTTP 403), so no log-level cause is asserted anywhere in this cycle.

This test pins the durable artifacts of THIS resume:

* the raw public run/jobs/annotations snapshot of 52686508363;
* the resume diagnosis (mechanism, durable delta, adjudication);
* the deterministic forensics tool and its committed artifact - including
  discrimination controls that prove it separates wrapper exit paths
  (quantum / auth / no-signature) instead of always answering the same
  thing, and that it fails closed on a wrong run id;
* the local audit-context probe artifact (all healthy-pool models and the
  independent_auditor agent boot rc=0 in this environment);
* the point-in-time core-lane census (systemic audit-step failure, zero
  core /audit refs) with its own moving-target disclosure;
* the audit-readiness profile selection for this run, with the previous
  cycle's profile left byte-stable.

No network call is made: the forensics tool runs with --skip-git-probe in
tests, and the probe artifact is read, not re-executed.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402
from product import audit_failure_forensics as af  # noqa: E402

RUN_ID = "52690548809"
RESUMED = "52686508363"
SNAPSHOT_HEAD = "8e6d7f6a37ae6cf563d5fb740f22d342f6d0a607"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run{RESUMED}_jobs_raw.json"
CENSUS = ORCH / f"CYCLE_{RUN_ID}_core_lane_census_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
FORENSICS = ORCH / f"CYCLE_{RUN_ID}_audit_failure_forensics.json"
PROBE = ORCH / f"CYCLE_{RUN_ID}_audit_context_probe.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
PRIOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
PRIOR_REPLAY = (ROOT / "results" / "product" / "live_cache_replay"
                / f"CYCLE_{RESUMED}" / "summary.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_report_claims_this_test_path():
    assert REPORT.is_file()
    assert f"product/tests/test_cycle_{RUN_ID}.py" in REPORT.read_text(
        encoding="utf-8")


def test_raw_snapshot_shows_the_16s_audit_step_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"]["conclusion"] == "failure"
    assert steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    # exactly 16 s, far inside the 2700 s quantum
    assert af.step_seconds(steps["Independent audit"]) == 16.0
    # logs are admin-only; the 403 body is recorded as a probe, not content
    probe = raw["logs_probe"]
    assert probe["http_status"] == 403
    assert probe["readable"] is False
    assert "Must have admin rights to Repository." in probe["body"]
    # the annotation surface is a single generic exit-code annotation with
    # NO wrapper marker of any kind
    ann = raw["annotations"]
    assert ann["http_status"] == 200
    assert len(ann["records"]) == 1
    assert "exit code 1" in ann["records"][0]["message"]


def test_resume_diagnosis_is_unadjudicated_and_matches_the_raw_records():
    diag = _load(DIAG)
    raw = _load(RAW)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == "52684120992"
    assert diag["resumed_by_run_id"] == RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == (
        "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE")
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["cause_unobserved"] is True
    assert mech["exit_code"] is None
    assert mech["independent_audit_step_seconds"] == 16.0
    # cross-check the diagnosis against the raw snapshot, not against prose
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert orch["team"]["job"] == jobs["team"]["conclusion"] == "success"
    assert orch["audit"]["job"] == jobs["audit"]["conclusion"] == "failure"
    assert orch["run_conclusion"] == raw["run"]["conclusion"] == "failure"
    delta = diag["durable_delta"]
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == (
        "628247b66a8b913e55c9cf95eebefa6425de89b3")
    assert delta["changed_files"] == 14
    assert delta["classification"] == "COMMITTED_DELTA"
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False


def test_forensics_classifies_the_committed_records(tmp_path):
    out = tmp_path / "forensics.json"
    rc = af.main([
        "--raw", str(RAW), "--census", str(CENSUS),
        "--run-id", RUN_ID, "--resumed-run-id", RESUMED,
        "--skip-git-probe", "--out", str(out),
    ])
    assert rc == 0
    rec = _load(out)
    assert rec["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert rec["mechanism_status"] == (
        "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE")
    assert rec["problems"] == []
    obs = rec["observed"]
    assert obs["team_job"] == "success"
    assert obs["audit_job"] == "failure"
    assert obs["failed_step_seconds"] == 16.0
    assert obs["gate_read_step"] == "skipped"
    assert obs["logs_endpoint_status"] == 403
    assert obs["quantum_reached"] is False
    assert obs["annotations"]["exit_codes"] == [1]
    assert obs["annotations"]["marker_hits"] == {}
    # the exit path is an INFERENCE from wrapper source + annotation surface
    assert rec["inferred"]["wrapper_exit_path"] == "no_signature_exit_rc"
    assert rec["inferred"]["wrapper_deduction"].startswith("INFERENCE")
    assert rec["adjudication"]["status"] == "UNADJUDICATED"
    # without the git probe the run must say so instead of assuming
    assert any("git ref/accept-commit probe" in u for u in rec["unobserved"])


def test_committed_forensics_artifact_carries_the_git_probe(tmp_path):
    rec = _load(FORENSICS)
    probe = rec["inputs"]["git_probe"]
    assert probe["gate_ref_present"] is False
    assert probe["accept_commit_present"] is False
    assert probe["n_core_audit_refs"] == 0
    assert rec["adjudication"]["status"] == "UNADJUDICATED"
    assert rec["wrapper_source"] == (
        "origin/main:.github/scripts/run-ox-with-retry.sh")


def test_forensics_separates_wrapper_exit_paths():
    """Discrimination controls: the tool must NOT answer 'no signature'
    when the annotation surface actually carries a wrapper marker, and it
    must fail closed on a wrong run id."""
    raw = _load(RAW)
    wrapper_text, _ = af.load_wrapper_text()
    assert wrapper_text

    def variant(marker: str) -> dict:
        v = json.loads(json.dumps(raw))
        v["annotations"]["records"][0]["message"] = (
            f"::warning::{marker} pid=1")
        return v

    quantum = af.analyze(variant("LEX_WORK_QUANTUM_EXPIRED"), None,
                         wrapper_text, None, RUN_ID, RESUMED)
    assert quantum["inferred"]["wrapper_exit_path"] == (
        "marker_present:quantum")
    assert quantum["inferred"]["wrapper_exit_path"] != "no_signature_exit_rc"

    auth = af.analyze(variant("LEX_MODEL_AUTH_POOL_EXHAUSTED"), None,
                      wrapper_text, None, RUN_ID, RESUMED)
    assert auth["inferred"]["wrapper_exit_path"] == (
        "marker_present:auth")

    wrong = af.analyze(raw, None, wrapper_text, None, RUN_ID, "00000000000")
    assert "raw_run_id_mismatch" in wrong["problems"]

    both_halves = af.analyze(
        raw, None, wrapper_text,
        {"gate_ref_present": True, "accept_commit_present": True},
        RUN_ID, RESUMED)
    assert both_halves["adjudication"]["status"] == "BOTH_HALVES_PRESENT"

    # a shape the tool does not recognise fails loudly, not silently
    broken = json.loads(json.dumps(raw))
    broken["jobs"] = []
    assert af.analyze(broken, None, wrapper_text, None, RUN_ID,
                      RESUMED)["classification"] == (
                          "RAW_SNAPSHOT_SHAPE_UNEXPECTED")


def test_wrapper_exit_paths_locate_the_real_branches():
    wrapper_text, source = af.load_wrapper_text()
    assert wrapper_text and "run-ox-with-retry" in source
    paths = af.wrapper_exit_paths(wrapper_text)
    assert paths["no_signature_exit_rc"] is not None
    assert paths["quantum_exit_78"] is not None
    assert paths["auth_pool_exhausted_exit_76"] is not None
    assert paths["network_exhausted_exit_75"] is not None
    assert paths["zero_delta_exit_67"] is not None
    assert len(paths["sha256"]) == 64


def test_census_records_the_systemic_pattern():
    census = _load(CENSUS)
    assert census["schema"] == "github-actions-core-lane-census/1"
    runs = census["runs_list"]
    hist = runs["conclusion_histogram"]
    assert runs["total_count"] == sum(hist.values())
    assert hist.get("success") is None  # zero successful core-lane runs
    assert hist["failure"] == 33 and hist["None"] == 4
    sampled = census["sampled_jobs"]
    assert len(sampled) == 10
    audit_failures = [s for s in sampled
                      if any(j["name"] == "audit"
                             and j["conclusion"] == "failure"
                             for j in s["jobs"])]
    assert len(audit_failures) == 8
    durations = set()
    for s in audit_failures:
        ia = next(j for j in s["jobs"] if j["name"] == "audit")
        durations.add(ia["independent_audit"]["seconds"])
    assert durations == {16.0}  # deterministic signature across runs
    # the other two sampled runs failed in the TEAM job, so audit was skipped
    assert len(sampled) - len(audit_failures) == 2
    assert census["audit_refs"]["n_core_audit_refs"] == 0
    assert census["lab_product_head"].startswith("0d60cefb")
    # moving-target disclosure is mandatory for any later reuse
    assert "re-fetched before reuse" in census["point_in_time_note"]


def test_context_probe_artifact_shows_all_boots_ok():
    rec = _load(PROBE)
    assert rec["schema"] == "product-audit-context-probe/1"
    assert rec["run_id"] == RUN_ID
    assert rec["verdict"] == "ALL_BOOTS_OK"
    boots = rec["boots"]
    assert len(boots) == 5
    assert sum(1 for b in boots if b["kind"] == "pool_model_boot") == 4
    assert sum(1 for b in boots if b["kind"] == "independent_auditor_boot") == 1
    for b in boots:
        assert b["exit_code"] == 0, b
        assert b["token_seen"] is True, b
    card = rec["agent_card"]
    assert card["agent_file_present"] is True
    assert card["registry_card_count_independent_auditor"] == 1
    # the probe never claims to have found the CI cause
    assert "does NOT identify the CI log-level cause" in rec["claim_ceiling"]


def test_audit_readiness_profile_selects_and_fails_closed():
    prof = ar.select_profile(RUN_ID)
    assert prof["mechanism_kind"] == "observed_jobs_api"
    assert prof["resumed_run_id"] == RESUMED
    assert prof["independent_audit_step_seconds"] == 16.0
    assert prof["changed_files"] == 14
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    # the resumed snapshot id still resolves to ITS OWN dossier (written by
    # cycle 52686508363), which this cycle must not silently repoint
    old = ar.select_profile(RESUMED)
    assert old["resumed_run_id"] == "52684120992"
    assert old["cycle_test"] == f"product/tests/test_cycle_{RESUMED}.py"
    with pytest.raises(SystemExit):
        ar.select_profile("00000000000")


def test_snapshot_deliverables_are_present_and_green():
    """The resumed snapshot's owed deliverable is complete on this tree."""
    assert PRIOR_REPORT.is_file()
    assert (ROOT / "product" / "tests"
            / f"test_cycle_{RESUMED}.py").is_file()
    replay = _load(PRIOR_REPLAY)
    assert replay["verdict"] == "PASS"
    assert replay["checks"] and all(replay["checks"].values())
    diag = _load(DIAG)
    assert diag["durable_delta"]["content"]["replay"].startswith(
        "product/live_cache_replay.py -> PASS 16/16")


def test_no_auditor_namespace_path_was_written():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json"
    rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{RUN_ID}.md"
    assert not gate.exists() and not rep.exists()
