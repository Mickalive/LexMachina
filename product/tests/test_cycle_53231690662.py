"""Operational resume 53231690662: audit-readiness repair of snapshot 53229956319.

Chain diagnosed here (all UNADJUDICATED, none accepted by narrative):

* 53228607311 -- valid FAST-MVP zoom/pan delta (de6c8a4b), team job green;
  its audit job died at "Independent audit" in 18 s because the selected
  free-pool model opencode/big-pickle answered "Free usage limit reached" and
  the wrapper treated the exit as non-transient without retrying (no gate,
  no /audit ref, integrate skipped).
* 53229956319 -- operational resume of 53228607311. Its team job succeeded in
  ~12.5 min but produced ONLY 24 tracked query-cache rewrites (live retrieval
  side effects of verification calls; no code, test, report, diagnosis or
  state change). Its audit job died in 16 s with the SAME free-usage-limit
  refusal; again no gate and no /audit ref.

This test locks the resume's durable repairs fail-closed:

* the audit-step log evidence parser/artifact names the observed cause
  (AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT) for both runs from committed job logs
  (HTTP 200, token-free, sha256-pinned);
* resume_snapshot_diagnosis classifies a cache-only snapshot delta as
  CACHE_ONLY_DELTA_NO_DELIVERABLE (never COMMITTED_DELTA, never ZERO);
* the frozen cache manifest in force matches the working tree again: the
  re-freeze supersedes the NEWEST snapshot (not the original 38759730609 with
  its stale reason), lists every drifted entry with the commit that last
  changed it, and product/cache_rewrite_attribution.py --check is green
  (it was failing with 23 mismatched entries before this cycle);
* the audit-readiness instrument knows both the observed-audit-log mechanism
  kind and the cache-only delta kind, and its dossier profile for this resume
  passes check_resumed_diagnosis;
* the inherited lane deliverable (53228607311 zoom/pan viewport) is preserved
  and still measured true on this head; the snapshot is audit-ready and
  UNADJUDICATED;
* state attribution names the EXECUTING run (53231690662), keeps the
  fail-closed posture and the accepted pointer's both-halves evidence.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "53231690662"
RESUMED_RUN_ID = "53229956319"
PREDECESSOR_RUN_ID = "53228607311"
SNAPSHOT_HEAD = "9b2028241538ef45e6c4a3fd164ebf6dc636a221"
PREDECESSOR_HEAD = "de6c8a4b50e5553506396cd8d9e7a5fc1cda4d66"
SELECTED_MODEL = "opencode/big-pickle"

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
LOGS_DIR = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_logs"
LOG_EVIDENCE = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_audit_step_log_evidence.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
RAW_PRED = ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_run_jobs_raw.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"


def _load(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_audit_step_log_evidence_names_the_free_usage_limit_for_both_runs():
    ev = _load(LOG_EVIDENCE)
    assert ev["schema"] == "product-audit-step-log-evidence/1"
    assert ev["resuming_run_id"] == EXECUTING_RUN_ID
    assert ev["logs_endpoint_status"] == 200
    assert set(ev["runs"]) == {RESUMED_RUN_ID, PREDECESSOR_RUN_ID}
    for rid, entry in ev["runs"].items():
        assert entry["present"] is True, rid
        assert entry["classification"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT", rid
        assert entry["model_pool"]["selected"] == SELECTED_MODEL, rid
        assert entry["model_pool"]["requested"] == "opencode/x-preview-f-free", rid
        assert entry["exit_codes"] == [1], rid
        assert entry["markers"]["free_usage_limit"] is True, rid
        assert entry["markers"]["non_transient_failure"] is True, rid
        assert entry["markers"]["quantum_expired"] is False, rid
        assert "Free usage limit reached" in entry["quota_error"]["message"]
        log_path = Path(entry["file"])
        if not log_path.is_absolute():
            log_path = ROOT / log_path
        assert log_path.is_file(), log_path
        raw = log_path.read_bytes()
        assert entry["sha256"] == hashlib.sha256(raw).hexdigest(), rid
        assert entry["bytes"] == len(raw), rid
        text = raw.decode("utf-8", errors="replace")
        assert "ghs_" not in text, "committed audit logs must be token-free"
    classes = ev["observed_failure_classes"]
    assert classes == ["AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"]
    joined = json.dumps(ev.get("control_plane_items") or [])
    assert "quota" in joined.lower()
    assert "run-ox-with-retry" in joined or "NETWORK_RE" in joined


def test_audit_log_parser_distinguishes_failure_classes():
    from product import audit_step_log_evidence as asle

    quota = (
        "LEX_MODEL_POOL size=4 slot=1 requested=opencode/x-preview-f-free "
        "selected=opencode/big-pickle index=2\n"
        "Error: Free usage limit reached. Connect a provider or subscribe to "
        "OpenCode Go to keep going, or switch models.\n"
        "OpenCode failed without transient/auth signature (rc=1)\n"
        "##[error]Process completed with exit code 1.\n"
    )
    rec = asle.parse_audit_log(quota)
    assert rec["classification"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
    assert rec["model_pool"]["selected"] == SELECTED_MODEL
    assert rec["exit_codes"] == [1]
    assert rec["markers"]["quantum_expired"] is False

    quantum = (
        "##[error]Process completed with exit code 78.\n"
        "##[error]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=1\n"
    )
    rec_q = asle.parse_audit_log(quantum)
    assert rec_q["classification"] == "AUDIT_WORK_QUANTUM_EXPIRED"
    assert rec_q["markers"]["quantum_expired"] is True

    parameter = (
        "Upstream request failed: [unsupported_parameter] "
        "Unrecognized request argument supplied: permissions.\n"
        "##[error]Process completed with exit code 1.\n"
    )
    rec_p = asle.parse_audit_log(parameter)
    assert rec_p["classification"] == "AUDIT_MODEL_UPSTREAM_REJECTED_REQUEST_PARAMETER"

    assert asle.parse_audit_log("nothing familiar\n")["classification"] == (
        "UNCLASSIFIED_AUDIT_FAILURE")


def test_raw_job_snapshots_are_committed_and_consistent():
    for path, rid in ((RAW, RESUMED_RUN_ID), (RAW_PRED, PREDECESSOR_RUN_ID)):
        snap = _load(path)
        assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
        assert snap["logs_endpoint_status"] == 200
        assert snap["run"]["id"] == int(rid)
        jobs = {j["name"]: j for j in snap["jobs"]}
        assert jobs["team"]["conclusion"] == "success", rid
        assert jobs["audit"]["conclusion"] == "failure", rid
        team_steps = {s["name"]: s["conclusion"]
                      for s in jobs["team"]["steps"]}
        audit_steps = {s["name"]: s["conclusion"]
                       for s in jobs["audit"]["steps"]}
        assert team_steps["Run lane cycle"] == "success", rid
        assert audit_steps["Independent audit"] == "failure", rid
        assert audit_steps["Enforce audit scope and read gate"] == "skipped", rid
        assert jobs["integrate"]["conclusion"] == "skipped", rid


def test_resume_diagnosis_classes_cache_only_delta_and_audit_log_mechanism():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["independent_audit_step_seconds"] <= 120
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert orch["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "CACHE_ONLY_DELTA_NO_DELIVERABLE"
    assert delta["changed_files"] == 24
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert sample and all(s.startswith("results/product/query_cache/")
                          for s in sample)
    assert len(sample) == 20

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_delta_classification_keeps_non_cache_commits_as_committed():
    """Non-vacuity control: only query-cache-only deltas get the new class."""
    from product import resume_snapshot_diagnosis as rsd

    cache_only = rsd._delta(
        f"origin/cycle/core/product/{RESUMED_RUN_ID}/team",
        f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team",
    )
    assert cache_only["classification"] == "CACHE_ONLY_DELTA_NO_DELIVERABLE"
    assert cache_only["changed_files"] == 24

    committed = rsd._delta(
        f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team",
        "origin/lab/product",
    )
    assert committed["classification"] == "COMMITTED_DELTA"
    assert committed["changed_files"] > 0


def test_refrozen_cache_manifest_supersedes_newest_and_matches_the_tree():
    from product import cache_rewrite_attribution as cra

    snap = cra.newest_snapshot()
    assert snap is not None
    assert snap.name == f"CYCLE_{EXECUTING_RUN_ID}_cache_manifest.json"
    payload = _load(snap)
    assert payload["schema"] == "product-cache-manifest/2"
    assert payload["run_id"] == int(EXECUTING_RUN_ID)
    assert payload["supersedes"]["path"] == (
        "results/product/CYCLE_39799042649_cache_manifest.json")
    counts = payload["supersedes"]["drift_counts"]
    assert counts == {"rewritten": 23, "added": 430, "removed": 0}
    drift = payload["drift_since_superseded"]
    assert len(drift) == counts["rewritten"] + counts["added"] + counts["removed"]
    assert all(row.get("attributed") is True for row in drift)
    assert all(row.get("last_changed_commit") for row in drift)
    changed_in_snapshot_run = [
        row for row in drift
        if row.get("last_changed_commit") == SNAPSHOT_HEAD
        and row["kind"] == "rewritten_since_superseded"
    ]
    assert len(changed_in_snapshot_run) == 9

    entries = {str(e["path"]): str(e["sha256"]) for e in payload["entries"]}
    tree = cra.current_tree_integrity(entries)
    assert tree["intact"], (
        f"snapshot in force does not match tree: {tree['n_mismatch']} "
        f"mismatched, {tree['n_missing']} missing")

    # snapshot_payload itself defaults to the newest snapshot (bug fix:
    # earlier versions always pointed at the original 38759730609 manifest).
    fresh = cra.snapshot_payload(None)
    assert fresh["supersedes"]["path"] == str(snap.relative_to(ROOT))


def test_cache_rewrite_attribution_check_is_green():
    proc = subprocess.run(
        [sys.executable, "product/cache_rewrite_attribution.py", "--check"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_audit_readiness_profile_knows_this_failure_mode_and_passes():
    from product import audit_readiness as ar

    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["delta_kind"] == "cache_only"
    assert prof["selected_model"] == SELECTED_MODEL
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 24
    assert Path(prof["raw"]).is_file()
    assert Path(prof["resume_diag"]).is_file()
    assert Path(prof["audit_log_evidence"]).is_file()
    assert ar.select_profile(RESUMED_RUN_ID) == prof

    ar.PROFILE.clear()
    ar.PROFILE.update(prof)
    try:
        check = ar.check_resumed_diagnosis()
    finally:
        ar.PROFILE.clear()
    assert check["status"] == "PASS", check


def test_inherited_zoom_pan_deliverable_is_preserved_and_still_true():
    from product import resume_snapshot_diagnosis as rsd

    # The snapshot's predecessor diff is exactly the 53228607311 zoom/pan
    # delta; the cache-only snapshot on top carries no code change.
    committed = rsd._delta(
        f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team",
        "origin/lab/product",
    )
    sample = committed["changed_paths_sample"]
    assert any("product/static/query.html" in p for p in sample), sample
    assert any("product/tests/test_map_zoom_pan_53228607311.py" in p
               for p in sample), sample

    probe = _load(ROOT / "results" / "product" / "map_zoom_pan"
                  / f"CYCLE_{PREDECESSOR_RUN_ID}.json")
    assert probe["all_invariants"] is True
    assert probe["failed_invariants"] == []
    assert str(probe["run_id"]) == PREDECESSOR_RUN_ID
    assert (ROOT / "reports" / "product"
            / f"CYCLE_{PREDECESSOR_RUN_ID}.md").is_file()
    assert (ROOT / "product" / "tests"
            / f"test_map_zoom_pan_{PREDECESSOR_RUN_ID}.py").is_file()

    if shutil.which("node"):
        out = Path("/tmp") / f"lex_zoom_probe_{EXECUTING_RUN_ID}.json"
        proc = subprocess.run(
            ["node", "product/map_zoom_pan_probe.js",
             "results/product/CYCLE_fixture_bundle.json",
             "--run-id", EXECUTING_RUN_ID, "--out", str(out)],
            cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            check=False)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        fresh = _load(out)
        assert fresh["all_invariants"] is True
        assert fresh["failed_invariants"] == []


def test_state_is_honest_and_fail_closed():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    # Later operational resumes legitimately advance current_cycle_run_id to
    # the executing run; this cycle's claim is that 53231690662 was named when
    # it was the executing run, never that future cycles cannot advance it.
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["owner_decision_required"] is False
    assert st["frozen_bars_met"] is False

    # Accepted pointer is not advanced by this resume and its both-halves
    # evidence still verifies from the committed tree.
    from product.state_contract import accepted_pointer_evidence
    pointer = accepted_pointer_evidence(st, ROOT)
    assert pointer["problems"] == [], pointer
    assert st["accepted_run_id"] == "CYCLE_40284658455"

    block = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert block["run_id"] == int(EXECUTING_RUN_ID)
    assert block["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert block["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert block["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert block["diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
    assert block["audit_log_evidence"] == (
        f"results/product/orchestration/CYCLE_{EXECUTING_RUN_ID}"
        "_audit_step_log_evidence.json")
    assert block["audit_failure"]["classification"] == (
        "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT")
    assert block["audit_failure"]["selected_model"] == SELECTED_MODEL
    assert block["audit_failure"]["exit_code"] == 1
    assert block["durable_delta"]["classification"] == (
        "CACHE_ONLY_DELTA_NO_DELIVERABLE")
    assert block["durable_delta"]["changed_files"] == 24
    assert block["cache_snapshot"] == (
        f"results/product/CYCLE_{EXECUTING_RUN_ID}_cache_manifest.json")
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["continue_recommended"] is True

    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert RESUMED_RUN_ID in hist
    assert "CACHE_ONLY" in hist[RESUMED_RUN_ID]["status"]
    assert "PASS" not in str(hist[RESUMED_RUN_ID].get("audit_gate") or "").upper()
    assert EXECUTING_RUN_ID in hist
    assert "PASS" not in str(hist[EXECUTING_RUN_ID].get("audit_gate") or "").upper()


def test_report_names_the_diagnosis_and_claim_ceiling():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        f"Run:** {EXECUTING_RUN_ID}", RESUMED_RUN_ID, PREDECESSOR_RUN_ID,
        "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT", "Free usage limit reached",
        SELECTED_MODEL, "CACHE_ONLY_DELTA_NO_DELIVERABLE",
        "CACHE_ONLY_DELTA", "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM",
        "UNADJUDICATED", "human_gate_ready**: false",
        "machine_gate_ready**: false", "continue_recommended**: **true**",
        "frozen", "Claim ceiling", "CYCLE_53231690662_cache_manifest.json",
    ):
        assert needle in text, needle
    assert "ghs_" not in text
