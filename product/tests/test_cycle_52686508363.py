"""Cycle 52686508363: the resumed 52684120992 snapshot is real, replayable
and audit-ready.

Run 52684120992 persisted a 92-file live OpenCaseLaw retrieval capture and
then died: its team job succeeded, its independent audit job failed at the
'Independent audit' step 17 s in (inside the work quantum), the gate-read
step was skipped, no gate file exists in any ref, and no accept commit
exists - so the run is UNADJUDICATED, not rejected.

This test pins the four durable artifacts of the resume that finished that
run's owed work:

* the live-cache replay of its own committed bytes (query -> bundle -> sourced
  answer -> counter-authority -> shipped page), reproduced out-of-tree;
* the resume diagnosis (mechanism, durable delta, adjudication);
* the public run/jobs snapshot the diagnosis is derived from;
* the cache-integrity verdict over the snapshot's 92 envelopes, with
  discrimination controls that prove the validator actually rejects defects.

No network call is made: the replay driver installs its own non-loopback
trap, and the integrity check only reads committed bytes.
"""
import json
import math
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product.live_cache_replay import run as replay_run  # noqa: E402
from product.query.bundle import validate_bundle  # noqa: E402
from product.query_cache_integrity import (  # noqa: E402
    CACHE_ROOT, commit_cache_files, inspect, validate_envelope,
)

RUN_ID = "52686508363"
INTERRUPTED = "52684120992"
SNAPSHOT_COMMIT = "628247b66a8b913e55c9cf95eebefa6425de89b3"
QUERY = "Kündigung Mietvertrag Mietrecht"

REPLAY_DIR = ROOT / "results" / "product" / "live_cache_replay" / f"CYCLE_{RUN_ID}"
SUMMARY = REPLAY_DIR / "summary.json"
BUNDLE = REPLAY_DIR / "rent-default-live-cache.bundle.json"
DIAGNOSIS = (ROOT / "results" / "product" / "orchestration"
             / f"CYCLE_{INTERRUPTED}_resume_diagnosis.json")
RAW = (ROOT / "results" / "product" / "orchestration"
       / f"CYCLE_{INTERRUPTED}_run_jobs_raw.json")
COMMIT_REPORT = (ROOT / "results" / "product" / "query_cache_integrity"
                 / f"CYCLE_{RUN_ID}_commit.json")
FULL_REPORT = (ROOT / "results" / "product" / "query_cache_integrity"
               / f"CYCLE_{RUN_ID}_full.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"


def test_report_claims_this_test_path():
    assert REPORT.is_file()
    assert f"product/tests/test_cycle_{RUN_ID}.py" in REPORT.read_text(
        encoding="utf-8")


def test_replay_summary_is_complete_and_defect_free():
    rec = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert rec["schema"] == "product-live-cache-replay/1"
    assert rec["run_id"] == RUN_ID
    assert rec["resumed_interrupted_run_id"] == INTERRUPTED
    assert rec["query"] == QUERY
    assert rec["verdict"] == "PASS"
    assert rec["checks"] and all(rec["checks"].values())
    assert len(rec["checks"]) == 16
    assert rec["n_failed_checks"] == []
    assert rec["bundle"]["n_decisions"] == 150
    assert rec["bundle"]["n_clusters"] >= 2
    assert rec["bundle"]["rows_with_xy"] == 150
    assert rec["bundle"]["rows_with_source_link"] == 150
    assert rec["bundle"]["validate_errors"] == []
    assert sum(rec["bundle"]["languages"].values()) == 150
    assert rec["answer"]["status"] == "ready"
    assert rec["answer"]["n_cited"] == 2
    span = rec["counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_verified"] >= 1
    assert span["n_verified_defective"] == 0
    assert span["n_selected"] == 0
    net = rec["network"]
    assert net["adapter_network_calls"] == 0
    assert net["adapter_cache_writes"] == 0
    assert net["adapter_cache_misses"] == 0
    assert net["independent_cache_probe"]["n_files_touched"] == 0
    assert net["trap_probe"] == "blocked before any packet left the machine"
    assert rec["page_contract"]["ok"] is True
    assert rec["posture"]["human_gate_ready"] is False


def test_replay_bundle_is_source_linked_and_validates():
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    assert validate_bundle(bundle) == []
    rows = bundle["decisions"]
    assert len(rows) == 150
    for row in rows:
        assert row.get("decision_id")
        assert isinstance(row.get("x"), (int, float))
        assert math.isfinite(row["x"]) and math.isfinite(row["y"])
        assert -1.0 <= row["x"] <= 1.0
        assert -1.0 <= row["y"] <= 1.0
        assert row.get("canonical_url") or row.get("source_url")
    cited = bundle["answer"]["cited_decision_ids"]
    ids = {row["decision_id"] for row in rows}
    assert cited and set(cited).issubset(ids)


def test_replay_reproduces_from_the_same_bytes_in_an_out_of_tree_dir(tmp_path):
    out = replay_run(
        run_id=f"{RUN_ID}-repro",
        query=QUERY,
        interrupted_run_id=INTERRUPTED,
        cache_commit=SNAPSHOT_COMMIT,
        out_dir=tmp_path / "replay",
    )
    fresh = out["record"]
    committed = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert fresh["verdict"] == "PASS"
    assert fresh["checks"] == committed["checks"]
    assert fresh["bundle"]["n_decisions"] == committed["bundle"]["n_decisions"]
    assert fresh["bundle"]["n_clusters"] == committed["bundle"]["n_clusters"]
    assert fresh["bundle"]["languages"] == committed["bundle"]["languages"]
    assert fresh["answer"] == committed["answer"]
    assert fresh["counter_evidence_span"]["verified_ids"] == (
        committed["counter_evidence_span"]["verified_ids"])
    fresh_bundle = out["bundle"]
    committed_bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    assert [r["decision_id"] for r in fresh_bundle["decisions"]] == (
        [r["decision_id"] for r in committed_bundle["decisions"]])
    assert [(r["x"], r["y"]) for r in fresh_bundle["decisions"]] == (
        [(r["x"], r["y"]) for r in committed_bundle["decisions"]])


def test_snapshot_diagnosis_is_explicitly_unadjudicated():
    diag = json.loads(DIAGNOSIS.read_text(encoding="utf-8"))
    assert diag["run_id"] == INTERRUPTED
    assert diag["predecessor_run_id"] == "52681731874"
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == (
        "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE")
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["cause_unobserved"] is True
    assert mech["exit_code"] is None
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["skipped"] is True
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["integrate"]["job"] == "skipped"
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 92
    assert delta["out_of_scope_files"] == []
    assert all(p.startswith("results/product/query_cache/")
               for p in delta["changed_paths_sample"])
    assert delta["snapshot_head"] == SNAPSHOT_COMMIT
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False


def test_raw_jobs_snapshot_shows_the_audit_step_failure():
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(INTERRUPTED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    team = {s["name"]: s["conclusion"] for s in jobs["team"]["steps"]}
    assert team["Run lane cycle"] == "success"
    assert team["Enforce lane write scope"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    audit = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert audit["Independent audit"] == "failure"
    assert audit["Enforce audit scope and read gate"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    # The 17 s step duration is why no work-quantum expiry may be claimed.
    step = next(s for s in jobs["audit"]["steps"]
                if s["name"] == "Independent audit")
    assert step["started_at"] and step["completed_at"]
    assert step["completed_at"] >= step["started_at"]


def test_cache_integrity_of_the_resumed_snapshot():
    commit_report = json.loads(COMMIT_REPORT.read_text(encoding="utf-8"))
    assert commit_report["schema"] == "product-query-cache-integrity/1"
    assert commit_report["scope"] == {
        "kind": "commit", "commit": SNAPSHOT_COMMIT,
        "n_cache_files_in_commit": 92}
    assert commit_report["n_files"] == 92
    assert commit_report["n_errors"] == 0
    assert commit_report["verdict"] == "PASS"
    assert commit_report["missing_cache_files"] == []

    full = json.loads(FULL_REPORT.read_text(encoding="utf-8"))
    assert full["scope"]["kind"] == "whole_cache"
    assert full["n_files"] >= 92
    assert full["n_errors"] == 0
    assert full["verdict"] == "PASS"

    # The commit's files resolve to real, clean envelopes right now.
    paths, missing = commit_cache_files(SNAPSHOT_COMMIT)
    assert missing == []
    assert len(paths) == 92
    assert inspect(paths)["verdict"] == "PASS"


def test_integrity_validator_rejects_each_defect_class(tmp_path):
    """Discrimination controls: every defect the tool claims to catch."""
    paths, _ = commit_cache_files(SNAPSHOT_COMMIT)
    good_path = paths[0]
    clean = tmp_path / f"{good_path.name}"
    shutil.copyfile(good_path, clean)
    assert validate_envelope(clean) == []
    assert inspect([clean])["verdict"] == "PASS"

    doc = json.loads(clean.read_text(encoding="utf-8"))

    bad_key = tmp_path / ("0" * 64 + ".json")
    bad_key.write_text(json.dumps(doc), encoding="utf-8")
    codes = [f["code"] for f in validate_envelope(bad_key)]
    assert "key_filename_mismatch" in codes

    non_200 = tmp_path / "non200.json"
    non_200.write_text(json.dumps(dict(doc, status=503, key="non200")),
                       encoding="utf-8")
    assert any(f["code"] == "non_200_status"
               for f in validate_envelope(non_200))

    foreign = tmp_path / "foreign.json"
    doc3 = dict(doc, key="foreign", url="https://evil.example/api/decisions")
    foreign.write_text(json.dumps(doc3), encoding="utf-8")
    assert any(f["code"] == "non_canonical_host"
               for f in validate_envelope(foreign))

    broken = tmp_path / "broken.json"
    broken.write_text('{"body": "{', encoding="utf-8")
    assert [f["code"] for f in validate_envelope(broken)] == [
        "unreadable_or_invalid_json"]

    bad_body = tmp_path / "bad_body.json"
    bad_body.write_text(json.dumps(dict(doc, key="bad_body", body="not-json")),
                        encoding="utf-8")
    assert any(f["code"] == "body_not_json"
               for f in validate_envelope(bad_body))

    missing_body = tmp_path / "missing_body.json"
    doc4 = {k: v for k, v in doc.items() if k != "body"}
    doc4["key"] = "missing_body"
    missing_body.write_text(json.dumps(doc4), encoding="utf-8")
    assert any(f["code"] == "missing_field"
               for f in validate_envelope(missing_body))

    report = inspect([clean, bad_key, non_200, foreign, broken, bad_body,
                      missing_body])
    assert report["verdict"] == "FAIL"
    assert report["n_errors"] >= 5


def test_audit_readiness_profile_selects_and_fails_closed():
    from product.audit_readiness import select_profile

    prof = select_profile(RUN_ID)
    assert prof["mechanism_kind"] == "observed_jobs_api"
    assert prof["resumed_run_id"] == INTERRUPTED
    assert prof["changed_files"] == 92
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    # The resumed run id resolves to the same dossier, not to a default.
    assert select_profile(INTERRUPTED) == prof
    # Unknown ids still fail closed instead of publishing another run's claims.
    with pytest.raises(SystemExit):
        select_profile("00000000000")


def test_cache_root_is_the_product_owned_directory():
    assert CACHE_ROOT == ROOT / "results" / "product" / "query_cache"
    assert CACHE_ROOT.is_dir()
