"""Operational resume 52637201617: audit-readiness resume of snapshot 52635740205.

Run 52635740205 (query-map viewport) SUCCEEDED as a producer - team job green,
8-file durable delta persisted - and then died in the independent-audit job
after 16.0 s with exit code 1 because the model the pool selected answered
``Free usage limit reached``, a sentence the retry wrapper's auth/transient
patterns do not match, so it stopped without rotating the pool.  No gate was
written, no /audit ref exists, and the run stayed UNADJUDICATED.  The
immediately preceding cycle's audit job (52615908720) died the same way, so
the class is observed twice from committed job logs, not inferred.

This test locks the resume end to end:

* the resume diagnosis and the raw run/jobs snapshot pin the OBSERVED
  mechanism (``OBSERVED_LOGS_AVAILABLE_NO_QUANTUM``, logs HTTP 200, exit 1,
  quantum never reached) and the workflow classification
  ``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE``;
* the lane-cycle log-evidence artifact classifies BOTH audit legs as
  ``MODEL_FREE_USAGE_LIMIT_REACHED`` from their own committed ``*_audit.log``
  bytes (the team lane-cycle logs are green and are recorded as candidates,
  not misread as failures), with the wrapper/quotas control-plane gaps
  recorded - never edited - under their owning component;
* the audit-readiness instrument gains a first-class profile for this run and
  its C1 claim words the OBSERVED cause (free-quota exhaustion on the audit
  job), not the model-gateway wording used for other observed_log runs;
* state attributes the EXECUTING run (int), keeps the fail-closed posture and
  the accepted pointer (CYCLE_40284658455 / 7be4480e), and records both runs
  in run_history without laundering either into accepted;
* no gate is minted anywhere: no results/audit/product gate file, no /audit
  ref for the resumed or executing run;
* the resumed viewport deliverable is still green on this head: probe
  13/13 invariants, page contract PASS 108, committed artifact reproduces.

No frozen bar, rubric, threshold or serve verdict is touched; zero external
spend; posture stays fail-closed.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52637201617"
RESUMED_RUN_ID = "52635740205"
PREDECESSOR_RUN_ID = "52615908720"
FREE_USAGE_CLASS = "MODEL_FREE_USAGE_LIMIT_REACHED"
DIAG_CLASS = "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"

STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
ORCH = ROOT / "results" / "product" / "orchestration"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
ORCH_EVIDENCE = ORCH / f"CYCLE_{RESUMED_RUN_ID}_orchestration.json"
LOG_EV = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
ARTIFACT = (ROOT / "results" / "product" / "map_viewport"
            / f"CYCLE_{RESUMED_RUN_ID}.json")
VIEWPORT_TEST = ROOT / "product" / "tests" / f"test_map_viewport_{RESUMED_RUN_ID}.py"
PROBE = ROOT / "product" / "map_viewport_probe.js"
VERIFY = ROOT / "product" / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
NODE = shutil.which("node")

STATE_BLOCK = f"cycle_{EXECUTING_RUN_ID}_operational_resume"
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{EXECUTING_RUN_ID}_GATE.json"
RESUMED_GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{RESUMED_RUN_ID}_GATE.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def _readiness() -> dict:
    """One in-process audit-readiness run (no cycle-test/smoke recursion)."""
    from product import audit_readiness as ar
    return ar.run(EXECUTING_RUN_ID, include_tests=False, include_smoke=False)


# ---------------------------------------------------------------- diagnosis


def test_resume_diagnosis_pins_the_observed_audit_step_failure():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == DIAG_CLASS
    # The producer leg was GREEN: this is an audit-job failure, not a
    # producer failure, and the diagnosis must not say otherwise.
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["failed_step"] is None
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] is None
    assert mech["exit_code"] == 1

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 8
    sample = " ".join(delta["changed_paths_sample"])
    assert "product/map_viewport_probe.js" in sample
    assert f"test_map_viewport_{RESUMED_RUN_ID}.py" in sample

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


def test_orchestration_evidence_records_the_two_leg_outcome():
    rec = _load(ORCH_EVIDENCE)
    assert rec["run_id"] == int(RESUMED_RUN_ID)
    assert rec["observation"]["conclusion"] == "failure"
    assert rec["job_conclusions"] == {
        "audit": "failure", "integrate": "skipped",
        "resilience": "success", "team": "success",
    }
    cls = rec["classification"]
    assert cls["class"] == "AUDIT_STEP_FAILED_NO_GATE"
    assert cls["producing_snapshot_survived"] is True
    evidence = " ".join(cls["evidence"])
    assert "Independent audit" in evidence and "16.0 s" in evidence
    assert "gate-reader step concluded 'skipped'" in evidence
    # Re-derivation from the committed raw snapshot must agree with the
    # classification this cycle published.
    from product import audit_step_diagnosis as asd
    fresh = asd.classify(_load(RAW))
    assert fresh["classification"] == DIAG_CLASS
    assert fresh["team"]["conclusion"] == "success"
    assert fresh["audit"]["gate_file_written"] is False
    assert fresh["audit"]["independent_audit_step_seconds"] == 16.0


# ------------------------------------------------------------- log evidence


def test_log_evidence_names_the_free_usage_limit_class_for_both_audit_legs():
    ev = _load(LOG_EV)
    assert ev["schema"] == "product-lane-cycle-log-evidence/1"
    assert ev["resuming_run_id"] == EXECUTING_RUN_ID
    assert ev["logs_endpoint_status"] == 200
    assert ev["observed_failure_classes"] == [FREE_USAGE_CLASS]

    for run_id in (RESUMED_RUN_ID, PREDECESSOR_RUN_ID):
        entry = ev["runs"][run_id]
        # The CLASSIFYING log is the audit job's own agent log: both team
        # lane cycles succeeded, so preferring the team log would publish
        # UNCLASSIFIED for a run whose cause is stated verbatim.
        assert entry["classification"] == FREE_USAGE_CLASS, run_id
        assert entry["log_kind"] == "independent_audit", run_id
        assert entry["exit_codes"] == [1], run_id
        markers = entry["markers"]
        assert markers["free_usage_limit"] is True, run_id
        assert markers["quantum_expired"] is False, run_id
        assert markers["zero_delta_guard"] is False, run_id
        assert markers["agent_card_ok"] is True, run_id
        assert entry["model_pool"]["selected"], run_id
        kinds = {c["log_kind"]: c["classification"] for c in entry["logs"]}
        assert kinds["team_lane_cycle"] == "UNCLASSIFIED_LANE_CYCLE_FAILURE"
        assert kinds["independent_audit"] == FREE_USAGE_CLASS

    items = {c["item"] for c in ev["control_plane_items"]}
    assert "free_usage_limit_is_not_a_retryable_wrapper_signature" in items
    wrapper = next(c for c in ev["control_plane_items"]
                   if c["item"].startswith("free_usage_limit"))
    assert wrapper["owner"].startswith("control-plane")
    # Observed evidence, not a verdict: no run is labelled accepted/rejected.
    assert "no run is labelled accepted or rejected" in ev["meaning"]
    assert "ghs_" not in json.dumps(ev), "runner token leaked into evidence"


# ------------------------------------------------- audit-readiness dossier


def test_audit_readiness_instrument_models_this_failure_mode():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed_log"
    assert prof["lane_cycle_classification"] == FREE_USAGE_CLASS
    assert prof["classification"] == DIAG_CLASS
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["failed_job"] == "audit"
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 8
    assert prof["cycle_test"] == (
        f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py")
    assert prof["state_block"] == STATE_BLOCK
    # Unknown run ids still fail closed (no silent default inheritance).
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    rec = _readiness()
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["overall_status"] in ("PASS", "PARTIAL")
    assert rec["profile"] == RESUMED_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    # include_tests/include_smoke=False skips exactly these three; every
    # other check runs against the live tree and must be green.
    assert set(rec["skipped_checks"]) == {
        "cycle_test", "progressive_smoke", "mvp_core_tests"}
    by_id = {c["id"]: c for c in rec["checks"]}
    for check_id in ("runtime_preflight", "state_contract", "posture",
                     "resumed_diagnosis", "claim_artifacts", "audit_namespace"):
        assert by_id[check_id]["status"] == "PASS", check_id
    assert by_id["resumed_diagnosis"]["detail"]["mechanism_kind"] == "observed_log"
    assert by_id["resumed_diagnosis"]["detail"]["failed_job"] == "audit"
    assert by_id["resumed_diagnosis"]["detail"]["changed_files"] == 8

    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert "Free usage limit reached" in c1["claim"]
    assert RESUMED_RUN_ID in c1["claim"]
    assert "no work quantum was reached" in c1["claim"]
    c2 = next(c for c in rec["claims"] if c["id"] == "C2")
    assert "8-file durable delta" in c2["claim"]
    assert "UNADJUDICATED" in c2["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False
    assert rec["posture"]["frozen_bar_scored"] is False


def test_committed_audit_readiness_dossier_is_fail_closed():
    if not DOSSIER.is_file():
        pytest.skip("dossier is generated later in this same cycle "
                    "(bootstrap window); strict pins activate once committed")
    rec = _load(DOSSIER)
    assert rec["run_id"] == EXECUTING_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["profile"] == RESUMED_RUN_ID
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["overall_status"] in ("PASS", "PARTIAL")
    by_id = {c["id"]: c for c in rec["checks"]}
    assert by_id["resumed_diagnosis"]["status"] == "PASS"
    evidence = " ".join(by_id["resumed_diagnosis"]["evidence"])
    assert f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json" in evidence
    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert "Free usage limit reached" in c1["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False
    assert rec["audit_entry_points"]["current_report"] == (
        f"reports/product/CYCLE_{EXECUTING_RUN_ID}.md")
    assert "ghs_" not in json.dumps(rec), "runner token leaked into dossier"


# ------------------------------------------------------------------- state


def test_state_records_this_resume_fail_closed_and_keeps_the_accepted_pointer():
    st = _load(STATE)
    # The type is part of the contract: a string here broke three historical
    # non-regression assertions (str >= int) after cycle 52635740205.
    assert isinstance(st["current_cycle_run_id"], int)
    # Pointer pin, not an exact pin: later cycles legitimately advance
    # ``current_cycle_run_id`` past this cycle's run (cf. the same amendment
    # in test_cycle_40263666190_resume.py and test_cycle_40269774540_repair.py).
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID), (
        "current_cycle_run_id regressed below this cycle's executing run",
        st["current_cycle_run_id"], EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    assert st["lane"] == "product"

    blk = st[STATE_BLOCK]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["repair_round"] == 0
    assert blk["direction_version"] == 68
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"].startswith("75ab8d3b")
    for key in ("diagnosis", "raw_snapshot", "log_evidence",
                "audit_readiness_dossier"):
        ref = blk[key]
        assert ref.startswith("results/product/"), (key, ref)
        if key != "audit_readiness_dossier":
            assert (ROOT / ref).is_file(), ref
    assert FREE_USAGE_CLASS in json.dumps(blk)
    assert blk["observed_mechanism"]["classification"] == DIAG_CLASS
    assert blk["observed_mechanism"]["failed_job"] == "audit"
    assert blk["observed_mechanism"]["quantum_expired"] is False

    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])

    # Accepted pointer unchanged: no independent audit exists for this run,
    # so the pointer may not advance.
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")

    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert RESUMED_RUN_ID in hist
    resumed = hist[RESUMED_RUN_ID]
    assert resumed["audit_gate"] == "NONE_YET"
    assert "UNADJUDICATED" in resumed["summary"]
    assert EXECUTING_RUN_ID in hist
    mine = hist[EXECUTING_RUN_ID]
    assert "OPERATIONAL_RESUME" in mine["status"]
    assert mine["audit_gate"] == "NONE_YET"
    assert FREE_USAGE_CLASS in json.dumps(mine)
    assert "UNADJUDICATED" in mine["summary"]
    # Neither run may be laundered into accepted by narrative.
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate")).upper()

    nxt = st["next_recommendation"]
    assert "NEXT:" in nxt
    assert "resume" in nxt.lower()
    assert "audit" in nxt.lower()
    refs = " ".join(str(r) for r in st.get("evidence_refs") or [])
    for needle in (f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
                   f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json",
                   f"CYCLE_{EXECUTING_RUN_ID}.md",
                   f"test_cycle_{EXECUTING_RUN_ID}.py"):
        assert needle in refs, needle


# ------------------------------------------------------------- no gate mint


def test_no_gate_minted_and_no_audit_namespace_write():
    assert not GATE.exists(), "producer must never mint an audit gate"
    assert not RESUMED_GATE.exists(), "the resumed run has no gate either"
    for run in (EXECUTING_RUN_ID, RESUMED_RUN_ID):
        refs = _git("ls-remote", "--heads", "origin",
                    f"refs/heads/cycle/core/product/{run}/audit")
        assert refs == "", f"unexpected /audit ref for {run}: {refs}"
    if DOSSIER.is_file():
        rec = _load(DOSSIER)
        assert rec["posture"]["gate_minted"] is False
        assert rec["posture"]["audit_write_scope"].startswith("producer wrote")


# ------------------------------------------- resumed deliverable still green


def test_resumed_viewport_deliverable_is_still_green():
    assert VIEWPORT_TEST.is_file(), "resumed snapshot's viewport test missing"
    assert ARTIFACT.is_file(), "committed viewport artifact missing"
    record = _load(ARTIFACT)
    assert record["schema"] == "product-map-viewport-probe/1"
    assert record["n_decisions"] == 105
    assert record["n_clusters"] == 8
    assert len(record["invariants"]) == 13
    assert record["all_invariants"] is True
    assert all(record["invariants"].values())
    if NODE is None:  # pragma: no cover - defensive
        pytest.skip("node runtime unavailable")
    probe = subprocess.run(
        [NODE, str(PROBE), str(BUNDLE)], cwd=str(ROOT), capture_output=True,
        text=True, timeout=180)
    assert probe.returncode == 0, probe.stdout + probe.stderr
    fresh = json.loads(probe.stdout)
    assert fresh["all_invariants"] is True
    assert fresh["invariants"] == record["invariants"]
    page = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], cwd=str(ROOT), capture_output=True,
        text=True, timeout=180)
    assert page.returncode == 0, page.stdout + page.stderr
    # Page contract grew by +10 retrieval-provenance assertions at cycle
    # 52665430900 (98 -> 108); the viewport assertions below are still required.
    assert "PASS 108 assertions" in page.stdout, page.stdout[-400:]


# ------------------------------------------------------------ report of record


def test_report_of_record_names_this_run_and_the_observed_class():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (EXECUTING_RUN_ID, RESUMED_RUN_ID, PREDECESSOR_RUN_ID,
                   "Free usage limit", FREE_USAGE_CLASS, DIAG_CLASS,
                   "UNADJUDICATED", "human_gate_ready", "continue_recommended"):
        assert needle in text, needle
    assert "ghs_" not in text, "runner token leaked into report"
