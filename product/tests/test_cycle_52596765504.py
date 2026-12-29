#!/usr/bin/env python3
"""Cycle test for product run 52596765504 (operational resume, direction v68).

Entry point for the independent audit of run 52596765504.  The run resumed the
persisted producer snapshot of 52596337374, whose team job had died at the
lane-cycle step on an exhausted model-pool quota (zero durable delta), and whose
predecessor 52592697409 had died at write-scope enforcement after minting two
auditor-namespace files for 52590052521.

Everything asserted here is re-derived from committed bytes: the raw run/jobs
snapshots, the job log, the resume diagnosis, the retirement manifest and the
product state.  No assertion needs the network, a token, or a git ref this
checkout does not already carry.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ORCH = REPO_ROOT / "results" / "product" / "orchestration"

RUN_ID = "52596765504"
RESUMED_RUN_ID = "52596337374"
PREDECESSOR_RUN_ID = "52592697409"
MINTED_GATE_RUN = "52590052521"
#: The snapshot commit both the resumed run and its predecessor point at.
SNAPSHOT_COMMIT = "d8978cf8b7c67f42ef4bd999346cbda02e18921b"

RAW_RESUMED = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
RAW_PREDECESSOR = ORCH / f"CYCLE_{PREDECESSOR_RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
LOG_EVIDENCE = ORCH / f"CYCLE_{RUN_ID}_lane_cycle_log_evidence.json"
LOG_FILE = (ORCH / f"CYCLE_{RUN_ID}_lane_cycle_logs"
            / f"{RESUMED_RUN_ID}_team_lane_cycle.log")
GATE_PROVENANCE = (REPO_ROOT / "results" / "product" / "gate_provenance"
                   / f"CYCLE_{RUN_ID}.json")
RETIREMENT = (REPO_ROOT / "results" / "product" / "incidents"
              / f"CYCLE_{RUN_ID}_self_minted_retirement.json")
SLICE_SUMMARY = (REPO_ROOT / "results" / "product" / "offline_slice"
                 / f"{RUN_ID}-rent-default" / "summary.json")
STATE = REPO_ROOT / "state" / "product.json"

DIRV = 68


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing committed artifact: {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                         capture_output=True, text=True)
    assert out.returncode == 0, f"git {' '.join(args)}: {out.stderr[:300]}"
    return out.stdout


def _team_steps(doc: dict) -> dict[str, str]:
    team = next(j for j in doc["jobs"] if j["name"] == "team")
    return {s["name"]: s["conclusion"] for s in team["steps"]}


def _annotations(doc: dict) -> list[str]:
    team = next(j for j in doc["jobs"] if j["name"] == "team")
    return [a.get("message", "") for a in team.get("annotations") or []]


# --------------------------------------------------------------------------
# 1. why the resumed run stopped
# --------------------------------------------------------------------------

def test_resume_diagnosis_matches_the_workflow_record() -> None:
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] == (
        f"results/product/orchestration/CYCLE_{RESUMED_RUN_ID}_team_step_raw.json")

    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert orch["failed_step"] == "Run lane cycle"
    assert orch["audit"]["skipped"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_ran"] is False
    assert orch["team"]["write_scope_step_ran"] is False

    mechanism = orch["mechanism"]
    assert mechanism["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mechanism["logs_endpoint_status"] == 200
    assert mechanism["quantum_expired"] is False


def test_the_snapshot_carried_no_durable_delta_and_is_unadjudicated() -> None:
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == SNAPSHOT_COMMIT
    assert delta["predecessor_head"] == SNAPSHOT_COMMIT

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["verdict_written"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False


def test_the_raw_snapshots_are_the_workflows_own_step_record() -> None:
    resumed = _load(RAW_RESUMED)
    assert resumed["schema"] == "github-actions-run-jobs-snapshot/1"
    assert resumed["logs_endpoint_status"] == 200
    assert resumed["run"]["conclusion"] == "failure"
    steps = _team_steps(resumed)
    assert steps["Run lane cycle"] == "failure"
    assert steps["Validate active MVP producer state"] == "skipped"
    assert steps["Enforce lane write scope"] == "skipped"
    assert steps["Persist team snapshot"] == "success"
    assert "Process completed with exit code 1." in _annotations(resumed)

    predecessor = _load(RAW_PREDECESSOR)
    assert predecessor["run"]["conclusion"] == "failure"
    steps = _team_steps(predecessor)
    assert steps["Run lane cycle"] == "success"
    assert steps["Enforce lane write scope"] == "failure"
    assert steps["Persist team snapshot"] == "success"
    assert any("lane crossed protected scope" in a
               for a in _annotations(predecessor)), _annotations(predecessor)


# --------------------------------------------------------------------------
# 2. the observed mechanism, from the committed job log
# --------------------------------------------------------------------------

def test_the_lane_cycle_log_evidence_classifies_the_quota_death() -> None:
    evidence = _load(LOG_EVIDENCE)
    assert evidence["schema"] == "product-lane-cycle-log-evidence/1"
    assert evidence["resuming_run_id"] == RUN_ID
    assert evidence["logs_endpoint_status"] == 200
    entry = evidence["runs"][RESUMED_RUN_ID]
    assert entry["present"] is True
    assert entry["classification"] == "MODEL_POOL_QUOTA_EXHAUSTED"
    assert entry["exit_codes"] == [1]
    assert entry["markers"]["quantum_expired"] is False
    assert entry["markers"]["quota_exhausted"] is True
    assert entry["model_pool"]["slot"] == "core:product:v68:52596337374"
    assert entry["model_pool"]["selected"] == "opencode/big-pickle"
    assert evidence["observed_failure_classes"] == [
        "MODEL_POOL_QUOTA_EXHAUSTED"]


def test_the_quota_class_is_re_derived_from_the_log_bytes_not_the_artifact() -> None:
    """The parser is pure: the committed log alone must reproduce the class."""
    from product import lane_cycle_log_evidence as lclog

    text = LOG_FILE.read_text(encoding="utf-8", errors="replace")
    parsed = lclog.parse_lane_cycle_log(text)
    assert parsed["classification"] == lclog.CLASS_QUOTA
    assert parsed["markers"]["quota_exhausted"] is True
    # and the neighbouring classes must NOT claim it
    assert parsed["classification"] != lclog.CLASS_MODEL_PARAMETER
    assert parsed["classification"] != lclog.CLASS_QUANTUM
    assert parsed["classification"] != lclog.CLASS_UNCLASSIFIED
    assert parsed["markers"]["quantum_expired"] is False


# --------------------------------------------------------------------------
# 3. the auditor namespace: retired, disclosed, and not re-minted
# --------------------------------------------------------------------------

def test_the_producer_minted_audit_files_are_retired_byte_exactly() -> None:
    prov = _load(GATE_PROVENANCE)
    assert prov["schema"] == "product-gate-provenance/1"
    assert prov["run_id"] == RUN_ID
    assert prov["audit_namespace"]["producer_minted_unadjudicated_chain"] == []
    assert prov["this_run_minted_gate"] is False
    assert prov["this_run_minted_report"] is False
    assert prov["producer_minted_paths_naming_this_run"] == []

    retirement = prov["retirement"]
    assert retirement["manifest_present"] is True
    assert retirement["all_retired"] is True
    retired = {e["original_path"]: e for e in retirement["entries"]}
    for original in (
        f"results/audit/product/CYCLE_{MINTED_GATE_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{MINTED_GATE_RUN}.md",
    ):
        entry = retired[original]
        assert entry["original_absent_from_worktree"] is True, original
        assert entry["retired_present"] is True, original
        assert entry["matches_manifest_sha256"] is True, original
        assert entry["recovered_from_git_byte_identical"] is True, (
            original, "the retired copy must equal the bytes the producer "
                      "snapshot committed, so nothing was lost by removing it")
        assert entry["added_by_producer_snapshot"]["sha"] == SNAPSHOT_COMMIT


def test_the_retired_files_are_gone_from_the_index_and_the_worktree() -> None:
    for original in (
        f"results/audit/product/CYCLE_{MINTED_GATE_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{MINTED_GATE_RUN}.md",
    ):
        assert not (REPO_ROOT / original).exists(), original
        assert original not in _git("ls-files", "--", original).split(), original
    # the retirement manifest itself is product-owned evidence
    manifest = _load(RETIREMENT)
    assert manifest["schema"] == "product-self-minted-retirement/1"
    assert manifest["all_retired"] is True
    assert manifest["run_id"] == RUN_ID


def test_the_historical_accepted_baseline_is_disclosed_and_never_deleted() -> None:
    prov = _load(GATE_PROVENANCE)
    baseline = prov["audit_namespace"]["producer_minted_accepted_baseline"]
    # Pre-existing, claim-bearing files minted by earlier producer snapshots
    # and already on the accepted branch: disclosed here, never removed.
    assert len(baseline) == 6, [e["path"] for e in baseline]
    for entry in baseline:
        assert (REPO_ROOT / entry["path"]).is_file(), entry["path"]
        assert entry["added_by_producer_snapshot"]["subject"].startswith(
            "product cycle "), entry


def test_this_run_minted_no_gate_and_the_accepted_pointer_is_intact() -> None:
    from product import state_contract as sc

    prov = _load(GATE_PROVENANCE)
    assert prov["accepted_pointer"]["problems"] == []
    report = sc.check(DIRV, state_path=STATE)
    assert report["workflow_validation"]["ok"] is True
    assert report["write_scope"]["ok"] is True, report["write_scope"]
    assert report["audit_artifact_ownership"]["producer_wrote_audit_paths"] == []
    assert report["shadow_state"]["findings"] == []
    assert report["ok"] is True
    assert prov["posture"] == {
        "continue_recommended": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "direction_version": DIRV,
    }


# --------------------------------------------------------------------------
# 4. the product itself still runs end to end
# --------------------------------------------------------------------------

def test_the_query_to_map_vertical_slice_is_runnable_and_sourced() -> None:
    summary = _load(SLICE_SUMMARY)
    assert summary["verified"] is True
    assert summary["degraded"] is False
    assert summary["page_contract"] is True
    assert summary["page_contract_detail"] == "PASS 88 assertions"
    stats = summary["stats"]
    assert stats["n_decisions"] == 100
    assert stats["n_clusters"] >= 2
    assert stats["rows_with_source_link"] == stats["n_decisions"]
    assert stats["rows_with_canonical_url"] == stats["n_decisions"]
    assert stats["rows_with_xy"] == stats["n_decisions"]
    assert stats["rows_with_cluster_id"] == stats["n_decisions"]
    assert stats["answer_status"] == "ready"
    assert stats["counter_rows"] >= 1
    assert stats["content_coverage"]["n_pointer_only"] == 0
    assert stats["content_coverage"]["n_with_local_content"] == stats["n_decisions"]
    replay = stats["fixture_replay"]
    assert replay["network"] == "none"
    assert stats["adapter_transport_attempts"] == 0

    bundle = _load(REPO_ROOT / summary["bundle"])
    assert bundle["query"], "the bundle must carry the frozen question"
    assert len(bundle["decisions"]) == stats["n_decisions"]
    assert bundle["answer"]["cited_decision_ids"], "the answer must cite sources"


def test_state_names_this_cycle_and_keeps_the_posture_fail_closed() -> None:
    state = _load(STATE)
    assert state["direction_version"] == DIRV
    assert state["cycle_status"] == "COMPLETE"
    assert state["current_cycle_run_id"] == RUN_ID
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert state[flag] is False, flag
    block = state["cycle_52596765504_operational_resume"]
    assert block["run_id"] == int(RUN_ID)
    assert block["resumed_run_id"] == int(RESUMED_RUN_ID)
    assert block["gate_minted"] is False
    assert block["posture_unchanged"] is True
