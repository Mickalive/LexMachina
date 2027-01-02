"""Operational resume of run 53261357998 — rc-67 zero-delta diagnosis, the missing-gate diagnosis for 53259815360, deliverable re-verification.

Run 53261357998 (`Core product dirV68 repair0`) ended before any gate: its
team job failed at `Run lane cycle` after 271 s with the public check-run
annotations `LEX_ZERO_DELTA_REPAIR` and `Process completed with exit code 67.`
— the workflow's repair-intent zero-delta guard, because HEAD was unchanged
and the tree was clean. Validation/write-scope were skipped, the always-run
persist step published `b291fec9`, byte-identical to predecessor 53259815360's
team ref (`ZERO_DURABLE_DELTA`), audit/integrate were skipped: UNADJUDICATED.

The chain also has a SECOND, separately diagnosed reason it never gated, which
this cycle pins from bytes: predecessor 53259815360 had a green team job and
an 8-file committed delta, but its independent-audit job failed at
`Independent audit` after 17 s (public annotation `exit code 1`, job logs
HTTP 403, mechanism UNOBSERVED), leaving no `/audit` ref and no gate.

This module pins those facts, re-verifies the preserved vertical slice (page
contract, answer <-> counter-authority coverage, v68 content family) from
committed bytes, pins the new audit-readiness profile/dossier and keeps the
fail-closed posture.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.state_contract import accepted_pointer_evidence  # noqa: E402

RUN = "53262036323"
SNAPSHOT_RUN = "53261357998"
PREDECESSOR_RUN = "53259815360"
GATELESS_PREDECESSOR_RUN = "53255122280"
SNAPSHOT_HEAD = "b291fec94786e7bcca723d325812473e6c7010d3"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
PRED_RAW = ORCH / f"CYCLE_{PREDECESSOR_RUN}_run_jobs_raw.json"
PRED_STEP_DIAG = ORCH / f"CYCLE_{PREDECESSOR_RUN}_audit_step_diagnosis.json"
PRED_RESUME_DIAG = ORCH / f"CYCLE_{PREDECESSOR_RUN}_resume_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / f"CYCLE_{GATELESS_PREDECESSOR_RUN}.json")
COVERAGE_ARTIFACT = (ROOT / "results" / "product" / "answer_counter_coverage"
                     / f"CYCLE_{GATELESS_PREDECESSOR_RUN}.json")
FETCHER = PRODUCT / "fetch_run_jobs_snapshot.py"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
COVERAGE_PROBE = PRODUCT / "answer_counter_coverage_probe.js"
NODE = shutil.which("node")

INVARIANTS = [
    "coverage_counts_qualified_cited_uncited",
    "uncited_list_names_exactly_the_uncited_rows",
    "uncited_row_opens_the_decision_detail_panel",
    "no_section_without_qualified_row_or_without_an_answer",
    "all_cited_is_disclosed_explicitly",
    "uncited_list_is_bounded_with_disclosure",
    "coverage_is_display_only",
    "new_query_reset_clears_coverage",
]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _node(args: list[str], *, expect_ok: bool = True) -> dict:
    proc = subprocess.run([NODE, *args], capture_output=True, text=True,
                          cwd=str(ROOT), timeout=300)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode == 1, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_raw_snapshot_records_zero_delta_guard_and_skipped_steps():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53261357998
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Run lane cycle"]["started_at"] == "2027-01-02T06:41:15Z"
    assert steps["Run lane cycle"]["completed_at"] == "2027-01-02T06:45:46Z"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    team_id = str(jobs["team"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(team_id, [])]
    assert "LEX_ZERO_DELTA_REPAIR" in msgs, msgs
    assert "Process completed with exit code 67." in msgs, msgs
    # The capture is reproducible: the committed fetcher is the command that
    # produced this shape, and it names the correct job-logs endpoint.
    assert FETCHER.is_file()
    text = FETCHER.read_text(encoding="utf-8")
    assert "/actions/jobs/" in text
    assert "lex-github-run-jobs-snapshot/1" in text


def test_diagnosis_observes_zero_delta_repair_and_zero_durable_delta():
    diag = _load(RESUME_DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 271.0
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_conclusion"] == "skipped"
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["zero_delta_repair"] is True
    assert mech["exit_code"] == 67
    assert "LEX_ZERO_DELTA_REPAIR" in mech["claim"]
    assert "exit code 67" in mech["claim"]
    assert "no provider, auth or timeout cause is claimed" in mech["claim"]
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["observed_failure"]["exit_code"] == 67
    assert step["observed_failure"]["zero_delta_repair"] is True
    assert step["observed_failure"]["quantum_expired"] is False
    assert step["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == SNAPSHOT_HEAD
    assert delta["changed_files"] == 0

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    for rel in (
        f"results/audit/product/CYCLE_{SNAPSHOT_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{SNAPSHOT_RUN}.md",
        f"results/audit/product/CYCLE_{RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN}.md",
    ):
        assert not (ROOT / rel).exists(), rel
    findings = diag["validation_findings"]
    assert findings["missing_claimed_cycle_tests"] == []


def test_predecessor_missing_gate_is_diagnosed_from_bytes():
    """The chain's absent gate is the predecessor's audit failure, not a verdict."""
    raw = _load(PRED_RAW)
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"]["conclusion"] == "failure"
    assert steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    audit_id = str(jobs["audit"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(audit_id, [])]
    assert "Process completed with exit code 1." in msgs, msgs

    step = _load(PRED_STEP_DIAG)
    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 17.0
    assert step["audit"]["gate_file_written"] is False
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["exit_code"] == 1
    assert step["mechanism"]["quantum_expired"] is False
    assert "no provider, auth, timeout or token mechanism is claimed" in step["mechanism"]["claim"]
    assert step["adjudication"]["product_defect"] is False

    diag = _load(PRED_RESUME_DIAG)
    assert diag["run_id"] == PREDECESSOR_RUN
    assert diag["predecessor_run_id"] == GATELESS_PREDECESSOR_RUN
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 8
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False


@pytest.mark.skipif(
    NODE is None or not COVERAGE_PROBE.is_file(),
    reason="node runtime or product/answer_counter_coverage_probe.js unavailable",
)
def test_answer_counter_coverage_leg_is_preserved_and_green():
    report = _node([str(COVERAGE_PROBE)])
    assert report["schema"] == "product-answer-counter-coverage-probe/1"
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    assert report["failed_invariants"] == []
    recorded = _load(COVERAGE_ARTIFACT)
    assert recorded["all_invariants"] is True
    assert sorted(recorded["invariants"]) == sorted(INVARIANTS)
    assert recorded["states"] == report["states"]


@pytest.mark.skipif(
    NODE is None or not COVERAGE_PROBE.is_file(),
    reason="node runtime or product/answer_counter_coverage_probe.js unavailable",
)
def test_page_contract_passes_on_fixture_and_offline_slices():
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 152, page.stdout
    for slice_bundle in sorted(
            (ROOT / "results" / "product" / "offline_slice").glob(
                "40247189361-*/*.bundle.json")):
        one = subprocess.run(
            [NODE, str(PRODUCT / "verify_query_page.js"), str(slice_bundle)],
            capture_output=True, text=True, cwd=str(ROOT), timeout=300,
        )
        assert one.returncode == 0, (slice_bundle, one.stdout + one.stderr)


def test_v68_content_family_verification_is_preserved():
    rec = _load(CONTENT_FAMILY)
    assert rec["schema"] == "product-content-family-probe/1"
    assert str(rec["run_id"]) == GATELESS_PREDECESSOR_RUN
    totals = rec["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 52
    assert totals["n_decisions"] == 5200
    assert totals["n_verified"] == 64
    assert totals["n_verified_defective"] == 0
    assert totals["defect_histogram"] == {
        "D1_empty_evidence": 0, "D2_letterhead_zone": 0,
        "D3_markup_residue": 0, "D4_language_marker_mismatch": 0,
    }
    assert rec["false_reject_count"] == 0
    assert rec["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert rec["confirmed_set"]["still_verified"] is True
    assert rec["ordered_work_2_success_rule"]["met"] is True
    assert rec["ordered_work_2_full_success_rule"]["met"] is True


def test_audit_readiness_profile_is_pinned_and_dossier_is_green():
    """Profile pinning always runs; on-disk dossier check is deferred only
    while this dossier is being generated by audit_readiness itself."""
    from product import audit_readiness as ar

    assert ar.CYCLE_TEST_GENERATION_ENV == "LEX_AUDIT_READINESS_GENERATING"
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == SNAPSHOT_RUN
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "team"
    assert prof["mechanism_kind"] == "observed_zero_delta_repair"
    assert prof["annotations_available"] is True
    assert prof["exit_code"] == 67
    assert prof["quantum_seconds"] is None
    assert prof["delta_kind"] == "zero"
    assert prof["changed_files"] == 0
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN}.py"
    assert prof["state_block"] == f"cycle_{RUN}_operational_resume"
    for key in ("raw", "resume_diag", "current_report", "inherited_report",
                "predecessor_gate_diagnosis", "predecessor_audit_diagnosis"):
        assert Path(prof[key]).is_file(), (key, prof[key])
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    if os.environ.get(ar.CYCLE_TEST_GENERATION_ENV) == RUN:
        # audit_readiness.check_cycle_test is running this file to certify the
        # dossier that will be written after it returns; reading that dossier
        # now would be circular. A standalone run checks it in full below.
        return

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN
    assert dossier["resumed_run_id"] == SNAPSHOT_RUN
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN
    assert dossier["direction_version"] == 68
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert dossier["overall_status"] == "PASS"
    assert len(dossier["checks"]) == 9
    assert all(c["status"] == "PASS" for c in dossier["checks"])
    ids = [c["id"] for c in dossier["checks"]]
    assert ids == ["runtime_preflight", "state_contract", "posture",
                   "resumed_diagnosis", "claim_artifacts", "cycle_test",
                   "progressive_smoke", "mvp_core_tests", "audit_namespace"]
    ct = next(c for c in dossier["checks"] if c["id"] == "cycle_test")
    assert ct["detail"]["generation_mode"] is True
    assert ct["detail"]["generation_env"] == ar.CYCLE_TEST_GENERATION_ENV
    assert ct["detail"]["failed"] == 0
    assert ct["detail"]["errors"] == 0
    rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
    assert rd["detail"]["mechanism_kind"] == "observed_zero_delta_repair"
    assert rd["detail"]["problems"] == []
    assert rd["detail"]["changed_files"] == 0
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert resumed["mechanism"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert resumed["quantum_seconds"] is None
    assert resumed["exit_code"] == 67
    assert resumed["failed_job"] == "team"
    assert resumed["durable_delta"] == "ZERO_DURABLE_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in ("53261357998", "after 271.0 s", "LEX_ZERO_DELTA_REPAIR",
                   "exit code 67", "ZERO_DURABLE_DELTA",
                   "no provider/auth/timeout cause is asserted"):
        assert needle in c1["claim"], needle
    assert c1["artifacts"] == [
        "results/product/orchestration/CYCLE_53261357998_run_jobs_raw.json",
        "results/product/orchestration/CYCLE_53261357998_resume_diagnosis.json",
    ]
    entry = dossier["audit_entry_points"]
    assert entry["predecessor_gate_diagnosis"] == (
        "results/product/orchestration/CYCLE_53259815360_resume_diagnosis.json")
    assert entry["predecessor_audit_diagnosis"] == (
        "results/product/orchestration/CYCLE_53259815360_audit_step_diagnosis.json")
    assert "results/audit/" not in json.dumps(entry)
    assert "ACCEPTED" not in json.dumps(dossier)


def test_post_bootstrap_probe_uses_a_fresh_interpreter(monkeypatch):
    """A first-ever bootstrap on a clean runner must not report FAIL.

    The defect this pins: ``bootstrap_query_env.sh`` installs into the user
    site, which a running process only sees after restart, so the old
    in-process re-probe reported ``missing: [numpy, sklearn]`` in the very
    process whose bootstrap had just printed ``query fast-path runtime: OK``
    (observed on this cycle's fresh runner).  The post-bootstrap probe must
    therefore run in a fresh child, exactly like the next workflow step.
    """
    from product import audit_readiness as ar

    missing = {
        "python": "3", "required": {}, "pinned": {}, "installed": {},
        "installed_matches_pin": {}, "missing": ["numpy", "sklearn"],
        "ok": False, "remedy": "bash product/bootstrap_query_env.sh",
        "requirements_file": "product/requirements-query.txt",
        "workflow_gap": "gap",
    }
    ok_probe = dict(missing, missing=[], ok=True,
                    installed={"numpy": "2.5.4", "sklearn": "1.9.1"})
    monkeypatch.setattr(ar.query_env, "probe", lambda: dict(missing))
    monkeypatch.setattr(ar.query_env, "installed_version", lambda name: None)
    monkeypatch.setattr(
        ar, "_run",
        lambda *a, **k: {"command": "bash product/bootstrap_query_env.sh",
                         "exit_code": 0, "seconds": 1.0, "stdout_tail": "",
                         "stderr_tail": "", "timed_out": False})
    monkeypatch.setattr(
        ar, "_probe_in_fresh_interpreter",
        lambda: {"probe": dict(ok_probe), "pytest": "9.1.1"})
    check = ar.check_runtime_preflight(auto_bootstrap=True)
    assert check["status"] == "PASS"
    assert check["detail"]["post_bootstrap_probe"] == "fresh_interpreter"
    assert check["detail"]["after"]["ok"] is True
    assert check["detail"]["after"]["missing"] == []
    assert check["detail"]["after"]["pytest"] == "9.1.1"

    # Without a fresh interpreter the same bootstrap still reads as a failure:
    # that is the exact false FAIL the fix removes, so it stays observable.
    monkeypatch.setattr(ar, "_probe_in_fresh_interpreter", lambda: None)
    stale = ar.check_runtime_preflight(auto_bootstrap=True)
    assert stale["detail"]["post_bootstrap_probe"] == "in_process"
    assert stale["status"] == "FAIL"

    # A pre-installed environment needs no bootstrap and stays green.
    monkeypatch.setattr(ar.query_env, "probe", lambda: dict(ok_probe))
    monkeypatch.setattr(ar.query_env, "installed_version", lambda name: "9.1.1")
    already = ar.check_runtime_preflight(auto_bootstrap=True)
    assert already["status"] == "PASS"
    assert already["detail"]["post_bootstrap_probe"] == "not_run"


def test_state_records_the_resume_and_keeps_fail_closed_posture():
    st = _load(STATE)
    assert st["direction_version"] == 68
    # Monotonic pointer convention (see test_cycle_40284658455): the field
    # names the executing cycle and advances every run, so a later resume must
    # not make this test fail while a regression below this cycle still does.
    assert int(st["current_cycle_run_id"]) >= int(RUN)
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert st[flag] is False, flag
    block = st[f"cycle_{RUN}_operational_resume"]
    assert block["run_id"] == int(RUN)
    assert block["resumed_snapshot"]["run_id"] == int(SNAPSHOT_RUN)
    assert block["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert block["predecessor_run_id"] == int(PREDECESSOR_RUN)
    assert block["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert block["failed_job"] == "team"
    assert block["mechanism"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert block["mechanism_detail"]["zero_delta_repair"] is True
    assert block["mechanism_detail"]["exit_code"] == 67
    assert block["mechanism_detail"]["quantum_expired"] is False
    assert block["mechanism_detail"]["logs_endpoint_status"] == 403
    assert block["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert block["durable_delta"]["changed_files"] == 0
    pred = block["predecessor_gate_diagnosis"]
    assert pred["run_id"] == int(PREDECESSOR_RUN)
    assert pred["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert pred["mechanism"] == "UNOBSERVED"
    assert pred["exit_code"] == 1
    assert pred["audit_ref_present"] is False
    assert block["audit_readiness_dossier"]["overall_status"] == "PASS"
    assert block["audit_readiness_dossier"]["failed_checks"] == 0
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert block["adjudication"]["gate_minted"] is False
    pointer = accepted_pointer_evidence(st, ROOT)
    assert not pointer["problems"], pointer
    assert pointer["gate_ok"] is True and pointer["accept_commit_present"] is True
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    history = [e for e in st["run_history"] if e.get("run_id") == int(RUN)]
    assert len(history) == 1
    assert history[0]["audit_gate"] == "NONE_YET"


def test_report_publishes_diagnosis_without_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN, SNAPSHOT_RUN, PREDECESSOR_RUN,
                   "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                   "OBSERVED_ZERO_DELTA_REPAIR",
                   "LEX_ZERO_DELTA_REPAIR", "exit code 67", "271.0",
                   "ZERO_DURABLE_DELTA", "b291fec9", "HTTP 403",
                   "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                   "UNOBSERVED", "exit code 1", "17.0",
                   "fetch_run_jobs_snapshot.py", "PASS 152", "8/8",
                   "bstger_SK.2023.49", "PASS 9/9", "UNADJUDICATED",
                   "human_gate_ready", "No frozen bar"):
        assert needle in text, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      'accepted_this_cycle": true'):
        assert forbidden not in text, forbidden
