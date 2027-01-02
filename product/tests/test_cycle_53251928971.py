"""Operational resume of run 53250911678 — diagnosis + counter-authority emphasis.

Run 53250911678 (`Core product dirV68 repair0`) failed before any gate: its
team job ended at `Run lane cycle` after 496 s with the workflow's
repair-intent zero-delta guard (`LEX_ZERO_DELTA_REPAIR`, exit code 67, seen in
the public check-run annotations), the validation and write-scope steps were
skipped, and the always-run persist step published the unchanged tree.  The
team ref `56380059` is byte-identical to predecessor 53248694092's team ref, so
the durable delta is ZERO_DURABLE_DELTA; audit and integrate were skipped, no
gate or audit ref exists and the snapshot is UNADJUDICATED.

This module pins the resume's claims from committed bytes only: the raw
public run/jobs snapshot, diagnosis classification/mechanism, zero durable
delta, unadjudicated status, this cycle's runnable counter-authority emphasis
UI leg, the bounded audit-readiness dossier, and the fail-closed state/posture.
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

RUN = "53251928971"
SNAPSHOT_RUN = "53250911678"
PREDECESSOR_RUN = "53248694092"
SNAPSHOT_HEAD = "563800595ccb133cfd5fed4a9336565065c9e6f6"
PREDECESSOR_HEAD = "563800595ccb133cfd5fed4a9336565065c9e6f6"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
ARTIFACT = (ROOT / "results" / "product" / "counter_emphasis"
            / f"CYCLE_{RUN}.json")
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE = PRODUCT / "counter_emphasis_probe.js"
NODE = shutil.which("node")

INVARIANTS = [
    "default_off_keeps_all_points_and_contrast",
    "emphasis_dims_only_non_signals",
    "emphasis_composes_with_filter",
    "emphasis_composes_with_cluster_focus",
    "emphasis_discloses_counts_in_status_and_aria",
    "emphasis_toggle_off_restores_full_map",
    "emphasis_preserves_bundle_and_geometry",
    "new_query_reset_clears_emphasis",
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_emphasis_probe.js unavailable",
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


def test_raw_snapshot_records_zero_delta_guard_annotations_and_skipped_steps():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53250911678
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == "1268435888e11913a7803620b5dea90f34e80305"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    assert jobs["integrate"]["conclusion"] == "skipped"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "failure"
    assert team_steps["Run lane cycle"]["started_at"] == "2027-01-02T04:57:03Z"
    assert team_steps["Run lane cycle"]["completed_at"] == "2027-01-02T05:05:19Z"
    assert team_steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert team_steps["Clean generated junk"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    team_id = str(jobs["team"]["id"])
    msgs = [a.get("message", "")
            for a in (raw.get("annotations") or {}).get(team_id, [])]
    assert "LEX_ZERO_DELTA_REPAIR" in msgs, msgs
    assert "Process completed with exit code 67." in msgs, msgs


def test_resume_diagnosis_observes_zero_delta_guard_and_claims_no_other_cause():
    diag = _load(DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 496.0
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_conclusion"] == "skipped"
    audit = orch["audit"]
    assert audit["conclusion"] == "skipped"
    assert audit["failed_step"] is None
    assert audit["gate_file_written"] is False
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
    assert orch["integrate"]["conclusion"] == "skipped"
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["team"]["failed_step"] == "Run lane cycle"
    assert step["audit"]["conclusion"] == "skipped"
    assert step["observed_failure"]["exit_code"] == 67
    assert step["observed_failure"]["zero_delta_repair"] is True
    assert step["observed_failure"]["annotations_available"] is True
    assert step["mechanism"]["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert step["mechanism"]["quantum_expired"] is False
    assert step["mechanism"]["zero_delta_repair"] is True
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
    assert findings["dossiers_with_skipped_mandatory_reruns"] == []
    claimed = {row["path"]: row for row in findings["claimed_cycle_tests"]}
    assert f"product/tests/test_cycle_{PREDECESSOR_RUN}.py" in claimed
    assert all(row["present"] is True for row in claimed.values())


def test_counter_emphasis_probe_passes_all_eight_invariants():
    report = _node([str(PROBE)])
    assert report["schema"] == "product-counter-emphasis-probe/1"
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    assert report["failed_invariants"] == []
    states = report["states"]
    assert states["default_off_keeps_all_points_and_contrast"]["alphas"] == [
        0.88, 0.88, 0.88, 0.88, 0.88]
    assert states["emphasis_dims_only_non_signals"]["alphas"] == [
        0.88, 0.88, 0.88, 0.12, 0.12]
    assert states["emphasis_dims_only_non_signals"]["red_alpha"] == 1
    assert states["emphasis_dims_only_non_signals"]["disc_alpha"] == 1
    assert states["emphasis_dims_only_non_signals"]["surface_alpha"] == 1
    assert states["emphasis_composes_with_filter"]["pts"] == [
        "em-qualified", "em-plain-1"]
    assert states["emphasis_composes_with_filter"]["alphas"] == [0.88, 0.12]
    assert states["emphasis_composes_with_cluster_focus"]["alphas"] == [
        0.88, 0.88, 0.12, 0.12, 0.12]
    assert states["new_query_reset_clears_emphasis"]["pre"] == {
        "emphasis": True, "aria": "true"}
    assert states["new_query_reset_clears_emphasis"]["post"] == {
        "emphasis": False, "aria": "false"}


def test_committed_counter_emphasis_probe_artifact_is_reproducible():
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = _load(ARTIFACT)
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(INVARIANTS)
    fresh = _node([str(PROBE)])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["states"] == recorded["states"]
    assert fresh["failed_invariants"] == recorded["failed_invariants"] == []


def test_discrimination_control_without_emphasis_dimming_fails_only_emphasis(tmp_path):
    """Removing the emphasis term from the draw predicate must break emphasis.

    The control restores the pre-leg behaviour: rows are still drawn and
    focus-dimmed exactly as before, but the emphasis toggle no longer dims
    non-signal points.
    """
    html = PAGE.read_text(encoding="utf-8")
    needle = "const isDim=focusDimmed(p)||emphasisDimmed(p);"
    assert html.count(needle) == 1, "emphasis draw term is not the expected one"
    mutant = tmp_path / "pre_emphasis.html"
    mutant.write_text(html.replace(needle, "const isDim=focusDimmed(p);", 1),
                      encoding="utf-8")
    broken = _node([str(PROBE), str(mutant)], expect_ok=False)
    assert broken["all_invariants"] is False
    failed = set(broken["failed_invariants"])
    assert failed == {
        "emphasis_dims_only_non_signals",
        "emphasis_composes_with_filter",
        "emphasis_composes_with_cluster_focus",
    }, broken["failed_invariants"]
    for name in ("default_off_keeps_all_points_and_contrast",
                 "emphasis_discloses_counts_in_status_and_aria",
                 "emphasis_toggle_off_restores_full_map",
                 "emphasis_preserves_bundle_and_geometry",
                 "new_query_reset_clears_emphasis"):
        assert broken["invariants"][name] is True, name


def test_prior_probes_and_page_contract_stay_green():
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 143, page.stdout
    for needle in (
        "toolbar exposes the counter-emphasis toggle (aria-pressed=false)",
        "emphasis starts off and every point keeps full contrast",
        "emphasis keeps every decision on the map (no row removed)",
        "emphasis classifies qualified/adversarial/surface rows as signals and dims only the plain row",
        "emphasis discloses its live signal count and that nothing was removed",
        "clicking again restores the full-contrast map",
        "starting a new query resets the filter controls and the map view",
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
    assert reset["all_invariants"] is True, reset["failed_invariants"]
    reveal = _node([str(PRODUCT / "reveal_view_probe.js"), str(BUNDLE)])
    assert reveal["all_invariants"] is True, reveal["failed_invariants"]
    map_syn = _node([str(PRODUCT / "map_view_probe.js"), "--synthetic"])
    assert map_syn["all_invariants"] is True
    detail = _node([str(PRODUCT / "detail_reveal_probe.js"), str(BUNDLE)])
    assert detail["all_invariants"] is True, detail.get("invariants")
    filters = _node([str(PRODUCT / "filter_match_list_probe.js"), str(BUNDLE)])
    assert filters["all_invariants"] is True, filters["failed_invariants"]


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
    assert resumed["quantum_seconds"] is None
    assert resumed["failed_job"] == "team"
    assert resumed["durable_delta"] == "ZERO_DURABLE_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in ("Run lane cycle", "496.0 s", "LEX_ZERO_DELTA_REPAIR",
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
                   "Run lane cycle", "496", SNAPSHOT_HEAD[:8],
                   "observed_zero_delta_repair", "counterEmphasis",
                   "counter_emphasis_probe.js", "PASS 143",
                   "PASS 9/9", "UNADJUDICATED", "human_gate_ready",
                   "No frozen bar"):
        assert needle in text, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      'accepted_this_cycle": true'):
        assert forbidden not in text, forbidden
