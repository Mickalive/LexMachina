"""Operational resume 53234030647: verify snapshot 53231690662 and diagnose its audit failure.

Chain being resumed (all UNADJUDICATED, none accepted by narrative):

* 53228607311 -- valid FAST-MVP zoom/pan delta; audit job died at
  "Independent audit" because opencode/big-pickle answered "Free usage limit
  reached" (no gate, integrate skipped).
* 53229956319 -- resume of 53228607311; produced only 24 query-cache rewrites
  (CACHE_ONLY_DELTA_NO_DELIVERABLE) and its audit job hit the same refusal.
* 53231690662 -- resume of 53229956319; its team job succeeded and persisted a
  real 17-file repair snapshot (0c21ad95: audit-step log evidence parser,
  observed_audit_log/cache_only dossier support, cache-manifest re-freeze
  repair, cycle test/report/state), but its audit job died at "Independent
  audit" in 16 s because the pool had rotated and the newly selected free slot
  (opencode/nemotron-3.5-lightning-free, index 1) answered "Free usage limit
  reached"; wrapper exited 1 without retrying, no gate was written and
  integrate was skipped.

This test locks the current resume fail-closed:

* the new committed audit log (token-free, sha256-pinned) and parser classify
  53231690662's audit failure as AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT on the
  rotated model slot, and the control-plane wording is derived from the
  observed run rather than a hard-coded model name;
* the committed run/jobs snapshot and resume diagnosis show team job success,
  a real 17-file COMMITTED_DELTA over 53229956319 (not cache-only), a 16 s
  audit-step failure, no gate and UNADJUDICATED adjudication;
* the resumed snapshot's work (53231690662's audit-readiness repair, frozen
  cache manifest and prior dossier) is preserved and still verified; the
  content-family fixed-path measurement is consumed unchanged;
* the audit-readiness instrument knows a new profile for 53234030647 and its
  check_resumed_diagnosis passes, while the historical 53231690662 profile
  still resolves unchanged;
* state attribution names this executing run, keeps the fail-closed posture
  and the accepted pointer's both-halves evidence, and preserves the prior
  resume block;
* the report names the diagnosis and claim ceiling.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "53234030647"
RESUMED_RUN_ID = "53231690662"
PREDECESSOR_RUN_ID = "53229956319"
SNAPSHOT_HEAD = "0c21ad954ea24a8bee88292acc07d8a7d51819ea"
PREDECESSOR_HEAD = "9b2028241538ef45e6c4a3fd164ebf6dc636a221"
SELECTED_MODEL = "opencode/nemotron-3.5-lightning-free"
SELECTED_INDEX = "1"
REQUESTED_MODEL = "opencode/x-preview-f-free"
QUOTA_MESSAGE = (
    "Free usage limit reached. Connect a provider or subscribe to OpenCode Go "
    "to keep going, or switch models."
)

STATE = ROOT / "state" / "product.json"
ORCH = ROOT / "results" / "product" / "orchestration"
LOGS_DIR = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_logs"
LOG_EVIDENCE = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_audit_step_log_evidence.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
PREVIOUS_DOSSIER = (
    ROOT / "results" / "product" / "audit_readiness"
    / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json")
CONTENT_FAMILY = (
    ROOT / "results" / "product" / "counter_content_family"
    / "CYCLE_40257275384.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"


def _load(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_audit_step_log_evidence_names_the_rotated_free_slot():
    ev = _load(LOG_EVIDENCE)
    assert ev["schema"] == "product-audit-step-log-evidence/1"
    assert ev["resuming_run_id"] == EXECUTING_RUN_ID
    assert ev["logs_endpoint_status"] == 200
    assert set(ev["runs"]) == {RESUMED_RUN_ID}
    entry = ev["runs"][RESUMED_RUN_ID]
    assert entry["present"] is True
    assert entry["classification"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
    pool = entry["model_pool"]
    assert pool["size"] == "4"
    assert pool["slot"] == RESUMED_RUN_ID
    assert pool["requested"] == REQUESTED_MODEL
    assert pool["selected"] == SELECTED_MODEL
    assert pool["index"] == SELECTED_INDEX
    assert entry["exit_codes"] == [1]
    assert entry["attempts"] == [{"attempt": 1, "max_attempts": 8}]
    assert entry["quota_error"]["message"] == QUOTA_MESSAGE
    markers = entry["markers"]
    assert markers["free_usage_limit"] is True
    assert markers["non_transient_failure"] is True
    assert markers["agent_card_ok"] is True
    assert markers["quantum_expired"] is False

    log_path = Path(entry["file"])
    if not log_path.is_absolute():
        log_path = ROOT / log_path
    assert log_path.is_file(), log_path
    raw_bytes = log_path.read_bytes()
    assert entry["sha256"] == hashlib.sha256(raw_bytes).hexdigest()
    assert entry["bytes"] == len(raw_bytes)
    text = raw_bytes.decode("utf-8", errors="replace")
    assert "ghs_" not in text, "committed audit logs must be token-free"
    assert f"selected={SELECTED_MODEL} index={SELECTED_INDEX}" in text
    assert "Free usage limit reached" in text

    assert ev["observed_failure_classes"] == [
        "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"]
    joined = json.dumps(ev.get("control_plane_items") or [])
    assert "quota" in joined.lower()
    assert SELECTED_MODEL in joined
    assert f"run {RESUMED_RUN_ID}" in joined
    assert "NETWORK_RE" in joined
    assert "run-ox-with-retry" in joined


def test_log_parser_and_control_plane_wording_are_non_vacuous():
    from product import audit_step_log_evidence as asle

    raw = (LOGS_DIR / f"{RESUMED_RUN_ID}_audit_independent_audit.log").read_text(
        encoding="utf-8", errors="replace")
    rec = asle.parse_audit_log(raw)
    assert rec["classification"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
    assert rec["model_pool"]["selected"] == SELECTED_MODEL
    assert rec["model_pool"]["index"] == SELECTED_INDEX
    assert rec["exit_codes"] == [1]
    assert rec["markers"]["quantum_expired"] is False

    # The control-plane wording must follow whatever run/model the evidence
    # contains; a hard-coded model name would fail this synthetic record.
    items = asle._control_plane_items({
        "999": {
            "present": True,
            "model_pool": {
                "selected": "example/synthetic-free-model",
                "index": "7",
                "requested": "example/requested",
            },
        },
    })
    joined = json.dumps(items)
    assert "run 999" in joined
    assert "example/synthetic-free-model" in joined
    assert "index 7" in joined
    assert SELECTED_MODEL not in joined


def test_raw_job_snapshot_is_committed_and_consistent():
    snap = _load(RAW)
    assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
    assert snap["logs_endpoint_status"] == 200
    assert snap["run"]["id"] == int(RESUMED_RUN_ID)
    assert snap["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in snap["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"


def test_resume_diagnosis_records_committed_delta_and_audit_mechanism():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert 0 < orch["audit"]["independent_audit_step_seconds"] <= 120
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert orch["adjudication"]["verdict_written"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 17
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert len(sample) == 17
    assert any(s == "product/audit_step_log_evidence.py" for s in sample)
    assert any(s == "product/tests/test_cycle_53231690662.py" for s in sample)
    assert any(s == "results/product/CYCLE_53231690662_cache_manifest.json"
               for s in sample)
    assert any(s == "reports/product/CYCLE_53231690662.md" for s in sample)
    assert any(s == "state/product.json" for s in sample)
    assert not all(s.startswith("results/product/query_cache/") for s in sample)

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_resumed_work_and_frozen_cache_manifest_are_preserved():
    from product import audit_readiness as ar
    from product import cache_rewrite_attribution as cra

    prev = _load(PREVIOUS_DOSSIER)
    assert prev["overall_status"] == "PASS"
    assert prev["failed_checks"] == []
    assert prev["skipped_checks"] == []

    for rel in (
        "product/audit_step_log_evidence.py",
        "product/audit_step_diagnosis.py",
        "product/resume_snapshot_diagnosis.py",
        "product/cache_rewrite_attribution.py",
        "product/tests/test_cycle_53231690662.py",
        f"reports/product/CYCLE_{RESUMED_RUN_ID}.md",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_audit_step_log_evidence.json",
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json",
        f"results/product/CYCLE_{RESUMED_RUN_ID}_cache_manifest.json",
    ):
        assert (ROOT / rel).is_file(), rel

    snap = cra.newest_snapshot()
    assert snap is not None
    assert snap.name == f"CYCLE_{RESUMED_RUN_ID}_cache_manifest.json"
    payload = _load(snap)
    entries = {str(e["path"]): str(e["sha256"]) for e in payload["entries"]}
    tree = cra.current_tree_integrity(entries)
    assert tree["intact"], (
        f"frozen manifest does not match tree: {tree['n_mismatch']} mismatched, "
        f"{tree['n_missing']} missing")

    # Consume the accepted fixed-path content-family measurement unchanged.
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 49
    assert totals["n_decisions"] == 4900
    assert totals["n_verified"] == 55
    assert totals["n_verified_defective"] == 0
    assert all(v == 0 for v in totals["defect_histogram"].values())
    assert cf["false_reject_count"] == 0
    assert cf["ordered_work_2_full_success_rule"]["met"] is True

    # The new profile pins that same measurement rather than re-deriving it.
    pinned = ar.select_profile(EXECUTING_RUN_ID)["content_family_expected"]
    assert pinned == {
        "n_bundles": 49,
        "n_decisions": 4900,
        "n_verified": 55,
        "n_verified_defective": 0,
        "false_reject_count": 0,
    }


def test_cache_rewrite_attribution_check_is_green():
    proc = subprocess.run(
        [sys.executable, "product/cache_rewrite_attribution.py", "--check"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_audit_readiness_profile_passes_and_history_is_preserved():
    from product import audit_readiness as ar

    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["mechanism_kind"] == "observed_audit_log"
    assert prof["delta_kind"] == "committed"
    assert prof["selected_model"] == SELECTED_MODEL
    assert prof["requested_model"] == REQUESTED_MODEL
    assert prof["audit_failure_class"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
    assert prof["exit_code"] == 1
    assert prof["changed_files"] == 17
    for key in ("raw", "resume_diag", "audit_log_evidence",
                "inherited_report", "current_report"):
        assert Path(prof[key]).is_file(), (key, prof[key])

    # The previous cycle's profile must keep resolving to its own run facts so
    # its committed dossier stays reproducible.
    old = ar.select_profile(RESUMED_RUN_ID)
    assert old["resumed_run_id"] == PREDECESSOR_RUN_ID
    assert old["selected_model"] == "opencode/big-pickle"

    ar.PROFILE.clear()
    ar.PROFILE.update(prof)
    try:
        check = ar.check_resumed_diagnosis()
    finally:
        ar.PROFILE.clear()
    assert check["status"] == "PASS", check


def test_state_is_honest_and_fail_closed():
    from product.state_contract import accepted_pointer_evidence

    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert int(st["current_cycle_run_id"]) == int(EXECUTING_RUN_ID)
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["owner_decision_required"] is False
    assert st["frozen_bars_met"] is False

    pointer = accepted_pointer_evidence(st, ROOT)
    assert pointer["problems"] == [], pointer
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    rec = st["next_recommendation"]
    assert "NEXT:" in rec
    assert "audit" in rec.lower() or "resume" in rec.lower()
    assert "UNADJUDICATED" in rec
    assert "40284658455" in rec

    # Prior resume block must survive unchanged in substance.
    prev_block = st[f"cycle_{RESUMED_RUN_ID}_operational_resume"]
    assert prev_block["run_id"] == int(RESUMED_RUN_ID)
    assert prev_block["resumed_snapshot"]["run_id"] == int(PREDECESSOR_RUN_ID)

    block = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert block["run_id"] == int(EXECUTING_RUN_ID)
    assert block["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert block["resumed_snapshot"]["predecessor_run_id"] == int(
        PREDECESSOR_RUN_ID)
    assert block["resumed_snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert block["resumed_snapshot"]["predecessor_team_ref_head"] == (
        PREDECESSOR_HEAD)
    assert block["diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}"
        "_resume_diagnosis.json")
    assert block["audit_log_evidence"] == (
        f"results/product/orchestration/CYCLE_{EXECUTING_RUN_ID}"
        "_audit_step_log_evidence.json")
    af = block["audit_failure"]
    assert af["classification"] == "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT"
    assert af["mechanism_status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert af["selected_model"] == SELECTED_MODEL
    assert af["requested_model"] == REQUESTED_MODEL
    assert af["pool_index"] == SELECTED_INDEX
    assert af["exit_code"] == 1
    assert af["quantum_expired"] is False
    assert af["failed_step"] == "Independent audit"
    assert 0 < af["independent_audit_step_seconds"] <= 120
    assert af["gate_written"] is False
    assert "Free usage limit reached" in af["message"]
    dd = block["durable_delta"]
    assert dd["classification"] == "COMMITTED_DELTA"
    assert dd["changed_files"] == 17
    assert dd["snapshot_head"] == SNAPSHOT_HEAD
    assert dd["predecessor_head"] == PREDECESSOR_HEAD
    assert block["cache_snapshot"] == (
        f"results/product/CYCLE_{RESUMED_RUN_ID}_cache_manifest.json")
    assert block["audit_readiness_dossier"] == (
        f"results/product/audit_readiness/CYCLE_{EXECUTING_RUN_ID}"
        "_audit_readiness.json")
    assert block["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py")
    assert block["report"] == f"reports/product/CYCLE_{EXECUTING_RUN_ID}.md"
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["continue_recommended"] is True

    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert RESUMED_RUN_ID in hist
    assert "PASS" not in str(hist[RESUMED_RUN_ID].get("audit_gate") or "").upper()
    assert EXECUTING_RUN_ID in hist
    assert "PASS" not in str(hist[EXECUTING_RUN_ID].get("audit_gate") or "").upper()
    assert hist[EXECUTING_RUN_ID]["status"] == (
        "OPERATIONAL_RESUME_AUDIT_READINESS_VERIFIED")

    # No producer-minted auditor gate for either run.
    for rid in (EXECUTING_RUN_ID, RESUMED_RUN_ID):
        gate = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{rid}_GATE.json")
        assert not gate.exists(), gate


def test_report_names_the_diagnosis_and_claim_ceiling():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        f"**Run:** {EXECUTING_RUN_ID}",
        RESUMED_RUN_ID,
        PREDECESSOR_RUN_ID,
        "AUDIT_AGENT_MODEL_FREE_USAGE_LIMIT",
        "Free usage limit reached",
        SELECTED_MODEL,
        "COMMITTED_DELTA",
        "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM",
        "UNADJUDICATED",
        "human_gate_ready**: false",
        "machine_gate_ready**: false",
        "continue_recommended**: **true**",
        "frozen",
        "Claim ceiling",
        f"CYCLE_{RESUMED_RUN_ID}_cache_manifest.json",
    ):
        assert needle in text, needle
    assert "ghs_" not in text
