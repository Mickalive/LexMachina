"""Contract tests for the operational resume of snapshot run 50214784018.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest absent
in the producer image) and under pytest where available. Every assertion reads
committed bytes or captured API metadata; no benchmark/falsifier/probe is run.
"""
import json
import hashlib
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50217553813"
RESUMED = "50214784018"
SNAPSHOT_HEAD = "13ba67351f1f7170a626092fbd9502e8b07d4acf"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_state_twins_identical_and_counts():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b
    s = json.loads(a)
    assert s["evidence_refs_n"] == len(s["evidence_refs"])
    assert s["direction_version"] == 68
    assert len(s["evidence_refs"]) == len(set(s["evidence_refs"]))


def test_accepted_run_id_not_advanced():
    s = _load("state/evaluation.json")
    assert s["accepted_run_id"] == 40258497460
    assert _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")["gate"] == "PASS"


def test_posture_all_false():
    s = _load("state/evaluation.json")
    for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
              "owner_decision_required", "packet_admitted"):
        assert s.get(k) is False, k


def test_orchestration_failure_metadata():
    run = _load(f"results/evaluation/orchestration/{RUN}_github_api/run_{RESUMED}.json")
    jobs = _load(f"results/evaluation/orchestration/{RUN}_github_api/jobs_{RESUMED}.json")
    assert run["id"] == 50214784018
    assert run["conclusion"] == "failure"
    by_name = {j["name"]: j for j in jobs["jobs"]}
    assert by_name["team"]["conclusion"] == "success"
    assert by_name["audit"]["conclusion"] == "failure"
    assert by_name["integrate"]["conclusion"] == "skipped"
    assert by_name["resilience"]["conclusion"] == "success"
    failed_steps = [s["name"] for s in by_name["audit"]["steps"] if s.get("conclusion") == "failure"]
    assert failed_steps == ["Independent audit"]
    # every team validation/scope/persist step green
    for name in ("Validate active MVP producer state", "Enforce lane write scope",
                 "Persist team snapshot", "Run lane cycle"):
        step = [s for s in by_name["team"]["steps"] if s["name"] == name]
        assert step and step[0]["conclusion"] == "success", name


def test_audit_log_limitation_disclosed():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    h1 = v["H1_orchestration_failure"]
    assert h1["diagnosis_confidence"] == "INFERENCE_NOT_LOG_PROVEN"
    assert h1["diagnosis"] == "AUDIT_LEG_FAILURE_PROVIDER_OR_MODEL_RESOLUTION_SUSPECTED"
    assert len(h1["log_capture_limitation"]) >= 1
    statuses = {int(l["http_status"]) for l in h1["log_capture_limitation"]
                if str(l.get("resource", "")).endswith("/logs")}
    assert statuses and statuses <= {401, 403}
    assert v["failed_hypotheses"] == []
    assert v["verdict"] == "SNAPSHOT_50214784018_VERIFIED_AUDIT_READY"


def test_cross_lane_control_sweep_published():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    cs = v["H1_orchestration_failure"]["control_sweep"]
    assert cs["n_audit_jobs_that_ran"] >= 8
    assert cs["n_audit_failed_at_independent_audit_only"] == cs["n_audit_jobs_that_ran"]
    assert set(cs["lanes_covered"]) >= {"evaluation", "product"}
    assert cs["audit_duration_max_s"] is not None and cs["audit_duration_max_s"] <= 300
    assert cs["team_green_in_sweep"] >= 8
    # the sweep is a sample, never a census
    assert "NOT a complete census" in cs["scope"]


def test_v68_item1_correction_preserved():
    s = _load("state/evaluation.json")
    p = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    assert p in s["evidence_refs"]
    assert (REPO / p).is_file()
    assert hashlib.sha256((REPO / p).read_bytes()).hexdigest() == \
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"


def test_v68_item2_reported_not_executed():
    v = _load(f"results/evaluation/operational_resume_{RESUMED}/verification_{RUN}.json")
    h4 = v["H4_item2_precondition_reported_only"]
    assert h4["status"] == "NOT_YET_DISCRIMINATING"
    assert h4["conditional_remeasure_executed"] is False
    assert h4["accepted_product_mount_unchanged"] is True


def test_no_snapshot_claim_artifact_mutated_in_tracked_tree():
    out = subprocess.run(["git", "diff", "--name-only", SNAPSHOT_HEAD],
                         cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    illegal = [p for p in out if p.strip() and p not in STATE_FILES]
    assert illegal == [], illegal


def test_freeze_pins_hypothesis():
    h = (REPO / "evaluation/OPERATIONAL_RESUME_50217553813_HYPOTHESIS_V1.json").read_bytes()
    f = _load("evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json")
    assert f["hypothesis_sha256"] == hashlib.sha256(h).hexdigest()
    assert f["frozen_before_execution"] is True
    assert f["snapshot_head"] == SNAPSHOT_HEAD
    # convenience booleans live in the append-only freeze amendment (the
    # original freeze carries the same claims inside frozen_non_claims)
    a = _load("evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_AMENDMENT_V1.json")
    assert a["amends"] == "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json"
    assert a["no_benchmark_rerun"] is True
    assert a["no_frozen_bar_edit"] is True
    assert a["no_posture_flag_change"] is True
    assert a["original_freeze_sha256"] == hashlib.sha256(
        (REPO / "evaluation/OPERATIONAL_RESUME_50217553813_FREEZE_V1.json").read_bytes()).hexdigest()
