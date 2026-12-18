"""Audit-ready pin for the operational resume of run 50390358850 (exec 50398075984).

Every number and posture claim in ``reports/product/CYCLE_50398075984.md`` is
re-derived here from committed artifacts only:

* the persisted producer snapshot ``fb981355`` (19-file committed delta over
  its predecessor 50385426712's ``c3d678e3``) and its public run/jobs
  diagnosis: the TEAM job's own "Run lane cycle" step died at
  ``LEX_WORK_QUANTUM_EXPIRED seconds=2700`` / exit 78 after 2705.0 s — a
  different failure class from its predecessor's audit-step death — so audit
  and integrate never ran, no gate exists, and the run is UNADJUDICATED;
* the correction of record for the snapshot's own dossier: it records
  ``overall_status=FAIL`` with ``mvp_core_tests`` 251 passed / 1 failed while
  its report claimed the suite green, and the instrument kept counts but no
  failing-test name — which is why ``check_mvp_tests`` now records
  ``failed_tests`` / ``error_tests`` and the coverage pin in
  ``test_core_lane_run_sweep`` is derived from the filesystem instead of a
  frozen integer;
* the fresh re-verification on this run's bytes: served slice PASS 10/10,
  70-bundle fixed-path content probe (0 verified+defective, 0 false rejects),
  abstention scan clean, and a fresh public run sweep (0 success again; the
  public run total itself moved 94 -> 37 between the two readings);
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

RUN_ID = "50398075984"          # executing (resume) run
RESUMED_RUN_ID = "50390358850"  # the persisted snapshot being resumed
PREDECESSOR_RUN_ID = "50385426712"

SNAPSHOT_HEAD = "fb981355dea027d95f0c29aa4b0bfadcc6929f32"
PREDECESSOR_HEAD = "c3d678e3a1d046bbde3f4e0a5b2bc3bd347b372b"

RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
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
    assert SNAPSHOT_HEAD.startswith("fb981355")
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert str(diag["run_id"]) == RESUMED_RUN_ID
    assert str(diag["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"].endswith(
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json")
    # The snapshot's 19-file committed delta over 50385426712 is measured
    # from git refs, not asserted from prose.
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 19
    # Nothing in the snapshot's own claim-bearing artifacts was rewritten.
    for rel in (
        "reports/product/CYCLE_50385426712.md",
        "results/product/counter_content_family/CYCLE_50390358850.json",
        "results/product/audit_readiness/CYCLE_50390358850_audit_readiness.json",
        "results/product/server_slice/50390358850/summary.json",
    ):
        assert (REPO_ROOT / rel).is_file(), rel


def test_quantum_expiry_is_observed_from_public_annotations() -> None:
    snap = _load(RAW)
    assert snap["run"]["conclusion"] == "failure"
    assert snap["logs_endpoint_status"] == 403          # job logs never read
    diag = _load(DIAG)
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert "LEX_WORK_QUANTUM_EXPIRED" in json.dumps(snap["annotations"])
    # The producer died before state validation / write scope ran, so those
    # steps are skipped while the always-run persist step still published the
    # tree — exactly the behaviour the classification encodes.
    team = next(j for j in snap["jobs"] if j.get("name") == "team")
    steps = {s.get("name"): s.get("conclusion") for s in team.get("steps", [])}
    assert steps.get("Run lane cycle") == "failure"
    assert steps.get("Persist team snapshot") == "success"
    assert orch["audit"]["gate_file_written"] is False
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accept"]["accept_commit"] is None


# ---------------------------------------------------------------------------
# 2. The snapshot dossier's failure is diagnosed, not repeated
# ---------------------------------------------------------------------------

def test_snapshot_dossier_failure_is_recorded_and_corrected() -> None:
    """The snapshot's dossier FAILed while its report claimed green.

    This is the validation failure of record for the persisted snapshot: the
    committed dossier says ``overall_status=FAIL`` / ``failed_checks ==
    ["mvp_core_tests"]`` at 251 passed and 1 failed, whereas
    ``reports/product/CYCLE_50390358850.md`` section 2.7 claims the full
    MVP set green.  The claim cannot be reproduced from the committed
    dossier, so this cycle publishes the correction instead of repeating it.
    """
    dossier = _load(SNAPSHOT_DOSSIER)
    assert dossier["overall_status"] == "FAIL"
    assert dossier["failed_checks"] == ["mvp_core_tests"]
    mvp = next(c for c in dossier["checks"] if c["id"] == "mvp_core_tests")
    assert mvp["status"] == "FAIL"
    assert mvp["detail"]["passed"] == 251
    assert mvp["detail"]["failed"] == 1
    assert mvp["detail"]["timed_out"] is False
    # The instrument kept counts only: no failing-test name was recorded, so
    # the identity of the failing test is NOT recoverable from the dossier's
    # own bytes.  That gap is the reason for the fix pinned below.
    assert "failed_tests" not in mvp["detail"]
    report = SNAPSHOT_REPORT.read_text(encoding="utf-8")
    # The claim under correction is the suite-green sentence; the report may
    # legitimately name the check id when it lists the dossier's checks.
    assert "Full `MVP_CORE_TESTS` (22 files) green" in report
    assert "251" not in report          # ...and never quotes the dossier's counts


def test_dossier_now_records_the_failing_test_names() -> None:
    """``check_mvp_tests`` must name failures, not only count them."""
    source = (REPO_ROOT / "product" / "audit_readiness.py").read_text(
        encoding="utf-8")
    assert "counts = parse_pytest_counts(text)" in source
    parsed = ar.parse_pytest_counts(
        "FAILED product/tests/test_example.py::test_x - assert 1 == 2\n"
        "1 failed, 251 passed, 28 warnings in 94.597s\n"
    )
    assert parsed["failed"] == 1
    assert parsed["passed"] == 251
    assert parsed["failed_tests"] == ["product/tests/test_example.py::test_x"]
    assert parsed["error_tests"] == []
    clean = ar.parse_pytest_counts("272 passed, 28 warnings in 100.38s\n")
    assert clean["failed"] == 0 and clean["failed_tests"] == []
    # A collect-time ERROR line is named too, because it fails the dossier
    # for a different reason than a test failure.
    err = ar.parse_pytest_counts(
        "ERROR product/tests/test_missing.py - file not found\n"
        "no tests ran\n"
    )
    assert err["error_tests"] == ["product/tests/test_missing.py"]


# ---------------------------------------------------------------------------
# 3. Fresh vertical slice / content re-verification on this run's bytes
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
    assert counts["rows_with_source_url"] == 100
    bundle = _load(SERVED_DIR / "served.bundle.json")
    prov = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    assert prov.get("content_filter") is not None
    assert prov.get("applied") is True
    assert prov.get("n_downgraded", 0) >= 1
    downgraded = prov.get("downgraded_ids") or []
    row = next(r for r in bundle["decisions"]
               if r.get("decision_id") == downgraded[0])
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced"] is True
    assert row["counter_evidence_unevidenced_reason"] == "no_intent_marker"


def test_fresh_content_probe_is_zero_defect_over_70_bundles() -> None:
    cf = _load(PROBE_FRESH)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 70
    assert totals["n_decisions"] == 7000
    assert totals["n_verified"] == 78
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"] is True
    assert SOUND_ROW in json.dumps(cf["confirmed_set"])
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
    # Historical pre-fix residue is preserved side by side, never rewritten.
    hist = cf["all_committed"]["totals"]
    assert hist["n_bundles"] >= 169
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44


def test_fresh_abstention_invariant_scan_has_no_post_filter_residue() -> None:
    art = _load(ABST_INV)
    assert art["schema"] == "product-abstention-invariant-scan/2"
    totals = art["totals"]
    # Population counts are pinned on the COMMITTED artifact bytes: the live
    # bundle population grows every cycle (167 -> 169 between the last two
    # cycles), and freezing a live count in a permanent test is the exact
    # defect class repaired in test_core_lane_run_sweep this cycle.
    assert totals["n_bundles_scanned"] == 169
    assert totals["n_post_filter_bundles"] == 70
    assert totals["n_post_filter_verified_defective"] == 0
    assert totals["n_post_filter_abstained_verified_defective"] == 0
    assert art["set_relations"]["abstention_violating_not_pinned"] == []
    assert art["post_filter_verified_defective"] == []
    assert art["pre_filter_residue"], "historical residue must stay disclosed"
    assert totals["n_abstained_sound_retained"] == 11
    assert any(SOUND_ROW in row for row in art["abstained_sound_retained"])
    # The instrument itself still runs clean on today's tree: a fresh scan
    # must produce the same INVARIANTS (empty violation/residue sets), while
    # population counts are allowed to have grown past the committed pin.
    from product import abstention_invariant_scan as ais
    fresh = ais.scan()
    assert fresh["post_filter_verified_defective"] == []
    assert fresh["set_relations"]["abstention_violating_not_pinned"] == []
    assert fresh["totals"]["n_post_filter_verified_defective"] == 0
    assert fresh["totals"]["n_bundles_scanned"] >= totals["n_bundles_scanned"]


# ---------------------------------------------------------------------------
# 4. The run sweep denominator, published side by side with the streak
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
    den = art["committed_snapshot_denominator"]
    assert den["committed_snapshots_classified"] == 50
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
    # The public run total is a moving surface: the committed sweep of record
    # read 94 runs at 21:5x and this cycle reads 37 from the same endpoint
    # 20 minutes later, with the identical oldest window and 0 successes in
    # both readings.  Both are published; neither is silently replaced.
    old = _load(OLD_SWEEP)
    assert old["api_population"]["total_count_reported"] == 94
    assert old["api_population"]["success_count"] == 0
    assert api["total_count_reported"] == 37
    assert (api["window"]["oldest_created_at"]
            == old["api_population"]["window"]["oldest_created_at"])
    assert art["finding"]["zero_success_in_recorded_population"] is True


# ---------------------------------------------------------------------------
# 5. Profile, report, state
# ---------------------------------------------------------------------------

def test_audit_readiness_profile_resolves_for_this_run() -> None:
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["delta_kind"] == "committed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 19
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
    # cycles legitimately advance current_cycle_run_id past this cycle's
    # executing run; only a regression below it is a defect
    assert str(state["current_cycle_run_id"]).isdigit()
    assert int(state["current_cycle_run_id"]) >= int(RUN_ID)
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
    report = REPORT.read_text(encoding="utf-8")
    for needle in ("50390358850", "LEX_WORK_QUANTUM_EXPIRED",
                   "human_gate_ready=false", "continue_recommended=true"):
        assert needle in report, needle


def test_producer_minted_no_auditor_namespace_path_or_gate() -> None:
    audit = REPO_ROOT / "results" / "audit" / "product"
    committed = sorted(
        p.name for p in audit.glob(f"CYCLE_{RUN_ID}*")) if audit.is_dir() else []
    assert committed == [], committed
    assert not (audit / f"CYCLE_{RUN_ID}_GATE.json").exists()
    rep = REPO_ROOT / "reports" / "audit" / "product"
    committed_rep = (sorted(p.name for p in rep.glob(f"CYCLE_{RUN_ID}*"))
                     if rep.is_dir() else [])
    assert committed_rep == [], committed_rep
    # Re-classify the raw snapshot offline: the classification this report
    # quotes must be the instrument's, not a narrative.
    rec = asd.classify(_load(RAW))
    assert rec["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert rec["mechanism"]["quantum_seconds"] == 2700
    assert rec["mechanism"]["exit_code"] == 78
