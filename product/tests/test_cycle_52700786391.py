"""Cycle 52700786391: operational resume of snapshot run 52698206210.

Run 52698206210's team job succeeded and persisted a 12-file in-scope durable
delta (commit fcd7e50d), then its audit job died at the 'Independent audit'
step after 17.0 s (inside the 2700 s quantum) with the gate-read step skipped,
no `/audit` ref, no gate and no accept commit -> UNADJUDICATED; the job logs
are admin-only (HTTP 403).

The diagnosis is preserved from observed public records only (no log-level
cause asserted).  The executable product delta fixes the live/HTTP boundary
that allowed the exact double-encoded Latin-1/UTF-8 mojibake query class
measured in snapshot 52695506124 (`KÃ¼ndigung...` / lowercased
`kã¼ndigung...`) to emit poisoned cache keys and double-encoded upstream
OpenCaseLaw URLs (e.g. `query=K%C3%83%C2%BCndigung+Mietvertrag`).  One shared
deterministic normalizer now serves the committed-delta audit, the HTTP query
routes, the query pipeline and the answer-derived adversarial probes; clean
queries are returned byte-identically with no provenance side effects.

This test pins:

* the raw public run/jobs/annotations snapshot of 52698206210;
* the resume diagnosis (mechanism, step windows, durable delta, UNADJUDICATED,
  byte-preservation of all 12 snapshot files);
* the normalization detector/normalizer, clean-query invariance and provenance;
* the shipped server's real-socket fixture path: a mojibake request is served
  under the clean cache key and never writes a mojibake response-cache key;
* the offline normalization probe artifact, audit-readiness profile selection
  and fail-closed posture / absence of auditor-namespace writes.

No network call is made.
"""
import datetime
import json
import subprocess
import sys
import urllib.parse
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "product" / "tests"))

from product import audit_readiness as ar  # noqa: E402
from product import query_cache_delta_audit as da  # noqa: E402
from product.query import query_encoding as qenc  # noqa: E402
from product.server import _normalize_query as server_normalize_query  # noqa: E402
from product.query.adversarial_retrieval import plan_adversarial_queries  # noqa: E402
import test_server_query_api as srv  # noqa: E402

RUN_ID = "52700786391"
RESUMED = "52698206210"
PREDECESSOR = "52690548809"
SNAPSHOT_HEAD = "fcd7e50dcc43f2cfb607119a700f987a8d9bbc46"
PREDECESSOR_HEAD = "365fd9ee8cc1d04401d7cd7d4b0a65da1ad1b424"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run{RESUMED}_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
PROBE = (ROOT / "results" / "product" / "query_encoding_normalization"
         / f"CYCLE_{RUN_ID}_normalization_probe.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"

CLEAN_QUERY = "Kündigung Mietvertrag Mietrecht"
UPPER_MOJIBAKE = "KÃ¼ndigung Mietvertrag Mietrecht"
LOWER_MOJIBAKE_MARKERS = (
    "kã¼ndigung mietvertrag mietrecht Ausnahme Grenze "
    "Rechtsmissbrauch Treu und Glauben Einschränkung"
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


def test_raw_snapshot_shows_the_17s_audit_step_failure_and_team_success():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == (
        "a0a16455c80e113575980c1d070743b65596f7c8")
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
    assert _step_seconds(audit_steps["Independent audit"]) == 17.0
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert _step_seconds(team_steps["Run lane cycle"]) == 887.0
    assert team_steps["Validate active MVP producer state"]["conclusion"] == (
        "success")
    assert team_steps["Enforce lane write scope"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"
    probe = raw["logs_probe"]
    assert probe["http_status"] == 403
    assert probe["readable"] is False
    assert "Must have admin rights to Repository." in probe["body"]
    anns = raw["annotations"]["records"]
    assert len(anns) == 1
    assert anns[0]["message"] == "Process completed with exit code 1."
    assert "LEX_" not in json.dumps(anns)


def test_resume_diagnosis_preserves_snapshot_and_labels_unadjudicated():
    diag = _load(DIAG)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["resumed_by_run_id"] == RUN_ID
    mech = diag["orchestration"]["mechanism"]
    assert mech["status"] == "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["independent_audit_step_seconds"] == 17.0
    assert mech["lane_cycle_step_seconds"] == 887.0
    assert mech["exit_code"] is None
    assert mech["cause_unobserved"] is True
    assert diag["orchestration"]["audit"]["failed_step"] == "Independent audit"
    assert diag["orchestration"]["audit"]["gate_file_written"] is False
    assert diag["orchestration"]["audit"]["skipped"] is True
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 12
    # The 12 files of the resumed snapshot must remain byte-identical.
    changed = subprocess.run(
        ["git", "diff", "--name-only", PREDECESSOR_HEAD, SNAPSHOT_HEAD],
        cwd=str(ROOT), capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()
    assert len(changed) == 12
    assert set(changed) == set(delta["changed_paths_sample"])
    is_ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT_HEAD, "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True, check=False,
    )
    assert is_ancestor.returncode == 0, "HEAD must descend from the snapshot"
    # Claim-bearing snapshot artifacts stay byte-identical to fcd7e50d.
    # Code/state files from that snapshot may gain backwards-compatible
    # additions (shared detector import, new readiness profile, new state
    # block), but no historical claim or cache byte is rewritten.
    claim_paths = [
        "reports/product/CYCLE_52698206210.md",
        "results/product/orchestration/"
        "CYCLE_52698206210_resume_diagnosis.json",
        "results/product/orchestration/"
        "CYCLE_52698206210_run52695506124_jobs_raw.json",
        "results/product/query_cache_delta_audit/"
        "CYCLE_52698206210_snapshot365fd9ee.json",
        "results/product/query_cache_integrity/"
        "CYCLE_52698206210_commit.json",
        "results/product/query_cache_integrity/"
        "CYCLE_52698206210_full.json",
        "results/product/audit_readiness/"
        "CYCLE_52698206210_audit_readiness.json",
    ]
    for path in claim_paths:
        at_snapshot = subprocess.run(
            ["git", "show", f"{SNAPSHOT_HEAD}:{path}"],
            cwd=str(ROOT), capture_output=True, check=True,
        ).stdout
        assert (ROOT / path).read_bytes() == at_snapshot, path
    delta_after = subprocess.run(
        ["git", "diff", "--name-only", SNAPSHOT_HEAD, "HEAD"],
        cwd=str(ROOT), capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()
    assert not any(p.startswith("results/product/query_cache/")
                   for p in delta_after)
    assert not any(p.startswith(("results/audit/product/",
                                 "reports/audit/product/")) for p in changed)
    assert not any(p.startswith(("results/audit/product/",
                                 "reports/audit/product/"))
                   for p in delta_after)


@pytest.mark.parametrize("raw,repaired,markers", [
    (UPPER_MOJIBAKE, CLEAN_QUERY, ["Ã¼"]),
    (LOWER_MOJIBAKE_MARKERS,
     "kündigung mietvertrag mietrecht Ausnahme Grenze "
     "Rechtsmissbrauch Treu und Glauben Einschränkung", ["ã¼"]),
])
def test_mojibake_queries_repair_deterministically(raw, repaired, markers):
    assert qenc.repair_mojibake(raw) == repaired
    classification = qenc.classify_query(raw)
    assert classification["status"] == "mojibake"
    assert classification["repairable"] is True
    assert classification["markers"] == markers
    normalized, prov = qenc.normalize_query(raw)
    assert normalized == repaired
    assert not qenc.MOJIBAKE_PAIR_RE.search(normalized)
    assert prov["normalized"] is True
    assert prov["original"] == raw
    assert prov["repaired"] == repaired
    # A clean URL-encoded upstream request is what the canonical host expects,
    # never the double-encoded %C3%83%C2%BC form observed in the bad cache.
    url = "https://mcp.opencaselaw.ch/api/decisions?" + urllib.parse.urlencode(
        {"query": normalized, "language": "fr", "limit": 30})
    assert "%C3%83%C2%BC" not in url
    assert "%C3%BCndigung" in url
    assert da.repair_mojibake(raw) == repaired
    assert da.classify_query(raw) == classification


@pytest.mark.parametrize("clean", [
    CLEAN_QUERY,
    "résiliation bail loyer locazione",
    "Einschränkung Ausnahme Grenze Treu und Glauben",
])
def test_clean_queries_are_byte_identical_and_provenance_free(clean):
    assert qenc.classify_query(clean) == {"status": "clean"}
    assert qenc.repair_mojibake(clean) is None
    assert qenc.normalize_query(clean) == (clean, None)
    assert server_normalize_query(clean) == (clean, None)


def test_http_boundary_normalizes_mojibake_before_cache_keying():
    assert server_normalize_query(UPPER_MOJIBAKE) == (
        CLEAN_QUERY, qenc.normalize_query(UPPER_MOJIBAKE)[1])


def test_adversarial_probe_planner_repairs_mojibake_answer_prose():
    prose = (
        "Bei KÃ¼ndigung des Mietvertrags kã¼ndigung mietvertrag mietrecht "
        "gilt Treu und Glauben; Einschränkung und Ausnahme sind zu prüfen."
    )
    clean, prov = qenc.normalize_query(prose)
    assert prov["normalized"] is True
    for text in (clean, prose):
        plan = plan_adversarial_queries(CLEAN_QUERY, text)
        assert len(plan) == 4
        assert not any(qenc.MOJIBAKE_PAIR_RE.search(p["query"]) for p in plan)


def test_shipped_server_serves_mojibake_request_under_clean_cache_key():
    """Real socket, fixture mode: no mojibake response-cache key is created."""
    with srv._Server() as server:
        mojibake_q = urllib.parse.quote(UPPER_MOJIBAKE)
        clean_q = urllib.parse.quote(CLEAN_QUERY)
        moji_map = srv._json(
            f"/api/query/map?q={mojibake_q}&n=40&mode=fixture", server.port)
        clean_map = srv._json(
            f"/api/query/map?q={clean_q}&n=40&mode=fixture", server.port)
        assert "error" not in moji_map, moji_map.get("error")
        assert moji_map["query"] == CLEAN_QUERY
        assert moji_map["bundle"] == clean_map["bundle"]
        stats = srv._json("/api/cache/stats", server.port)
        keys = stats.get("keys") or []
        query_keys = [k for k in keys if k.startswith("query_")]
        assert query_keys
        assert not any("Ã" in k or "%C3%83" in k for k in query_keys), (
            "the HTTP boundary must never key a response under mojibake"
        )
        assert any(f"query_map:{CLEAN_QUERY}:40:fixture" == k for k in keys)


def test_offline_normalization_probe_artifact_passes():
    probe = _load(PROBE)
    assert probe["schema"] == "product-query-encoding-normalization-probe/1"
    assert probe["run_id"] == RUN_ID
    assert probe["direction_version"] == 68
    assert probe["status"] == "PASS"
    assert all(probe["checks"].values())
    assert probe["bundle_signatures"]["canonical_clean"]["validate_errors"] == []
    assert (probe["bundle_signatures"]["canonical_clean"]
            ["query_encoding_provenance"] is None)
    assert (probe["bundle_signatures"]["upper_mojibake"]
            ["substantive_content_sha256"]
            == probe["bundle_signatures"]["canonical_clean"]
            ["substantive_content_sha256"])
    assert (probe["bundle_signatures"]["upper_mojibake"]
            ["query_encoding_provenance"]["normalized"] is True)
    for name in ("product/query/query_encoding.py", "product/server.py",
                 "product/query/adversarial_retrieval.py"):
        assert probe["source_sha256"][name]


def test_audit_readiness_profile_and_fail_closed_posture():
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["mechanism_kind"] == "observed_jobs_api"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert ar.select_profile("52698206210")["resumed_run_id"] == "52695506124"
    state = _load(STATE)
    assert state["direction_version"] == 68
    # current_cycle_run_id names the executing cycle and advances monotonically
    # on every subsequent resume (established convention).
    assert int(state["current_cycle_run_id"]) >= int(RUN_ID)
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["run_id"] == int(RUN_ID)
    assert block["resumed_run_id"] == RESUMED
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert state[key] is False
    assert state["continue_recommended"] is True
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session", "owner_decision_required",
                "frozen_bars_met"):
        assert block["posture"][key] is False
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["external_spend"] == "zero"
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RUN_ID}_GATE.json").exists()
