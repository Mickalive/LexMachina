"""Cycle 52698206210: operational resume of snapshot run 52695506124.

Run 52695506124's team job succeeded and persisted 16 OpenCaseLaw cache
envelopes (14 `/decisions`, 1 `/leading-cases`, 2 `/citations`) under
`results/product/query_cache/**`, then its audit job died at the
'Independent audit' step after 16.0 s (inside the 2700 s quantum) with the
gate-read step skipped, no `/audit` ref, no gate and no accept commit ->
UNADJUDICATED; the job logs are admin-only (HTTP 403).

The snapshot's committed delta is structurally valid (16/16 envelopes PASS,
HTTP 200) but is NOT usable canonical-query retrieval evidence: 13 of its 14
query-bearing entries carry double-encoded Latin-1/UTF-8 mojibake query
params (`KÃ¼ndigung...` / lowercased `kã¼ndigung...`), and the canonical
offline probe reads 70 unique cache keys of which 0 belong to the delta.
This cycle preserves the snapshot bytes, adds `query_cache_delta_audit.py`
to detect encoding + provenance defects, and records the finding.

This test pins:

* the raw public run/jobs/annotations snapshot of 52695506124;
* the resume diagnosis (mechanism, step windows, durable delta, UNADJUDICATED);
* the committed-cache delta audit artifact (13 mojibake / 1 clean, 0/70 reads
  from delta, canonical bundle shape still valid offline);
* pure discrimination controls for the mojibake detector, coverage
  attribution, assessment and fail-closed wrong-commit handling;
* the audit-readiness profile selection for this run with prior profiles
  left intact, and the fail-closed posture / absence of auditor-namespace
  writes.

No network call is made.
"""
import datetime
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402
from product import query_cache_delta_audit as da  # noqa: E402
from product import query_cache_integrity as qci  # noqa: E402

RUN_ID = "52698206210"
RESUMED = "52695506124"
PREDECESSOR = "52690548809"
SNAPSHOT_HEAD = "365fd9ee8cc1d04401d7cd7d4b0a65da1ad1b424"
PREDECESSOR_HEAD = "41df8fcd88553b927916266b66c8b3290bfe2a99"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run{RESUMED}_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
DELTA_AUDIT = (ROOT / "results" / "product" / "query_cache_delta_audit"
               / f"CYCLE_{RUN_ID}_snapshot365fd9ee.json")
INTEGRITY_COMMIT = (ROOT / "results" / "product" / "query_cache_integrity"
                    / f"CYCLE_{RUN_ID}_commit.json")
INTEGRITY_FULL = (ROOT / "results" / "product" / "query_cache_integrity"
                  / f"CYCLE_{RUN_ID}_full.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"
CLEAN_CACHE_FILE = (
    "results/product/query_cache/fa/"
    "fac6412febe17594e7c57ab381d7dee49fcfc23ecd88b3007b33db3bdc5b55f6.json"
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _step_seconds(step: dict) -> float:
    def parse(value: str) -> datetime.datetime:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (parse(step["completed_at"]) - parse(step["started_at"])).total_seconds()


def test_report_claims_this_test_path():
    assert REPORT.is_file()
    assert f"product/tests/test_cycle_{RUN_ID}.py" in REPORT.read_text(
        encoding="utf-8")


def test_raw_snapshot_shows_the_16s_audit_step_failure_and_team_success():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == (
        "ad15456540a7096ed9a8746137b2c4469a15520b")
    assert raw["run"]["name"] == "Core product dirV68 repair0"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == (
        "skipped")
    assert _step_seconds(audit_steps["Independent audit"]) == 16.0
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert _step_seconds(team_steps["Run lane cycle"]) == 857.0
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    probe = raw["logs_probe"]
    assert probe["http_status"] == 403
    assert probe["readable"] is False
    assert "Must have admin rights to Repository." in probe["body"]
    ann = raw["annotations"]
    assert ann["audit_job_id"] == 163089685906
    assert ann["http_status"] == 200
    assert len(ann["records"]) == 1
    message = ann["records"][0]["message"]
    assert "exit code 1" in message
    assert "LEX_" not in message


def test_resume_diagnosis_is_unadjudicated_and_matches_the_raw_records():
    diag = _load(DIAG)
    raw = _load(RAW)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["resumed_by_run_id"] == RUN_ID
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
    assert mech["independent_audit_step_seconds"] == 16.0
    assert mech["lane_cycle_step_seconds"] == 857.0
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert orch["team"]["job"] == jobs["team"]["conclusion"] == "success"
    assert orch["audit"]["job"] == jobs["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["skipped"] is True
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["job"] == "skipped"
    assert orch["run_conclusion"] == raw["run"]["conclusion"] == "failure"
    delta = diag["durable_delta"]
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 16
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_paths_sample"] and all(
        p.startswith("results/product/query_cache/")
        for p in delta["changed_paths_sample"])
    content = delta["content"]
    assert "13 of 14" in content["encoding_finding"]
    assert "0 of them belong to this 16-file snapshot delta" in (
        content["provenance_finding"])
    assert "NOT self-sufficient" in content["provenance_finding"]
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False


def test_integrity_artifacts_are_structural_pass_and_whole_cache_reconciles():
    commit = _load(INTEGRITY_COMMIT)
    assert commit["scope"]["n_cache_files_in_commit"] == 16
    assert commit["n_files"] == 16
    assert commit["n_errors"] == 0
    assert commit["verdict"] == "PASS"
    full = _load(INTEGRITY_FULL)
    assert full["n_files"] == 1125
    assert full["n_errors"] == 0
    assert full["verdict"] == "PASS"
    # discrimination control for the factored doc validator: a mojibake entry
    # is structurally valid (encoding is a separate audit dimension)
    doc = _load(ROOT / CLEAN_CACHE_FILE)
    assert qci.validate_envelope_doc(doc, Path(CLEAN_CACHE_FILE).stem) == []
    broken = dict(doc)
    broken["key"] = "0" * 64
    codes = {f["code"] for f in qci.validate_envelope_doc(
        broken, Path(CLEAN_CACHE_FILE).stem)}
    assert "key_filename_mismatch" in codes


def test_delta_audit_finds_mojibake_and_zero_delta_provenance():
    rec = _load(DELTA_AUDIT)
    assert rec["schema"] == "product-query-cache-delta-audit/1"
    assert rec["run_id"] == RUN_ID
    assert rec["commit"] == SNAPSHOT_HEAD
    assert rec["predecessor"] == PREDECESSOR_HEAD
    assert rec["commit_subject"] == "product cycle 52695506124 repair 0"
    assert rec["changed_files_total"] == 16
    assert rec["changed_paths_outside_cache"] == []
    cd = rec["cache_delta"]
    assert cd["n_entries"] == 16
    assert cd["n_deleted"] == 0
    assert cd["by_git_status"] == {"A": 14, "M": 2}
    assert cd["by_body_kind"] == {"citation": 2, "search": 14}
    assert cd["by_query_encoding"] == {
        "clean": 1, "mojibake": 13, "no_query": 2}
    assert cd["n_distinct_queries"] == 9
    assert cd["all_http_200"] is True
    assert cd["structural_verdict"] == "PASS"
    assert cd["structural_defects"] == []
    assert cd["fetched_at_min_iso"] == "2026-12-30T06:36:45Z"
    assert cd["fetched_at_max_iso"] == "2026-12-30T06:38:55Z"
    assert len(cd["mojibake_entries"]) == 13
    for entry in cd["mojibake_entries"]:
        assert da.MOJIBAKE_PAIR_RE.search(entry["query"])
        assert entry["repaired_query"] is not None
        assert not da.MOJIBAKE_PAIR_RE.search(entry["repaired_query"])
        assert "ndigung" in entry["repaired_query"]
    clean = cd["clean_query_entries"]
    assert len(clean) == 1
    assert clean[0]["cache_file"] == CLEAN_CACHE_FILE
    assert clean[0]["query"] == "Kündigung Mietvertrag Mietrecht"
    assert clean[0]["limit"] == "50"
    assert clean[0]["result_total"] == 739
    assert clean[0]["result_returned"] == 50
    assert clean[0]["git_status"] == "M"

    probe = rec["canonical_probe"]
    assert probe["query"] == "Kündigung Mietvertrag Mietrecht"
    assert probe["network_guard"]["non_loopback_trap_armed"] is True
    assert probe["network_guard"]["cache_writes_observed"] == 0
    cov = probe["delta_coverage"]
    assert cov["n_unique_read_keys"] == 70
    assert cov["n_delta_keys"] == 16
    assert cov["n_read_keys_supplied_by_delta"] == 0
    assert cov["n_read_keys_from_prior_cache"] == 70
    assert cov["fraction_read_keys_supplied_by_delta"] == 0.0
    assert cov["all_read_keys_supplied_by_delta"] is False
    assert cov["read_keys_supplied_by_delta"] == []
    assert cov["delta_keys_never_read_count"] == 16
    shape = probe["bundle_shape"]
    assert shape["validate_errors"] == []
    assert shape["n_decisions"] == 150
    assert shape["n_clusters"] == 8
    assert shape["rows_with_xy"] == 150
    assert shape["rows_with_source_link"] == 150
    assert shape["answer_status"] == "ready"
    assert shape["n_cited_decision_ids"] == 2
    assert shape["counter_span_applied"] is True
    assessment = rec["assessment"]
    assert assessment["structural_envelopes"] == "PASS"
    assert assessment["query_encoding"] == "DEFECTIVE_MOJIBAKE"
    assert assessment["mojibake_entries"] == 13
    assert assessment["canonical_probe_self_sufficient"] is False
    assert assessment["usable_as_canonical_live_replay_source"] is False
    assert "0 bytes from this delta" in assessment["finding"]


def test_mojibake_detector_discrimination_controls():
    assert da.classify_query("Kündigung Mietvertrag Mietrecht") == {
        "status": "clean"}
    assert da.repair_mojibake("Kündigung Mietvertrag Mietrecht") is None
    upper = da.classify_query("KÃ¼ndigung Mietvertrag Mietrecht")
    assert upper["status"] == "mojibake"
    assert upper["repairable"] is True
    assert upper["repaired_query"] == "Kündigung Mietvertrag Mietrecht"
    lower_raw = ("kã¼ndigung mietvertrag mietrecht Ausnahme Grenze "
                 "Rechtsmissbrauch Treu und Glauben Einschränkung")
    lower = da.classify_query(lower_raw)
    assert lower["status"] == "mojibake"
    assert lower["repairable"] is True
    assert lower["repaired_query"] == (
        "kündigung mietvertrag mietrecht Ausnahme Grenze Rechtsmissbrauch "
        "Treu und Glauben Einschränkung")
    # a citation entry has no query at all
    assert da.classify_query(None) == {"status": "no_query"}
    # clean non-ASCII words are not falsely flagged
    assert da.classify_query("résiliation bail loyer locazione") == {
        "status": "clean"}
    assert da.classify_query("Einschränkung Ausnahme Grenze") == {
        "status": "clean"}


def test_coverage_and_assessment_discrimination_controls():
    all_covered = da.summarize_coverage(["a", "b"], ["a", "b", "c"])
    assert all_covered["all_read_keys_supplied_by_delta"] is True
    assert all_covered["n_read_keys_supplied_by_delta"] == 2
    assert all_covered["n_read_keys_from_prior_cache"] == 0
    assert all_covered["fraction_read_keys_supplied_by_delta"] == 1.0
    assert all_covered["delta_keys_never_read_by_probe"] == ["c"]

    partial = da.summarize_coverage(["a", "b"], ["b", "c"])
    assert partial["all_read_keys_supplied_by_delta"] is False
    assert partial["n_read_keys_supplied_by_delta"] == 1
    assert partial["n_read_keys_from_prior_cache"] == 1
    assert partial["fraction_read_keys_supplied_by_delta"] == 0.5

    empty = da.summarize_coverage([], ["a"])
    assert empty["all_read_keys_supplied_by_delta"] is False
    assert empty["fraction_read_keys_supplied_by_delta"] is None

    clean_ok = da.assess_delta(
        True, 0,
        {"delta_coverage": da.summarize_coverage(["a"], ["a"])})
    assert clean_ok["query_encoding"] == "CLEAN"
    assert clean_ok["usable_as_canonical_live_replay_source"] is True
    mojibake = da.assess_delta(
        True, 1,
        {"delta_coverage": da.summarize_coverage(["a"], ["a"])})
    assert mojibake["query_encoding"] == "DEFECTIVE_MOJIBAKE"
    assert mojibake["usable_as_canonical_live_replay_source"] is False
    unclean_probe = da.assess_delta(
        True, 0,
        {"delta_coverage": da.summarize_coverage(["a"], ["b"])})
    assert unclean_probe["canonical_probe_self_sufficient"] is False
    assert unclean_probe["usable_as_canonical_live_replay_source"] is False
    bad_struct = da.assess_delta(
        False, 0,
        {"delta_coverage": da.summarize_coverage(["a"], ["a"])})
    assert bad_struct["structural_envelopes"] == "FAIL"
    assert bad_struct["usable_as_canonical_live_replay_source"] is False


def test_delta_audit_fails_closed_on_unknown_commit():
    with pytest.raises(RuntimeError):
        da.load_commit_delta("0" * 40)
    with pytest.raises(RuntimeError):
        da.load_commit_delta(SNAPSHOT_HEAD, predecessor="0" * 40)
    # the immutable snapshot cache files are still on disk untouched
    assert (ROOT / CLEAN_CACHE_FILE).is_file()
    for entry in _load(DELTA_AUDIT)["cache_delta"]["entries"]:
        assert (ROOT / entry["cache_file"]).is_file()


def test_audit_readiness_profile_selects_and_leaves_prior_profiles_intact():
    prof = ar.select_profile(RUN_ID)
    assert prof["mechanism_kind"] == "observed_jobs_api"
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["independent_audit_step_seconds"] == 16.0
    assert prof["lane_cycle_step_seconds"] == 857.0
    assert prof["changed_files"] == 16
    assert prof["changed_paths_include"] == (
        "results/product/query_cache/",)
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert prof["delta_audit"] == DELTA_AUDIT
    old = ar.select_profile(PREDECESSOR)
    assert old["resumed_run_id"] == "52686508363"
    assert old["cycle_test"] == (
        "product/tests/test_cycle_52690548809.py")
    with pytest.raises(SystemExit):
        ar.select_profile("00000000000")


def test_state_posture_is_fail_closed_and_labels_this_resume():
    st = _load(STATE)
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    # current_cycle_run_id names the executing cycle and advances monotonically
    # on every subsequent resume (established convention: see
    # test_cycle_40284658455.py and test_cycle_47617844948.py).
    assert int(st["current_cycle_run_id"]) >= int(RUN_ID)
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480ed3ca623b77ea082404")
    block = st[f"cycle_{RUN_ID}_operational_resume"]
    assert block["snapshot_commit"] == SNAPSHOT_HEAD
    assert block["predecessor_commit"] == PREDECESSOR_HEAD
    assert block["status"] == "COMPLETE"
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["human_gate_ready"] is False
    assert block["posture"]["machine_gate_ready"] is False
    assert block["posture"]["packet_admitted"] is False
    assert block["posture"]["ready_for_owner_session"] is False
    assert block["posture"]["owner_decision_required"] is False


def test_no_auditor_namespace_path_was_written():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json"
    rep = ROOT / "reports" / "audit" / "product" / f"CYCLE_{RUN_ID}.md"
    assert not gate.exists() and not rep.exists()
    # the resumed snapshot itself also has no auditor half
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED}_GATE.json").exists()
    assert not (ROOT / "reports" / "audit" / "product"
                / f"CYCLE_{RESUMED}.md").exists()
