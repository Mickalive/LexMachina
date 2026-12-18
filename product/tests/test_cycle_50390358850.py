"""Audit-ready pin for the operational resume of run 50385426712 (exec 50390358850).

Every number and posture claim in ``reports/product/CYCLE_50390358850.md`` is
re-derived here from committed artifacts only:

* the persisted producer snapshot ``c3d678e3`` (18-file committed delta over
  its predecessor 50383070599's ``8dfd84cc``) and its public run/jobs
  diagnosis (producer job green end to end, audit job's "Independent audit"
  step died after 16.0 s with exit code 1, no gate, UNADJUDICATED /
  UNOBSERVED);
* the audit-step signature computed for that run: exit 1 is reachable only
  through the wrapper's final fall-through, no ``LEX_*`` branch is annotated,
  and the slot model is recomputed from the run's own workflow/head bytes;
* the NEW public-API core-lane run sweep: 94 recorded runs, 0 success, with
  the committed-snapshot streak published beside it rather than merged;
* the v68 rejection/incumbent deliverable re-verified on fresh bytes: a fresh
  served slice (PASS 10/10) and a fresh 68-bundle fixed-path content probe
  (0 verified+defective rows, 0 false rejects, sound row still verified);
* the fresh abstention-invariant scan, the audit-readiness profiles, the
  fail-closed posture and the accepted pointer.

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

RUN_ID = "50390358850"          # executing (resume) run
RESUMED_RUN_ID = "50385426712"  # the persisted snapshot being resumed
PREDECESSOR_RUN_ID = "50383070599"

SNAPSHOT_HEAD = "c3d678e3a1d046bbde3f4e0a5b2bc3bd347b372b"
PREDECESSOR_HEAD = "8dfd84cc74415cdaac262995c400399e1d0f0058"
RUN_HEAD_SHA = "b316dfbbe3810f6d2efe86c9783bc2e74582e920"

RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
FAST = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_fast_fail.json"
SIG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_step_signature.json"
SWEEP = ORCH / f"CYCLE_{RUN_ID}_core_lane_sweep.json"
PROBE_FRESH = RESULTS / "counter_content_family" / f"CYCLE_{RUN_ID}.json"
SERVED_DIR = RESULTS / "server_slice" / RUN_ID
SERVED_SUMMARY = SERVED_DIR / "summary.json"
SERVED_BUNDLE = SERVED_DIR / "served.bundle.json"
ABST_INV = RESULTS / "abstention_invariant" / f"CYCLE_{RUN_ID}.json"
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
STATE = REPO_ROOT / "state" / "product.json"

SOUND_ROW = "bstger_SK.2023.49"


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. The persisted snapshot is real, complete and preserved
# ---------------------------------------------------------------------------

def test_snapshot_diagnosis_is_committed_and_preserved() -> None:
    assert SNAPSHOT_HEAD.startswith("c3d678e3")
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert str(diag["run_id"]) == RESUMED_RUN_ID
    assert str(diag["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] == (
        "results/product/orchestration/"
        f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
    )
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 18
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_ref"] == (
        f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team"
    )
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    for needle in (
        "product/audit_readiness.py",
        "product/tests/test_cycle_50385426712.py",
        "reports/product/CYCLE_50385426712.md",
        "results/product/server_slice/50385426712/served.bundle.json",
        "state/product.json",
    ):
        assert needle in sample, needle
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["audit"]["gate_file_present"] is False
    assert SNAPSHOT_REPORT.is_file()
    assert "- Direction version: 68" in SNAPSHOT_REPORT.read_text(encoding="utf-8")


def test_audit_step_failure_reproduces_from_the_raw_snapshot() -> None:
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == RUN_HEAD_SHA
    assert raw["logs_endpoint_status"] == 403

    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "success"
    assert steps["Validate active MVP producer state"]["conclusion"] == "success"
    assert steps["Enforce lane write scope"]["conclusion"] == "success"
    assert steps["Persist team snapshot"]["conclusion"] == "success"

    assert jobs["audit"]["conclusion"] == "failure"
    astep = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert astep["Independent audit"]["conclusion"] == "failure"
    assert astep["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert astep["Persist audit snapshot"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"

    messages = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert messages == ["Process completed with exit code 1."]
    assert not any("LEX_" in m for m in messages)

    # The classification is re-derived from the bytes, not copied from prose.
    rec = asd.classify(raw)
    assert rec["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert (rec["audit"] or {}).get("independent_audit_step_seconds") == 16.0
    assert (rec["mechanism"] or {}).get("status") == "UNOBSERVED"


def test_fast_fail_streak_is_measured_over_committed_snapshots() -> None:
    fast = _load(FAST)
    assert fast["run_id"] == RESUMED_RUN_ID
    assert fast["fast_fail"] is True
    assert fast["recurrence"]["streak_length"] == 2
    assert fast["recurrence"]["streak_run_ids"] == [
        "50383070599", "50385426712"]
    assert fast["recurrence"]["streak_step_seconds"] == [17.0, 16.0]
    assert fast["wrapper_retry_contract"]["auth_class_retried"] is False
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False


# ---------------------------------------------------------------------------
# 2. The audit-step signature: computed from bytes, inference-labelled
# ---------------------------------------------------------------------------

def test_audit_step_signature_narrowed_the_exit_path() -> None:
    sig = _load(SIG)
    assert sig["schema"] == "product-audit-step-signature/1"
    assert sig["run_id"] == RESUMED_RUN_ID
    assert sig["raw_snapshot"].endswith(
        f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json")

    wrapper = sig["wrapper_at_run_head"]
    assert wrapper["available"] is True
    assert wrapper["source"] == f"{RUN_HEAD_SHA}:.github/scripts/run-ox-with-retry.sh"
    assert wrapper["exit_1_has_annotation"] is False
    assert wrapper["fallthrough"]["line"] == 248
    assert "without transient/auth signature" in wrapper["fallthrough"]["text"]
    # Every other annotated exit is present, so the observed single generic
    # annotation rules those branches out rather than merely not showing them.
    exit_codes = sorted({e["exit_code"] for e in wrapper["exit_paths"]})
    assert exit_codes == [0, 75, 76, 78]

    contract = sig["workflow_slot_contract"]
    assert contract["available"] is True
    assert contract["team_step_exports_slot"] is True
    assert contract["audit_step_exports_slot"] is False
    assert contract["team_slot_key"] == f"core:product:v68:{RESUMED_RUN_ID}"
    assert contract["audit_slot_key"] == RESUMED_RUN_ID

    # Both jobs of this run hashed to the same pool index, so "the audit job
    # picked a different model than the green team job" is NOT the explanation
    # for this run; the model is named rather than guessed.
    for label in ("audit_job_key", "team_job_key"):
        sel = sig["slot_selections"][label]
        assert sel["index"] == 3
        assert sel["model"] == "opencode/deepseek-v4.1-flash-free"
    assert sig["formula_validation"]["status"] == "REPRODUCED"

    match = sig["duration_match"]
    assert match["this_run_ci_step_seconds"] == 16.0
    assert match["prior_run_ci_step_seconds"] == 17.0
    assert match["local_reproduction_seconds"] == 16.0

    cross = sig["committed_reproduction_cross_check"]
    assert cross["ci_job_logs_read"] is False
    assert cross["ci_logs_endpoint_status"] == 403
    quota = cross["quota_error_against_wrapper_patterns"]
    assert quota["NETWORK_RE"]["matched"] is False
    assert quota["AUTH_RE"]["matched"] is False
    assert quota["would_retry"] is False
    assert "Free usage limit reached" in cross["quota_error_line"]

    assert sig["inference"]["kind"] == "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION"
    assert "the CI error line itself" in " ".join(sig["inference"]["not_observed"])
    ceiling = sig["claim_ceiling"]
    assert "ORCHESTRATION SIGNATURE EVIDENCE ONLY" in ceiling
    assert "makes no product, acceptance, gate or serve claim" in ceiling


# ---------------------------------------------------------------------------
# 3. The denominator: public-API sweep beside the committed streak
# ---------------------------------------------------------------------------

def test_core_lane_sweep_publishes_denominator_and_streak_side_by_side() -> None:
    art = _load(SWEEP)
    assert art["schema"] == "product-core-lane-run-sweep/1"
    assert art["run_id"] == RUN_ID
    api = art["api_population"]
    assert api["total_count_reported"] == 94
    assert api["complete"] is True
    assert api["success_count"] == 0
    assert api["conclusion_histogram"] == {"None": 4, "failure": 90}
    denom = art["committed_snapshot_denominator"]
    assert denom["committed_snapshots_classified"] == 49
    streak = art["trailing_streak_from_committed_bytes"]
    assert streak["streak_length"] == 2
    assert streak["streak_run_ids"] == ["50383070599", "50385426712"]
    finding = art["finding"]
    assert finding["zero_success_in_recorded_population"] is True
    assert finding["denominator_is_api_total_count"] == 94
    assert "lower bound" in finding["note"]
    # The sweep never merges the two denominators and never claims a cause.
    assert "no failure mechanism is asserted" in art["claim_ceiling"]
    assert "no gate is minted" in art["claim_ceiling"]


# ---------------------------------------------------------------------------
# 4. The lane deliverable re-verified on fresh bytes
# ---------------------------------------------------------------------------

def test_fresh_vertical_slice_is_runnable_and_passes() -> None:
    summary = _load(SERVED_SUMMARY)
    assert summary["artifact_dir"] == f"results/product/server_slice/{RUN_ID}"
    assert summary["verdict"] == "PASS"
    assert len(summary["checks"]) == 10
    assert {c["status"] for c in summary["checks"]} == {"PASS"}
    counts = summary["counts"]
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["n_cited"] == 2
    assert counts["rows_with_source_url"] == 100
    assert counts["page_contract_assertions"] == 82
    assert summary["timing_s"]["total_s"] < 10.0
    for name in ("first_page.bundle.json", "served.bundle.json"):
        assert (SERVED_DIR / name).is_file()
    served = _load(SERVED_BUNDLE)
    prov = (served.get("provenance") or {}).get("counter_evidence_span") or {}
    assert prov.get("content_filter") is not None
    # The accepted defective incumbent is still downgraded on the served page.
    assert prov.get("downgraded_ids") == ["bge_BGE_121_III_260"]
    row = next(r for r in served["decisions"]
               if r["decision_id"] == "bge_BGE_121_III_260")
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced"] is True
    assert row["counter_evidence_unevidenced_reason"] == "no_intent_marker"
    # The first-page counter-honesty fix still holds: only status-bearing rows
    # ship a counter status (2 cited + 1 candidate-limiting).
    assert sum(1 for r in served["decisions"]
               if r.get("counter_status") != "none") == counts[
        "counter_status_bearing_rows"]


def test_fresh_content_probe_is_zero_defect_over_68_bundles() -> None:
    fresh = _load(PROBE_FRESH)
    assert str(fresh["run_id"]) == RUN_ID
    totals = fresh["fixed_path_family"]["totals"]
    assert totals == {
        "n_bundles": 68,
        "n_decisions": 6800,
        "n_verified": 78,
        "n_verified_defective": 0,
        "defect_histogram": {
            "D1_empty_evidence": 0,
            "D2_letterhead_zone": 0,
            "D3_markup_residue": 0,
            "D4_language_marker_mismatch": 0,
        },
    }
    assert fresh["false_reject_count"] == 0
    confirmed = fresh["confirmed_set"]
    assert confirmed["decision_id"] == SOUND_ROW
    assert confirmed["still_verified"] is True
    assert confirmed["defects"] == []
    assert fresh["ordered_work_2_success_rule"]["met"] is True
    assert fresh["ordered_work_2_full_success_rule"]["met"] is True
    # The historical pre-filter population stays disclosed, never rewritten.
    hist = fresh["all_committed"]["totals"]
    assert hist["n_bundles"] == 167
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44


def test_fresh_abstention_invariant_scan_has_no_post_filter_residue() -> None:
    art = _load(ABST_INV)
    assert art["schema"] == "product-abstention-invariant-scan/2"
    assert art["post_filter_verified_defective"] == []
    assert art["post_filter_abstained_verified_defective"] == []
    assert art["pre_filter_residue"], "historical residue must stay disclosed"
    assert any(SOUND_ROW in row for row in art["abstained_sound_retained"])


# ---------------------------------------------------------------------------
# 5. Audit-readiness profiles: this run's added, the snapshot's preserved
# ---------------------------------------------------------------------------

def test_audit_readiness_profiles_resolve_for_both_runs() -> None:
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["delta_kind"] == "committed"
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 18
    for key in ("raw", "resume_diag", "inherited_report", "current_report",
                "content_family", "abstention_invariant_artifact"):
        assert Path(prof[key]).is_file(), key
    cycle_test = str(prof["cycle_test"])
    assert (REPO_ROOT / cycle_test).is_file()
    assert cycle_test in ar.MVP_CORE_TESTS
    assert prof["state_block"] in _load(STATE)

    # The snapshot's own profile is preserved rather than re-pointed here.
    snap = ar.select_profile(RESUMED_RUN_ID)
    assert snap["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert str(snap["current_report"]).endswith(
        f"CYCLE_{RESUMED_RUN_ID}.md")
    assert ar.select_profile(PREDECESSOR_RUN_ID) == snap

    # The profile's expected numbers are exactly the fresh artifact's totals.
    cf = _load(Path(prof["content_family"]))
    totals = cf["fixed_path_family"]["totals"]
    for key in ("n_bundles", "n_decisions", "n_verified", "n_verified_defective"):
        assert totals[key] == prof["content_family_expected"][key]
    assert cf["false_reject_count"] == prof["content_family_expected"][
        "false_reject_count"
    ]


# ---------------------------------------------------------------------------
# 6. Posture and write scope
# ---------------------------------------------------------------------------

def test_state_block_and_posture_are_fail_closed() -> None:
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st.get("owner_decision_required") in (False, None)
    # The pointer may only ADVANCE past this cycle: it is never rewound onto a
    # superseded run, and whatever report it names must exist on disk.  (This
    # test originally pinned ``== 50390358850``, which broke every successor
    # cycle's suite; repaired by cycle 50398075984 to the advancing form the
    # earlier cycle tests already use.)
    assert str(st["current_cycle_run_id"]).isdigit()
    assert int(st["current_cycle_run_id"]) >= int(RUN_ID)
    assert st["report_of_record"].startswith("reports/product/CYCLE_")
    assert st["report_of_record"].endswith(".md")
    assert (REPO_ROOT / st["report_of_record"]).is_file()
    block = st["cycle_50390358850_operational_resume"]
    assert str(block["run_id"]) == RESUMED_RUN_ID
    assert str(block["executing_run_id"]) == RUN_ID
    assert str(block["resumed_run_id"]) == RESUMED_RUN_ID
    assert str(block["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    assert block["direction_version"] == 68
    # Every prior block and the accepted pointer stay in place.
    for key in ("cycle_50385426712_operational_resume",
                "cycle_50383070599_operational_resume",
                "cycle_50375857769_operational_resume"):
        assert key in st, key
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    )
    assert REPORT.is_file()
    assert "- Direction version: 68" in REPORT.read_text(encoding="utf-8")


def test_producer_minted_no_auditor_namespace_path_or_gate() -> None:
    for rid in (PREDECESSOR_RUN_ID, RESUMED_RUN_ID, RUN_ID):
        assert not (REPO_ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{rid}_GATE.json").exists()
        assert not (REPO_ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{rid}.md").exists()
