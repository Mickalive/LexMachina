"""Cycle 50459558607 — operational resume of snapshot 50459013489.

Run 50459013489 ("Core product dirV68 repair0") failed at the TEAM job's
step 6 ``Run lane cycle`` after 241.0 s with **exit code 67** and the public
check-run annotations ``Process completed with exit code 67.`` +
``LEX_ZERO_DELTA_REPAIR`` — the workflow's own zero-delta guard, which fires
on a repair round when HEAD is unchanged and ``git status --porcelain`` is
empty.  State validation and write scope were skipped, so the ``if: always()``
persist step published the **UNCHANGED predecessor tree**
(``ZERO_DURABLE_DELTA``: ``origin/cycle/core/product/50459013489/team`` and
``origin/cycle/core/product/50456284654/team`` are both
``46f8af5a828b43dfac181ef0414f1cf1a6bff72c``); audit and integrate were
skipped -> no gate, no audit ref, no accept commit -> UNADJUDICATED.

Why a repair round existed at all is now OBSERVED rather than inferred: the
predecessor 50456284654's own TEAM job succeeded, and its independent-audit
step died after 16.0 s with exit code 1.  This cycle fetched that job's log
(HTTP 200 through the resuming runner's persisted token, cross-host auth
strip) and committed it, and ``product/audit_job_log_evidence.py`` classifies
it as ``AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED`` — the recorded
CP-MODEL-QUOTA-CLASS signature, read from bytes instead of guessed.

This test re-derives, from artifacts produced by fresh executions this cycle:
the orchestration diagnosis (mechanism OBSERVED), the zero-delta ref fact and
the absence of a predecessor clobber, the log-backed predecessor audit
classification, the served vertical slice, the grown full-family D2/D3/D4
re-probe (92 fixed-path bundles), the zero-network recorded-cache replay, the
progressive smoke, the re-measured fixture anchor exposure (item (4) stays
open: DO_NOT_CLOSE), the scope-guard verdict, the state block/posture and the
audit-readiness dossier.  It mints no gate, labels no run, writes no
``results/audit/**`` and touches no frozen input.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN = "50459558607"
RESUMED = "50459013489"
PREDECESSOR = "50456284654"
SNAPSHOT_HEAD = "46f8af5a828b43dfac181ef0414f1cf1a6bff72c"

RAW = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_step_diagnosis.json"
RESUME_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json"
FAST_FAIL = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_fast_fail.json"
PRED_RAW = ROOT / f"results/product/orchestration/CYCLE_{PREDECESSOR}_run_jobs_raw.json"
PRED_STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{PREDECESSOR}_audit_step_diagnosis.json"
PRED_LOG = ROOT / f"results/product/orchestration/CYCLE_{PREDECESSOR}_step_logs/{PREDECESSOR}_audit.log"
PRED_LOG_EV = ROOT / f"results/product/orchestration/CYCLE_{PREDECESSOR}_audit_job_log_evidence.json"
SCOPE_GUARD = ROOT / f"results/product/orchestration/CYCLE_{RUN}_scope_guard.json"
SLICE = ROOT / f"results/product/server_slice/{RUN}/summary.json"
SERVED_BUNDLE = ROOT / f"results/product/server_slice/{RUN}/served.bundle.json"
REPLAY = ROOT / f"results/product/live_cache_replay/CYCLE_{RUN}/summary.json"
SMOKE = ROOT / f"results/product/progressive_smoke/CYCLE_{RUN}_progressive_smoke.json"
FAMILY = ROOT / f"results/product/counter_content_family/CYCLE_{RUN}.json"
EXPOSURE = ROOT / f"results/product/fixture_anchor_exposure/CYCLE_{RUN}.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN}.md"
INHERITED_REPORT = ROOT / f"reports/product/CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state/product.json"
PROFILE_RUN = RESUMED
DOSSIER = (ROOT / "results/product/audit_readiness"
           / f"CYCLE_{PROFILE_RUN}_audit_readiness.json")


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
    assert raw["logs_endpoint_status"] == 404
    assert raw.get("capture", {}).get("source") == \
        "github_actions_jobs_api+check_run_annotations"

    assert step["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    team = step["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 241.0
    assert team["team_snapshot_persisted"] is True
    assert team["team_snapshot_persisted_after_failed_team_job"] is True
    assert team["producer_state_validation_ran"] is False
    assert team["producer_state_validation_step_conclusion"] == "skipped"
    assert team["write_scope_step_ran"] is False
    assert team["write_scope_step_conclusion"] == "skipped"
    assert step["audit"]["conclusion"] == "skipped"
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"

    # The mechanism is OBSERVED from the public annotations, not inferred.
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
    mech = resume["orchestration"]["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert mech["exit_code"] == 67
    assert "LEX_ZERO_DELTA_REPAIR" in mech["annotation_messages"]
    # The note must report the status the committed snapshot measured (404 on
    # this run), not a hard-coded 403.
    assert f"HTTP {raw['logs_endpoint_status']}" in mech["note"]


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
    snap = _git("rev-parse", f"origin/cycle/core/product/{RESUMED}/team").strip()
    pred = _git("rev-parse", f"origin/cycle/core/product/{PREDECESSOR}/team").strip()
    assert snap == pred == SNAPSHOT_HEAD
    assert _git("diff", "--name-only",
                f"origin/cycle/core/product/{PREDECESSOR}/team",
                f"origin/cycle/core/product/{RESUMED}/team").strip() == ""
    # The predecessor's detailed claim-bearing report is intact in this tree:
    # byte-identical to the copy the persisted snapshot carries.
    assert INHERITED_REPORT.is_file()
    proc = subprocess.run(
        ["git", "show", f"{SNAPSHOT_HEAD}:reports/product/CYCLE_{PREDECESSOR}.md"],
        cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[:200]
    assert INHERITED_REPORT.read_text(encoding="utf-8") == proc.stdout
    assert len(proc.stdout) > 3000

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
    assert doc["fast_fail"] is False          # team-side stop, not an audit fast fail
    assert doc["exit_code"] == 67
    assert doc["gate_file_written"] is False
    rec = doc["recurrence"]
    assert rec["available"] is True
    assert rec["unparsable"] == []
    assert rec["snapshots_classified"] >= 69
    assert RESUMED in rec["streak_run_ids"]
    assert rec["streak_length"] >= 1
    assert doc["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False


def test_predecessor_audit_step_death_is_observed_from_its_committed_job_log():
    """The repair round's root cause is read from bytes, not inferred."""
    pred_step = load(PRED_STEP_DIAG)
    assert pred_step["classification"] == \
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert pred_step["team"]["conclusion"] == "success"
    audit = pred_step["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_step"] == "skipped"
    assert audit["gate_file_written"] is False

    # The log body this cycle fetched and committed.
    assert PRED_LOG.is_file() and PRED_LOG.stat().st_size > 1000
    ev = load(PRED_LOG_EV)
    assert ev["schema"] == "product-audit-job-log-evidence/1"
    assert ev["run_id"] == PREDECESSOR
    assert ev["executing_run_id"] == RUN
    assert ev["classification"] == "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED"
    assert ev["fetch"]["logs_endpoint_status"] == 200
    assert ev["fetch"]["ci_job_logs_read"] is True
    assert ev["exit_codes"] == [1]
    assert ev["annotations"] == ["Process completed with exit code 1."]
    markers = ev["markers"]
    assert markers["free_usage_limit_line_present"] is True
    assert markers["wrapper_non_transient_rc1"] is True
    assert markers["quantum_expired"] is False
    assert markers["model_health_gate"] is False
    assert markers["agent_started"] is False
    assert ev["upstream_error"]["signature"] == "free_usage_limit"
    assert "Free usage limit reached" in ev["upstream_error"]["detail"]
    assert ev["wrapper"]["would_retry"] is False
    assert ev["wrapper"]["wrapper_reported_rc"] == 1
    assert ev["model_pool"][-1]["slot"] == PREDECESSOR
    # The committed log bytes are pinned to the evidence artifact's own hash.
    import hashlib
    blob = PRED_LOG.read_bytes()
    assert ev["log"]["bytes"] == len(blob)
    assert ev["log"]["sha256"] == hashlib.sha256(blob).hexdigest()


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


def test_full_family_reprobe_is_zero_defect_with_zero_false_rejects():
    fam = load(FAMILY)
    assert fam["schema"] == "product-content-family-probe/1"
    assert fam["run_id"] == RUN
    assert fam["direction_version"] == 68
    totals = fam["fixed_path_family"]["totals"]
    # The family grew this cycle with this run's two served bundles: 90 -> 92.
    assert totals["n_bundles"] == 92
    assert totals["n_decisions"] == 9200
    assert totals["n_verified"] == 96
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
    assert fam["all_committed"]["totals"]["n_bundles"] == 191
    # This cycle's served bundles joined the fixed path (bytes, not hard-code).
    new = [b for b in fam["fixed_path_family"]["bundles"]
           if f"/server_slice/{RUN}/" in b["path"]]
    assert len(new) == 2, [b["path"] for b in new]
    assert all(b["n_verified_defective"] == 0 for b in new)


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


def test_progressive_smoke_ships_a_working_query_api():
    smoke = load(SMOKE)
    assert smoke["schema"].startswith("product-progressive-smoke")
    assert smoke["run_id"] == RUN
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"] == 23
    assert smoke["failures"] == []


def test_fixture_anchor_exposure_reeasured_still_says_do_not_close():
    """Ordered-work item (4) conditional: re-measured, stays fail-closed."""
    doc = load(EXPOSURE)
    assert doc["schema"] == "product-fixture-anchor-exposure/1"
    assert doc["run_id"] == RUN
    assert doc["direction_version"] == 68
    decision = doc["decision"]
    assert decision["rule"] == \
        "close_allowed <=> exposure rows on fixture_fixed_path == 0"
    assert decision["close_allowed"] is False
    assert decision["verdict"] == "DO_NOT_CLOSE"
    assert decision["pipeline_gate_changed"] is False
    fixed = doc["populations"]["fixture_fixed_path"]
    # Population grew with the fixed path (90 -> 92 bundles), so the exposure
    # number is re-measured, not copied from an older artifact.
    assert fixed["n_bundles"] == 92
    assert fixed["n_decisions"] == 9200
    assert fixed["n_changed_rows"] == decision["exposure_rows_on_fixture_fixed_path"]
    assert fixed["n_changed_rows"] > 0
    assert fixed["n_bundles_with_exposure"] > 0
    assert fixed["n_counter_evidence_verified_flips"] > 0
    # Closing would flip the known sound row -> ordered work (1) forbids it.
    ow1 = doc["ordered_work_1_interaction"]
    assert ow1["closing_would_flip_confirmed_sound_row"] is True
    assert fixed["confirmed_sound_row_in_exposure"] is True
    # The old 0-row premise does not reproduce at this head; both numbers are
    # published so a reader can see the divergence instead of a stale claim.
    premise = doc["premise_reconciliation"]
    assert premise["premise_holds_at_current_head"] is False
    assert premise["both_numbers_published"] is True
    # The already-anchored gate-packet population stays an idempotence check.
    anchored = doc["populations"]["already_anchored"]
    assert anchored["n_bundles_already_carrying_anchor"] == anchored["n_bundles"]
    assert anchored["confirmed_sound_row_in_exposure"] is False


def test_scope_guard_covers_every_changed_path():
    if not SCOPE_GUARD.is_file():
        pytest.skip("scope-guard artifact not written in this checkout")
    guard = load(SCOPE_GUARD)
    assert guard["schema"] == "product-cycle-scope-guard/1"
    assert guard["run_id"] == RUN
    assert guard["resumed_run_id"] == RESUMED
    assert guard["clean"] is True, guard["violations"]
    assert guard["violations"] == []
    assert RESUMED in guard["restore_ref"] or PREDECESSOR in guard["restore_ref"]
    assert not [r for r in guard["records"]
                if r["verdict"] == "FOREIGN_RUN_RESTORED"]
    # Six diagnosis artifacts this cycle wrote under OTHER chain runs' ids
    # (the run/jobs snapshots and step diagnoses of 50455904363 and
    # 50456284654, plus the predecessor's committed audit job log) passed
    # through the guard's designed `--allow` escape hatch.  Each must be
    # EXACTLY one of those six, allowed, and ADDITIVE: absent from the
    # baseline ref, so no foreign claim-bearing byte was modified.
    expected_allowed = {
        f"results/product/orchestration/CYCLE_50455904363_run_jobs_raw.json",
        f"results/product/orchestration/CYCLE_50455904363_audit_step_diagnosis.json",
        f"results/product/orchestration/CYCLE_{PREDECESSOR}_run_jobs_raw.json",
        f"results/product/orchestration/CYCLE_{PREDECESSOR}_audit_step_diagnosis.json",
        f"results/product/orchestration/CYCLE_{PREDECESSOR}_audit_job_log_evidence.json",
        f"results/product/orchestration/CYCLE_{PREDECESSOR}_step_logs/{PREDECESSOR}_audit.log",
    }
    foreign = [r for r in guard["records"] if r["verdict"] == "FOREIGN_RUN_WRITE"]
    assert {r["path"] for r in foreign} == expected_allowed, foreign
    assert all(r["allowed"] is True for r in foreign)
    baseline = guard["baseline"]
    for r in foreign:
        exists = subprocess.run(
            ["git", "cat-file", "-e", f"{baseline}:{r['path']}"],
            cwd=ROOT, capture_output=True).returncode == 0
        assert not exists, f"foreign path pre-existed in baseline: {r['path']}"
    assert not any(r["path"].startswith(("results/audit/", "reports/audit/"))
                   for r in guard["records"])
    # The resumed run's own namespace is where this cycle's diagnosis lives.
    resumed_paths = [r["path"] for r in guard["records"]
                     if r["verdict"] == "RESUMED_RUN_DIAGNOSIS"]
    assert any(RESUMED in p for p in resumed_paths), resumed_paths
    own = [r["path"] for r in guard["records"] if r["verdict"] == "OWN_RUN"]
    assert any(RUN in p for p in own), own


def test_state_block_report_and_posture():
    state = load(STATE)
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "ready_for_owner_session",
                 "machine_gate_ready"):
        assert state[flag] is False
    assert str(state["current_cycle_run_id"]) == RUN
    block = state[f"cycle_{RESUMED}_operational_resume"]
    assert block["run_id"] == RESUMED
    assert block["resuming_run_id"] == RUN
    assert block["predecessor_run_id"] == PREDECESSOR
    assert block["snapshot_head"] == SNAPSHOT_HEAD
    assert block["orchestration"]["classification"] == \
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert block["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    note = state["cycle_notes"][RUN]
    assert note["direction_version"] == 68
    assert note["evidence"]
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert f"CYCLE_{RUN}" in text
    assert RESUMED in text and PREDECESSOR in text
    assert "LEX_ZERO_DELTA_REPAIR" in text
    assert "AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED" in text


def test_audit_readiness_dossier_is_pass_when_present():
    if not DOSSIER.is_file():
        pytest.skip("dossier not written in this checkout")
    dossier = load(DOSSIER)
    assert dossier["profile"] == PROFILE_RUN
    assert dossier["overall_status"] == "PASS", dossier.get("failed_checks")
    assert dossier["budget"]["budget_ok"] is True


def test_resume_diagnosis_note_reports_the_measured_logs_status():
    """The promoted note derives its HTTP status from the snapshot bytes."""
    from product.resume_snapshot_diagnosis import promote_zero_delta

    def orch(status):
        return {"mechanism": {"exit_code": 67, "logs_endpoint_status": status}}

    raw = {"annotations": {"1": [{"message": "LEX_ZERO_DELTA_REPAIR"}]}}

    m403 = promote_zero_delta(orch(403), raw)["mechanism"]
    assert m403["status"] == "OBSERVED_ZERO_DELTA_REPAIR"
    assert "unauthenticated, HTTP 403" in m403["note"]
    m404 = promote_zero_delta(orch(404), raw)["mechanism"]
    assert "unauthenticated, HTTP 404" in m404["note"]
    assert "HTTP 403" not in m404["note"]
    mnone = promote_zero_delta(orch(None), raw)["mechanism"]
    assert "status unavailable" in mnone["note"]
    # Absent marker -> the instrument leaves the classifier's output alone.
    assert promote_zero_delta(orch(403), {"annotations": {}}) == orch(403)
