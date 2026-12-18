"""Cycle 50239410386 - operational resume of persisted producer snapshot 50239410386.

Pinned facts (see reports/product/CYCLE_50239410386.md):

1. Snapshot cbb0b633 ("product cycle 50237163143: operational resume
   audit-readiness package (run 50239410386, dirV68)") is a 10-file committed
   delta over predecessor 50237163143's 0e6942f8: the audit-readiness package
   that cycle built for 50237163143 (profile, report, state block, cycle test,
   dossier, raw/diagnosis/step-diagnosis artifacts) plus state/product.json and
   two advanced historical alias assertions.  No frozen artifact, bundle byte,
   bar or rubric moved.
2. Run 50239410386's TEAM job succeeded end to end (Run lane cycle 602.0 s,
   state validation, write scope and always-run persist all green); its AUDIT
   job failed at "Independent audit" after 16.0 s with exit code 1, gate/persist
   steps were skipped, integrate was skipped, resilience succeeded.  No audit
   ref, gate file or accept commit exists: UNADJUDICATED.
3. In executing run 50241333874 the job-log endpoint answered HTTP 403, so the
   CI log body is NOT readable and the mechanism is UNOBSERVED: only the public
   run/jobs snapshot and one generic exit-1 annotation are claimed.  No
   provider/model/auth/timeout/quota cause is asserted and no audit-log evidence
   artifact is published for this run.
4. Executing run 50241333874 preserved the snapshot's completed work bytes
   (only the historical tests' stale alias assertions and the state pointer were
   advanced, plus this cycle's own audit-readiness surfaces), and re-verified
   the MVP slice and the v68 rejection/incumbent leg from committed bytes.  No
   gate was minted.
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

RUN_ID = "50239410386"
EXECUTING_RUN_ID = "50241333874"
PREDECESSOR = "50237163143"
SNAPSHOT_HEAD = "cbb0b633dc7beb1783fc299579a8373a13bdcb57"
PREDECESSOR_HEAD = "0e6942f87dcd6c1e623b6f1b689bba6be8d1dd8b"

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

# Bytes of the predecessor snapshot's completed audit-readiness package
# preserved byte-for-byte by snapshot cbb0b633 and by this resume.
PRESERVED = {
    "reports/product/CYCLE_50237163143.md":
        "b16fc7a694eae861cb93cdf47230265e0d295720449773116a42c78b2972bc43",
    "results/product/audit_readiness/CYCLE_50237163143_audit_readiness.json":
        "c77b498332d0c0a9923aa541cc3db588db3d0af99d21074eeca7a22e883b69d2",
    "results/product/orchestration/CYCLE_50237163143_audit_step_diagnosis.json":
        "a8e41da51bc28994a713aa4865ebd3a4c9686b4420c6410c16c6cd1c98b9cd22",
    "results/product/orchestration/CYCLE_50237163143_resume_diagnosis.json":
        "5c9c23f11da6beb24787d62ff821f400e7e44e771978dfccda1f027efda07e8c",
    "results/product/orchestration/CYCLE_50237163143_run_jobs_raw.json":
        "f24f495991ae5cf7a1059bf310731cc69cb8ae51eda35371533ed2b4323e1b68",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. raw run/jobs snapshot ------------------------------------------- #

def test_raw_snapshot_shows_green_team_and_failed_audit_step():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    # The logs endpoint answered 403 this cycle, so the CI log body is NOT
    # readable and the mechanism stays UNOBSERVED.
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
    assert any("exit code 1" in (a.get("message") or "") for a in audit_ann)
    # No accepted commit or audit ref is observable for this run.
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RUN_ID}_GATE.json").exists()


# --- 2. resume diagnosis ------------------------------------------------- #

def test_resume_diagnosis_classification_and_delta():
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
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["team"]["conclusion"] == "success"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 10
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert len(sample) == 10
    assert "state/product.json" in sample
    assert "product/audit_readiness.py" in sample
    assert any(p.startswith("results/product/audit_readiness/") for p in sample)
    assert any(p.startswith("results/product/orchestration/") for p in sample)
    assert all(not p.startswith("results/audit/") for p in sample)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False


def test_audit_step_diagnosis_names_the_unobserved_mechanism():
    step = _load(STEP_DIAG)
    assert step["schema"] == "product-audit-step-diagnosis/1"
    assert step["run_id"] == RUN_ID
    assert step["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert step["team"]["conclusion"] == "success"
    assert step["team"]["team_snapshot_persisted"] is True
    assert step["team"]["failed_step"] is None
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["gate_file_written"] is False
    assert step["integrate"]["conclusion"] == "skipped"
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_endpoint_status"] == 403
    assert step["mechanism"]["quantum_expired"] is False
    assert step["adjudication"]["product_defect"] is False
    assert step["adjudication"]["verdict_written"] is False


def test_no_audit_log_or_evidence_claimed_for_unobserved_run():
    # With logs 403, no audit-log body or log-evidence artifact may be
    # fabricated for this run.
    assert not (ORCH / f"CYCLE_{RUN_ID}_audit_job_log_evidence.json").exists()
    assert not (ORCH / f"CYCLE_{RUN_ID}_step_logs").exists()


# --- 3. profile + state --------------------------------------------------- #

def test_profile_registered_and_executing_alias_resolves():
    assert RUN_ID in ar.PROFILES and "alias_of" not in ar.PROFILES[RUN_ID]
    assert ar.PROFILES[EXECUTING_RUN_ID] == {"alias_of": RUN_ID}
    prof = ar.select_profile(RUN_ID)
    assert prof == ar.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["changed_files"] == 10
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


def test_state_block_pinned_and_posture_fail_closed():
    st = _load(STATE)
    blk = st[f"cycle_{RUN_ID}_operational_resume"]
    assert blk["mode"] == "operational_resume"
    assert blk["run_id"] == RUN_ID
    assert blk["resumed_run_id"] == RUN_ID
    assert blk["predecessor_run_id"] == PREDECESSOR
    assert blk["executing_run_id"] == EXECUTING_RUN_ID
    assert blk["direction_version"] == 68
    assert blk["durable_delta"]["changed_files"] == 10
    assert blk["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert blk["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert blk["orchestration_failure_of_record"]["adjudication"] == (
        "UNADJUDICATED")
    assert blk["orchestration_failure_of_record"]["verdict_written"] is False
    assert blk["orchestration_failure_of_record"]["gate_file_written"] is False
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


# --- 4. report, dossier, preserved delta, claim artifacts --------------- #

def test_report_exists_and_names_this_run():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in (RUN_ID, EXECUTING_RUN_ID, PREDECESSOR, "UNADJUDICATED",
                   "UNOBSERVED", "403", "16.0 s", "602.0 s"):
        assert needle in text


def test_preserved_snapshot_bytes_unchanged():
    for rel, expected in PRESERVED.items():
        path = ROOT / rel
        assert path.is_file(), rel
        blob = path.read_bytes()
        assert hashlib.sha256(blob).hexdigest() == expected, rel


def test_dossier_is_published_and_pass():
    assert DOSSIER.is_file()
    doc = _load(DOSSIER)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RUN_ID
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["profile"] == RUN_ID
    assert doc["resumed_run"]["mechanism"] == "UNOBSERVED"
    ids = {c["id"] for c in doc["checks"]}
    assert {"runtime_preflight", "state_contract", "posture",
            "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"} <= ids
    # Self-referential bootstrap: generating the dossier runs the cycle test,
    # which reads the committed dossier.  During bootstrap only cycle_test may
    # be non-PASS; every other check must be PASS and nothing skipped.  The
    # committed dossier of record is fully green.
    non_self = [c for c in doc["checks"] if c["id"] != "cycle_test"]
    assert all(c["status"] == "PASS" for c in non_self)
    assert doc["skipped_checks"] == []
    assert set(doc["failed_checks"]) <= {"cycle_test"}
    assert (doc["overall_status"] == "PASS"
            or doc["failed_checks"] == ["cycle_test"])
    c1 = next(c for c in doc["claims"] if c["id"] == "C1")
    assert "NOT claimed" in c1["claim"]
    assert "16.0 s" in c1["claim"]


def test_claim_artifacts_intact():
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert ABSTENTION.is_file()
    before = _load(BEFORE)
    after = _load(AFTER)
    d2 = "gr_gerichte_ERZ 2010 25"
    brow = next(r for r in before["decisions"] if r["decision_id"] == d2)
    arow = next(r for r in after["decisions"] if r["decision_id"] == d2)
    assert brow["counter_evidence_verified"] is True
    assert arow["counter_evidence_verified"] is False
    assert arow["counter_evidence_unevidenced_reason"] == "pivot_absent"
    # The one sound counter row must survive the rejection leg: it stays
    # verified with no frozen content defect on its own committed bundle.
    sound_path = ROOT / cf["confirmed_set"]["path"]
    sound = _load(sound_path)
    srow = next(r for r in sound["decisions"]
                if r["decision_id"] == "bstger_SK.2023.49")
    assert srow["counter_evidence_verified"] is True
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["confirmed_set"]["defects"] == []
    assert cf["confirmed_set"]["present"] is True


def test_no_gate_minted_for_any_involved_run():
    for run in (PREDECESSOR, RUN_ID, EXECUTING_RUN_ID):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run}_GATE.json"
        assert not gate.exists()
        rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{run}.md"
        assert not rep.exists()
