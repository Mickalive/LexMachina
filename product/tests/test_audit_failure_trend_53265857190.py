"""Offline tests for the cross-run independent-audit stop trend (cycle 53265857190).

Everything here runs against committed bytes: the lane's own run/jobs
snapshots, the committed agent wrapper and a synthetic control snapshot.  No
network, no token, no gate, no auditor-namespace write.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_failure_trend as aft  # noqa: E402

RUN_ID = "53265857190"
ARTIFACT = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RUN_ID}_audit_failure_trend.json")
WRAPPER = ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"


def _independent_counts() -> dict:
    """Recompute the headline counts without the instrument's own code path."""
    n = team_green_audit_failed = audit_ok = gates = 0
    for path in sorted((ROOT / "results" / "product" / "orchestration")
                       .glob("CYCLE_*_run_jobs_raw.json")):
        snap = json.loads(path.read_text())
        jobs = {j.get("name"): j for j in snap.get("jobs") or []}
        team, audit = jobs.get("team") or {}, jobs.get("audit") or {}
        n += 1
        if team.get("conclusion") == "success" and \
                audit.get("conclusion") == "failure":
            team_green_audit_failed += 1
        if audit.get("conclusion") == "success":
            audit_ok += 1
        for step in audit.get("steps") or []:
            if step.get("name") == "Persist audit snapshot" and \
                    step.get("conclusion") == "success":
                gates += 1
    return {"n_snapshots": n, "team_green_audit_failed": team_green_audit_failed,
            "audit_jobs_succeeded": audit_ok, "persisted_gates": gates}


def test_committed_corpus_trend_is_recomputable_from_raw_snapshots():
    doc = aft.build(RUN_ID)
    want = _independent_counts()
    assert doc["n_snapshots"] == want["n_snapshots"], (
        doc["n_snapshots"], want["n_snapshots"])
    s = doc["summary"]
    assert s["n_team_green_audit_failure"] == want["team_green_audit_failed"]
    assert s["audit_jobs_succeeded"] == want["audit_jobs_succeeded"]
    assert s["workflow_persisted_gate_count"] == want["persisted_gates"]
    # Measured facts of the captured corpus, not aspirations.
    assert s["audit_jobs_succeeded"] == 0
    assert s["workflow_persisted_gate_count"] == 0
    assert s["integrate_success_count"] == 0
    assert 53262036323 in s["team_green_audit_failure_runs"]


def test_committed_artifact_matches_a_fresh_build_on_stable_fields():
    committed = json.loads(ARTIFACT.read_text())
    fresh = aft.build(RUN_ID)
    for key in ("schema", "run_id", "n_snapshots", "snapshots", "summary",
                "wrapper_exit_code_map", "exit_1_bounded_inference",
                "caveats", "claim_ceiling"):
        assert committed[key] == fresh[key], key


def test_wrapper_exit_code_map_is_parsed_from_the_committed_bytes():
    source = WRAPPER.read_text()
    parsed = aft.parse_wrapper_exit_codes(source)
    assert parsed["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    # Every literal must be a literal of the real file, line for line.
    lines = source.splitlines()
    for entry in parsed["literals"]:
        assert entry["context"] in lines[entry["line"] - 1], entry
        assert entry["meaning"], f"code {entry['code']} has no proven meaning"
    numeric = set(parsed["numeric_exit_codes"])
    # The wrapper can emit exactly the observed classes it claims to cover.
    assert {64, 65, 66, 67, 70, 75, 76, 77, 1} <= numeric
    passthrough_codes = {p["code"] for p in parsed["passthroughs"]}
    assert {"$rc", "$?"} <= passthrough_codes
    # The $rc passthrough is the only route by which an opencode child's
    # non-transient exit code reaches the workflow step.
    rc_lines = [p for p in parsed["passthroughs"] if p["code"] == "$rc"]
    assert any('exit "$rc"' in p["context"] for p in rc_lines)


def test_observed_exit_codes_are_checked_against_the_wrapper():
    doc = aft.build(RUN_ID)
    s = doc["summary"]
    assert s["observed_audit_exit_codes"] == [1, 78]
    assert s["observed_team_exit_codes"] == [67, 78]
    # 1 and 67 are wrapper literals; 78 (historical quantum) is not present in
    # the current wrapper bytes and must be flagged, not silently absorbed.
    assert 78 in s["observed_exit_codes_absent_from_wrapper_bytes"]
    assert 1 not in s["observed_exit_codes_absent_from_wrapper_bytes"]
    assert 67 not in s["observed_exit_codes_absent_from_wrapper_bytes"]


def test_exit_1_inference_is_bounded_and_names_its_unobservable_half():
    b = aft.build(RUN_ID)["exit_1_bounded_inference"]
    assert b["status"] == "BOUNDED_INFERENCE"
    assert 53262036323 in b["applies_to_runs"]
    assert 53259815360 in b["applies_to_runs"]
    assert len(b["candidate_emission_sites_from_committed_bytes"]) == 3
    assert any("exit \"$rc\"" in s
               for s in b["candidate_emission_sites_from_committed_bytes"])
    assert any("restore_overlay" in s
               for s in b["candidate_emission_sites_from_committed_bytes"])
    assert any("mkdir" in s
               for s in b["candidate_emission_sites_from_committed_bytes"])
    assert "only job logs (HTTP 403, admin rights) could separate them" in \
        b["still_unobserved"]
    assert "no provider, auth, token, model or product-defect" in b["not_claimed"]
    ruled = " ".join(b["ruled_out_by_the_observed_code"])
    for code in ("75", "67", "64/65/66", "76/77"):
        assert code in ruled, code


def test_control_synthetic_snapshot_with_a_green_audit_is_classified_apart():
    """Discrimination control: a green audit must NOT trend as a failure."""
    import tempfile
    synthetic = {
        "schema": "lex-github-run-jobs-snapshot/1",
        "run": {"id": 999000111, "name": "Core product dirV68 repair0",
                "conclusion": "success"},
        "jobs": [
            {"id": 1, "name": "team", "conclusion": "success", "steps": [
                {"name": "Persist team snapshot", "conclusion": "success"}]},
            {"id": 2, "name": "audit", "conclusion": "success", "steps": [
                {"name": "Independent audit", "conclusion": "success"},
                {"name": "Enforce audit scope and read gate",
                 "conclusion": "success"},
                {"name": "Persist audit snapshot", "conclusion": "success"}]},
            {"id": 3, "name": "integrate", "conclusion": "success", "steps": []},
        ],
        "annotations": {},
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "CYCLE_999000111_run_jobs_raw.json"
        path.write_text(json.dumps(synthetic))
        doc = aft.build("999000111", orch_dir=Path(tmp))
    assert doc["n_snapshots"] == 1
    row = doc["snapshots"][0]
    assert row["audit_conclusion"] == "success"
    assert row["audit_failed_step"] is None
    assert row["workflow_persisted_gate"] is True
    assert row["audit_exit_code"] is None
    s = doc["summary"]
    assert s["audit_jobs_succeeded"] == 1
    assert s["workflow_persisted_gate_count"] == 1
    assert s["n_team_green_audit_failure"] == 0
    assert doc["exit_1_bounded_inference"]["applies_to_runs"] == []


def test_instrument_never_writes_the_auditor_namespace_or_a_gate(tmp_path):
    out = tmp_path / "trend.json"
    assert aft.main(["--run-id", RUN_ID, "--out", str(out)]) == 0
    doc = json.loads(out.read_text())
    assert doc["schema"] == "product-audit-failure-trend/1"
    assert "results/audit" not in str(out) and "reports/audit" not in str(out)
    assert "mints no gate" in doc["claim_ceiling"]
    # The instrument itself creates no file outside the caller's --out path.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["trend.json"]
