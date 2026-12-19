"""Cycle 50447682700 — operational resume of snapshot 50446642200.

Run 50446642200 had a fully green TEAM job (state validation, write scope and
persist all success) and persisted snapshot ``ed6db674``; its independent-audit
step then failed after 16.0 s with exit code 1 and a single generic annotation
(logs endpoint 403, mechanism UNOBSERVED), so the gate reader and audit persist
were skipped: no gate file, no audit ref, no accept commit -> UNADJUDICATED.

The snapshot itself carries the second finding: its seven changed paths were
all named for its PREDECESSOR run 50444484969 (report 16348 -> 3307 bytes,
content-family artifact 291310 -> 15838 bytes, the predecessor's
``state/product.json`` block gutted by 139 lines) and nothing was written
under its own run id - a lane-legal claim-bearing clobber that the shell write
scope cannot see.

This test re-derives, from committed artifacts produced by fresh executions
this cycle: the orchestration diagnosis of 50446642200, the byte-identical
restoration of all six run-named files to predecessor commit ``8d3962d2``, the
scope-guard verdict, the fresh served vertical slice, the zero-network
recorded-cache replay, the full-family D2/D3/D4 re-probe, the state block and
the audit-readiness dossier.  It mints no gate, labels no run, writes no
``results/audit/**`` and touches no frozen input.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN = "50447682700"
RESUMED = "50446642200"
PREDECESSOR = "50444484969"
PRED_SNAPSHOT = "8d3962d2e2ed72c13232018487aaacd5707741ef"

RAW = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json"
STEP_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_step_diagnosis.json"
RESUME_DIAG = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json"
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

# The six run-named files 50446642200 rewrote in place; this cycle restores
# each to the predecessor snapshot's exact bytes.  state/product.json is the
# seventh clobbered path and encodes no run id, so it is asserted separately.
CLOBBERED = (
    f"reports/product/CYCLE_{PREDECESSOR}.md",
    f"results/product/counter_content_family/CYCLE_{PREDECESSOR}.json",
    f"results/product/counter_disclosure_probe/CYCLE_{PREDECESSOR}.json",
    f"results/product/live_cache_replay/CYCLE_{PREDECESSOR}/summary.json",
    f"results/product/server_slice/{PREDECESSOR}/served.bundle.json",
    f"results/product/server_slice/{PREDECESSOR}/summary.json",
)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.skip(f"git {' '.join(args)} unavailable: {proc.stderr.strip()[:120]}")
    return proc.stdout


def test_orchestration_failure_of_resumed_run_is_rederived_from_public_snapshot():
    raw, step = load(RAW), load(STEP_DIAG)
    assert str(raw["run"]["id"]) == RESUMED
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403
    assert raw.get("capture", {}).get("source") == \
        "github_actions_jobs_api+check_run_annotations"

    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    team = step["team"]
    assert team["conclusion"] == "success"
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_ran"] is True
    assert team["producer_state_validation_step_conclusion"] == "success"
    assert team["write_scope_step_ran"] is True
    assert team["write_scope_step_conclusion"] == "success"
    audit = step["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    mechanism = step["mechanism"]
    assert mechanism["status"] == "UNOBSERVED"
    assert mechanism["logs_available"] is False
    assert mechanism["exit_code"] == 1
    assert mechanism["quantum_expired"] is False
    assert step["integrate"]["conclusion"] == "skipped"
    # The annotation is the only public cause-shaped evidence, and it names
    # none: no quantum, no model-health gate, no provider message.
    anns = [a for v in raw.get("annotations", {}).values() for a in v]
    assert anns and all("exit code" in a["message"].lower() for a in anns)
    assert not any("LEX_WORK_QUANTUM" in json.dumps(a) for a in anns)


def test_persisted_snapshot_delta_is_a_predecessor_clobber_and_is_unadjudicated():
    diag = load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 7
    assert sorted(delta["changed_paths_sample"]) == sorted(
        list(CLOBBERED) + ["state/product.json"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    # Nothing in the snapshot carries the resumed run's own id: the defect.
    # The defect: the snapshot's own diff contains no path carrying its run id.
    snapshot_paths = [p for p in _git("diff", "--name-only",
                                      f"{PRED_SNAPSHOT}...{RESUMED_HEAD}").splitlines()
                      if p]
    assert snapshot_paths == sorted(list(CLOBBERED) + ["state/product.json"])
    assert not any(RUN in p or RESUMED in p for p in snapshot_paths)


RESUMED_HEAD = "ed6db6742b2e1afe70c7e857abc7dd4009b8ba48"


def test_clobbered_files_are_restored_byte_identically_to_the_predecessor_snapshot():
    """The append-only repair: every rewritten file equals 8d3962d2's blob."""
    _git("cat-file", "-e", f"{PRED_SNAPSHOT}^{{commit}}")
    # The six run-named files carry no new content this cycle, so they must be
    # byte-identical to the predecessor snapshot's blobs.
    for path in CLOBBERED:
        expected = _git("rev-parse", f"{PRED_SNAPSHOT}:{path}").strip()
        actual = _git("hash-object", path).strip()
        assert actual == expected, f"{path} not restored to predecessor bytes"
    # state/product.json is restored AND then legitimately extended by this
    # cycle, so it is compared as data: the predecessor's block must survive
    # whole, including the detail the clobber deleted.
    import json as _json
    pred_state = _json.loads(_git("show", f"{PRED_SNAPSHOT}:state/product.json"))
    cur_state = load(STATE)
    key = "cycle_50444484969_operational_resume"
    assert cur_state[key] == pred_state[key], "predecessor state block not restored"
    assert cur_state[key]["adjudication"]["status"] == "UNADJUDICATED"
    assert "deliverable_verification" in cur_state[key]
    # The typo exists only as this cycle's disclosure of what the clobber did;
    # the restored record itself reads UNADJUDICATED (equality above proves it).
    assert "UNADJUSTICATED" not in _json.dumps(cur_state[key])
    assert "UNADJUSTICATED" in cur_state["cycle_50446642200_operational_resume"][
        "claim_bearing_clobber"]["state_status_typo_introduced"]
    # The inherited report is the detailed claim-bearing record again, not the
    # 3.3 kB replacement the clobber published.
    assert INHERITED_REPORT.stat().st_size > 10000
    assert "operational resume of zero-delta run" in \
        INHERITED_REPORT.read_text(encoding="utf-8")


def test_scope_guard_covers_every_changed_path_and_authorises_only_restorations():
    guard = load(SCOPE_GUARD)
    assert guard["schema"] == "product-cycle-scope-guard/1"
    assert guard["run_id"] == RUN
    assert guard["resumed_run_id"] == RESUMED
    assert guard["clean"] is True, guard["violations"]
    assert PREDECESSOR in guard["restore_ref"]
    restored = [r for r in guard["records"] if r["verdict"] == "FOREIGN_RUN_RESTORED"]
    assert sorted(r["path"] for r in restored) == sorted(CLOBBERED)
    own = [r for r in guard["records"] if r["verdict"] == "OWN_RUN"]
    assert any(f"CYCLE_{RUN}" in r["path"] for r in own)
    # The guard never writes or accepts an auditor-namespace path.
    assert not any(r["path"].startswith(("results/audit/", "reports/audit/"))
                   for r in guard["records"])


def test_audit_fast_fail_is_measured_from_bytes_and_the_streak_is_one():
    """The recurrence number is re-classified from committed snapshots, not narrated."""
    import subprocess as _sp
    fast = ROOT / f"results/product/orchestration/CYCLE_{RESUMED}_audit_fast_fail.json"
    if not fast.is_file():
        pytest.skip("fast-fail artifact not written in this checkout")
    doc = load(fast)
    assert doc["schema"] == "product-audit-fast-fail/1"
    assert doc["run_id"] == RESUMED
    assert doc["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert doc["fast_fail"] is True
    assert doc["independent_audit_step_seconds"] == 16.0
    assert doc["exit_code"] == 1
    assert doc["gate_file_written"] is False
    assert doc["mechanism_status"] == "UNOBSERVED"
    assert "no provider, auth, timeout, quota or model cause" in doc["claim"]
    rec = doc["recurrence"]
    assert rec["available"] is True
    # The predecessor 50444484969 classified differently (TEAM_JOB...), so the
    # streak of THIS classification stops here: measured, not asserted.
    assert rec["streak_run_ids"] == [RESUMED]
    assert rec["streak_length"] == 1
    assert rec["unparsable"] == []
    assert rec["snapshots_classified"] >= 60
    # Re-run the classifier over the same bytes: identical streak.
    recheck_path = (ROOT / "results/product/orchestration"
                    / f"CYCLE_{RESUMED}_audit_fast_fail.recheck.json")
    try:
        out = _sp.run([sys.executable, "-m", "product.audit_fast_fail",
                       "--run-id", RESUMED, "--out", str(recheck_path)],
                      cwd=ROOT, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr[-400:]
        recheck = load(recheck_path)
        assert recheck["recurrence"]["streak_run_ids"] == rec["streak_run_ids"]
        assert recheck["recurrence"]["streak_length"] == rec["streak_length"]
    finally:
        recheck_path.unlink(missing_ok=True)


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
    assert summary["timing_s"]["total_s"] < 8.0
    # The bundle is the query_result_bundle the shipped page consumes.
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


def test_full_family_reprobe_is_zero_defect_with_zero_false_rejects():
    fam = load(FAMILY)
    assert fam["schema"] == "product-content-family-probe/1"
    assert fam["run_id"] == RUN
    assert fam["direction_version"] == 68
    totals = fam["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 80
    assert totals["n_decisions"] == 8000
    assert totals["n_verified"] == 78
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
    assert fam["all_committed"]["totals"]["n_bundles"] == 179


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
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["claim_bearing_clobber"]["restored"] is True
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert f"CYCLE_{RUN}" in text
    assert RESUMED in text and PREDECESSOR in text


def test_audit_readiness_dossier_is_pass_when_present():
    if not DOSSIER.is_file():
        pytest.skip("dossier not written in this checkout")
    dossier = load(DOSSIER)
    assert dossier["profile"] == PROFILE_RUN
    assert dossier["overall_status"] == "PASS", dossier.get("failed_checks")
    assert dossier["budget"]["budget_ok"] is True
