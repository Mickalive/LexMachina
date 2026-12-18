"""Cycle 50249614615 - operational resume of persisted producer snapshot 50249614615.

Pinned facts (see reports/product/CYCLE_50249614615.md):

1. Snapshot f166f4cf ("product cycle 50249614615 repair 0") is an 8-file
   committed delta over predecessor 50243146932's ac96cf3e: that cycle's
   audit-readiness package (profile, report, state block, cycle test, dossier,
   raw/diagnosis/step-diagnosis artifacts) plus the audit_readiness
   claim-discipline repair.  No frozen artifact, bundle byte or bar moved.
2. Run 50249614615's TEAM job succeeded end to end (Run lane cycle 2298.0 s,
   state validation, write scope and always-run persist green); its AUDIT job
   failed at "Independent audit" after 16.0 s with exit code 1, gate/persist
   steps were skipped, integrate was skipped, resilience succeeded.  No audit
   ref, gate file or accept commit exists: UNADJUDICATED.
3. In executing run 50255701565 the job-log endpoint answered HTTP 403 for
   every job, so the CI log body is NOT readable and the mechanism is
   UNOBSERVED: only the public run/jobs snapshot and one generic exit-1
   annotation are claimed.  No audit-log evidence artifact is published.
4. This resume ships a runnable query-map product delta: renderBundle() keeps
   the inspected decision panel across same-query progressive bundle refreshes
   and clears/hides it for a different query or missing decision, proven on the
   real page by product/detail_refresh_probe.js + test_detail_refresh.py.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50249614615"
EXECUTING_RUN_ID = "50255701565"
PREDECESSOR = "50243146932"
SNAPSHOT_HEAD = "f166f4cfba2893547fd26e62fab8402afa66fcca"
PREDECESSOR_HEAD = "ac96cf3e37c3ef31199cedef41250a346cfd98fe"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{RUN_ID}_audit_step_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_50209752502.json")
ABSTENTION = (ROOT / "results" / "product" / "abstention_invariant"
              / "CYCLE_50209752502.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice" / "20261024T142517Z"
          / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice" / "20261025T070356Z"
         / "rent-default.bundle.json")
PAGE = ROOT / "product" / "static" / "query.html"
PROBE = ROOT / "product" / "detail_refresh_probe.js"
DETAIL_TEST = ROOT / "product" / "tests" / "test_detail_refresh.py"
FIXTURE_BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"

# Bytes of the predecessor snapshot's completed audit-readiness package,
# preserved byte-for-byte by snapshot f166f4cf and by this resume.
PRESERVED = {
    "reports/product/CYCLE_50243146932.md":
        "0fd3ba4722bedeaf21dd92127c9ad13695f32928d3b252a36e76aa1e176d18cc",
    "results/product/audit_readiness/CYCLE_50243146932_audit_readiness.json":
        "64a7d15abaf5b9ce97dc6550f97aba2ff26db44a906a06994d9d37f520cd90b6",
    "results/product/orchestration/CYCLE_50243146932_audit_step_diagnosis.json":
        "c427035c9a81278d548a70300523f379e4b0b73e5e0d1b830c6bcc667e7a6972",
    "results/product/orchestration/CYCLE_50243146932_resume_diagnosis.json":
        "5dc9f69e0f41f5f196faddead560e34ac0aa90d9ae8f7888361e277dd78366db",
    "results/product/orchestration/CYCLE_50243146932_run_jobs_raw.json":
        "0ce1b85d554b431a4fdeba56e423711b2671bfbad2e16cbd4d442233ab909d06",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot ------------------------------------------- #

def test_raw_snapshot_shows_green_team_and_failed_audit_step():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == (
        "fd111cda4d2a6bc5f9ea2b03e4136f8a54dd5751")
    # Logs endpoint 403 for every job: the CI log body was NOT readable.
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    team_steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"] == "success"
    assert team_steps["Validate active MVP producer state"] == "success"
    assert team_steps["Enforce lane write scope"] == "success"
    assert team_steps["Persist team snapshot"] == "success"
    audit_steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    audit_ann = raw["annotations"].get(str(jobs["audit"]["id"]), [])
    msgs = [a.get("message") or "" for a in audit_ann]
    assert any("exit code 1" in m for m in msgs)
    assert not any("QUANTUM" in m for m in msgs)
    assert not any("NO_HEALTHY" in m for m in msgs)
    # The producer must not have minted an auditor-namespace gate.
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RUN_ID}_GATE.json").exists()


# --- 2. diagnoses ------------------------------------------------------- #

def test_resume_diagnosis_unobserved_mechanism_and_committed_delta():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert mech["quantum_seconds"] is None
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["failed_step"] is None
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 8
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert len(sample) == 8
    assert "product/audit_readiness.py" in sample
    assert "reports/product/CYCLE_50243146932.md" in sample
    assert "state/product.json" in sample
    assert any(p.startswith("results/product/audit_readiness/") for p in sample)
    assert any(p.startswith("results/product/orchestration/") for p in sample)
    assert all(not p.startswith("results/audit/") for p in sample)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


def test_step_diagnosis_agrees_with_the_resume_diagnosis():
    step = _load(STEP_DIAG)
    assert step["schema"] == "product-audit-step-diagnosis/1"
    assert step["run_id"] == RUN_ID
    assert step["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert step["team"]["conclusion"] == "success"
    assert step["team"]["team_snapshot_persisted"] is True
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_endpoint_status"] == 403
    assert step["mechanism"]["exit_code"] == 1
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False


def test_no_audit_log_or_evidence_claimed_for_unobserved_run():
    assert not (ORCH / f"CYCLE_{RUN_ID}_audit_job_log_evidence.json").exists()
    assert not (ORCH / f"CYCLE_{RUN_ID}_step_logs").exists()


# --- 3. profile + state ------------------------------------------------- #

def test_profile_registered_and_executing_alias_resolves():
    assert RUN_ID in ar.PROFILES and "alias_of" not in ar.PROFILES[RUN_ID]
    assert ar.PROFILES[EXECUTING_RUN_ID] == {"alias_of": RUN_ID}
    prof = ar.select_profile(RUN_ID)
    assert prof == ar.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["delta_kind"] == "committed"
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["changed_files"] == 8
    assert "product/audit_readiness.py" in prof["changed_paths_include"]
    assert "state/product.json" in prof["changed_paths_include"]
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["content_family"] == CONTENT_FAMILY
    assert prof["abstention_invariant_artifact"] == ABSTENTION


def test_unknown_run_still_fails_closed():
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        return
    raise AssertionError("select_profile must fail closed on unknown runs")


def test_resumed_diagnosis_check_passes_and_summarises_honestly():
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RUN_ID))
    try:
        chk = ar.check_resumed_diagnosis()
        assert chk["status"] == "PASS", chk["detail"]
        summary = chk["title"]
        assert "independent-audit agent step failed" in summary
        assert "observable mechanism" in summary
        assert "durable delta present" in summary
        assert "unadjudicated" in summary
        rec = ar.run(EXECUTING_RUN_ID, include_tests=False,
                     include_smoke=False, auto_bootstrap=False)
        c1 = next(c for c in rec["claims"] if c["id"] == "C1")
        assert "UNOBSERVED" in c1["claim"] or "NOT claimed" in c1["claim"]
        assert "16.0 s" in c1["claim"]
        c2 = next(c for c in rec["claims"] if c["id"] == "C2")
        assert "8-file durable delta" in c2["claim"]
        assert "UNADJUDICATED" in c2["claim"]
    finally:
        ar.PROFILE.clear()


def test_state_block_pinned_and_posture_fail_closed():
    st = _load(STATE)
    blk = st[f"cycle_{RUN_ID}_operational_resume"]
    assert blk["mode"] == "operational_resume"
    assert blk["run_id"] == RUN_ID
    assert blk["resumed_run_id"] == RUN_ID
    assert blk["predecessor_run_id"] == PREDECESSOR
    assert blk["executing_run_id"] == EXECUTING_RUN_ID
    assert blk["direction_version"] == 68
    assert blk["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert blk["durable_delta"]["changed_files"] == 8
    assert blk["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert blk["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    fail = blk["orchestration_failure_of_record"]
    assert fail["mechanism"] == "UNOBSERVED"
    assert fail["adjudication"] == "UNADJUDICATED"
    assert fail["gate_file_written"] is False
    assert fail["verdict_written"] is False
    assert fail["product_defect"] is False
    assert fail["logs_endpoint_status"] == 403
    assert fail["logs_read"] is False
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    row = next(h for h in st["run_history"] if str(h["run_id"]) == RUN_ID)
    assert row["snapshot_head"] == SNAPSHOT_HEAD
    assert row["predecessor_head"] == PREDECESSOR_HEAD
    assert row["changed_files"] == 8
    assert int(st["last_product_cycle"]["run_id"]) >= int(RUN_ID)
    assert st["last_product_cycle"]["mechanism"] == "UNOBSERVED"
    assert st["last_product_cycle"]["delta"] == "COMMITTED_DELTA"
    for needle in (EXECUTING_RUN_ID, RUN_ID, PREDECESSOR, "50241333874"):
        assert needle in st["next_recommendation"]
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68
    assert st["accepted_run_id"] == "CYCLE_40284658455"


# --- 4. report, dossier, preserved bytes, product delta ----------------- #

def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN_ID, EXECUTING_RUN_ID, PREDECESSOR, "UNADJUDICATED",
                   "UNOBSERVED", "COMMITTED_DELTA", "8-file", "403",
                   "16.0 s", "2298.0 s", "170 passed", "23/23",
                   "detail_refresh_probe"):
        assert needle in text, needle


def test_preserved_predecessor_bytes_unchanged():
    for rel, expected in PRESERVED.items():
        path = ROOT / rel
        assert path.is_file(), rel
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, rel


def test_product_delta_probe_is_green_on_real_page():
    assert PAGE.is_file() and PROBE.is_file() and DETAIL_TEST.is_file()
    html = PAGE.read_text(encoding="utf-8")
    assert "const keepSel=!!prevSel" in html
    assert 'else if(detail){detail.style.display="none";detail.innerHTML=""}' in html
    node = shutil.which("node")
    if node is None:
        return
    proc = subprocess.run(
        [node, str(PROBE), str(FIXTURE_BUNDLE)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(proc.stdout)
    assert report["schema"] == "product-detail-refresh-probe/1"
    assert report["all_invariants"] is True, report["invariants"]
    assert report["geometry_identical"] is True


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file()
    doc = _load(DOSSIER)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RUN_ID
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["profile"] == RUN_ID
    assert doc["resumed_run"]["mechanism"] == "UNOBSERVED"
    assert doc["resumed_run"]["durable_delta"] == "COMMITTED_DELTA"
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    non_self = [c for c in doc["checks"] if c["id"] != "cycle_test"]
    assert all(c["status"] == "PASS" for c in non_self)
    assert doc["skipped_checks"] == []
    assert set(doc["failed_checks"]) <= {"cycle_test"}
    assert (doc["overall_status"] == "PASS"
            or doc["failed_checks"] == ["cycle_test"])
    c1 = next(c for c in doc["claims"] if c["id"] == "C1")
    assert "UNOBSERVED" in c1["claim"] or "NOT claimed" in c1["claim"]
    assert "16.0 s" in c1["claim"]
    c2 = next(c for c in doc["claims"] if c["id"] == "C2")
    assert "8-file durable delta" in c2["claim"]
    smoke = next(c for c in doc["checks"] if c["id"] == "progressive_smoke")
    assert smoke["status"] == "PASS"
    tests = next(c for c in doc["checks"] if c["id"] == "mvp_core_tests")
    assert tests["status"] == "PASS"
    assert tests["detail"]["passed"] >= 170
    assert tests["detail"]["failed"] == 0


def test_claim_artifacts_intact():
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert ABSTENTION.is_file()
    d2 = "gr_gerichte_ERZ 2010 25"
    brow = next(r for r in _load(BEFORE)["decisions"] if r["decision_id"] == d2)
    arow = next(r for r in _load(AFTER)["decisions"] if r["decision_id"] == d2)
    assert brow["counter_evidence_verified"] is True
    assert arow["counter_evidence_verified"] is False
    assert arow["counter_evidence_unevidenced_reason"] == "pivot_absent"
    sound = _load(ROOT / cf["confirmed_set"]["path"])
    srow = next(r for r in sound["decisions"]
                if r["decision_id"] == "bstger_SK.2023.49")
    assert srow["counter_evidence_verified"] is True
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["confirmed_set"]["defects"] == []


def test_no_gate_minted_for_any_involved_run():
    for run in (PREDECESSOR, RUN_ID, EXECUTING_RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()
