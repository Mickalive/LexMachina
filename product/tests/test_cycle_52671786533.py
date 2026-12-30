"""Cycle test for operational resume 52671786533 of snapshot 52665430900.

Locks the resumable, audit-ready slice:
* the persisted snapshot's team job stopped on the workflow work quantum
  (LEX_WORK_QUANTUM_EXPIRED seconds=2700, exit 78) and its diagnosis is
  re-derivable from the committed raw snapshot + job log;
* the snapshot carries a 15-file COMMITTED_DELTA over 52660659612 and is
  UNADJUDICATED with no gate and no /audit ref;
* the delivered FAST-MVP delta (display-only retrieval provenance panel) is
  green on this head: probe 16/16 invariants, 0 network, 0 bundle mutation,
  page contract PASS 108;
* state posture stays fail-closed and the audit-readiness profile/dossier
  resolve for the resumed run and its resuming alias.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "52671786533"
RESUMED_RUN_ID = "52665430900"
PREDECESSOR_RUN_ID = "52660659612"
RAW = ROOT / "results/product/orchestration/CYCLE_52671786533_52665430900_team_step_raw.json"
DIAG = ROOT / "results/product/orchestration/CYCLE_52671786533_resume_diagnosis.json"
LOG_EV = ROOT / "results/product/orchestration/CYCLE_52671786533_lane_cycle_log_evidence.json"
LOG = ROOT / "results/product/orchestration/CYCLE_52671786533_lane_cycle_logs/52665430900_team_lane_cycle.log"
PROVENANCE_ART = ROOT / "results/product/retrieval_provenance/CYCLE_52665430900.json"
STATE = ROOT / "state/product.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN_ID}.md"
DOSSIER = ROOT / f"results/product/audit_readiness/CYCLE_{RUN_ID}_audit_readiness.json"
FIXTURE = ROOT / "results/product/CYCLE_fixture_bundle.json"
PAGE = ROOT / "product/static/query.html"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_diagnosis_classifies_quantum_expiry_committed_delta_unadjudicated():
    rec = _load(DIAG)
    assert rec["run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["raw_snapshot"] == RAW.relative_to(ROOT).as_posix()
    orch = rec["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert (orch["team"] or {}).get("failed_step") == "Run lane cycle"
    assert (orch["team"] or {}).get("team_snapshot_persisted") is True
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert orch["audit"]["gate_file_written"] is False
    delta = rec["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 15
    assert delta["snapshot_head"] != delta["predecessor_head"]
    joined = " ".join(delta["changed_paths_sample"])
    for needle in ("product/retrieval_provenance_probe.js",
                   "product/static/query.html",
                   "product/fetch_run_snapshot.py",
                   "product/verify_query_page.js"):
        assert needle in joined, needle
    adj = rec["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_raw_snapshot_and_log_evidence_agree_on_the_observed_cause():
    raw = _load(RAW)
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["team"]["steps"][-1]["name"] == "Complete job"
    steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Persist team snapshot"] == "success"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert LOG.is_file() and LOG.stat().st_size > 10000

    ev = _load(LOG_EV)
    assert ev["resuming_run_id"] == RUN_ID
    assert ev["observed_failure_classes"] == ["WORK_QUANTUM_EXPIRED"]
    entry = ev["runs"][RESUMED_RUN_ID]
    assert entry["classification"] == "WORK_QUANTUM_EXPIRED"
    assert entry["markers"]["quantum_expired"] is True
    assert entry["markers"]["zero_delta_guard"] is False
    assert 78 in entry["exit_codes"]
    # the parser must separate the run's own annotation from quoted history
    assert "LEX_ZERO_DELTA_REPAIR" in entry["markers"][
        "markers_quoted_from_history_only"]


def test_delivered_retrieval_provenance_panel_is_green_on_this_head():
    art = _load(PROVENANCE_ART)
    assert art["probe"] == "retrieval_provenance_probe/1"
    assert art["failed_invariants"] == []
    assert len(art["invariants"]) == 16
    assert all(art["invariants"].values())
    states = art["states"]
    assert states["fetch_calls"] == 0
    assert states["mutation"] == {
        "decisions_unchanged": True,
        "provenance_unchanged": True,
        "geometry_unchanged": True,
    }
    assert states["bare_panel_html"] == ""
    assert states["rendered_variant_rows"] == states["n_variants"]

    probe = subprocess.run(
        ["node", "product/retrieval_provenance_probe.js", str(FIXTURE)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    assert probe.returncode == 0, probe.stdout + probe.stderr
    fresh = json.loads(probe.stdout)
    assert fresh["failed_invariants"] == []
    assert len(fresh["invariants"]) >= 16
    assert fresh["states"]["fetch_calls"] == 0
    assert fresh["states"]["bare_panel_html"] == ""

    page = subprocess.run(
        ["node", "product/verify_query_page.js", str(FIXTURE)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    assert page.returncode == 0, page.stdout + page.stderr
    assert "PASS 108 assertions" in page.stdout

    html = PAGE.read_text(encoding="utf-8")
    assert 'id="retrievalProvenance"' in html
    assert "renderRetrievalProvenance()" in html
    assert "marqueur de provenance de recherche, pas une qualification juridique" in html


def test_prior_cycle_deliverables_remain_green():
    # 52652268852 proximity explanation + 52660659612 neighbour counter cue
    probe = subprocess.run(
        ["node", "product/proximity_probe.js", str(FIXTURE)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    assert probe.returncode == 0, probe.stdout + probe.stderr
    fresh = json.loads(probe.stdout)
    assert fresh["failed_invariants"] == []
    assert fresh["invariants"].get("counter_neighbour_badge_accurate") is True
    assert fresh["states"]["fetch_calls"] == 0


def test_state_records_resume_and_preserves_fail_closed_posture():
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["owner_decision_required"] is False
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert int(st["current_cycle_run_id"]) >= int(RUN_ID)

    block = st["cycle_52671786533_operational_resume"]
    assert block["run_id"] == RUN_ID
    assert block["resumed_run_id"] == RESUMED_RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert block["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert block["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert block["mechanism"]["quantum_seconds"] == 2700
    assert block["mechanism"]["exit_code"] == 78
    assert block["adjudication"] == "UNADJUDICATED"
    assert block["audit_gate_written"] is False
    assert block["gate_verdict"] is None
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["changed_files"] == 15
    assert "52665430900" in json.dumps(block["preserved_deliverable"])
    assert "retrieval" in json.dumps(block["preserved_deliverable"]).lower()


def test_audit_readiness_profiles_resolve_for_resumed_and_resuming_run():
    from product import audit_readiness as ar

    prof = ar.select_profile(RESUMED_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 15
    assert prof["cycle_test"] == "product/tests/test_cycle_52671786533.py"
    assert prof["state_block"] == "cycle_52671786533_operational_resume"
    alias = ar.select_profile(RUN_ID)
    assert alias["resumed_run_id"] == RESUMED_RUN_ID
    # fail closed on an unknown run id
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover
        raise AssertionError("unknown run id must not inherit another profile")


def test_report_dossier_and_no_audit_namespace_written():
    report = REPORT.read_text(encoding="utf-8")
    for needle in ["52665430900", "52660659612", "WORK_QUANTUM_EXPIRED",
                   "LEX_WORK_QUANTUM_EXPIRED", "UNADJUDICATED",
                   "retrieval provenance", "PASS 108",
                   "human_gate_ready", "continue_recommended", "no gate"]:
        assert needle.lower() in report.lower(), needle
    if DOSSIER.exists():
        d = _load(DOSSIER)
        assert d["overall_status"] == "PASS"
        assert d["failed_checks"] == []
        assert d["skipped_checks"] == []
        assert d["run_id"] == RUN_ID
        assert d["resumed_run_id"] == RESUMED_RUN_ID
    for rid in (RESUMED_RUN_ID, RUN_ID):
        assert not (ROOT / f"results/audit/product/CYCLE_{rid}_GATE.json").exists()
        assert not (ROOT / f"reports/audit/product/CYCLE_{rid}.md").exists()
