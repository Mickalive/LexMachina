"""Cycle 50231558548 - operational resume of persisted producer snapshot 50231558548.

Pinned facts (see reports/product/CYCLE_50231558548.md):

1. Snapshot ef74e5f6 ("product cycle 50231558548 repair 0") is a 12-file
   committed delta over predecessor 50228393036's 53035249: the audit-readiness
   package that cycle built for 50228393036 (profile, report, state block,
   cycle test, dossier, raw/diagnosis/log-evidence and the committed team+audit
   job logs) plus state/product.json.  No frozen artifact, bundle byte, bar or
   rubric moved.
2. Run 50231558548's TEAM job succeeded end to end (Run lane cycle 2417.0 s,
   state validation, write scope and always-run persist all green); its AUDIT
   job failed at "Independent audit" after 16.0 s with exit code 1, gate/persist
   steps were skipped, integrate was skipped, resilience succeeded.  No audit
   ref, gate file or accept commit exists: UNADJUDICATED.
3. In executing run 50237163143 the job-log endpoint answered HTTP 403
   ("Must have admin rights to Repository."), so the CI log body is NOT
   readable and the mechanism is UNOBSERVED: only the public run/jobs snapshot
   and one generic exit-1 annotation are claimed.  No provider/model/auth/
   timeout/quota cause is asserted and no audit-log evidence artifact is
   published for this run.
4. Executing run 50237163143 preserved the snapshot bytes, added the
   audit-readiness surfaces for THIS run (a real, non-alias profile 50231558548
   with alias 50237163143 -> 50231558548, report, state block, cycle test and
   PASS dossier) and re-verified the MVP slice and the v68 rejection/incumbent
   leg from committed bytes.  No gate was minted.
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

RUN_ID = "50231558548"
EXECUTING_RUN_ID = "50237163143"
PREDECESSOR = "50228393036"
SNAPSHOT_HEAD = "ef74e5f6efe0a1e150e1c7d79736e45f912f1ca9"
PREDECESSOR_HEAD = "53035249ef884768ee31044c5b83f5077f04be2e"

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

# Bytes of the predecessor snapshot's audit-readiness package preserved
# byte-for-byte by snapshot ef74e5f6 and by this resume.
PRESERVED = {
    "reports/product/CYCLE_50228393036.md":
        "a6c748501f9cddc823fd26c7857720948ed2471daaa31a26eec6cd61e6f71e99",
    "results/product/audit_readiness/CYCLE_50228393036_audit_readiness.json":
        "a1883045f9e93b90e3417c412cb4221b43a16edad3c4aa6350a208091469f757",
    "results/product/orchestration/CYCLE_50228393036_audit_job_log_evidence.json":
        "ff55b176a8d56a7fe9888269d3c13cc1f1ba4ccf1b2fa09abebbcb30931d8b6e",
    "results/product/orchestration/CYCLE_50228393036_audit_step_diagnosis.json":
        "2be66629947e52b22d64a241225eee603bc4ba5ffec887f7c22ff0c264b9df64",
    "results/product/orchestration/CYCLE_50228393036_resume_diagnosis.json":
        "577721396d36c3fccf9bc4c441b0dbcc69e32fc0e2edc86ffab04e1c971cbc83",
    "results/product/orchestration/CYCLE_50228393036_run_jobs_raw.json":
        "f939b831f295d3ca2e127f04829422c4ee75799cbdf11b0edc4b0ca4c976fc7c",
    "results/product/orchestration/CYCLE_50228393036_step_logs/"
    "50228393036_audit.log":
        "9b3e451896642012d34cead1bd85551cf376f6a294e6d4ae6b8b1c4214d147e7",
    "results/product/orchestration/CYCLE_50228393036_step_logs/"
    "50228393036_team.log":
        "d83d5ff780bdc8d9d024b74ea74d12c759a4b99e3447b96e5d48df4820073420",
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
    assert delta["changed_files"] == 12
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    sample = delta["changed_paths_sample"]
    assert len(sample) == 12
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
    # Executing run 50237163143 has since become a resumed snapshot in its
    # own right (operational resume run 50239410386), and 50239410386 has
    # since become a resumed snapshot too (operational resume run 50241333874),
    # so both carry their own real profiles; 50241333874 is the current alias
    # into 50239410386.
    assert "alias_of" not in ar.PROFILES[EXECUTING_RUN_ID]
    assert "alias_of" not in ar.PROFILES["50239410386"]
    assert ar.PROFILES["50241333874"] == {"alias_of": "50239410386"}
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["exit_code"] == 1
    assert prof["quantum_seconds"] is None
    assert prof["changed_files"] == 12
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
    assert blk["durable_delta"]["changed_files"] == 12
    assert blk["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert blk["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert blk["orchestration_failure_of_record"]["adjudication"] == (
        "UNADJUDICATED")
    assert blk["orchestration_failure_of_record"]["verdict_written"] is False
    assert blk["orchestration_failure_of_record"]["gate_file_written"] is False
    assert int(st["current_cycle_run_id"]) >= int(EXECUTING_RUN_ID)
    assert any(int(h["run_id"]) == int(RUN_ID) for h in st["run_history"])
    # last_product_cycle advances on later resume cycles; it must not regress.
    assert int(st["last_product_cycle"]["run_id"]) >= int(RUN_ID)
    assert EXECUTING_RUN_ID in st["next_recommendation"]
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
                   "UNOBSERVED", "403", "16.0 s", "2417.0 s"):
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
