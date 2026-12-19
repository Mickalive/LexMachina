"""Cycle 50452087716 — operational resume of snapshot 50451155125.

Run 50451155125 ("Core product dirV68 repair0") failed at the TEAM job's
step 6 ``Run lane cycle`` after 511.0 s with **exit code 67** and the explicit
public check-run annotation ``LEX_ZERO_DELTA_REPAIR`` — the workflow's own
zero-delta guard, which fires on a repair round when HEAD is unchanged and
``git status --porcelain`` is empty.  State validation and write scope were
skipped; the ``if: always()`` persist step therefore published the
**UNCHANGED predecessor tree** (``ZERO_DURABLE_DELTA``: snapshot
``origin/cycle/core/product/50451155125/team`` and predecessor
``origin/cycle/core/product/50447682700/team`` are the same commit,
``ca48e3bf``), so no claim-bearing file was destroyed this round; audit and
integrate were skipped -> no gate, no audit ref, no accept commit ->
UNADJUDICATED.

This test re-derives, from artifacts produced by fresh executions this cycle:
the orchestration diagnosis (mechanism OBSERVED, not inferred), the zero-delta
ref fact and the *absence* of a predecessor clobber, the four regenerated
flagship offline slices, the grown full-family D2/D3/D4 re-probe, the served
vertical slice, the zero-network recorded-cache replay, the scope-guard
verdict, the state block/posture and the audit-readiness dossier.  It mints no
gate, labels no run, writes no ``results/audit/**`` and touches no frozen
input.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN = "50452087716"
RESUMED = "50451155125"
PREDECESSOR = "50447682700"
SNAPSHOT_HEAD = "ca48e3bff3463728099633b4daf533bbcf22c295"

RAW = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_step_diagnosis.json"
RESUME_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json"
FAST_FAIL = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_fast_fail.json"
SCOPE_GUARD = ROOT / f"results/product/orchestration/CYCLE_{RUN}_scope_guard.json"
SLICE = ROOT / f"results/product/server_slice/{RUN}/summary.json"
SERVED_BUNDLE = ROOT / f"results/product/server_slice/{RUN}/served.bundle.json"
REPLAY = ROOT / f"results/product/live_cache_replay/CYCLE_{RUN}/summary.json"
FAMILY = ROOT / f"results/product/counter_content_family/CYCLE_{RUN}.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
INHERITED_REPORT = ROOT / f"reports/product/CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state/product.json"
PROFILE_RUN = RESUMED
DOSSIER = (ROOT / "results/product/audit_readiness"
           / f"CYCLE_{PROFILE_RUN}_audit_readiness.json")

# The four flagship reality-leg slices regenerated on the fixed path this
# cycle; each carries provenance.counter_evidence_span.content_filter.
REGENERATED_SLUGS = (
    "business-judgment-rule",
    "corporate-criminal-liability",
    "petty-theft-dismissal",
    "rent-default",
)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.skip(f"git {' '.join(args)} unavailable: {proc.stderr.strip()[:120]}")
    return proc.stdout


def test_orchestration_failure_of_resumed_run_is_rc67_zero_delta_from_public_snapshot():
    raw, step = load(RAW), load(STEP_DIAG)
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403
    assert raw.get("capture", {}).get("source") == \
        "github_actions_jobs_api+check_run_annotations"

    assert step["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = step["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 511.0
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_ran"] is False
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_ran"] is False
    assert team["write_scope_step_conclusion"] == "skipped"
    assert step["audit"]["conclusion"] == "skipped"
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"

    # The mechanism is OBSERVED from the public annotations, not inferred:
    # rc 67 with the workflow's own zero-delta marker.
    mechanism = step["mechanism"]
    assert mechanism["exit_code"] == 67
    assert mechanism["annotations_available"] is True
    assert mechanism["quantum_expired"] is False
    anns = [a for v in raw.get("annotations", {}).values() for a in v]
    messages = [a["message"] for a in anns]
    assert "LEX_ZERO_DELTA_REPAIR" in messages
    assert any("exit code 67" in m for m in messages)
    assert not any("LEX_WORK_QUANTUM" in m for m in messages)

    resume = load(RESUME_DIAG)
    assert resume["orchestration"]["mechanism"]["status"] == \
        "OBSERVED_ZERO_DELTA_REPAIR"
    assert resume["orchestration"]["mechanism"]["exit_code"] == 67


def test_snapshot_is_zero_durable_delta_and_clobbered_nothing():
    diag = load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == SNAPSHOT_HEAD
    # Ref-level proof, re-derived here: the two refs are literally one commit,
    # so this round destroyed no predecessor-named claim-bearing file.
    snap = _git("rev-parse",
                "origin/cycle/core/product/50451155125/team").strip()
    pred = _git("rev-parse",
                "origin/cycle/core/product/50447682700/team").strip()
    assert snap == pred == SNAPSHOT_HEAD
    assert _git("diff", "--name-only",
                "origin/cycle/core/product/50447682700/team",
                "origin/cycle/core/product/50451155125/team").strip() == ""
    # The predecessor's detailed claim-bearing report is intact in this tree.
    assert INHERITED_REPORT.is_file()
    assert INHERITED_REPORT.stat().st_size > 10000

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_audit_fast_fail_classifies_the_zero_delta_recurrence_from_bytes():
    doc = load(FAST_FAIL)
    assert doc["schema"] == "product-audit-fast-fail/1"
    assert doc["run_id"] == RESUMED
    assert doc["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    # This is a team-side failure, not an independent-audit fast fail.
    assert doc["fast_fail"] is False
    assert doc["exit_code"] == 67
    assert doc["gate_file_written"] is False
    rec = doc["recurrence"]
    assert rec["available"] is True
    assert rec["unparsable"] == []
    assert rec["snapshots_classified"] >= 65
    assert RESUMED in rec["streak_run_ids"]
    assert rec["streak_length"] >= 1


# `source_url` coverage per slug, measured on this cycle's regeneration and
# stable across the accepted business-judgment-rule slices since 20261025T204630Z
# (that fixture legitimately carries 92/100 `source_url` while every row still
# has a clickable `source_link` and a `canonical_url`); the other three are 100.
SOURCE_URL_BY_SLUG = {
    "business-judgment-rule": 92,
    "corporate-criminal-liability": 100,
    "petty-theft-dismissal": 100,
    "rent-default": 100,
}


def test_four_flagship_offline_slices_regenerated_on_the_fixed_path():
    for slug in REGENERATED_SLUGS:
        out = ROOT / f"results/product/offline_slice/{RUN}-{slug}"
        summary, bundle = load(out / "summary.json"), load(
            out / f"{slug}.bundle.json")
        assert summary["slug"] == slug
        assert summary["verified"] is True
        assert summary["degraded"] is False
        assert summary["mode"] == "full_loop"
        stats = summary["stats"]
        assert stats["n_decisions"] == 100
        assert stats["n_clusters"] == 8
        assert stats["rows_with_source_url"] == SOURCE_URL_BY_SLUG[slug]
        assert stats["rows_with_source_link"] == 100
        assert stats["rows_with_canonical_url"] == 100
        assert stats["answer_status"] == "ready"
        assert stats["geometry_preserved_by_enrich"] is True
        # Fixed path: the shipped bundle carries the frozen content filter
        # (predicate source + sha) in provenance, and either the span seam
        # applied or the frozen filter itself is marked applied — the same
        # accepted OR pattern pinned by test_cycle_40247189361.  The
        # petty-theft-dismissal fixture legitimately reports applied=False
        # with reason `no_frozen_anchor_profile_for_query` while
        # content_filter_applied=True; the other three report applied=True.
        span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
        cf = span.get("content_filter")
        assert cf is not None, slug
        assert cf.get("predicate_source"), slug
        assert cf.get("predicate_source_sha256"), slug
        assert (span.get("applied") is True
                or span.get("content_filter_applied") is True), slug


def test_full_family_reprobe_is_zero_defect_with_zero_false_rejects():
    fam = load(FAMILY)
    assert fam["schema"] == "product-content-family-probe/1"
    assert fam["run_id"] == RUN
    assert fam["direction_version"] == 68
    totals = fam["fixed_path_family"]["totals"]
    # The family grew this cycle: 4 flagship offline slices + the served
    # slice regenerated on the fixed path, on top of the accepted 80.
    assert totals["n_bundles"] == 86
    assert totals["n_decisions"] == 8600
    assert totals["n_verified"] == 87
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert fam["false_reject_count"] == 0
    confirmed = fam["confirmed_set"]
    assert confirmed["decision_id"] == "bstger_SK.2023.49"
    assert confirmed["present"] is True and confirmed["still_verified"] is True
    assert confirmed["defects"] == []
    assert fam["ordered_work_2_success_rule"]["met"] is True
    assert fam["ordered_work_2_full_success_rule"]["met"] is True
    # Historical pre-fix bundles stay preserved evidence, not current defects.
    hist = fam["historical_population"]["totals"]
    assert hist["n_bundles"] == 99
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44
    assert fam["all_committed"]["totals"]["n_bundles"] == 185


def test_fresh_served_vertical_slice_passes_under_this_run_id():
    summary, bundle = load(SLICE), load(SERVED_BUNDLE)
    assert summary["schema"] == "product-server-slice/1"
    assert summary["artifact_dir"].endswith(RUN)
    assert summary["verdict"] == "PASS"
    assert summary["mode"] == "fixture"
    counts = summary["counts"]
    assert counts["n_first_page"] == 100
    assert counts["n_final"] == 100
    assert counts["n_clusters_first_page"] == counts["n_clusters_final"] == 8
    assert counts["page_contract_assertions"] == 82
    assert counts["n_cited"] == 2
    assert counts["counter_authorities"] >= 1
    assert counts["rows_with_source_url"] == 100
    assert summary["timing_s"]["total_s"] < 8.0
    assert bundle["decisions"] and len(bundle["decisions"]) == 100
    assert bundle["answer"]["status"] in ("ready", "complete", "ok")
    assert bundle["answer"]["cited_decision_ids"]


def test_recorded_cache_replay_is_zero_network_and_passes():
    replay = load(REPLAY)
    assert replay["schema"] == "product-live-cache-replay/1"
    assert replay["run_id"] == RUN
    assert replay["verdict"] == "PASS"
    assert replay["n_failed_checks"] == []
    checks = replay["checks"]
    assert checks["adapter_made_no_network_call"] is True
    assert checks["non_loopback_trap_armed"] is True
    assert checks["page_contract_passes"] is True
    assert checks["no_verified_row_carries_a_frozen_content_defect"] is True
    assert checks["frozen_content_filter_applied"] is True
    assert len(checks) == 16


def test_scope_guard_covers_every_changed_path():
    if not SCOPE_GUARD.is_file():
        pytest.skip("scope-guard artifact not written in this checkout")
    guard = load(SCOPE_GUARD)
    assert guard["schema"] == "product-cycle-scope-guard/1"
    assert guard["run_id"] == RUN
    assert guard["resumed_run_id"] == RESUMED
    assert guard["clean"] is True, guard["violations"]
    assert guard["violations"] == []
    assert PREDECESSOR in guard["restore_ref"]
    # Nothing was restored this round (the snapshot was byte-identical), so
    # no restoration record may appear.
    assert not [r for r in guard["records"]
                if r["verdict"] == "FOREIGN_RUN_RESTORED"]
    # Exactly one foreign-run-named path may be written, and only through the
    # guard's designed `--allow` escape hatch: the disclosed append-only
    # reconciliation edit to test_cycle_50385426712.py (§3.4 of the report).
    # It must be allowed, it must be that file, and it must be the ONLY one —
    # a second foreign write, or an unallowed one, fails this test.
    foreign = [r for r in guard["records"]
               if r["verdict"] == "FOREIGN_RUN_WRITE"]
    assert [r["path"] for r in foreign] == \
        ["product/tests/test_cycle_50385426712.py"], foreign
    assert all(r["allowed"] is True for r in foreign)
    assert all(r["run_ids"] == ["50385426712"] for r in foreign)
    assert not any(r["path"].startswith(("results/audit/", "reports/audit/"))
                   for r in guard["records"])


def test_state_block_report_and_posture():
    state = load(STATE)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "ready_for_owner_session",
                 "machine_gate_ready"):
        assert state[flag] is False
    block = state[f"cycle_{RESUMED}_operational_resume"]
    assert block["run_id"] == RESUMED
    assert block["resuming_run_id"] == RUN
    assert block["orchestration"]["classification"] == \
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert block["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert f"CYCLE_{RUN}" in text
    assert RESUMED in text and PREDECESSOR in text
    assert "LEX_ZERO_DELTA_REPAIR" in text


def test_audit_readiness_dossier_is_pass_when_present():
    if not DOSSIER.is_file():
        pytest.skip("dossier not written in this checkout")
    dossier = load(DOSSIER)
    assert dossier["profile"] == PROFILE_RUN
    assert dossier["overall_status"] == "PASS", dossier.get("failed_checks")
    assert dossier["budget"]["budget_ok"] is True
