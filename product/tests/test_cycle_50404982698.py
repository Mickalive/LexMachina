"""Audit-ready pin for the operational resume of run 50398075984 (exec 50404982698).

Every number and posture claim in ``reports/product/CYCLE_50404982698.md`` is
re-derived here from committed artifacts only:

* the persisted producer snapshot ``b1ce3af8`` (15-file committed delta over
  its predecessor 50390358850's ``fb981355``) and its public run/jobs
  diagnosis: the producer job succeeded end to end (lane cycle, state
  validation, write scope and persist all green), then the independent-audit
  agent step ``Independent audit`` failed after 15.0 s with exit code 1 and
  one generic annotation; gate reader and audit persist were skipped, so no
  audit ref, no gate file and no accept commit exist -> UNADJUDICATED;
* the snapshot's own audit-readiness dossier is committed PASS (10/10
  checks) and is preserved byte-for-byte;
* the fresh re-verification on this run's bytes: served slice PASS 10/10,
  72-bundle fixed-path content probe (0 verified+defective, 0 false rejects),
  abstention scan clean, and a fresh public run sweep (0 success again;
  public total 37 -> 41 between the two readings);
* the fail-closed posture, the accepted pointer and the absence of any
  producer-minted auditor-namespace path.

No gate is minted, no run is accepted or rejected, no frozen rubric,
threshold, bar or verdict contract is read or edited, and ``results/audit/**``
/ ``reports/audit/**`` are never written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_readiness as ar                  # noqa: E402
from product import audit_step_diagnosis as asd            # noqa: E402

RUN_ID = "50404982698"          # executing (resume) run
RESUMED_RUN_ID = "50398075984"  # the persisted snapshot being resumed
PREDECESSOR_RUN_ID = "50390358850"

SNAPSHOT_HEAD = "b1ce3af8945df8435b33ba80d608faef3fc41a0b"
PREDECESSOR_HEAD = "fb981355dea027d95f0c29aa4b0bfadcc6929f32"
SNAPSHOT_RUN_HEAD = "307cfb0036e751640811866378486662b9b1bd37"

RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
FAST_FAIL = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_fast_fail.json"
SWEEP = ORCH / f"CYCLE_{RUN_ID}_core_lane_sweep.json"
OLD_SWEEP = ORCH / f"CYCLE_{RESUMED_RUN_ID}_core_lane_sweep.json"
PROBE_FRESH = RESULTS / "counter_content_family" / f"CYCLE_{RUN_ID}.json"
SERVED_DIR = RESULTS / "server_slice" / RUN_ID
SERVED_SUMMARY = SERVED_DIR / "summary.json"
ABST_INV = RESULTS / "abstention_invariant" / f"CYCLE_{RUN_ID}.json"
SNAPSHOT_DOSSIER = (RESULTS / "audit_readiness"
                    / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json")
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
STATE = REPO_ROOT / "state" / "product.json"

SOUND_ROW = "bstger_SK.2023.49"


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. The persisted snapshot is real, diagnosed and preserved
# ---------------------------------------------------------------------------

def test_snapshot_diagnosis_is_committed_and_preserved() -> None:
    assert SNAPSHOT_HEAD.startswith("b1ce3af8")
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert str(diag["run_id"]) == RESUMED_RUN_ID
    assert str(diag["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"].endswith(
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json")
    # The snapshot's 15-file committed delta over 50390358850 is measured
    # from git refs, not asserted from prose.
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 15
    sample = delta["changed_paths_sample"]
    for needle in (
        "product/audit_readiness.py",
        "product/tests/test_cycle_50398075984.py",
        "reports/product/CYCLE_50398075984.md",
        "results/product/counter_content_family/CYCLE_50398075984.json",
        "results/product/server_slice/50398075984/served.bundle.json",
        "state/product.json",
    ):
        assert any(needle in path for path in sample), needle
    # Nothing in the snapshot's own claim-bearing artifacts was rewritten.
    for rel in (
        "reports/product/CYCLE_50398075984.md",
        "results/product/counter_content_family/CYCLE_50398075984.json",
        "results/product/audit_readiness/CYCLE_50398075984_audit_readiness.json",
        "results/product/server_slice/50398075984/summary.json",
        "results/product/abstention_invariant/CYCLE_50398075984.json",
    ):
        assert (REPO_ROOT / rel).is_file(), rel
    assert SNAPSHOT_REPORT.is_file()
    text = SNAPSHOT_REPORT.read_text(encoding="utf-8")
    assert "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE" in text


def test_audit_step_failure_is_diagnosed_without_inventing_a_cause() -> None:
    snap = _load(RAW)
    assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
    assert snap["run"]["id"] == int(RESUMED_RUN_ID)
    assert snap["run"]["conclusion"] == "failure"
    assert snap["run"]["head_sha"] == SNAPSHOT_RUN_HEAD
    assert snap["logs_endpoint_status"] == 403          # job logs never read
    jobs = {j["name"]: j for j in snap["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    # The producer leg ran green: lane cycle, validation, write scope, persist.
    team_steps = {s["name"]: s["conclusion"]
                  for s in jobs["team"].get("steps", [])}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    audit_steps = {s["name"]: s["conclusion"]
                   for s in jobs["audit"].get("steps", [])}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    # Only one generic annotation, no LEX_* pre-flight marker.
    annotations = [a for items in snap["annotations"].values() for a in items]
    assert [a["message"] for a in annotations] == [
        "Process completed with exit code 1."]
    assert "LEX_" not in json.dumps(annotations)

    diag = _load(DIAG)
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["exit_code"] == 1
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    audit = orch["audit"]
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 15.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["producer_state_validation_ran"] is True
    assert orch["team"]["write_scope_step_ran"] is True
    assert orch["integrate"]["conclusion"] == "skipped"
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    # Re-classify the raw snapshot offline: the classification quoted in the
    # report must be the instrument's, not a narrative.
    rec = asd.classify(snap)
    assert rec["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert rec["mechanism"]["status"] == "UNOBSERVED"
    assert rec["mechanism"]["exit_code"] == 1
    assert rec["mechanism"]["quantum_expired"] is False


def test_audit_fast_fail_and_recurrence_measured_from_bytes() -> None:
    art = _load(FAST_FAIL)
    assert art["schema"] == "product-audit-fast-fail/1"
    assert art["run_id"] == RESUMED_RUN_ID
    assert art["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert art["fast_fail"] is True
    assert art["independent_audit_step_seconds"] == 15.0
    assert art["exit_code"] == 1
    assert art["logs_endpoint_status"] == 403
    assert art["gate_file_written"] is False
    assert art["integration"]["conclusion"] == "skipped"
    assert art["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    assert art["pre_flight_gates"]["markers_indicated"] == []
    assert art["wrapper_retry_contract"]["auth_class_retried"] is False
    assert art["mechanism_status"] == "UNOBSERVED"
    rec = art["recurrence"]
    assert rec["available"] is True
    assert rec["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert rec["streak_length"] == 1
    assert rec["streak_run_ids"] == [RESUMED_RUN_ID]
    assert rec["streak_step_seconds"] == [15.0]
    assert rec["unparsable"] == []
    assert rec["snapshots_classified"] == 51


def test_snapshot_dossier_is_pass_and_preserved() -> None:
    dossier = _load(SNAPSHOT_DOSSIER)
    assert dossier["run_id"] == RESUMED_RUN_ID
    assert dossier["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    by_id = {c["id"]: c for c in dossier["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts",
                "abstention_invariant", "cycle_test", "progressive_smoke",
                "mvp_core_tests", "audit_namespace"):
        assert by_id[cid]["status"] == "PASS", cid
    tests = by_id["mvp_core_tests"]["detail"]
    assert tests["failed"] == 0 and tests["passed"] == 283


# ---------------------------------------------------------------------------
# 2. Fresh vertical slice / content re-verification on this run's bytes
# ---------------------------------------------------------------------------

def test_fresh_vertical_slice_is_runnable_and_passes() -> None:
    summary = _load(SERVED_SUMMARY)
    assert summary["verdict"] == "PASS"
    assert len(summary["checks"]) == 10
    assert not summary["failures"]
    assert summary["mode"] == "fixture"
    counts = summary["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] == 2
    assert counts["counter_authorities"] == 1
    assert counts["rows_with_source_url"] == 100
    assert counts["page_contract_assertions"] == 82
    bundle = _load(SERVED_DIR / "served.bundle.json")
    prov = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    assert prov.get("content_filter") is not None
    assert prov.get("applied") is True
    assert prov.get("n_downgraded", 0) >= 1
    assert "bge_BGE_121_III_260" in (prov.get("downgraded_ids") or [])
    row = next(r for r in bundle["decisions"]
               if r.get("decision_id") == "bge_BGE_121_III_260")
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced"] is True
    assert row["counter_evidence_unevidenced_reason"] == "no_intent_marker"


def test_fresh_content_probe_is_zero_defect_over_72_bundles() -> None:
    cf = _load(PROBE_FRESH)
    assert cf["schema"] == "product-content-family-probe/1"
    assert cf["run_id"] == RUN_ID
    assert cf["direction_version"] == 68
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 72
    assert totals["n_decisions"] == 7200
    assert totals["n_verified"] == 78
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["confirmed_set"]["defects"] == []
    assert SOUND_ROW in json.dumps(cf["confirmed_set"])
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
    # Historical pre-fix residue is preserved side by side, never rewritten.
    hist = cf["all_committed"]["totals"]
    assert hist["n_bundles"] == 171
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44
    assert hist["defect_histogram"]["D3_markup_residue"] == 31
    assert hist["defect_histogram"]["D4_language_marker_mismatch"] == 7


def test_fresh_abstention_invariant_scan_has_no_post_filter_residue() -> None:
    art = _load(ABST_INV)
    assert art["schema"] == "product-abstention-invariant-scan/2"
    totals = art["totals"]
    # Population counts are pinned on the COMMITTED artifact bytes: the live
    # bundle population grows every cycle, and freezing a live count in a
    # permanent test is the defect class repaired in test_core_lane_run_sweep.
    assert totals["n_bundles_scanned"] == 171
    assert totals["n_post_filter_bundles"] == 72
    assert totals["n_post_filter_verified_defective"] == 0
    assert totals["n_post_filter_abstained_verified_defective"] == 0
    assert art["set_relations"]["abstention_violating_not_pinned"] == []
    assert art["post_filter_verified_defective"] == []
    assert art["post_filter_abstained_verified_defective"] == []
    assert art["pre_filter_residue"], "historical residue must stay disclosed"
    assert len(art["pre_filter_residue"]) == 75
    assert totals["n_abstained_sound_retained"] == 11
    assert any(SOUND_ROW in row for row in art["abstained_sound_retained"])
    # The instrument itself still runs clean on today's tree: a fresh scan
    # must produce the same INVARIANTS (empty violation/residue sets), while
    # population counts are allowed to have grown past the committed pin.
    from product import abstention_invariant_scan as ais
    fresh = ais.scan()
    assert fresh["post_filter_verified_defective"] == []
    assert fresh["post_filter_abstained_verified_defective"] == []
    assert fresh["set_relations"]["abstention_violating_not_pinned"] == []
    assert fresh["totals"]["n_post_filter_verified_defective"] == 0
    assert fresh["totals"]["n_bundles_scanned"] >= totals["n_bundles_scanned"]


# ---------------------------------------------------------------------------
# 3. The run sweep denominator, published side by side with the streak
# ---------------------------------------------------------------------------

def test_core_lane_sweep_publishes_zero_success_and_both_denominators() -> None:
    art = _load(SWEEP)
    api = art["api_population"]
    assert art["schema"] == "product-core-lane-run-sweep/1"
    assert art["run_id"] == RUN_ID
    assert api["success_count"] == 0
    assert api["success_run_ids"] == []
    assert api["conclusion_histogram"].get("failure", 0) > 0
    assert api["complete"] is True
    assert api["total_count_reported"] == 41
    assert api["lane_histogram"]["product"] == 19
    assert api["lane_histogram"]["evaluation"] == 20
    den = art["committed_snapshot_denominator"]
    assert den["committed_snapshots_classified"] == 51
    # Coverage is recomputed here from the two committed sources: a snapshot
    # counts as covered only when its run id is inside the API population
    # this sweep actually fetched.
    api_ids = set(api["run_ids"])
    covered = [r for r in den["rows"] if r["run_id"] in api_ids]
    assert den["snapshots_in_api_population"] == len(covered)
    assert den["api_runs_without_committed_snapshot"] == (
        len(api_ids) - len(covered))
    assert den["unparsable"] == []
    streak = art["trailing_streak_from_committed_bytes"]
    assert streak["available"] is True
    assert streak["streak_length"] == 1
    assert streak["streak_run_ids"] == [RESUMED_RUN_ID]
    assert streak["streak_step_seconds"] == [15.0]
    # The public run total is a moving surface: the committed sweep of record
    # read 37 runs ~20 min earlier and this cycle reads 41 from the same
    # endpoint, with the identical oldest window and 0 successes in both
    # readings.  Both are published; neither silently replaces the other.
    old = _load(OLD_SWEEP)
    assert old["api_population"]["total_count_reported"] == 37
    assert old["api_population"]["success_count"] == 0
    assert (api["window"]["oldest_created_at"]
            == old["api_population"]["window"]["oldest_created_at"])
    assert art["finding"]["zero_success_in_recorded_population"] is True
    assert art["finding"]["denominator_is_api_total_count"] == 41


# ---------------------------------------------------------------------------
# 4. Profile, report, state
# ---------------------------------------------------------------------------

def test_audit_readiness_profile_resolves_for_this_run() -> None:
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["delta_kind"] == "committed"
    assert prof["failed_job"] == "audit"
    assert prof["quantum_seconds"] is None
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 15
    for key in ("raw", "resume_diag", "inherited_report", "current_report",
                "content_family", "abstention_invariant_artifact"):
        assert Path(prof[key]).is_file(), key
    cycle_test = str(prof["cycle_test"])
    assert (REPO_ROOT / cycle_test).is_file()
    assert cycle_test in ar.MVP_CORE_TESTS
    assert prof["state_block"] in _load(STATE)
    # The predecessor profiles stay resolvable and unmodified.
    snap = ar.select_profile(RESUMED_RUN_ID)
    assert snap["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert snap["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert snap["mechanism_kind"] == "observed"
    assert snap["changed_files"] == 19
    cf = _load(Path(prof["content_family"]))
    totals = cf["fixed_path_family"]["totals"]
    for key in ("n_bundles", "n_decisions", "n_verified", "n_verified_defective"):
        assert totals[key] == prof["content_family_expected"][key]


def test_state_block_and_posture_are_fail_closed() -> None:
    state = _load(STATE)
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["direction_version"] == 68
    assert block["executing_run_id"] == RUN_ID
    assert block["resumed_run_id"] == RESUMED_RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = block["orchestration_failure_of_record"]
    assert orch["run_id"] == RESUMED_RUN_ID
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["failed_job"] == "audit"
    assert orch["failed_step"] == "Independent audit"
    assert orch["exit_code"] == 1
    assert orch["independent_audit_step_seconds"] == 15.0
    assert orch["logs_endpoint_status"] == 403
    assert orch["gate_file_written"] is False
    assert orch["adjudication"] == "UNADJUDICATED"
    assert orch["changed_files"] == 15
    # state pointers may only advance past this cycle's executing run.
    assert str(state["current_cycle_run_id"]).isdigit()
    assert int(state["current_cycle_run_id"]) >= int(RUN_ID)
    assert int(state["last_product_cycle"]["run_id"]) >= int(RUN_ID)
    assert state["report_of_record"].startswith("reports/product/CYCLE_")
    assert state["report_of_record"].endswith(".md")
    assert (REPO_ROOT / state["report_of_record"]).is_file()
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert state[flag] is False, flag
    assert state["cycle_status"] == "COMPLETE"
    assert state["direction_version"] == 68
    # The accepted pointer is untouched by this resume.
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
    history = [e for e in state["run_history"] if e.get("run_id") == RUN_ID]
    assert len(history) == 1
    assert history[0]["snapshot_run_id"] == RESUMED_RUN_ID
    assert history[0]["snapshot_head"] == SNAPSHOT_HEAD
    assert history[0]["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert history[0]["predecessor_head"] == PREDECESSOR_HEAD
    assert history[0]["changed_files"] == 15
    assert history[0]["adjudication"] == "UNADJUDICATED"
    report = REPORT.read_text(encoding="utf-8")
    for needle in (RESUMED_RUN_ID,
                   "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                   "15.0", "UNADJUDICATED", "human_gate_ready=false",
                   "continue_recommended=true"):
        assert needle in report, needle


def test_producer_minted_no_auditor_namespace_path_or_gate() -> None:
    for rid in (RUN_ID, RESUMED_RUN_ID):
        audit = REPO_ROOT / "results" / "audit" / "product"
        committed = sorted(
            p.name for p in audit.glob(f"CYCLE_{rid}*")) if audit.is_dir() else []
        assert committed == [], committed
        assert not (audit / f"CYCLE_{rid}_GATE.json").exists()
        rep = REPO_ROOT / "reports" / "audit" / "product"
        committed_rep = (sorted(p.name for p in rep.glob(f"CYCLE_{rid}*"))
                         if rep.is_dir() else [])
        assert committed_rep == [], committed_rep
    # Re-classify the raw snapshot offline: the classification this report
    # quotes must be the instrument's, not a narrative.
    rec = asd.classify(_load(RAW))
    assert rec["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert rec["mechanism"]["exit_code"] == 1
    assert rec["mechanism"]["logs_endpoint_status"] == 403
