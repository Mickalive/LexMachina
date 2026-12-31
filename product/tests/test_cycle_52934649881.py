"""Operational resume 52934649881: run 52930519061 quota failure + audit-namespace repair.

Run 52930519061's team job died inside ``Run lane cycle`` (exit 1): the model
quota was exhausted (``Free usage limit reached`` on ``nemotron-3.5-lightning-free``
and again on ``big-pickle``), so the wrapper rotated and then aborted with
``OpenCode failed without transient/auth signature (rc=1)``.  The scope guard was
skipped, ``Persist team snapshot`` still published snapshot ``74573cbf`` under
``if: always()``, and no audit ref was minted.

That snapshot minted a producer-authored ``PASS`` gate and audit report for run
52928347689 into the independent auditor's namespace - the exact defect retired
byte-exactly in cycle 40168184617.  This cycle re-homes those two files into
``reports/product/incidents/`` byte-identically, leaves the accepted baseline
untouched, records the quota census across the failing window, and proves the
repair with committed artifacts.  No gate is minted and no run is accepted.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / "CYCLE_52930519061_team_step_raw.json"
DIAG = ORCH / "CYCLE_52930519061_audit_step_diagnosis.json"
RESUME = ORCH / "CYCLE_52930519061_resume_diagnosis.json"
REPAIR = ORCH / "CYCLE_52934649881_audit_namespace_repair.json"
CENSUS = ORCH / "CYCLE_52934649881_model_quota_census.json"
REPORT = ROOT / "reports" / "product" / "CYCLE_52934649881.md"
STATE = ROOT / "state" / "product.json"
RETIRED_GATE = ROOT / "reports" / "product" / "incidents" / \
    "self_minted_gate_52928347689.RETIRED.json"
RETIRED_REPORT = ROOT / "reports" / "product" / "incidents" / \
    "self_minted_report_52928347689.RETIRED.md"
ORIGINAL_GATE = ROOT / "results" / "audit" / "product" / \
    "CYCLE_52928347689_GATE.json"
ORIGINAL_REPORT = ROOT / "reports" / "audit" / "product" / \
    "CYCLE_52928347689.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_team_step_failure_is_observed_quota_and_unadjudicated():
    raw = _load(RAW)
    assert raw["run"]["id"] == 52930519061
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    steps = {s["name"]: s["conclusion"]
             for j in raw["jobs"] for s in j["steps"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert steps["Validate active MVP producer state"] == "success"
    assert steps["Run lane cycle"] == "failure"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    anns = raw["annotations"][str(jobs["team"]["id"])]
    messages = [a["message"] for a in anns]
    assert any("exit code 1" in m for m in messages)
    assert any("LEX_MODEL_AUTH_FAILURE model=opencode/nemotron-3.5-lightning-free"
               in m for m in messages)
    assert any("LEX_MODEL_ROTATE selected=opencode/big-pickle" in m
               for m in messages)

    d = _load(DIAG)
    assert d["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert d["adjudication"] == "UNADJUDICATED"

    r = _load(RESUME)
    assert r["schema"] == "product-resume-snapshot-diagnosis/1"
    assert r["run_id"] == "52930519061"
    assert r["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert r["adjudication"] == "UNADJUDICATED"
    chain = r["audit_namespace"]["producer_minted_unadjudicated_chain"]
    assert [e["path"] for e in chain] == [
        "results/audit/product/CYCLE_52928347689_GATE.json",
        "reports/audit/product/CYCLE_52928347689.md",
    ]


def test_quota_census_classifies_the_failing_window_from_evidence():
    census = _load(CENSUS)
    assert census["schema"] == "product-model-quota-census/1"
    counts = census["counts_by_classification"]
    assert counts["FREE_USAGE_LIMIT_REACHED"] == 16
    assert counts["WORK_QUANTUM_EXPIRED"] == 3
    assert counts.get("UNCLASSIFIED", 0) == 0
    row = next(r for r in census["failed_jobs"]
               if r["run_id"] == "52930519061")
    assert row["job"] == "team"
    assert row["failed_steps"] == ["Run lane cycle"]
    assert row["classification"]["kind"] == "FREE_USAGE_LIMIT_REACHED"
    assert row["classification"]["rotated_to"] == "opencode/big-pickle"
    assert row["classification"]["auth_quarantined"] == \
        "opencode/nemotron-3.5-lightning-free"
    assert row["classification"]["wrapper_exit_code"] == 1
    assert row["log_status"] == "LOG_FETCHED_WITH_RUNNER_GIT_CREDENTIAL"
    assert row["log_sha256"] and len(row["log_sha256"]) == 64
    assert any("Free usage limit reached" in line
               for line in row["log_evidence_excerpt"])
    hardening = census["upstream_hardening_items"]
    assert hardening and hardening[0]["id"] == "CP-AUTH-RE-FREE-QUOTA"
    assert "never edited from this lane" in hardening[0]["scope"]


def test_producer_minted_audit_files_are_retired_byte_exactly():
    repair = _load(REPAIR)
    assert repair["schema"] == "product-audit-namespace-repair/1"
    assert repair["finding"]["producer_minted_on_unadjudicated_chain_before"] == [
        "results/audit/product/CYCLE_52928347689_GATE.json",
        "reports/audit/product/CYCLE_52928347689.md",
    ]
    records = {r["original_path"]: r for r in repair["repair"]["records"]}
    assert set(records) == set(
        repair["finding"]["producer_minted_on_unadjudicated_chain_before"])
    for path, rec in records.items():
        assert rec["byte_identical"] is True, path
        assert rec["original_absent_after_repair"] is True, path
        assert rec["sha256_before_repair"] == rec["sha256_retired"], path
        assert rec["bytes"] > 0
    assert not ORIGINAL_GATE.exists()
    assert not ORIGINAL_REPORT.exists()
    assert RETIRED_GATE.exists() and RETIRED_REPORT.exists()

    from product import resume_chain_diagnosis as rcd
    inv = rcd.audit_namespace_inventory()
    assert inv["producer_minted_unadjudicated_chain"] == []
    assert inv["producer_minted_accepted_baseline"], "accepted baseline intact"
    paths = {e["path"] for e in inv["producer_minted_accepted_baseline"]}
    assert "results/audit/product/CYCLE_38812599575_GATE.json" in paths


def test_state_contract_is_green_after_the_repair():
    from product import state_contract

    # Pre-commit the only pending paths in the auditor's namespace are the two
    # intended byte-exact retirements (worktree deletions).  Everything else
    # must already be inside the lane's write scope, so the post-commit tree
    # (what the workflow's scope gate sees) is contract-clean.
    pending = state_contract.git_status_paths()
    audit_pending = state_contract.audit_artifact_violations(pending)
    assert sorted(audit_pending) == [
        "reports/audit/product/CYCLE_52928347689.md",
        "results/audit/product/CYCLE_52928347689_GATE.json",
    ]
    non_audit = [p for p in pending if p not in audit_pending]
    assert state_contract.scope_violations(non_audit) == []

    report = state_contract.check(direction_version=68, paths=[])
    assert report["write_scope"]["violations"] == []
    assert report["audit_artifact_ownership"]["producer_wrote_audit_paths"] == []
    assert report["ok"] is True, json.dumps(report, indent=1)[:2000]
    state = _load(STATE)
    assert state["direction_version"] == 68
    assert state["posture"]["continue_recommended"] is True
    assert state["posture"]["human_gate_ready"] is False
    assert state["posture"]["machine_gate_ready"] is False
    assert REPORT.exists()
