"""Cycle 52650372176: operational resume & audit-readiness of snapshot 52646926074.

Run 52646926074 SUCCEEDED as a producer: its team job was green and persisted
the 14-file answer-citation delta (``1e079b4e``), but its independent-audit
job FAILED in 16.0 s at the ``Independent audit`` step (exit code 1, annotation
``Process completed with exit code 1.``), the gate-reader and audit-persist
steps were skipped, integrate was skipped, and no /audit ref or gate exists.
The fetched audit job log (logs endpoint HTTP 200) shows the selected model
``opencode/nemotron-3.5-lightning-free`` answering
``Error: Free usage limit reached.`` followed by
``OpenCode failed without transient/auth signature (rc=1)`` — the same
MODEL_FREE_USAGE_LIMIT_REACHED class seen on the audit legs of 52615908720
and 52635740205, recurring because the retry wrapper does not match that
sentence.  No work quantum was reached; the run is UNADJUDICATED.

This cycle preserves the resumable snapshot: it diagnoses the audit-leg
failure from committed run/jobs evidence and the fetched log, re-verifies the
preserved answer-citation UI deliverable on this head (probe, 98-assertion page
contract, prior 15-test cycle), and records a fail-closed audit-readiness
dossier.  No gate is minted; posture stays fail-closed; the accepted pointer is
unchanged.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52650372176"
RESUMED_RUN_ID = "52646926074"
PREDECESSOR_RUN_ID = "52637201617"
FREE_USAGE_CLASS = "MODEL_FREE_USAGE_LIMIT_REACHED"
DIAG_CLASS = "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"

STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
LOG_EV = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json"
LOGS_DIR = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_logs"
LOG = LOGS_DIR / f"{RESUMED_RUN_ID}_audit.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
PRIOR_ARTIFACT = (ROOT / "results" / "product" / "answer_citation"
                  / f"CYCLE_{RESUMED_RUN_ID}.json")
PROBE = ROOT / "product" / "answer_citation_probe.js"
VERIFY = ROOT / "product" / "verify_query_page.js"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SERVE_PACKET = ROOT / "results" / "product" / "gate_packet" / "38839347028"
NODE = shutil.which("node")

STATE_BLOCK = f"cycle_{EXECUTING_RUN_ID}_operational_resume"
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{EXECUTING_RUN_ID}_GATE.json"
RESUMED_GATE = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED_RUN_ID}_GATE.json")

EXPECTED = {
    "de-kapitalverletzung": {
        "divergent": ["bvger_A-417_2013", "bvger_A-7441_2014",
                      "bvger_A-4147_2016"],
        "rings": 3,
        "older": {"red": 24, "amber": 1, "gold": 1, "discovery": 40,
                  "dashed_other": 0},
    },
    "fr-bail-entretien": {
        "divergent": [],
        "rings": 0,
        "older": {"red": 11, "amber": 4, "gold": 6, "discovery": 40,
                  "dashed_other": 0},
    },
    "it-responsabilita-medica": {
        "divergent": ["ti_gerichte_12.2013.100_d20130517"],
        "rings": 1,
        "older": {"red": 14, "amber": 11, "gold": 4, "discovery": 40,
                  "dashed_other": 0},
    },
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def _probe(bundle_path: Path) -> dict:
    proc = subprocess.run([NODE, str(PROBE), str(bundle_path)], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


needs_node = pytest.mark.skipif(NODE is None, reason="node runtime unavailable")


# ------------------------------------- diagnosis of failed audit leg 52646926074


def test_resume_diagnosis_pins_audit_free_usage_failure_no_gate():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["resilience"]["conclusion"] == "success"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_failed = [s["name"] for s in jobs["audit"]["steps"]
                    if s["conclusion"] == "failure"]
    assert audit_failed == ["Independent audit"]
    audit_steps = {s["name"]: s["conclusion"]
                   for s in jobs["audit"]["steps"]}
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    # Team persisted the snapshot after its green cycle step.
    team_steps = {s["name"]: s["conclusion"]
                  for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    # Audit log was fetched (HTTP 200) and referenced from the snapshot.
    assert jobs["audit"]["logs_status"] == 200
    assert jobs["audit"]["log_file"] == str(LOG.relative_to(ROOT))
    assert LOG.is_file()

    audit_ann = raw["annotations"]["162932842711"]
    msgs = " | ".join(a["message"] for a in audit_ann)
    assert "Process completed with exit code 1." in msgs

    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == DIAG_CLASS
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 14
    assert delta["snapshot_head"].startswith("1e079b4e")
    assert delta["predecessor_head"].startswith("1508afd0")
    for needle in ("product/answer_citation_probe.js",
                   "product/static/query.html",
                   "product/tests/test_cycle_52646926074.py"):
        assert any(needle in str(s)
                   for s in delta["changed_paths_sample"]), needle

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False

    # Re-derivation from the committed raw snapshot must agree.
    from product import audit_step_diagnosis as asd
    fresh = asd.classify(raw)
    assert fresh["classification"] == DIAG_CLASS
    assert fresh["mechanism"]["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert fresh["mechanism"]["exit_code"] == 1
    assert fresh["audit"]["failed_step"] == "Independent audit"
    assert fresh["audit"]["independent_audit_step_seconds"] == 16.0


def test_lane_cycle_log_evidence_classifies_audit_free_usage_and_matches_bytes():
    from product import lane_cycle_log_evidence as lcle
    log_text = LOG.read_text(encoding="utf-8", errors="replace")
    parsed = lcle.parse_lane_cycle_log(log_text)
    assert parsed["classification"] == FREE_USAGE_CLASS
    assert parsed["exit_codes"] == [1]
    markers = parsed["markers"]
    assert markers["free_usage_limit"] is True
    assert markers["non_transient_failure"] is True
    assert markers["quantum_expired"] is False
    assert parsed["model_pool"]["selected"] == "opencode/nemotron-3.5-lightning-free"
    assert "Free usage limit reached" in log_text
    assert "failed without transient/auth signature (rc=1)" in log_text

    ev = _load(LOG_EV)
    assert ev["schema"] == "product-lane-cycle-log-evidence/1"
    assert ev["resuming_run_id"] == EXECUTING_RUN_ID
    assert ev["logs_endpoint_status"] == 200
    assert ev["observed_failure_classes"] == [FREE_USAGE_CLASS]
    entry = ev["runs"][RESUMED_RUN_ID]
    assert entry["classification"] == FREE_USAGE_CLASS
    assert entry["log_kind"] == "independent_audit"
    assert entry["exit_codes"] == [1]
    assert entry["markers"]["free_usage_limit"] is True
    assert entry["markers"]["quantum_expired"] is False
    assert entry["markers"]["non_transient_failure"] is True
    assert "Process completed with exit code 1." in entry["markers"][
        "annotation_error_lines"]
    raw_bytes = LOG.read_bytes()
    assert entry["bytes"] == len(raw_bytes)
    assert entry["sha256"] == hashlib.sha256(raw_bytes).hexdigest()
    assert entry["file"] == str(LOG.relative_to(ROOT))
    items = " ".join(i["item"] for i in ev["control_plane_items"])
    assert "free_usage_limit_is_not_a_retryable_wrapper_signature" in items
    assert "ghs_" not in json.dumps(ev)
    assert "ghs_" not in log_text

    # Prior accepted audit-log classifications are unchanged.
    prev = ROOT / "results" / "product" / "orchestration"
    prior_audit = (prev / "CYCLE_52637201617_lane_cycle_logs"
                   / "52635740205_audit.log").read_text(encoding="utf-8",
                                                        errors="replace")
    assert lcle.parse_lane_cycle_log(prior_audit)[
        "classification"] == FREE_USAGE_CLASS


# ------------------------------ preserved answer-citation deliverable re-check


@needs_node
@pytest.mark.skipif(not SERVE_PACKET.is_dir(),
                    reason="served gate packet 38839347028 not present")
@pytest.mark.parametrize("question", sorted(EXPECTED))
def test_preserved_answer_citation_deliverable_probe_is_unchanged(question):
    bundle_path = SERVE_PACKET / "questions" / f"{question}.bundle.json"
    bundle = _load(bundle_path)
    report = _probe(bundle_path)
    want = EXPECTED[question]
    assert report["schema"] == "product-answer-citation-probe/1"
    assert report["n_decisions"] == len(bundle["decisions"])
    assert report["missing_cited_ids"] == []
    assert report["divergent_cited_ids"] == want["divergent"]
    assert report["answer_ring_count"] == want["rings"]
    assert report["answer_ring_centers_match"] is True
    assert report["cited_filter_matches"] is True
    assert report["older_counts"] == want["older"]
    assert report["geometry_point_stable"] is True
    assert report["bundle_mutated"] is False
    assert report["network_calls"] == 0
    assert report["answer_meta_has_missing_warning"] is False


@needs_node
def test_preserved_page_contract_and_prior_probe_artifact():
    assert PRIOR_ARTIFACT.is_file()
    art = _load(PRIOR_ARTIFACT)
    assert art["schema"] == "product-answer-citation-artifact/1"
    assert art["run_id"] == RESUMED_RUN_ID
    assert set(art["cases"]) == {
        "fixture", "de-kapitalverletzung", "fr-bail-entretien",
        "it-responsabilita-medica", "fixture_missing_cited"}
    proc = subprocess.run(
        [NODE, str(VERIFY), str(FIXTURE)], cwd=str(ROOT),
        capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # +10 retrieval-provenance assertions at cycle 52665430900 (98 -> 108).
    assert "PASS 108 assertions" in proc.stdout, proc.stdout[-400:]


# ---------------------------------------------------- audit-readiness dossier


def test_audit_readiness_profile_and_in_process_run():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed_log"
    assert prof["lane_cycle_classification"] == FREE_USAGE_CLASS
    assert prof["classification"] == DIAG_CLASS
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["failed_job"] == "audit"
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 14
    assert prof["exit_code"] == 1
    assert prof["audit_step_seconds"] == 16.0
    assert prof["cycle_test"] == f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py"
    assert prof["state_block"] == STATE_BLOCK
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    rec = ar.run(EXECUTING_RUN_ID, include_tests=False, include_smoke=False)
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["overall_status"] in ("PASS", "PARTIAL")
    assert rec["run_id"] == EXECUTING_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["profile"] == RESUMED_RUN_ID
    assert set(rec["skipped_checks"]) == {
        "cycle_test", "progressive_smoke", "mvp_core_tests"}
    by_id = {c["id"]: c for c in rec["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "audit_namespace"):
        assert by_id[cid]["status"] == "PASS", cid
    detail = by_id["resumed_diagnosis"]["detail"]
    assert detail["mechanism_kind"] == "observed_log"
    assert detail["delta_kind"] == "committed"
    assert detail["failed_job"] == "audit"
    assert detail["audit_step_seconds"] == 16.0
    assert detail["changed_files"] == 14

    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert RESUMED_RUN_ID in c1["claim"]
    assert "Free usage limit reached" in c1["claim"]
    assert "no work quantum was reached" in c1["claim"]
    assert "not inferred" in c1["claim"]
    assert "16.0 s" in c1["claim"]
    c2 = next(c for c in rec["claims"] if c["id"] == "C2")
    assert "14-file durable delta" in c2["claim"]
    assert "UNADJUDICATED" in c2["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False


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
    assert rec["skipped_checks"] == []
    assert rec["overall_status"] == "PASS"
    by_id = {c["id"]: c for c in rec["checks"]}
    assert all(c["status"] == "PASS" for c in rec["checks"])
    evidence = " ".join(by_id["resumed_diagnosis"]["evidence"])
    assert f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json" in evidence
    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert "Free usage limit reached" in c1["claim"]
    assert "no work quantum was reached" in c1["claim"]
    assert "not inferred" in c1["claim"]
    c2 = next(c for c in rec["claims"] if c["id"] == "C2")
    assert "14-file durable delta" in c2["claim"]
    assert "UNADJUDICATED" in c2["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False
    assert rec["audit_entry_points"]["current_report"] == (
        f"reports/product/CYCLE_{EXECUTING_RUN_ID}.md")
    assert "ghs_" not in json.dumps(rec)


# ------------------------------------------------------------------- state


def test_state_records_this_resume_fail_closed_and_keeps_the_accepted_pointer():
    st = _load(STATE)
    assert isinstance(st["current_cycle_run_id"], int)
    # Later operational resumes legitimately advance current_cycle_run_id past
    # this cycle's run; the type check stays, the pointer pin is >= (same
    # amendment pattern as test_cycle_52646926074.py, disclosed in
    # reports/product/CYCLE_52652268852.md).
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    assert st["lane"] == "product"

    blk = st[STATE_BLOCK]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["repair_round"] == 0
    assert blk["direction_version"] == 68
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"].startswith("1e079b4e")
    for key in ("diagnosis", "raw_snapshot", "log_evidence", "audit_log",
                "audit_readiness_dossier"):
        ref = blk[key]
        assert ref.startswith("results/product/"), (key, ref)
        if key != "audit_readiness_dossier":
            assert (ROOT / ref).is_file(), ref
    assert FREE_USAGE_CLASS in json.dumps(blk)
    mech = blk["observed_mechanism"]
    assert mech["classification"] == DIAG_CLASS
    assert mech["failed_job"] == "audit"
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert mech["failed_step_seconds"] == 16.0
    assert mech["logs_endpoint_status"] == 200
    delta = blk["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 14
    assert delta["snapshot_head"].startswith("1e079b4e")
    assert delta["predecessor_head"].startswith("1508afd0")
    assert "answer_citation_probe.js" in " ".join(
        delta["changed_paths_include"])
    assert blk["preserved_work"]["verification"]["verify_query_page"] == (
        "PASS 98 assertions")
    assert blk["accepted_pointer"]["advanced_this_cycle"] is False

    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
        ("owner_decision_required", False),
    ):
        assert st[key] is expected, (key, st[key])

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
    assert "UNADJUDICATED" in mine["summary"]
    assert FREE_USAGE_CLASS in mine["summary"]
    assert "no gate" in mine["summary"]
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate")).upper()

    nxt = st["next_recommendation"]
    assert "NEXT:" in nxt
    assert "audit" in nxt.lower()
    assert "quota" in nxt.lower()
    assert "citation" in nxt.lower()
    refs = " ".join(str(r) for r in st.get("evidence_refs") or [])
    for needle in (
            f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
            f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json",
            f"CYCLE_{EXECUTING_RUN_ID}.md",
            f"test_cycle_{EXECUTING_RUN_ID}.py",
            f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json",
            f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json",
            f"{RESUMED_RUN_ID}_audit.log",
            "answer_citation_probe.js"):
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


# ------------------------------------------------------------ report of record


def test_report_of_record_names_this_run_and_observed_classes():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (EXECUTING_RUN_ID, RESUMED_RUN_ID, PREDECESSOR_RUN_ID,
                   FREE_USAGE_CLASS, DIAG_CLASS, "Free usage limit",
                   "UNADJUDICATED", "human_gate_ready",
                   "continue_recommended", "16.0", "1e079b4e",
                   "COMMITTED_DELTA", "cited_decision_ids",
                   "answer_citation_probe.js", "no work quantum reached"):
        assert needle in text, needle
    assert "ghs_" not in text, "runner token leaked into report"
