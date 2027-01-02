"""Operational resume of run 53254249635 — diagnosis + answer/counter coverage.

Run 53254249635 (`Core product dirV68 repair0`) failed before any gate: its
team job ended at `Run lane cycle` after 391 s with the workflow's repair-intent
zero-delta guard (`LEX_ZERO_DELTA_REPAIR`, exit code 67, seen in the public
check-run annotations), the producer-state validation and write-scope steps were
skipped, and the always-run persist step published the unchanged tree.  The team
ref `0582417d` is identical to predecessor 53251928971's team ref, so the durable
delta is ZERO_DURABLE_DELTA; audit and integrate were skipped, no gate or audit
ref exists and the snapshot is UNADJUDICATED.

This module pins the resume's claims from committed bytes only: the raw public
run/jobs snapshot, the classification/mechanism, the zero durable delta, the
UNADJUDICATED status, this cycle's runnable answer <-> counter-authority coverage
leg, the fresh frozen-predicate verification of the lane's v68 rejection /
incumbent deliverable, the bounded audit-readiness dossier, and the fail-closed
state/posture.
"""
from __future__ import annotations

import json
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

RUN = "53255122280"
SNAPSHOT_RUN = "53254249635"
PREDECESSOR_RUN = "53251928971"
SNAPSHOT_HEAD = "0582417d874fad4c16eeb91d0f9634aaf3d23e00"
PREDECESSOR_HEAD = "0582417d874fad4c16eeb91d0f9634aaf3d23e00"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
ARTIFACT = (ROOT / "results" / "product" / "answer_counter_coverage"
            / f"CYCLE_{RUN}.json")
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / f"CYCLE_{RUN}.json")
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE = PRODUCT / "answer_counter_coverage_probe.js"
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
    NODE is None or not PROBE.is_file(),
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


def test_raw_snapshot_records_the_zero_delta_guard_and_skipped_steps():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53254249635
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["run_started_at"] == "2027-01-02T05:28:29Z"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "failure"
    assert team_steps["Run lane cycle"]["started_at"] == "2027-01-02T05:30:22Z"
    assert team_steps["Run lane cycle"]["completed_at"] == "2027-01-02T05:36:53Z"
    assert team_steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert team_steps["Clean generated junk"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    team_id = str(jobs["team"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(team_id, [])]
    assert "LEX_ZERO_DELTA_REPAIR" in msgs, msgs
    assert "Process completed with exit code 67." in msgs, msgs


def test_resume_diagnosis_observes_the_guard_and_claims_no_other_cause():
    diag = _load(DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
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
    assert step["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False


def test_durable_delta_is_zero_and_the_snapshot_stays_unadjudicated():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["snapshot_head"] == delta["predecessor_head"]
    assert delta["changed_files"] == 0
    assert delta["changed_paths_sample"] == []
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
    claimed = {row["path"]: row for row in findings["claimed_cycle_tests"]}
    assert f"product/tests/test_cycle_{PREDECESSOR_RUN}.py" in claimed
    assert all(row["present"] is True for row in claimed.values())


def test_answer_counter_coverage_probe_passes_all_eight_invariants():
    report = _node([str(PROBE)])
    assert report["schema"] == "product-answer-counter-coverage-probe/1"
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    assert report["failed_invariants"] == []
    states = report["states"]
    assert states["uncited_list_names_exactly_the_uncited_rows"][
        "uncited_ids"] == ["cov-uncited"]
    assert states["uncited_list_is_bounded_with_disclosure"]["cards"] == 12
    assert states["no_section_without_qualified_row_or_without_an_answer"] == {
        "no_qualified": "", "pending_answer": ""}
    assert states["coverage_is_display_only"]["bundle_equal"] is True
    assert states["coverage_is_display_only"]["geometry_equal"] is True


def test_committed_coverage_probe_artifact_is_reproducible():
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = _load(ARTIFACT)
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(INVARIANTS)
    fresh = _node([str(PROBE)])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["states"] == recorded["states"]
    assert fresh["failed_invariants"] == recorded["failed_invariants"] == []


def test_discrimination_control_without_the_coverage_render_fails_only_that_leg(tmp_path):
    """Dropping the render call must break coverage, not the whole page."""
    html = PAGE.read_text(encoding="utf-8")
    needle = "  renderAnswerCounterCoverage();"
    assert html.count(needle) == 1, "coverage render call is not the expected one"
    mutant = tmp_path / "no_coverage.html"
    mutant.write_text(html.replace(needle, "", 1), encoding="utf-8")
    broken = _node([str(PROBE), str(mutant)], expect_ok=False)
    assert broken["all_invariants"] is False
    failed = set(broken["failed_invariants"])
    # Removing the render call empties the panel: the counts/list/all-cited/
    # bounded/reset legs fail.  The detail-panel wiring and the "stays empty"
    # /display-only legs stay true — a page that renders nothing still renders
    # nothing, and openCoverageDecision() is independent of the render call.
    assert failed == {
        "coverage_counts_qualified_cited_uncited",
        "uncited_list_names_exactly_the_uncited_rows",
        "all_cited_is_disclosed_explicitly",
        "uncited_list_is_bounded_with_disclosure",
        "new_query_reset_clears_coverage",
    }, broken["failed_invariants"]
    for name in ("no_section_without_qualified_row_or_without_an_answer",
                 "uncited_row_opens_the_decision_detail_panel",
                 "coverage_is_display_only"):
        assert broken["invariants"][name] is True, name

    proc = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE), "",
         str(mutant)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    # The mutant still exposes the div and still boots; what breaks is the
    # coverage the render call was supposed to produce.
    assert "FAIL - coverage discloses the qualified/cited/uncited counts in the answer panel" \
        in proc.stdout, proc.stdout
    assert "FAIL - every uncited qualified counter-authority is named in the coverage list" \
        in proc.stdout, proc.stdout


def test_page_contract_passes_on_the_fixture_and_the_committed_offline_slices():
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 152, page.stdout
    for needle in (
        "answer panel exposes the counter-authority coverage section",
        "coverage counts qualified, cited and uncited rows from the bundle itself",
        "coverage discloses the qualified/cited/uncited counts in the answer panel",
        "every uncited qualified counter-authority is named in the coverage list",
        "a counter-authority the answer cites is never listed as uncited",
        "a coverage row opens the same decision panel every other link opens",
        "rendering the coverage leaves the bundle bytes untouched",
        "coverage stays silent until the answer has actually arrived",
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

    reset = _node([str(PRODUCT / "query_reset_probe.js")])
    assert reset["all_invariants"] is True, reset.get("failed_invariants")
    emphasis = _node([str(PRODUCT / "counter_emphasis_probe.js")])
    assert emphasis["all_invariants"] is True, emphasis["failed_invariants"]
    reveal = _node([str(PRODUCT / "reveal_view_probe.js"), str(BUNDLE)])
    assert reveal["all_invariants"] is True, reveal["failed_invariants"]
    map_syn = _node([str(PRODUCT / "map_view_probe.js"), "--synthetic"])
    assert map_syn["all_invariants"] is True
    detail = _node([str(PRODUCT / "detail_reveal_probe.js"), str(BUNDLE)])
    assert detail["all_invariants"] is True, detail.get("invariants")
    filters = _node([str(PRODUCT / "filter_match_list_probe.js"), str(BUNDLE)])
    assert filters["all_invariants"] is True, filters["failed_invariants"]


def test_frozen_predicate_verification_of_the_v68_deliverable_is_clean():
    """Fresh REPORTED-ONLY re-probe of committed bytes at this snapshot.

    Ordered work (1)+(2) of the lane question: the four decisions the accepted
    falsifier measured as verified-but-defective must come out unevidenced with
    a reason code, the confirmed sound row must stay verified, and the
    fixed-path family must carry zero D2/D3/D4 on the shipped bytes.
    """
    rec = _load(CONTENT_FAMILY)
    assert rec["schema"] == "product-content-family-probe/1"
    assert rec["run_id"] == RUN
    totals = rec["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 52
    assert totals["n_decisions"] == 5200
    assert totals["n_verified"] == 64
    assert totals["n_verified_defective"] == 0
    hist = totals["defect_histogram"]
    assert hist["D2_letterhead_zone"] == 0
    assert hist["D3_markup_residue"] == 0
    assert hist["D4_language_marker_mismatch"] == 0
    assert hist["D1_empty_evidence"] == 0
    assert rec["false_reject_count"] == 0
    assert rec["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert rec["confirmed_set"]["still_verified"] is True
    assert rec["confirmed_set"]["defects"] == []
    assert rec["ordered_work_2_success_rule"]["met"] is True
    assert rec["ordered_work_2_full_success_rule"]["met"] is True

    ba = rec["before_after"]["per_row"]
    assert ba["all_four_present"] is True
    assert ba["all_four_before_verified"] is True
    assert ba["all_four_after_unevidenced"] is True
    reasons = {row["decision_id"]: row["after_reason_code"]
               for row in ba["accepted_four_coverage"]}
    assert reasons == {
        "gr_gerichte_ERZ 2010 25": "pivot_absent",
        "bge_BGE_110_II_391": "pivot_absent",
        "ge_gerichte_CAPH_107_2004": "d3_markup_residue",
        "bge_BGE_121_III_260": "no_intent_marker",
    }
    for row in ba["accepted_four_coverage"]:
        assert row["before_verified"] is True
        assert row["after_verified"] is False
        assert row["observed_defects"] == row["expected_defects"]
        assert row["present"] is True

    historical = rec["all_committed"]["totals"]["defect_histogram"]
    assert historical["D2_letterhead_zone"] == 44
    assert historical["D3_markup_residue"] == 31
    assert historical["D4_language_marker_mismatch"] == 7
    assert rec["packet_v3_reemission"]["available"] is True
    assert rec["packet_v3_reemission"]["checks"]["packet_bytes_unchanged"] is True
    assert rec["packet_v3_reemission"]["v68_rejection_effect_on_v3"][
        "total_downgrades"] == 0
    totals_v3 = rec["packet_v3_reemission"]["totals"]
    assert totals_v3["accepted_guarded"]["n_emitted_verified"] == 1
    assert totals_v3["current_guarded"]["n_emitted_verified"] == 1


def test_audit_readiness_profile_is_pinned_and_dossier_is_green():
    from product import audit_readiness as ar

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
    for key in ("raw", "resume_diag", "current_report", "inherited_report"):
        assert Path(prof[key]).is_file(), (key, prof[key])
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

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
    rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
    assert rd["detail"]["mechanism_kind"] == "observed_zero_delta_repair"
    assert rd["detail"]["problems"] == []
    assert rd["detail"]["changed_files"] == 0
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert resumed["mechanism"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert resumed["exit_code"] == 67
    assert resumed["durable_delta"] == "ZERO_DURABLE_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in ("Run lane cycle", "LEX_ZERO_DELTA_REPAIR",
                   "exit code 67", "HTTP 403", "ZERO_DURABLE_DELTA",
                   "no provider/auth/timeout cause is asserted"):
        assert needle in c1["claim"], needle
    assert "ACCEPTED" not in json.dumps(dossier)


def test_state_records_the_resume_and_keeps_fail_closed_posture():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["current_cycle_run_id"] == RUN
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
    assert block["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert block["durable_delta"]["changed_files"] == 0
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert block["adjudication"]["gate_minted"] is False
    assert block["this_cycle_delta"]["invariants"] == INVARIANTS
    pointer = accepted_pointer_evidence(st, ROOT)
    assert not pointer["problems"], pointer
    assert pointer["gate_ok"] is True and pointer["accept_commit_present"] is True
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    history = [e for e in st["run_history"] if e.get("run_id") == int(RUN)]
    assert len(history) == 1
    assert history[0]["audit_gate"] == "NONE_YET"


def test_report_publishes_the_resume_without_acceptance_or_extra_claims():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN, SNAPSHOT_RUN, PREDECESSOR_RUN,
                   "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                   "ZERO_DURABLE_DELTA", "OBSERVED_ZERO_DELTA_REPAIR",
                   "LEX_ZERO_DELTA_REPAIR", "exit code 67", "HTTP 403",
                   "Run lane cycle", SNAPSHOT_HEAD[:8],
                   "observed_zero_delta_repair",
                   "answer_counter_coverage_probe.js", "PASS 152",
                   "content_family_probe", "bstger_SK.2023.49",
                   "PASS 9/9", "UNADJUDICATED", "human_gate_ready",
                   "No frozen bar"):
        assert needle in text, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      'accepted_this_cycle": true'):
        assert forbidden not in text, forbidden
