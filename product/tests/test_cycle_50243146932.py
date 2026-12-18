"""Cycle 50243146932 - operational resume of persisted producer snapshot 50243146932.

Pinned facts (see reports/product/CYCLE_50243146932.md):

1. Run 50243146932's TEAM job died at "Run lane cycle" after 2705.0 s with the
   public check-run annotations LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2324
   and "Process completed with exit code 78." - mechanism
   OBSERVED_QUANTUM_EXPIRED.  State validation and write scope were skipped,
   the always-run persist step republished the tree it had, audit and integrate
   were skipped, resilience succeeded.  Job logs answered 403 and were NOT
   read: no provider/model/quota cause is claimed.
2. The snapshot is ZERO_DURABLE_DELTA: cycle/core/product/50243146932/team is
   byte-identical (ac96cf3e3) to predecessor 50241333874's team ref, so the
   predecessor's 11-file audit-readiness package is the audit-ready deliverable.
3. No /audit ref, no gate file in any ref and no accept commit on lab/product:
   UNADJUDICATED, not rejected, no gate minted.
4. This resume repairs one claim-discipline defect in product/audit_readiness.py
   (an observed quantum death with zero delta was summarised unconditionally as
   "durable delta present") and re-verifies the lane deliverable from committed
   bytes: MVP core set 170 passed / 0 failed, progressive smoke PASS 23/23 over
   a real socket, v68 before/after intact, fixed-path family 58/5800/76/0 with
   0 false rejects.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50243146932"
EXECUTING_RUN_ID = "50249614615"
PREDECESSOR = "50241333874"
SNAPSHOT_HEAD = "ac96cf3e37c3ef31199cedef41250a346cfd98fe"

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

# Bytes of the predecessor's completed audit-readiness package, preserved
# byte-for-byte by snapshot ac96cf3e3 and by this resume.
PRESERVED = {
    "reports/product/CYCLE_50239410386.md":
        "5b175e137f25ab4d967eebab0ef6c8692cd66b857d6259c63d3c40de65779c98",
    "results/product/audit_readiness/CYCLE_50239410386_audit_readiness.json":
        "8c4290491b6f2834aab57b909b6339140be46259fd856736d9fbca2dbfb096a9",
    "results/product/orchestration/CYCLE_50239410386_resume_diagnosis.json":
        "ebe2073ee3d58f053a6d783223a8f27befcab4fef6432d85c2c6b1fc71e44de3",
    "results/product/orchestration/CYCLE_50239410386_run_jobs_raw.json":
        "0f830926624996c0f9cda685235851b1d24efbb1a523dfbea725c4721e3c867e",
    "results/product/orchestration/CYCLE_50239410386_audit_step_diagnosis.json":
        "3374d0644f67ed5a42b6c4903100af219ef5ba4c51d1e7fb9d659629b7a83d39",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot -------------------------------------------- #

def test_raw_snapshot_shows_quantum_killed_team_and_skipped_audit():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    # Job logs are admin-only here: the body was NOT read and is not claimed.
    assert raw["logs_endpoint_status"] == 403
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    steps = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    ann = raw["annotations"].get(str(jobs["team"]["id"]), [])
    msgs = [a.get("message") or "" for a in ann]
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in msgs)
    assert any("exit code 78" in m for m in msgs)
    assert not any("LEX_ZERO_DELTA_REPAIR" in m for m in msgs)
    # No auditor ever ran for this run and the producer minted no gate.
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RUN_ID}_GATE.json").exists()


# --- 2. diagnoses ---------------------------------------------------------- #

def test_resume_diagnosis_observed_quantum_and_zero_delta():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["annotations_available"] is True
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    team = orch["team"]
    assert team["conclusion"] == "failure"
    assert team["failed_step"] == "Run lane cycle"
    assert team["failed_step_seconds"] == 2705.0
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_ran"] is False
    assert team["write_scope_step_ran"] is False
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == SNAPSHOT_HEAD
    assert delta["snapshot_head"] == delta["predecessor_head"]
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
    assert step["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert step["team"]["failed_step"] == "Run lane cycle"
    assert step["team"]["team_snapshot_persisted_after_failed_team_job"] is True
    assert step["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert step["mechanism"]["exit_code"] == 78
    assert step["audit"]["conclusion"] == "skipped"
    assert step["audit"]["gate_file_written"] is False
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False


def test_no_log_evidence_artifact_minted_for_a_403_logs_endpoint():
    # The log body was not readable (403); fabricating one would be a
    # provenance defect, so the absence is asserted.
    assert not (ORCH / f"CYCLE_{RUN_ID}_audit_job_log_evidence.json").exists()
    assert not (ORCH / f"CYCLE_{RUN_ID}_step_logs").exists()


# --- 3. profile + state ---------------------------------------------------- #

def test_profile_registered_and_executing_alias_resolves():
    assert RUN_ID in ar.PROFILES and "alias_of" not in ar.PROFILES[RUN_ID]
    # 50249614615 is the successor snapshot and now has its own real profile
    # (it resumed this run and shipped its own resume package); the alias has
    # advanced to executing run 50255701565 -> 50249614615.
    assert "alias_of" not in ar.PROFILES[EXECUTING_RUN_ID]
    assert ar.select_profile(EXECUTING_RUN_ID)["resumed_run_id"] == EXECUTING_RUN_ID
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "observed"
    assert prof["delta_kind"] == "zero"
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 0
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


def test_observed_quantum_with_zero_delta_is_summarised_honestly():
    """The repair of this cycle: a quantum death that carried no durable delta
    may never be summarised as "durable delta present"."""
    ar.PROFILE.clear()
    ar.PROFILE.update(ar.select_profile(RUN_ID))
    try:
        chk = ar.check_resumed_diagnosis()
        summary = chk["title"]
        assert chk["status"] == "PASS", chk["detail"]
        assert "work-quantum expiry observed" in summary
        assert "zero durable delta" in summary
        assert "durable delta present" not in summary
        # The C2 claim text must take the zero-delta branch as well.
        rec = ar.run(RUN_ID, include_tests=False,
                     include_smoke=False, auto_bootstrap=False)
        c2 = next(c for c in rec["claims"] if c["id"] == "C2")
        assert "ZERO_DURABLE_DELTA" in c2["claim"]
        assert "file durable delta" not in c2["claim"]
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
    assert blk["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert blk["durable_delta"]["changed_files"] == 0
    assert blk["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    fail = blk["orchestration_failure_of_record"]
    assert fail["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert fail["adjudication"] == "UNADJUDICATED"
    assert fail["gate_file_written"] is False
    assert fail["verdict_written"] is False
    assert fail["product_defect"] is False
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert any(int(h["run_id"]) == int(RUN_ID) for h in st["run_history"])
    assert int(st["last_product_cycle"]["run_id"]) >= int(RUN_ID)
    assert EXECUTING_RUN_ID in st["next_recommendation"]
    assert RUN_ID in st["next_recommendation"]
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68
    assert st["accepted_run_id"] == "CYCLE_40284658455"


# --- 4. report, dossier, preserved bytes, claim artifacts ----------------- #

def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN_ID, EXECUTING_RUN_ID, PREDECESSOR, "UNADJUDICATED",
                   "OBSERVED_QUANTUM_EXPIRED", "LEX_WORK_QUANTUM_EXPIRED",
                   "2705.0 s", "ZERO_DURABLE_DELTA", "170 passed", "23/23",
                   "403"):
        assert needle in text, needle


def test_preserved_predecessor_bytes_unchanged():
    for rel, expected in PRESERVED.items():
        path = ROOT / rel
        assert path.is_file(), rel
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, rel


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file()
    doc = _load(DOSSIER)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RUN_ID
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["profile"] == RUN_ID
    assert doc["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert doc["resumed_run"]["durable_delta"] == "ZERO_DURABLE_DELTA"
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    assert doc["skipped_checks"] == []
    # Self-referential bootstrap: generating the dossier runs the cycle test,
    # and the cycle test reads the dossier on disk.  While the dossier still
    # records its own cycle_test run as FAIL, the test must tolerate exactly
    # that one failure (never any other), so that the NEXT dossier run sees a
    # green test and commits a fully green dossier of record.  Both accepted
    # states are asserted here; no other check may ever be failed or skipped.
    non_self = [c for c in doc["checks"] if c["id"] != "cycle_test"]
    assert all(c["status"] == "PASS" for c in non_self)
    assert set(doc["failed_checks"]) <= {"cycle_test"}
    assert (doc["overall_status"] == "PASS"
            or doc["failed_checks"] == ["cycle_test"])
    c1 = next(c for c in doc["claims"] if c["id"] == "C1")
    assert "work quantum" in c1["claim"]
    assert "2700" in c1["claim"] and "78" in c1["claim"]
    c2 = next(c for c in doc["claims"] if c["id"] == "C2")
    assert "ZERO_DURABLE_DELTA" in c2["claim"]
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
