"""Contract tests for the operational resume of snapshot run 50213053153.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest absent
in the producer image) and under pytest where available. Every assertion reads
committed bytes or captured API metadata; no benchmark/falsifier/probe is run.
"""
import json
import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50214784018"
RESUMED = "50213053153"
SNAPSHOT_HEAD = "6f3c922da556c6000febe7db35a836f9d1240b61"


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_state_twins_identical_and_counts():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    s = json.loads(a)
    assert s["evidence_refs_n"] == len(s["evidence_refs"])
    assert s["direction_version"] == 68


def test_accepted_run_id_not_advanced():
    s = _load("state/evaluation.json")
    assert s["accepted_run_id"] == 40258497460
    assert _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")["gate"] == "PASS"


def test_posture_all_false():
    s = _load("state/evaluation.json")
    for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session", "owner_decision_required"):
        assert s.get(k) is False


def test_orchestration_failure_metadata():
    run = _load(f"results/evaluation/orchestration/{RUN}_github_api/run_50213053153.json")
    jobs = _load(f"results/evaluation/orchestration/{RUN}_github_api/jobs_50213053153.json")
    assert run["id"] == 50213053153
    assert run["conclusion"] == "failure"
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"
    failed_steps = [s["name"] for s in by_name["audit"]["steps"] if s.get("conclusion") == "failure"]
    assert failed_steps == ["Independent audit"]


def test_audit_log_limitation_disclosed():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification.json")
    h1 = v["H1_orchestration_failure"]
    assert h1["diagnosis_confidence"] == "INFERENCE_NOT_LOG_PROVEN"
    assert len(h1["log_capture_limitation"]) >= 1
    assert v["failed_hypotheses"] == []
    assert v["verdict"] == "SNAPSHOT_50213053153_VERIFIED_AUDIT_READY"


def test_v68_item1_correction_preserved():
    s = _load("state/evaluation.json")
    p = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    assert p in s["evidence_refs"]
    assert (REPO / p).is_file()


def test_no_snapshot_claim_artifact_mutated_in_tracked_tree():
    import subprocess
    out = subprocess.run(["git", "diff", "--name-only", SNAPSHOT_HEAD],
                         cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    state_files = {"state/evaluation.json", "evaluation/state/evaluation.json"}
    illegal = [p for p in out if p.strip() and p not in state_files]
    assert illegal == [], illegal


def test_freeze_pins_hypothesis():
    h = (REPO / "evaluation/OPERATIONAL_RESUME_50214784018_HYPOTHESIS_V1.json").read_bytes()
    f = _load("evaluation/OPERATIONAL_RESUME_50214784018_FREEZE_V1.json")
    assert f["hypothesis_sha256"] == hashlib.sha256(h).hexdigest()
    assert f["frozen_before_execution"] is True
    assert f["no_benchmark_rerun"] is True
