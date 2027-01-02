"""Operational resume of run 53255122280 — quantum-expiry diagnosis, audit-readiness circularity repair, deliverable verification.

Run 53255122280 (`Core product dirV68 repair0`) ended before any gate: its
team job failed at `Run lane cycle` after 2705 s with the public check-run
annotation `LEX_WORK_QUANTUM_EXPIRED seconds=2700` and exit code 78; the
producer-state validation and write-scope steps were skipped and the
always-run persist step committed the agent's uncommitted 13-file tree
(5663dcba) over predecessor 0582417d (`COMMITTED_DELTA`). No audit ref, no
gate, no accept commit: UNADJUDICATED.

The committed snapshot also carries a validation defect this resume must
diagnose and repair: its own audit-readiness dossier records
`overall_status: FAIL`, `failed_checks: ["cycle_test"]`, because
`audit_readiness.check_cycle_test` ran a cycle test that asserted the very
dossier being generated was already PASS (a self-referential circularity),
while the cycle report claimed `PASS 9/9`. The historical report and dossier
are preserved byte-for-byte and superseded by this run's diagnosis; the
circularity is fixed by `CYCLE_TEST_GENERATION_ENV`, and the new dossier is
green.

This module pins those facts from committed bytes, re-verifies the preserved
answer <-> counter-authority coverage leg and v68 content-family result, and
keeps the fail-closed posture.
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

RUN = "53259815360"
SNAPSHOT_RUN = "53255122280"
PREDECESSOR_RUN = "53254249635"
SNAPSHOT_HEAD = "5663dcbab19b8043bfbb1500c2fed4cb091c4fd3"
PREDECESSOR_HEAD = "0582417d874fad4c16eeb91d0f9634aaf3d23e00"
OLD_DOSSIER_OVERALL = "FAIL"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
OLD_DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
               / f"CYCLE_{SNAPSHOT_RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
OLD_REPORT = ROOT / "reports" / "product" / f"CYCLE_{SNAPSHOT_RUN}.md"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / f"CYCLE_{SNAPSHOT_RUN}.json")
COVERAGE_ARTIFACT = (ROOT / "results" / "product" / "answer_counter_coverage"
                     / f"CYCLE_{SNAPSHOT_RUN}.json")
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

pytestmark = pytest.mark.skipif(
    NODE is None or not COVERAGE_PROBE.is_file(),
    reason="node runtime or product/answer_counter_coverage_probe.js unavailable",
)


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


def test_raw_snapshot_records_quantum_expiry_and_skipped_steps():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53255122280
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    assert steps["Run lane cycle"]["started_at"] == "2027-01-02T05:38:55Z"
    assert steps["Run lane cycle"]["completed_at"] == "2027-01-02T06:24:00Z"
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    team_id = str(jobs["team"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(team_id, [])]
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2332" in msgs, msgs
    assert "Agent quantum ended cleanly; workflow must snapshot and resume rather than hang." in msgs
    assert "Process completed with exit code 78." in msgs


def test_diagnosis_observes_quantum_expiry_and_committed_delta():
    diag = _load(RESUME_DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 2705.0
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_conclusion"] == "skipped"
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["zero_delta_repair"] is False
    assert mech["exit_code"] == 78
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in mech["claim"]
    assert "exit code 78" in mech["claim"]
    assert "No provider or auth cause is claimed" in mech["claim"]
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["observed_failure"]["exit_code"] == 78
    assert step["observed_failure"]["quantum_expired"] is True
    assert step["observed_failure"]["quantum_seconds"] == 2700
    assert step["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 13
    assert "product/answer_counter_coverage_probe.js" in delta["changed_paths_sample"]
    assert "product/audit_readiness.py" in delta["changed_paths_sample"]
    assert "state/product.json" in delta["changed_paths_sample"]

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
    recorded = {row["path"]: row for row in findings["audit_readiness_dossiers"]}
    old = recorded[f"results/product/audit_readiness/CYCLE_{SNAPSHOT_RUN}_audit_readiness.json"]
    assert old["overall_status"] == OLD_DOSSIER_OVERALL
    assert old["failed_checks"] == ["cycle_test"]


def test_prior_validation_defect_is_preserved_and_superseded_not_hidden():
    """The old dossier FAIL is real history: diagnosed, never overwritten."""
    old = _load(OLD_DOSSIER)
    assert old["run_id"] == SNAPSHOT_RUN
    assert old["overall_status"] == OLD_DOSSIER_OVERALL
    assert old["failed_checks"] == ["cycle_test"]
    ct = next(c for c in old["checks"] if c["id"] == "cycle_test")
    assert ct["status"] == "FAIL"
    assert ct["detail"]["present"] is True
    assert ct["detail"]["failed"] == 1
    assert ct["detail"]["passed"] == 8

    # The prior report's PASS 9/9 claim and the state block's PENDING record
    # remain byte-readable in history; this cycle's report corrects them.
    assert "PASS 9/9" in OLD_REPORT.read_text(encoding="utf-8")
    st = _load(STATE)
    prior = st["cycle_53255122280_operational_resume"]
    assert prior["audit_readiness_dossier"]["overall_status"] == "PENDING"
    assert prior["audit_readiness_dossier"]["failed_checks"] == 0
    block = st["cycle_53259815360_operational_resume"]
    vfd = block["validation_failure_diagnosis"]
    assert vfd["old_dossier_overall_status"] == "FAIL"
    assert vfd["old_dossier_failed_checks"] == ["cycle_test"]
    assert "self-referential" in vfd["cause"]
    assert "supersed" in vfd["correction"]
    text = REPORT.read_text(encoding="utf-8")
    for needle in ("FAIL", "cycle_test", "self-referential", "circular",
                   "supersed", "CYCLE_TEST_GENERATION_ENV", "PASS 9/9"):
        assert needle in text, needle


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
    states = report["states"]
    assert states["uncited_list_names_exactly_the_uncited_rows"][
        "uncited_ids"] == ["cov-uncited"]
    assert states["uncited_list_is_bounded_with_disclosure"]["cards"] == 12
    assert states["coverage_is_display_only"]["bundle_equal"] is True
    assert states["coverage_is_display_only"]["geometry_equal"] is True


def test_page_contract_passes_on_fixture_and_offline_slices():
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 152, page.stdout
    for needle in (
        "answer panel exposes the counter-authority coverage section",
        "coverage discloses the qualified/cited/uncited counts in the answer panel",
        "every uncited qualified counter-authority is named in the coverage list",
        "rendering the coverage leaves the bundle bytes untouched",
        "starting a new query clears the coverage section",
    ):
        assert needle in page.stdout, needle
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
    assert str(rec["run_id"]) == SNAPSHOT_RUN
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
    assert prof["mechanism_kind"] == "observed"
    assert prof["annotations_available"] is True
    assert prof["exit_code"] == 78
    assert prof["quantum_seconds"] == 2700
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 13
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN}.py"
    assert prof["state_block"] == f"cycle_{RUN}_operational_resume"
    for key in ("raw", "resume_diag", "current_report", "inherited_report"):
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
    # Dossier generation used the deferral channel; standalone run above did
    # not, so both branches of the circularity fix are exercised.
    assert ct["detail"]["generation_mode"] is True
    assert ct["detail"]["generation_env"] == ar.CYCLE_TEST_GENERATION_ENV
    assert ct["detail"]["failed"] == 0
    assert ct["detail"]["errors"] == 0
    rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
    assert rd["detail"]["mechanism_kind"] == "observed"
    assert rd["detail"]["problems"] == []
    assert rd["detail"]["changed_files"] == 13
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert resumed["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert resumed["quantum_seconds"] == 2700
    assert resumed["exit_code"] == 78
    assert resumed["failed_job"] == "team"
    assert resumed["durable_delta"] == "COMMITTED_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in ("53255122280", "work quantum (2700 s, exit 78)",
                   "public check-run annotations", "not inferred"):
        assert needle in c1["claim"], needle
    assert c1["artifacts"] == [
        "results/product/orchestration/CYCLE_53255122280_run_jobs_raw.json",
        "results/product/orchestration/CYCLE_53255122280_resume_diagnosis.json",
    ]
    assert "ACCEPTED" not in json.dumps(dossier)


def test_state_records_the_resume_and_keeps_fail_closed_posture():
    st = _load(STATE)
    assert st["direction_version"] == 68
    # ``current_cycle_run_id`` names the EXECUTING cycle and advances on every
    # run, so a superseded cycle's test asserts monotonicity instead of
    # ownership (the convention already used by test_cycle_40263666190,
    # test_cycle_40269774540 and test_cycle_40284658455).  An equality
    # assertion here would turn every later resume into a false failure; it
    # still fails if the pointer ever regresses below this cycle.
    pointer = int(st["current_cycle_run_id"])
    assert pointer >= int(RUN), (
        "current_cycle_run_id regressed below this cycle's run",
        st["current_cycle_run_id"], RUN)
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
    assert block["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert block["mechanism_detail"]["quantum_expired"] is True
    assert block["mechanism_detail"]["quantum_seconds"] == 2700
    assert block["mechanism_detail"]["exit_code"] == 78
    assert block["mechanism_detail"]["logs_endpoint_status"] == 403
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["changed_files"] == 13
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert block["adjudication"]["gate_minted"] is False
    assert block["audit_readiness_dossier"]["overall_status"] == "PASS"
    assert block["audit_readiness_dossier"]["failed_checks"] == 0
    pointer = accepted_pointer_evidence(st, ROOT)
    assert not pointer["problems"], pointer
    assert pointer["gate_ok"] is True and pointer["accept_commit_present"] is True
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    history = [e for e in st["run_history"] if e.get("run_id") == int(RUN)]
    assert len(history) == 1
    assert history[0]["audit_gate"] == "NONE_YET"


def test_report_publishes_diagnosis_and_correction_without_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN, SNAPSHOT_RUN, PREDECESSOR_RUN,
                   "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                   "OBSERVED_QUANTUM_EXPIRED",
                   "LEX_WORK_QUANTUM_EXPIRED seconds=2700", "exit code 78",
                   "2705", "HTTP 403", "Run lane cycle",
                   "COMMITTED_DELTA", "13", SNAPSHOT_HEAD[:8],
                   "FAIL", "cycle_test", "self-referential", "circular",
                   "CYCLE_TEST_GENERATION_ENV", "PASS 9/9",
                   "answer_counter_coverage_probe.js", "PASS 152",
                   "bstger_SK.2023.49", "UNADJUDICATED", "human_gate_ready",
                   "No frozen bar"):
        assert needle in text, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      'accepted_this_cycle": true'):
        assert forbidden not in text, forbidden
