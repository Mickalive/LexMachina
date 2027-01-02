"""Operational resume of run 53262036323 — the independent-audit step failure, bounded from bytes, plus the cross-run audit-stop trend.

Run 53262036323 (`Core product dirV68 repair0`) had a **green team job**
(12/12 steps through `Persist team snapshot`, a real 14-file committed delta
over 53261357998) and then lost the chain in the **audit job**: `Independent
audit` failed after 16.0 s with the public annotation `Process completed with
exit code 1.`, the gate-reader and persist steps were skipped, integrate was
skipped, job logs answer HTTP 403 → mechanism `UNOBSERVED`, no `/audit` ref,
no gate → `AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE` / UNADJUDICATED.

This cycle's new runnable delta is `product/audit_failure_trend.py`, which
aggregates all 13 committed public run/jobs snapshots and parses the committed
wrapper's exit-code map so the exit-1 mechanism is *bounded* (three candidate
emission sites; `75`/`67`/`64-66`/`76-77`/`78` ruled out by the observed code)
instead of being entirely open. Everything here runs against committed bytes:
no network, no token, no gate, no auditor-namespace write.
"""
from __future__ import annotations

import hashlib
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

from product import audit_failure_trend as aft  # noqa: E402
from product.state_contract import accepted_pointer_evidence  # noqa: E402

RUN = "53265857190"
RESUMED_RUN = "53262036323"
PREDECESSOR_RUN = "53261357998"
SNAPSHOT_HEAD = "885d2cc18d52b991a2fe64956c2fb18b09266617"
PREDECESSOR_HEAD = "b291fec94786e7bcca723d325812473e6c7010d3"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED_RUN}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED_RUN}_resume_diagnosis.json"
TREND = ORCH / f"CYCLE_{RUN}_audit_failure_trend.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_53255122280.json")
COVERAGE_ARTIFACT = (ROOT / "results" / "product" / "answer_counter_coverage"
                     / "CYCLE_53255122280.json")
WRAPPER = ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"
FETCHER = PRODUCT / "fetch_run_jobs_snapshot.py"
TREND_TEST = PRODUCT / "tests" / "test_audit_failure_trend_53265857190.py"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
COVERAGE_PROBE = PRODUCT / "answer_counter_coverage_probe.js"
NODE = shutil.which("node")

TEAM_GREEN_AUDIT_FAILURE_RUNS = [
    40196023042, 53236763303, 53241185772, 53242568284,
    53247297093, 53259815360, 53262036323,
]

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


def test_raw_snapshot_records_the_green_team_and_the_audit_step_failure():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["run"]["id"] == 53262036323
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    # The producer half was green end to end, including validation and scope.
    assert jobs["team"]["conclusion"] == "success"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    for step in ("Validate active MVP producer state", "Enforce lane write scope",
                 "Persist team snapshot", "Run lane cycle"):
        assert team_steps[step]["conclusion"] == "success", step
    # The audit half died at the agent step, before the gate was ever read.
    assert jobs["audit"]["conclusion"] == "failure"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Independent audit"]["started_at"] == "2027-01-02T07:23:48Z"
    assert audit_steps["Independent audit"]["completed_at"] == "2027-01-02T07:24:04Z"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_id = str(jobs["audit"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(audit_id, [])]
    assert "Process completed with exit code 1." in msgs, msgs
    assert not any("LEX_WORK_QUANTUM_EXPIRED" in m for m in msgs), msgs
    assert not any("LEX_ZERO_DELTA_REPAIR" in m for m in msgs), msgs
    # The capture is reproducible through the committed fetcher.
    assert FETCHER.is_file()
    text = FETCHER.read_text(encoding="utf-8")
    assert "/actions/jobs/" in text
    assert "lex-github-run-jobs-snapshot/1" in text


def test_resume_diagnosis_proves_the_committed_delta_and_unadjudicated_status():
    diag = _load(RESUME_DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    audit = orch["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["exit_code"] == 1
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert "no provider, auth, timeout or token mechanism is claimed" in mech["claim"]
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["observed_failure"]["exit_code"] == 1
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 14
    assert delta["changed_paths_sample"][:3] == [
        "product/audit_readiness.py",
        "product/fetch_run_jobs_snapshot.py",
        "product/tests/test_cycle_53259815360.py",
    ]

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    assert diag["validation_findings"]["missing_claimed_cycle_tests"] == []
    for rel in (
        f"results/audit/product/CYCLE_{RESUMED_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RESUMED_RUN}.md",
        f"results/audit/product/CYCLE_{RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN}.md",
    ):
        assert not (ROOT / rel).exists(), rel


def test_trend_artifact_is_recomputable_and_bounds_the_exit_1_mechanism():
    committed = _load(TREND)
    fresh = aft.build(RUN)
    for key in ("schema", "run_id", "n_snapshots", "snapshots", "summary",
                "wrapper_exit_code_map", "exit_1_bounded_inference",
                "caveats", "claim_ceiling"):
        assert committed[key] == fresh[key], key
    assert committed["schema"] == "product-audit-failure-trend/1"
    assert committed["n_snapshots"] == 13

    s = committed["summary"]
    assert s["by_classification"] == {
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE": 7,
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE": 6,
    }
    assert s["team_green_audit_failure_runs"] == TEAM_GREEN_AUDIT_FAILURE_RUNS
    assert s["audit_step_failure_seconds"] == [
        2705.0, 16.0, 16.0, 17.0, 16.0, 17.0, 16.0]
    assert s["audit_jobs_succeeded"] == 0
    assert s["workflow_persisted_gate_count"] == 0
    assert s["integrate_success_count"] == 0
    assert s["observed_audit_exit_codes"] == [1, 78]
    assert s["observed_team_exit_codes"] == [67, 78]
    assert s["observed_exit_codes_absent_from_wrapper_bytes"] == [78]

    w = committed["wrapper_exit_code_map"]
    source = WRAPPER.read_text(encoding="utf-8")
    assert w["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert set(w["numeric_exit_codes"]) == {0, 1, 64, 65, 66, 67, 70, 75, 76, 77}
    lines = source.splitlines()
    for entry in w["literals"]:
        assert entry["context"] in lines[entry["line"] - 1], entry
        assert entry["meaning"], entry
    assert {"$rc", "$?"} <= {p["code"] for p in w["passthroughs"]}
    assert any('exit "$rc"' in p["context"]
               for p in w["passthroughs"] if p["code"] == "$rc")

    b = committed["exit_1_bounded_inference"]
    assert b["status"] == "BOUNDED_INFERENCE"
    assert b["applies_to_runs"] == [53236763303, 53242568284, 53247297093,
                                    53259815360, 53262036323]
    assert len(b["candidate_emission_sites_from_committed_bytes"]) == 3
    assert "HTTP 403" in b["still_unobserved"]
    ruled = " ".join(b["ruled_out_by_the_observed_code"])
    for needle in ("75", "67", "64/65/66", "76/77", "78"):
        assert needle in ruled, needle
    assert "no provider, auth, token, model or product-defect" in b["not_claimed"]
    assert "mints no gate" in committed["claim_ceiling"]
    assert TREND_TEST.is_file()


@pytest.mark.skipif(
    NODE is None or not COVERAGE_PROBE.is_file(),
    reason="node runtime or product/answer_counter_coverage_probe.js unavailable",
)
def test_deliverable_is_reverified_from_committed_bytes():
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 152, page.stdout

    coverage = subprocess.run([NODE, str(COVERAGE_PROBE)], capture_output=True,
                              text=True, cwd=str(ROOT), timeout=300)
    assert coverage.returncode == 0, coverage.stdout + coverage.stderr
    report = json.loads(coverage.stdout)
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    recorded = _load(COVERAGE_ARTIFACT)
    assert recorded["all_invariants"] is True
    assert recorded["states"] == report["states"]

    fam = _load(CONTENT_FAMILY)
    totals = fam["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 52
    assert totals["n_decisions"] == 5200
    assert totals["n_verified"] == 64
    assert totals["n_verified_defective"] == 0
    assert fam["false_reject_count"] == 0
    assert fam["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert fam["confirmed_set"]["still_verified"] is True


def test_audit_readiness_profile_is_pinned_and_dossier_is_green():
    from product import audit_readiness as ar

    assert ar.CYCLE_TEST_GENERATION_ENV == "LEX_AUDIT_READINESS_GENERATING"
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == RESUMED_RUN
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN
    assert prof["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "unobserved_logs_unavailable"
    assert prof["annotations_available"] is True
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 14
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN}.py"
    assert prof["state_block"] == f"cycle_{RUN}_operational_resume"
    for key in ("raw", "resume_diag", "current_report", "inherited_report",
                "predecessor_gate_diagnosis", "predecessor_audit_diagnosis",
                "audit_failure_trend"):
        assert Path(prof[key]).is_file(), (key, prof[key])
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    if os.environ.get(ar.CYCLE_TEST_GENERATION_ENV) == RUN:
        # audit_readiness.check_cycle_test is running this file to certify the
        # dossier it is about to write; reading that dossier now would be
        # circular. A standalone run asserts it in full below.
        return

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN
    assert dossier["resumed_run_id"] == RESUMED_RUN
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN
    assert dossier["direction_version"] == 68
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert len(dossier["checks"]) == 9
    assert all(c["status"] == "PASS" for c in dossier["checks"])
    ids = [c["id"] for c in dossier["checks"]]
    assert ids == ["runtime_preflight", "state_contract", "posture",
                   "resumed_diagnosis", "claim_artifacts", "cycle_test",
                   "progressive_smoke", "mvp_core_tests", "audit_namespace"]
    rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
    assert rd["detail"]["problems"] == []
    assert rd["detail"]["mechanism_kind"] == "unobserved_logs_unavailable"
    assert rd["detail"]["delta_kind"] == "committed"
    assert rd["detail"]["changed_files"] == 14
    assert rd["detail"]["audit_step_seconds"] == 16.0
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert resumed["mechanism"] == "UNOBSERVED"
    assert resumed["exit_code"] == 1
    assert resumed["failed_job"] == "audit"
    assert resumed["durable_delta"] == "COMMITTED_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    ct = next(c for c in dossier["checks"] if c["id"] == "cycle_test")
    assert ct["detail"]["generation_mode"] is True
    assert ct["detail"]["failed"] == 0
    assert ct["detail"]["errors"] == 0
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in (RESUMED_RUN, "after 16.0 s", "'Independent audit'",
                   "exit code 1", "UNOBSERVED", "no cause is asserted"):
        assert needle in c1["claim"], needle
    assert c1["artifacts"] == [
        f"results/product/orchestration/CYCLE_{RESUMED_RUN}_run_jobs_raw.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN}_resume_diagnosis.json",
    ]
    c2 = next(c for c in dossier["claims"] if c["id"] == "C2")
    assert "14-file durable delta" in c2["claim"]
    entry = dossier["audit_entry_points"]
    assert entry["current_report"] == f"reports/product/CYCLE_{RUN}.md"
    assert entry["current_cycle_test"] == \
        f"python3 -m pytest product/tests/test_cycle_{RUN}.py -q"
    assert entry["audit_failure_trend"] == (
        f"results/product/orchestration/CYCLE_{RUN}_audit_failure_trend.json")
    assert entry["predecessor_gate_diagnosis"] == (
        f"results/product/orchestration/CYCLE_{PREDECESSOR_RUN}_resume_diagnosis.json")
    assert "results/audit/" not in json.dumps(entry)
    assert "ACCEPTED" not in json.dumps(dossier)


def test_state_records_the_resume_and_keeps_fail_closed_posture():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert int(st["current_cycle_run_id"]) >= int(RUN)
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert st[flag] is False, flag

    block = st[f"cycle_{RUN}_operational_resume"]
    assert block["run_id"] == int(RUN)
    assert block["resumed_snapshot"]["run_id"] == int(RESUMED_RUN)
    assert block["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert block["predecessor_run_id"] == int(PREDECESSOR_RUN)
    assert block["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["failed_job"] == "audit"
    assert block["mechanism"] == "UNOBSERVED"
    md = block["mechanism_detail"]
    assert md["failed_step"] == "Independent audit"
    assert md["independent_audit_step_seconds"] == 16.0
    assert md["exit_code"] == 1
    assert md["logs_endpoint_status"] == 403
    assert md["gate_step"] == "skipped" and md["persist_step"] == "skipped"
    assert md["quantum_expired"] is False
    delta = block["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 14
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    trend = block["audit_failure_trend"]
    assert trend["instrument"] == "product/audit_failure_trend.py"
    assert trend["artifact"] == (
        f"results/product/orchestration/CYCLE_{RUN}_audit_failure_trend.json")
    assert trend["n_snapshots"] == 13
    assert trend["team_green_audit_failure_runs"] == TEAM_GREEN_AUDIT_FAILURE_RUNS
    assert trend["audit_jobs_succeeded"] == 0
    assert trend["workflow_persisted_gate_count"] == 0
    assert trend["observed_audit_exit_codes"] == [1, 78]
    assert "exit \"$rc\"" in trend["exit_1_bounded_inference"]
    assert block["audit_readiness_dossier"]["overall_status"] == "PASS"
    assert block["audit_readiness_dossier"]["failed_checks"] == 0
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["gate_minted"] is False
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert "No frozen bar" in block["claim_ceiling"] or "frozen-bar" in \
        block["claim_ceiling"]

    ids = [i["id"] for i in st["control_plane_hardening_items"]]
    assert "CP-AUDIT-STEP-EXIT1-NO-RETRY" in ids
    item = next(i for i in st["control_plane_hardening_items"]
                if i["id"] == "CP-AUDIT-STEP-EXIT1-NO-RETRY")
    assert 'exit "$rc"' in item["gap"]
    assert "restore_overlay || exit 1" in item["gap"]
    assert ".github/** is control-plane scope" in item["why_a_lane_cannot_fix_it"]

    pointer = accepted_pointer_evidence(st, ROOT)
    assert not pointer["problems"], pointer
    assert pointer["gate_ok"] is True and pointer["accept_commit_present"] is True
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    history = [e for e in st["run_history"] if e.get("run_id") == int(RUN)]
    assert len(history) == 1
    assert history[0]["audit_gate"] == "NONE_YET"
    assert history[0]["resumed_run_id"] == int(RESUMED_RUN)
    assert history[0]["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"


def test_report_publishes_diagnosis_without_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        RUN, RESUMED_RUN, PREDECESSOR_RUN, SNAPSHOT_HEAD[:8], PREDECESSOR_HEAD[:8],
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "Independent audit", "16.0 s", "exit code 1", "HTTP 403", "UNOBSERVED",
        "COMMITTED_DELTA", "14 files", "audit_failure_trend.py",
        "13 committed snapshots", "0 audit jobs succeeded",
        "0 gates were persisted", "exit \"$rc\"", "restore_overlay",
        "MAX_ATTEMPTS=8", "64/65/66", "76/77", "78",
        "CP-AUDIT-STEP-EXIT1-NO-RETRY", "PASS 152", "8/8",
        "bstger_SK.2023.49", "PASS 9/9", "UNADJUDICATED", "human_gate_ready",
        "No frozen bar", "empty at dispatch",
    ):
        assert needle in text, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      'accepted_this_cycle": true'):
        assert forbidden not in text, forbidden
