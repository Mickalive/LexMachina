"""Audit-ready pin for operational resume of run 50341527624 (exec 50346146787).

Every number and posture claim in ``reports/product/CYCLE_50341527624.md`` is
re-derived here from committed artifacts only:

* the persisted producer snapshot ``c6e1ec60`` (14-file resume package over
  ``c8c6d5f2``) and its public run/jobs diagnosis (team success, audit
  independent-audit step death, UNADJUDICATED / UNOBSERVED);
* the new fast-fail instrument's record (streak measured from committed
  snapshots, retry-wrapper auth-class coverage, pre-flight gate absence) with
  its INFERENCE claim discipline;
* both live artifacts against the public OpenCaseLaw API (fresh-network chain
  11/11 and served-HTTP 15/15, including the generative answer);
* the fixture slice battery re-run under exec run 50346146787;
* the state block, ``current_cycle_run_id`` and the fail-closed posture.

Scope: product-owned artifacts plus read-only git/public-REST observation. No
gate is minted, no run is accepted or rejected, no frozen bar, rubric or
verdict contract is read, and ``.github/**`` is never edited.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_fast_fail as aff            # noqa: E402
from product import audit_step_diagnosis as asd       # noqa: E402

RUN_ID = "50346146787"          # executing (resume) run
RESUMED_RUN_ID = "50341527624"  # the persisted snapshot being resumed
PREDECESSOR_RUN_ID = "50338982651"

SNAPSHOT_HEAD = "c6e1ec6001d47b508fd6cbf03d3fc024d27d5e97"
PREDECESSOR_HEAD = "c8c6d5f2a2e58f847d16e40b51fcb1e43bedc253"

RAW = aff.ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
DIAG = aff.ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
FAST = aff.ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_fast_fail.json"
LIVE = REPO_ROOT / "results" / "product" / "live_slice" / f"{RUN_ID}.json"
SERVER = (REPO_ROOT / "results" / "product" / "server_live_check"
          / f"{RUN_ID}.json")
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
STATE = REPO_ROOT / "state" / "product.json"
VERTICAL = REPO_ROOT / "results" / "product" / "vertical_slice"
OFFLINE_BUNDLE = (REPO_ROOT / "results" / "product" / "offline_slice"
                  / "20261217T135951Z" / "rent-default.bundle.json")
FIXTURE_BUNDLE = REPO_ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


# ---------------------------------------------------------------------------
# 1. The persisted snapshot is real, complete and preserved
# ---------------------------------------------------------------------------

def test_the_persisted_snapshot_and_its_delta_are_exactly_as_reported() -> None:
    assert _git("rev-parse", f"origin/cycle/core/product/{RESUMED_RUN_ID}/team") \
        == SNAPSHOT_HEAD
    assert _git("rev-parse", f"origin/cycle/core/product/{PREDECESSOR_RUN_ID}/team") \
        == PREDECESSOR_HEAD
    files = _git("diff", "--name-only",
                 f"{PREDECESSOR_HEAD}..{SNAPSHOT_HEAD}").splitlines()
    assert len(files) == 14, files
    # The complete resume package for the predecessor cycle is all present.
    for required in (
        "reports/product/CYCLE_50338982651.md",
        "results/product/orchestration/CYCLE_50338982651_run_jobs_raw.json",
        "results/product/orchestration/CYCLE_50338982651_resume_diagnosis.json",
        "results/product/audit_readiness/CYCLE_50341527624_audit_readiness.json",
        "product/tests/test_cycle_50341527624.py",
        "state/product.json",
    ):
        assert required in files, required
    # This resume adds to it; it never rewrites it.
    local = _git("diff", "--name-only", f"{SNAPSHOT_HEAD}..HEAD").splitlines()
    for preserved in files:
        if preserved in ("state/product.json", "product/audit_readiness.py"):
            continue  # extended additively this cycle (state block + profile)
        assert preserved not in local, preserved


def test_the_snapshot_carries_a_complete_package_not_a_bare_delta() -> None:
    diag = _load(DIAG)
    assert str(diag["run_id"]) == RESUMED_RUN_ID
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 14
    assert diag["adjudication"]["status"] == "UNADJUDICATED"


# ---------------------------------------------------------------------------
# 2. Why the run stopped before a gate (public run/jobs evidence)
# ---------------------------------------------------------------------------

def test_the_orchestration_diagnosis_reproduces_from_the_raw_snapshot() -> None:
    raw = _load(RAW)
    art = _load(DIAG)
    assert str(raw["run"]["id"]) == RESUMED_RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"].startswith("5cbe0d19")
    fresh = asd.classify(raw)
    assert fresh["classification"] == art["orchestration"]["classification"] \
        == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert fresh["team"]["conclusion"] == "success"
    assert fresh["team"]["team_snapshot_persisted"] is True
    assert fresh["team"]["producer_state_validation_ran"] is True
    assert fresh["team"]["write_scope_step_ran"] is True
    assert fresh["audit"]["failed_step"] == "Independent audit"
    assert fresh["audit"]["independent_audit_step_seconds"] == 16.0
    assert fresh["audit"]["gate_step"] == "skipped"
    assert fresh["audit"]["persist_step"] == "skipped"
    assert fresh["audit"]["gate_file_written"] is False
    assert fresh["mechanism"]["exit_code"] == 1
    assert fresh["integrate"]["conclusion"] == "skipped"
    assert fresh["mechanism"]["status"] == "UNOBSERVED"
    # Logs are unreachable: no log body was read, no cause invented.
    assert raw.get("logs_endpoint_status") == 403
    assert art["adjudication"]["status"] == "UNADJUDICATED"
    # Step counts and the lane-cycle duration, straight from the raw steps.
    team = next(j for j in raw["jobs"] if j["name"] == "team")
    assert len(team["steps"]) == 12
    assert all(s["conclusion"] == "success" for s in team["steps"])
    cycle_step = next(s for s in team["steps"] if s["name"] == "Run lane cycle")
    from datetime import datetime, timezone
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    lane_s = (datetime.strptime(cycle_step["completed_at"], fmt)
              - datetime.strptime(cycle_step["started_at"], fmt)).total_seconds()
    assert lane_s == 1217.0
    audit = next(j for j in raw["jobs"] if j["name"] == "audit")
    assert audit["conclusion"] == "failure"
    # Exactly one generic annotation, empty raw_details, .github line 72.
    anns = [a for group in raw["annotations"].values() for a in group]
    assert len(anns) == 1
    assert anns[0]["message"] == "Process completed with exit code 1."
    assert anns[0]["path"] == ".github" and anns[0]["start_line"] == 72
    assert anns[0]["raw_details"] == ""


def test_no_gate_half_exists_for_the_resumed_run() -> None:
    assert not (REPO_ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED_RUN_ID}_GATE.json").exists()
    refs = _git("ls-remote", "--heads", "origin",
                f"refs/heads/cycle/core/product/{RESUMED_RUN_ID}/audit")
    assert refs == ""
    accepts = [line for line in _git("log", "--format=%H %s", "origin/lab/product")
               .splitlines() if RESUMED_RUN_ID in line]
    assert accepts == [], accepts


# ---------------------------------------------------------------------------
# 3. The fast-fail instrument (streak, retry coverage, pre-flight absence)
# ---------------------------------------------------------------------------

def test_the_fast_fail_record_reproduces_from_the_committed_snapshot() -> None:
    fresh = aff.build(RESUMED_RUN_ID, _load(RAW))
    stored = _load(FAST)
    fresh.pop("generated_at"), stored.pop("generated_at")
    assert fresh == stored


def test_the_streak_of_identical_audit_step_deaths_is_six() -> None:
    rec = _load(FAST)["recurrence"]
    assert rec["available"] is True
    assert rec["unparsable"] == []
    assert rec["snapshots_classified"] == 45
    assert rec["streak_run_ids"] == [
        "50316305611", "50319869023", "50323971378",
        "50328442359", "50338982651", "50341527624",
    ]
    assert rec["streak_length"] == 6
    assert rec["streak_step_seconds"] == [16.0, 16.0, 16.0, 16.0, 17.0, 16.0]
    assert all(s is not None and s <= aff.FAST_FAIL_SECONDS
               for s in rec["streak_step_seconds"])


def test_the_retry_wrapper_does_not_cover_the_auth_class() -> None:
    cov = _load(FAST)["wrapper_retry_contract"]
    assert cov["available"] is True
    assert cov["path"] == ".github/scripts/run-ox-with-retry.sh"
    coverage = cov["transient_signature_coverage"]
    assert coverage["http_429"] is True and coverage["http_503"] is True
    assert coverage["http_401"] is False
    assert coverage["http_403"] is False
    assert coverage["http_404"] is False
    assert cov["auth_class_retried"] is False
    # The measurement itself is discriminating (mutant checked in its own test).
    assert aff.wrapper_retry_coverage(aff.WRAPPER)["auth_class_retried"] is False


def test_no_wrapper_pre_flight_gate_is_indicated_and_the_claim_is_hedged() -> None:
    art = _load(FAST)
    gates = art["pre_flight_gates"]
    assert gates["captured_annotation_messages"] == 1
    assert gates["any_pre_flight_gate_indicated"] is False
    assert "ABSENCE-OF-EVIDENCE" in gates["deduction"]
    assert art["fast_fail"] is True
    assert art["mechanism_status"] == "UNOBSERVED"
    assert art["claim"].startswith("INFERENCE, NOT A LOG-BACKED CAUSE")
    assert "NO LOG BODY WAS READ" in art["claim"]
    assert "not a product defect" in art["claim"]
    assert "gate is minted" in art["claim_ceiling"].lower()
    assert ".github/** is control-plane scope" in art["control_plane"]


# ---------------------------------------------------------------------------
# 4. The live vertical slice against the public OpenCaseLaw API
# ---------------------------------------------------------------------------

def test_the_fresh_network_live_slice_passed_the_full_canonical_chain() -> None:
    d = _load(LIVE)
    assert d["run_id"] == RUN_ID
    assert d["verdict"] == "PASS" and d["n_failed_checks"] == []
    assert len(d["checks"]) == 11 and all(d["checks"].values())
    assert d["mode"] == "full_chain"
    assert d["stages_executed"] == {
        "answer": True, "canonical_chain": True, "counter_authority": True,
        "enrichment_attempted": True, "enrichment_completed": True,
        "map": True, "retrieval": True,
    }
    assert d["retrieval_mode_served"] == "refresh"
    fresh = d["freshness"]
    assert fresh["adapter_network_calls"] == 8
    assert fresh["adapter_cache_hits"] == 0
    assert fresh["adapter_failures"] == 0
    assert fresh["independent_cache_probe"]["files_added"]  # went to the network
    assert "live OpenCaseLaw API, not to a warm cache" in fresh["claim"]
    assert d["map"]["n_decisions"] == 158 and d["map"]["n_clusters"] == 8
    ans = d["answer"]
    assert ans["status"] == "ready" and ans["degraded"] is False
    assert ans["n_cited"] == 6
    assert d["counters"]["counter_authorities"] == 8
    assert d["counters"]["counter_status_bearing_rows"] == 14
    assert d["timing_s"]["upstream_retrieval_s"] == 51.3046
    assert d["timing_s"]["local_map_s"] == 0.1943
    assert d["timing_s"]["local_map_within_budget"] is True
    assert d["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                            "packet_admitted": False, "ready_for_owner_session": False}


def test_the_served_http_path_answers_generatively_not_with_the_fallback() -> None:
    d = _load(SERVER)
    assert d["run_id"] == RUN_ID
    assert d["verdict"] == "PASS"
    assert all(d["checks"].values()) and len(d["checks"]) == 15
    ans = d["answer"]
    assert ans["status"] == "ready"
    assert ans["method"] == "generative_audit_llm_v2"
    assert ans["model"] == "opencode/mimo-v2.6-flash-free"
    assert ans["n_cited"] == 1 and ans["cited_decision_ids"]
    assert ans["prose_head"] and "[" in ans["prose_head"]
    assert d["map"]["n_decisions"] == 190 and d["map"]["n_clusters"] == 8
    assert d["map"]["rows_with_xy"] == 190
    assert d["map"]["rows_with_source_url"] == 154
    assert d["checks"]["map_rows_have_source_link"] is True  # canonical_url on every row
    assert d["counters"]["counter_authorities"] == 5
    assert d["counters"]["counter_status_bearing_rows"] == 6
    assert d["timing_s"]["total_s"] == 328.85
    # Freshness is disclosed rather than conflated: this artifact reads through
    # the tracked cache; the fresh-network proof is the live_slice artifact.
    assert d["retrieval_counters"]["request_summary"]["network_calls"] == 0
    assert d["retrieval_counters"]["request_summary"]["cache_hits"] == 9
    assert d["retrieval_counters"]["cache_stats"]["n_keys"] >= 1068


# ---------------------------------------------------------------------------
# 5. The fixture slice battery re-ran under this exec run
# ---------------------------------------------------------------------------

def test_the_fixture_slice_battery_reran_under_this_run() -> None:
    vertical = _load(VERTICAL / f"CYCLE_{RUN_ID}_vertical_slice_e2e.json")
    assert vertical["verdict"] == "PASS"
    assert vertical["checks_total"] == 28 and vertical["checks_passed"] == 28
    assert vertical["failures"] == []
    assert all(c["ok"] for c in vertical["checks"])

    adapter = _load(VERTICAL / f"CYCLE_{RUN_ID}_query_bundle_adapter.json")
    assert adapter["verdict"] == "PASS"
    assert adapter["checks_total"] == 26 and adapter["checks_passed"] == 26
    assert adapter["failures"] == []

    for name in ("counter_evidence_reason", "result_count",
                 "record_metadata", "counter_emphasis"):
        probe = _load(VERTICAL / f"CYCLE_{RUN_ID}_{name}.json")
        assert probe["run_id"] == RUN_ID, name
        assert probe["all_invariants"] is True, name
        assert probe["geometry_identical"] is True, name

    # The reason/count probes must run against the offline-slice bundle (the
    # one that actually carries a counter row with seam provenance), exactly as
    # the previous cycle did.
    cer = _load(VERTICAL / f"CYCLE_{RUN_ID}_counter_evidence_reason.json")
    assert Path(cer["bundle"]) == OFFLINE_BUNDLE
    rc = _load(VERTICAL / f"CYCLE_{RUN_ID}_result_count.json")
    assert Path(rc["bundle"]) == OFFLINE_BUNDLE
    rm = _load(VERTICAL / f"CYCLE_{RUN_ID}_record_metadata.json")
    assert Path(rm["bundle"]) == FIXTURE_BUNDLE


# ---------------------------------------------------------------------------
# 6. State, report and posture
# ---------------------------------------------------------------------------

def test_the_state_block_records_this_resume_without_touching_the_posture() -> None:
    state = _load(STATE)
    block = state[f"cycle_{RESUMED_RUN_ID}_operational_resume"]
    assert block["executing_run_id"] == RUN_ID
    assert block["run_id"] == RESUMED_RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert block["direction_version"] == 68
    assert block["report_of_record"] == f"reports/product/CYCLE_{RESUMED_RUN_ID}.md"
    assert block["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert block["observed_snapshot"]["snapshot_head"] == SNAPSHOT_HEAD
    assert block["observed_snapshot"]["snapshot_parent"] == PREDECESSOR_HEAD
    assert block["observed_snapshot"]["commit_file_count"] == 14
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["gate_minted_by_this_resume"] is False
    assert block["posture"] == {"human_gate_ready": False,
                                "machine_gate_ready": False,
                                "packet_admitted": False,
                                "ready_for_owner_session": False,
                                "continue_recommended": True}
    assert state["current_cycle_run_id"] == RUN_ID
    # Fail-closed, everywhere it is asserted.
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["continue_recommended"] is True
    # Both DO-NOT-SERVE orders still stand, asserted by the block's own claim
    # ceiling and by the state contract below.
    assert "both DO-NOT-SERVE orders stand" in block["claim_ceiling"]
    rc = subprocess.run(
        [sys.executable, "product/state_contract.py", "--check",
         "--direction-version", "68"],
        cwd=REPO_ROOT, capture_output=True, text=True)
    assert rc.returncode == 0, rc.stdout + rc.stderr
    # The accepted pointer of record is untouched.
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == \
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"


def test_the_tracked_cache_side_effect_is_counted_and_disclosed() -> None:
    """The live runs wrote the tracked cache; that is published, not hidden."""
    # Union of committed-since-snapshot and still-uncommitted cache files, so
    # the count is reproducible before AND after this cycle's commit.
    committed = set(_git("diff", "--name-only", f"{SNAPSHOT_HEAD}..HEAD",
                         "--", "results/product/query_cache").splitlines())
    status = _git("status", "--porcelain", "-uall", "--",
                  "results/product/query_cache").splitlines()
    uncommitted = {line[3:].strip() for line in status}
    files = {f for f in (committed | uncommitted) if f.endswith(".json")}
    assert len(files) == 63, len(files)
    # Every written entry is an upstream fetch record with a durable timestamp.
    from datetime import datetime, timezone
    endpoints, times = set(), []
    for rel in sorted(files):
        rec = _load(REPO_ROOT / rel)
        endpoints.add(str(rec.get("path", "")).split("?")[0].split("/")[1])
        times.append(datetime.fromtimestamp(rec["fetched_at"], timezone.utc))
    assert endpoints == {"decisions", "leading-cases", "citations", "structure"}
    assert times and min(times).strftime("%Y-%m-%d") == "2026-12-18"
    assert min(times).strftime("%H:%M") >= "17:24"
    assert max(times).strftime("%H:%M") <= "17:34"
    # Both the report and the state block disclose the side effect and scope
    # the 0-cache-hits figure to the retrieval adapter legs.
    text = REPORT.read_text(encoding="utf-8")
    for token in ("34 new entries", "29 existing ones", "24 of those 29",
                  "17:24:33Z", "17:33:27Z",
                  "scoped to the **retrieval adapter legs of this artifact**"):
        assert token in text, token
    block = _load(STATE)[f"cycle_{RESUMED_RUN_ID}_operational_resume"]
    side = block["runnable_verification_this_cycle"]["fresh_network_live"][
        "tracked_cache_side_effect"]
    assert side["new_entries"] == 34 and side["rewritten_entries"] == 29
    assert side["rewritten_with_changed_body"] == 24
    assert side["committed_as_run_evidence"] is True
    assert "NOT purely warm-cache" in block[
        "runnable_verification_this_cycle"]["served_http_live"][
        "freshness_disclosure"]


def test_the_report_exists_and_carries_its_own_claim_ceiling() -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert f"# CYCLE_{RESUMED_RUN_ID}" in text
    assert "INFERENCE, NOT A LOG-BACKED CAUSE" in text
    assert "NO LOG BODY WAS READ" in text
    assert "no gate is minted" in text.lower()
    assert "fail-closed" in text
    for number in ("1217 s", "16.0 s", "12/12 steps",
                   "trailing streak of identically classified runs is 6",
                   "158 decisions", "190 decisions", "PASS 11/11",
                   "PASS 15/15", "generative_audit_llm_v2", "0.1943 s"):
        assert number in text, number


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
