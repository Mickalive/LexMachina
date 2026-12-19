"""Audit-ready pin for the operational resume of run 50383070599 (exec 50385426712).

Every number and posture claim in ``reports/product/CYCLE_50385426712.md`` is
re-derived here from committed artifacts only:

* the persisted producer snapshot ``8dfd84cc`` (13-file committed delta over
  its predecessor 50382172727's ``17bb3463``) and its public run/jobs diagnosis
  (producer job green end to end, audit job's "Independent audit" step died
  after 17.0 s with exit code 1, no gate, UNADJUDICATED / UNOBSERVED);
* the new audit-readiness profile for the snapshot (the prior cycle's report
  recorded that none existed) resolves for both the exec and the resumed run;
* the v68 rejection/incumbent deliverable re-verified on fresh bytes: a fresh
  served slice (PASS 10/10, content-filtered, downgrades ``bge_BGE_121_III_260``)
  and a fresh 66-bundle fixed-path content probe (0 verified+defective rows,
  0 false rejects, four named defective rows still downgraded, the sound
  ``bstger_SK.2023.49`` row still verified), while the snapshot's own claim
  artifacts remain byte-for-byte populated with their original numbers;
* the fresh abstention-invariant scan reconciles with its committed artifact;
* the v68 item-(2) precondition P1/P2 still hold on the current tree;
* the fail-closed posture, the accepted pointer and the state block.

No gate is minted, no run is accepted or rejected, no frozen rubric, threshold,
bar or verdict contract is read or edited, and ``results/audit/**`` /
``reports/audit/**`` are never written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import abstention_invariant_scan as ais       # noqa: E402
from product import audit_readiness as ar                  # noqa: E402
from product import audit_step_diagnosis as asd            # noqa: E402
from product import content_family_probe as cfp            # noqa: E402
from product import v68_item2_precondition as pre          # noqa: E402

RUN_ID = "50385426712"          # executing (resume) run
RESUMED_RUN_ID = "50383070599"  # the persisted snapshot being resumed
PREDECESSOR_RUN_ID = "50382172727"

SNAPSHOT_HEAD = "8dfd84cc74415cdaac262995c400399e1d0f0058"
PREDECESSOR_HEAD = "17bb34639e30a0c88fe03215f03972471d73cc49"

PRODUCT = REPO_ROOT / "product"
RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
FAST = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_fast_fail.json"
PROBE_FRESH = (RESULTS / "counter_content_family"
               / f"CYCLE_{RUN_ID}.json")
PROBE_SNAPSHOT = (RESULTS / "counter_content_family"
                  / f"CYCLE_{RESUMED_RUN_ID}.json")
SERVED_DIR = RESULTS / "server_slice" / RUN_ID
SERVED_SUMMARY = SERVED_DIR / "summary.json"
SERVED_BUNDLE = SERVED_DIR / "served.bundle.json"
SERVED_FIRST = SERVED_DIR / "first_page.bundle.json"
PRECOND_FRESH = (RESULTS / "v68_item2_precondition"
                 / f"CYCLE_{RUN_ID}.json")
PRECOND_SNAPSHOT = (RESULTS / "v68_item2_precondition"
                    / f"CYCLE_{RESUMED_RUN_ID}.json")
ABST_INV = RESULTS / "abstention_invariant" / f"CYCLE_{RUN_ID}.json"
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = (REPO_ROOT / "reports" / "product"
                   / f"CYCLE_{RESUMED_RUN_ID}.md")
STATE = REPO_ROOT / "state" / "product.json"

FOUR_DEFECTIVE = {
    "gr_gerichte_ERZ 2010 25": {"pivot_absent", "d2_letterhead_zone"},
    "bge_BGE_110_II_391": {"pivot_absent", "d2_letterhead_zone"},
    "ge_gerichte_CAPH_107_2004": {"d3_markup_residue"},
    "bge_BGE_121_III_260": {"no_intent_marker", "d3_markup_residue"},
}
SOUND_ROW = "bstger_SK.2023.49"


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. The persisted snapshot is real, complete and preserved
# ---------------------------------------------------------------------------

def test_snapshot_diagnosis_is_committed_and_preserved() -> None:
    assert SNAPSHOT_HEAD.startswith("8dfd84cc")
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
    assert delta["changed_files"] == 13
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_ref"] == (
        f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team"
    )
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    for needle in (
        "product/audit_readiness.py",
        "product/v68_item2_precondition.py",
        "product/tests/test_v68_item2_precondition.py",
        "reports/product/CYCLE_50383070599.md",
        "results/product/server_slice/50383070599/served.bundle.json",
        "state/product.json",
    ):
        assert needle in sample, needle
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["audit"]["gate_file_present"] is False
    assert SNAPSHOT_REPORT.is_file()
    assert "- Direction version: 68" in SNAPSHOT_REPORT.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. Why the audit stopped before a gate (public run/jobs evidence)
# ---------------------------------------------------------------------------

def test_audit_step_failure_reproduces_from_the_raw_snapshot() -> None:
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == "b316dfbbe3810f6d2efe86c9783bc2e74582e920"
    assert raw["logs_endpoint_status"] == 403
    assert raw["capture"]["captured_by"] == RUN_ID

    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["resilience"]["conclusion"] == "success"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"

    ann = raw["annotations"][str(jobs["audit"]["id"])]
    messages = [a["message"] for a in ann]
    assert messages == ["Process completed with exit code 1."]
    assert not any("LEX_" in m for m in messages)

    rec = asd.classify(raw)
    assert rec["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert rec["team"]["conclusion"] == "success"
    assert rec["team"]["producer_state_validation_step_conclusion"] == "success"
    assert rec["team"]["write_scope_step_conclusion"] == "success"
    assert rec["audit"]["conclusion"] == "failure"
    assert rec["audit"]["failed_step"] == "Independent audit"
    assert rec["audit"]["independent_audit_step_seconds"] == 17.0
    assert rec["audit"]["gate_file_written"] is False
    assert rec["mechanism"]["status"] == "UNOBSERVED"
    assert rec["mechanism"]["exit_code"] == 1
    assert rec["mechanism"]["quantum_expired"] is False
    assert rec["mechanism"]["annotations_available"] is True
    assert rec["mechanism"]["logs_endpoint_status"] == 403
    assert rec["observed_failure"]["messages"] == [
        "Process completed with exit code 1."
    ]

    diag = _load(DIAG)
    assert diag["orchestration"]["classification"] == rec["classification"]
    assert diag["orchestration"]["mechanism"]["status"] == "UNOBSERVED"
    assert diag["orchestration"]["audit"]["independent_audit_step_seconds"] == 17.0
    assert diag["orchestration"]["audit"]["gate_file_written"] is False
    assert diag["orchestration"]["adjudication"]["verdict_written"] is False


def test_fast_fail_artifact_measures_absent_preflight_and_recurrence() -> None:
    fast = _load(FAST)
    assert fast["schema"] == "product-audit-fast-fail/1"
    assert str(fast["run_id"]) == RESUMED_RUN_ID
    assert fast["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert fast["fast_fail"] is True
    assert fast["independent_audit_step_seconds"] == 17.0
    assert fast["exit_code"] == 1
    assert fast["logs_endpoint_status"] == 403
    assert fast["gate_file_written"] is False
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    assert fast["wrapper_retry_contract"]["auth_class_retried"] is False
    rec = fast["recurrence"]
    assert rec["available"] is True
    assert rec["classification"] == fast["classification"]
    assert rec["streak_run_ids"] == [RESUMED_RUN_ID]
    assert rec["streak_length"] == 1
    assert fast["mechanism_status"] == "UNOBSERVED"


# ---------------------------------------------------------------------------
# 3. The missing audit-readiness profile now resolves for both ids
# ---------------------------------------------------------------------------

def test_audit_readiness_profile_exists_and_resolves_both_ids() -> None:
    prof = ar.select_profile(RUN_ID)
    alias = ar.select_profile(RESUMED_RUN_ID)
    assert alias == prof
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["delta_kind"] == "committed"
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 13
    assert Path(prof["raw"]).is_file()
    assert Path(prof["resume_diag"]).is_file()
    assert Path(prof["inherited_report"]).is_file()
    assert Path(prof["current_report"]).is_file()
    assert Path(prof["content_family"]).is_file()
    assert Path(prof["abstention_invariant_artifact"]).is_file()
    cycle_test = str(prof["cycle_test"])
    assert (REPO_ROOT / cycle_test).is_file()
    assert cycle_test in ar.MVP_CORE_TESTS
    assert prof["state_block"] in _load(STATE)
    # The profile's expected numbers are exactly the fresh artifact's totals.
    cf = _load(Path(prof["content_family"]))
    totals = cf["fixed_path_family"]["totals"]
    for key in ("n_bundles", "n_decisions", "n_verified",
                "n_verified_defective"):
        assert totals[key] == prof["content_family_expected"][key]
    assert cf["false_reject_count"] == prof["content_family_expected"][
        "false_reject_count"
    ]


# ---------------------------------------------------------------------------
# 4. The v68 rejection/incumbent deliverable re-verified on fresh bytes
# ---------------------------------------------------------------------------

def test_fresh_content_probe_has_zero_defects_and_keeps_the_sound_row() -> None:
    fresh = _load(PROBE_FRESH)
    assert str(fresh["run_id"]) == RUN_ID
    totals = fresh["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 66
    assert totals["n_decisions"] == 6600
    assert totals["n_verified"] == 78
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert fresh["false_reject_count"] == 0
    assert fresh["confirmed_set"]["decision_id"] == SOUND_ROW
    assert fresh["confirmed_set"]["still_verified"] is True
    assert fresh["confirmed_set"]["defects"] == []
    assert fresh["ordered_work_2_success_rule"]["met"] is True
    assert fresh["ordered_work_2_full_success_rule"]["met"] is True
    assert fresh["ordered_work_2_full_success_rule"][
        "packet_v3_bytes_unchanged"
    ] is True

    cov = {row["decision_id"]: row
           for row in fresh["before_after"]["per_row"][
               "accepted_four_coverage"
           ]}
    assert set(cov) == set(FOUR_DEFECTIVE)
    for did, allowed in FOUR_DEFECTIVE.items():
        row = cov[did]
        assert row["present"] is True
        assert row["before_verified"] is True
        assert row["after_verified"] is False
        assert row["after_reason_code"] in allowed
        assert row["observed_defects"] == row["expected_defects"]
        assert row["observed_defects"], did
    per_row = fresh["before_after"]["per_row"]
    assert per_row["all_four_before_verified"] is True
    assert per_row["all_four_after_unevidenced"] is True
    assert per_row["defect_free_downgrades"] == []


def test_snapshot_probe_claim_artifact_is_preserved_unchanged() -> None:
    snap = _load(PROBE_SNAPSHOT)
    totals = snap["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 64
    assert totals["n_decisions"] == 6400
    assert totals["n_verified"] == 78
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert snap["false_reject_count"] == 0
    assert snap["confirmed_set"]["still_verified"] is True
    # The fresh probe adds exactly this cycle's two regenerated served bundles
    # and no historical bundle was edited.
    fresh_paths = {b["path"] for b in _load(PROBE_FRESH)[
        "fixed_path_family"]["bundles"]}
    snap_paths = {b["path"] for b in snap["fixed_path_family"]["bundles"]}
    added = fresh_paths - snap_paths
    assert added == {
        f"results/product/server_slice/{RUN_ID}/first_page.bundle.json",
        f"results/product/server_slice/{RUN_ID}/served.bundle.json",
    }
    assert snap_paths - fresh_paths == set()


def test_fresh_served_slice_is_content_filtered_and_downgrades_named_row() -> None:
    summary = _load(SERVED_SUMMARY)
    assert summary["verdict"] == "PASS"
    checks = summary["checks"]
    assert len(checks) == 10
    assert all(c["status"] == "PASS" for c in checks)
    counts = summary["counts"]
    assert counts["n_final"] == 100
    assert counts["n_clusters_final"] == 8
    assert counts["rows_with_source_url"] == 100
    assert counts["n_cited"] >= 1
    assert summary["query"] == "Kündigung Mietvertrag Mietrecht"
    assert summary["mode"] == "fixture"

    served = _load(SERVED_BUNDLE)
    prov = (served.get("provenance") or {}).get("counter_evidence_span") or {}
    assert prov.get("applied") is True
    assert isinstance(prov.get("content_filter"), dict)
    assert "bge_BGE_121_III_260" in (prov.get("downgraded_ids") or [])
    row = next(r for r in served["decisions"]
               if r["decision_id"] == "bge_BGE_121_III_260")
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced"] is True
    assert row["counter_evidence_unevidenced_reason"] == "no_intent_marker"

    for path in (SERVED_BUNDLE, SERVED_FIRST):
        probed = cfp.probe_bundle(path)
        assert probed["fixed_path_family"] is True
        assert probed["n_verified_defective"] == 0
        assert all(v == 0 for v in probed["defect_histogram"].values())


# ---------------------------------------------------------------------------
# 5. Fresh abstention-invariant scan and v68 item-(2) precondition
# ---------------------------------------------------------------------------

def test_fresh_abstention_invariant_scan_reconciles_with_artifact() -> None:
    art = _load(ABST_INV)
    # This cycle's own committed scan is pinned byte-for-byte: it was a
    # reconciliation of the tree AS OF 50385426712 and must never drift.
    assert art["totals"]["n_bundles_scanned"] == 165
    assert art["totals"]["n_post_filter_bundles"] == 66
    assert art["totals"]["n_post_filter_verified_defective"] == 0
    assert art["totals"]["n_post_filter_abstained_verified_defective"] == 0
    assert art["set_relations"]["abstention_violating_not_pinned"] == []

    # The live tree has since grown (later cycles ship more served bundles),
    # so the re-derivation asserts the INVARIANTS plus monotone growth rather
    # than pretending the bundle count is still frozen.  Every other key —
    # pre-filter provenance and the set relations — is still required to
    # reconcile exactly.
    #
    # `n_abstained_sound_retained` was moved into `growing` by cycle
    # 50452087716, which regenerated four flagship offline slices on the fixed
    # path: it is a per-bundle SET UNION over the scanned population, so it can
    # only increase when a bundle is appended (bundles are never rewritten).
    # The measured increment was exactly one row — the confirmed sound row
    # `bstger_SK.2023.49` in the newly regenerated corporate-criminal-liability
    # bundle — i.e. the ACCEPTED retention invariant ("an abstained row that is
    # content-DEFECT-FREE stays verified") holding on a new fixed-path bundle.
    # Growth is therefore reconciled structurally below (new rows may only come
    # from bundles that did not exist in the pinned scan, and only from the
    # POST_FILTER era), not accepted as a bare count.
    fresh = ais.scan()
    growing = ("n_bundles_scanned", "n_post_filter_bundles",
               "n_abstained_sound_retained")
    for key, value in art["totals"].items():
        if key in growing:
            assert fresh["totals"][key] >= value, key
        else:
            assert fresh["totals"][key] == value, key
    for key in ("pre_filter_residue", "post_filter_verified_defective",
                "post_filter_abstained_verified_defective"):
        assert fresh[key] == art[key], key

    # `set_relations` is exact for every key EXCEPT the two sound-retention
    # sets, which are per-bundle set unions over the scanned population and
    # therefore grow (append-only) when a later cycle ships a new bundle —
    # exactly what cycle 50452087716 did by regenerating four flagship
    # offline slices on the fixed path (measured increment: one row, the
    # confirmed sound `bstger_SK.2023.49` in the new corporate-criminal-
    # liability bundle).  For those two keys the reconciliation is structural:
    # pinned rows must survive, and every added row must come from a bundle
    # the pinned scan never saw, on the POST_FILTER (fixed) path.
    sound_keys = ("abstained_sound_set", "abstained_sound_not_pinned")
    for key, value in art["set_relations"].items():
        if key in sound_keys:
            assert set(value) <= set(fresh["set_relations"][key]), key
        else:
            assert fresh["set_relations"][key] == value, key
    pinned_paths = {r["path"] for r in art["records"]}
    fresh_by_path = {r["path"]: r for r in fresh["records"]}
    for key in sound_keys:
        for row in set(fresh["set_relations"][key]) - set(art["set_relations"][key]):
            bundle = row.split("#", 1)[0]
            assert bundle not in pinned_paths, f"pinned bundle gained a row: {row}"
            rec = fresh_by_path.get(bundle)
            assert rec is not None, bundle
            assert rec["era"] == "POST_FILTER", (bundle, rec["era"])

    # Append-only reconciliation of the retained-sound rows: the pinned rows
    # must all survive (nothing deleted), and every row the fresh scan adds
    # must belong to a bundle the pinned scan never saw AND that bundle must
    # be on the fixed (POST_FILTER) path — a pre-filter/historical bundle can
    # never be the source of new growth.
    pinned_rows = set(art["abstained_sound_retained"])
    fresh_rows = set(fresh["abstained_sound_retained"])
    assert pinned_rows <= fresh_rows, sorted(pinned_rows - fresh_rows)
    pinned_paths = {r["path"] for r in art["records"]}
    fresh_by_path = {r["path"]: r for r in fresh["records"]}
    added = fresh_rows - pinned_rows
    for row in sorted(added):
        bundle = row.split("#", 1)[0]
        assert bundle not in pinned_paths, f"pinned bundle gained a row: {row}"
        rec = fresh_by_path.get(bundle)
        assert rec is not None, bundle
        assert rec["era"] == "POST_FILTER", (bundle, rec["era"])
    # The pinned bundle inventory itself is append-only too.
    assert pinned_paths <= set(fresh_by_path)
    assert fresh["totals"]["n_post_filter_verified_defective"] == 0
    assert fresh["totals"]["n_post_filter_abstained_verified_defective"] == 0
    assert fresh["set_relations"]["abstention_violating_not_pinned"] == []


def test_v68_item2_precondition_still_satisfied_on_current_tree() -> None:
    fresh = _load(PRECOND_FRESH)
    assert fresh["direction_version"] == 68
    assert fresh["precondition"]["p1"] is True
    assert fresh["precondition"]["p2"] is True
    assert fresh["precondition"]["item2_precondition_satisfied"] is True
    assert fresh["p1_rejection_incumbent_leg"]["landed"] is True
    assert fresh["p2_full_family_regenerated"]["fixed_path_bundle_count"] == 66
    assert fresh["p2_full_family_regenerated"]["foreign_predicate_source"] == []
    rederived = pre.run(RUN_ID, direction_version=68)
    assert rederived["precondition"]["item2_precondition_satisfied"] is True
    # The fixed-path family only ever grows (each later cycle ships two more
    # served bundles), so the re-derivation asserts a superset of this
    # snapshot's count instead of a frozen equality that the next cycle
    # would silently break.
    assert rederived["p2_full_family_regenerated"][
        "fixed_path_bundle_count"
    ] >= 66
    # The snapshot's own precondition artifact is preserved unchanged.
    snap = _load(PRECOND_SNAPSHOT)
    assert snap["p2_full_family_regenerated"]["fixed_path_bundle_count"] == 64
    assert snap["precondition"]["item2_precondition_satisfied"] is True


# ---------------------------------------------------------------------------
# 6. State hygiene, posture and producer scope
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
    # superseded run, and whatever report it names must exist on disk.  This
    # cycle's own report stays the record of its claims either way (asserted
    # below via REPORT.is_file()).
    assert str(st["current_cycle_run_id"]).isdigit()
    assert int(st["current_cycle_run_id"]) >= int(RUN_ID)
    assert st["report_of_record"].startswith("reports/product/CYCLE_")
    assert st["report_of_record"].endswith(".md")
    assert (REPO_ROOT / st["report_of_record"]).is_file()
    block = st["cycle_50385426712_operational_resume"]
    assert str(block["run_id"]) == RUN_ID
    assert str(block["executing_run_id"]) == RUN_ID
    assert str(block["resumed_run_id"]) == RESUMED_RUN_ID
    assert str(block["predecessor_run_id"]) == PREDECESSOR_RUN_ID
    assert block["direction_version"] == 68
    # The snapshot's own block and the accepted pointer are preserved.
    assert "cycle_50383070599_operational_resume" in st
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    )
    assert REPORT.is_file()


def test_producer_minted_no_auditor_namespace_path_or_gate() -> None:
    for rid in (RESUMED_RUN_ID, RUN_ID):
        assert not (REPO_ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{rid}_GATE.json").exists()
        assert not (REPO_ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{rid}.md").exists()
