"""Cycle 50426884312 — operational resume of 50425382512 (audit fast-fail, UNOBSERVED).

Run 50425382512's producer job succeeded end to end and persisted a **cache-only**
delta (23 OpenCaseLaw envelopes, no report, no state block, no cycle test); its
audit job then failed at the "Independent audit" step after 16.0 s (exit 1, one
generic annotation, job logs HTTP 403, mechanism UNOBSERVED) and wrote no gate,
so the run is UNADJUDICATED.

This test pins this cycle's four claims:

1. the diagnosis of the interrupted run (orchestration artifacts);
2. the cache-only characterization of its committed delta (prewarm artifact);
3. the owed deliverable it never produced: an offline replay of that committed
   cache through the shipped query -> bundle -> clickable-map path
   (``product/live_cache_replay.py``), 16/16 checks, zero network;
4. the repair this cycle made to the replay's ``frozen_content_filter_applied``
   check (it now names the leg it tests, with negative controls) plus the
   standing posture: no gate minted, no verdict written, preserved
   50417281221 audit-readiness still PASS.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "product"))

from product.live_cache_replay import (  # noqa: E402
    CURRENT_CONTENT_FILTER_EXPRESSION,
    LEGACY_CONTENT_FILTER_EXPRESSION,
    content_filter_leg_ran,
)

STATE = ROOT / "state" / "product.json"
RUN = "50425382512"
CYCLE = "50426884312"
RAW = ROOT / f"results/product/orchestration/CYCLE_{RUN}_run_jobs_raw.json"
DIAG = ROOT / f"results/product/orchestration/CYCLE_{RUN}_resume_diagnosis.json"
FAST = ROOT / f"results/product/orchestration/CYCLE_{RUN}_audit_fast_fail.json"
PREWARM = ROOT / f"results/product/regression/CYCLE_{RUN}_query_cache_prewarm.json"
REPLAY_DE = ROOT / f"results/product/live_cache_replay/CYCLE_{CYCLE}/summary.json"
REPLAY_FR = (
    ROOT / f"results/product/live_cache_replay/CYCLE_{CYCLE}_rent_default/summary.json"
)
BUNDLE_DE = (
    ROOT
    / f"results/product/live_cache_replay/CYCLE_{CYCLE}/rent-default-live-cache.bundle.json"
)
BUNDLE_FR = (
    ROOT
    / f"results/product/live_cache_replay/CYCLE_{CYCLE}_rent_default/rent-default-live-cache.bundle.json"
)
READINESS = ROOT / "results/product/audit_readiness/CYCLE_50417281221_audit_readiness.json"
REPORT = ROOT / f"reports/product/CYCLE_{CYCLE}.md"

#: Frozen hypothesis the D1-D4 content filter has been pinned to since it was
#: admitted; this cycle must not have moved it.
FROZEN_HYPOTHESIS_SHA = "734a447dffd86a360a46ce9a804e3bb9f7eb224f9067777d78b62216e13e0881"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _replay(path: Path) -> dict:
    assert path.is_file(), f"missing replay artifact: {path}"
    return load(path)


# --------------------------------------------------------------------------- #
# 1. diagnosis of the interrupted run
# --------------------------------------------------------------------------- #
def test_diagnosis_classifies_the_audit_job_fast_fail():
    raw, diag, fast = load(RAW), load(DIAG), load(FAST)
    orch = diag["orchestration"]

    assert orch["run_id"] == RUN
    assert orch["run_conclusion"] == "failure"
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"

    # Producer half was green end to end: the delta exists because of it.
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["failed_step"] is None
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"

    # Audit half failed fast, with no gate and no mechanism evidence.
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False

    assert fast["fast_fail"] is True
    assert fast["independent_audit_step_seconds"] == 16.0
    assert fast["exit_code"] == 1
    assert fast["logs_endpoint_status"] == 403
    assert fast["pre_flight_gates"]["any_pre_flight_gate_indicated"] is False
    assert fast["integration"]["conclusion"] == "skipped"

    # The raw snapshot is the public evidence both instruments read.
    assert str(raw["run"]["id"]) == RUN
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 403

    # No cause may be asserted beyond the committed snapshot.
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["verdict_written"] is False
    assert "writes no gate" in diag["claim_ceiling"]


# --------------------------------------------------------------------------- #
# 2. the interrupted run's committed delta is cache-only
# --------------------------------------------------------------------------- #
def test_committed_delta_is_cache_only_and_resolves():
    p = load(PREWARM)
    assert str(p["run_id"]) == RUN
    assert p["base_commit"].startswith("1715866c")
    assert p["head_commit"].startswith("3923ea43")
    assert p["n_added"] == 23
    assert p["n_cache_before"] == 1153
    assert p["n_cache_after"] == 1176
    assert p["partition_by_api_path"] == {
        "citations": 6,
        "decisions_search": 15,
        "leading_cases": 2,
    }
    # Offline characterization: no live GET was issued for the prewarm itself
    # (the per-envelope statuses below are the committed fetch statuses).
    assert p["live_verification"]["requested"] is False

    # Cache-only means cache-only: every added file lives under the product
    # query cache, so no report/state/test was smuggled in with the delta.
    entries = p["entries"]
    assert isinstance(entries, list) and len(entries) == 23
    assert all(e["file"].startswith("results/product/query_cache/") for e in entries)
    assert all(e["status"] == 200 and e["key_consistent"] for e in entries)

    diag = load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 23
    assert delta["snapshot_head"].startswith("3923ea43")


# --------------------------------------------------------------------------- #
# 3. the owed deliverable: offline replay of that committed cache
# --------------------------------------------------------------------------- #
def test_replay_deliverables_pass_every_check_offline():
    for summary_path, bundle_path, rows in (
        (REPLAY_DE, BUNDLE_DE, 100),
        (REPLAY_FR, BUNDLE_FR, 150),
    ):
        s = _replay(summary_path)
        assert s["schema"] == "product-live-cache-replay/1"
        assert s["run_id"] == CYCLE
        assert s["resumed_interrupted_run_id"] == RUN
        assert s["retrieval_mode_requested"] == "offline"
        assert s["retrieval_mode_served"] == "offline"

        assert s["verdict"] == "PASS", s["n_failed_checks"]
        assert s["n_failed_checks"] == []
        assert len(s["checks"]) == 16
        assert all(s["checks"].values()), s["checks"]

        # Network innocence: three independent readings, all zero/armed.
        net = s["network"]
        assert net["adapter_network_calls"] == 0
        assert net["adapter_cache_writes"] == 0
        assert net["adapter_cache_hits"] > 0
        assert net["adapter_cache_misses"] == 0
        assert net["trap_probe"] == "blocked before any packet left the machine"
        probe = net["independent_cache_probe"]
        assert probe["n_files_touched"] == 0
        assert probe["files_added"] == [] and probe["files_removed"] == []

        # The shipped page renders the bundle (node DOM contract).
        assert s["page_contract"]["checked"] is True
        assert s["page_contract"]["ok"] is True
        assert s["page_contract"]["returncode"] == 0

        # The interrupted run really did owe (and lack) these artifacts, and
        # its committed cache really does resolve.
        assert s["interrupted_run_artifact_gap"]["all_absent"] is True
        inv = s["interrupted_run_cache_inventory"]
        assert inv["n_cache_files"] == 23
        assert inv["n_search"] == 17 and inv["n_decision"] == 6
        assert inv["all_status_200"] is True
        assert inv["missing_cache_files"] == []

        # Bundle integrity: the summary's digest is the file's digest, and the
        # map is the clickable contract (rows + xy + source links + clusters).
        bundle = load(bundle_path)
        digest = hashlib.sha256(bundle_path.read_bytes()).hexdigest()
        assert s["bundle"]["sha256"] == digest
        assert s["bundle"]["validate_errors"] == []
        assert s["bundle"]["n_decisions"] == rows
        assert isinstance(bundle["query"], str) and bundle["query"].strip()
        nodes = bundle["decisions"]
        assert len(nodes) == rows
        assert all(n.get("x") is not None and n.get("y") is not None for n in nodes)
        # Same predicate the shipped check uses: a row is linked when either
        # field carries the decision's canonical/source URL.
        assert all(n.get("canonical_url") or n.get("source_url") for n in nodes)
        assert len(bundle["clusters"]) >= 2
        assert s["bundle"]["n_clusters"] == len(bundle["clusters"])

        answer = s["answer"]
        assert answer["status"] == "ready"
        assert answer["n_cited"] >= 1 and answer["cited_decision_ids"]

        # Claim ceiling never expands: this is a replay, not a fresh run.
        assert "REPLAY OF AN INTERRUPTED LIVE RETRIEVAL" in s["claim_ceiling"]
        assert s["posture"] == {
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "packet_admitted": False,
            "ready_for_owner_session": False,
        }


# --------------------------------------------------------------------------- #
# 4. this cycle's repair: the content-filter check names the leg it tests
# --------------------------------------------------------------------------- #
def test_content_filter_predicate_names_the_leg_it_tests():
    fr = _replay(REPLAY_FR)
    pred = fr["content_filter_predicate"]
    assert pred["check"] == "frozen_content_filter_applied"
    assert pred["legacy_expression"] == LEGACY_CONTENT_FILTER_EXPRESSION
    assert pred["current_expression"] == CURRENT_CONTENT_FILTER_EXPRESSION
    assert pred["frozen_inputs_untouched"].startswith("no frozen rubric")

    # The observable effect on the no-anchor-profile bundle: the legacy
    # expression said False (it tested the SELECTION leg), the current one
    # says True (the frozen D1-D4 filter ran and downgraded an incumbent).
    assert pred["legacy_result_on_this_bundle"] is False
    assert pred["current_result_on_this_bundle"] is True

    de = _replay(REPLAY_DE)
    # On a profile-resolving query both expressions agree (strict superset).
    assert de["content_filter_predicate"]["legacy_result_on_this_bundle"] is True
    assert de["content_filter_predicate"]["current_result_on_this_bundle"] is True

    # Frozen inputs did not move: the D1-D4 filter provenance still carries the
    # admitted hypothesis digest in both bundles.
    for bundle_path in (BUNDLE_DE, BUNDLE_FR):
        span = load(bundle_path)["provenance"]["counter_evidence_span"]
        assert span["content_filter"]["frozen_hypothesis_sha256"] == FROZEN_HYPOTHESIS_SHA
        assert span["content_filter"]["predicate_source"].endswith(
            "counter_evidence_quality_benchmark.py"
        )

    # Negative controls: the predicate must not accept a filter provenance on
    # an undocumented reason, a disabled/failed selection leg, or no filter.
    assert content_filter_leg_ran({}) is False
    assert content_filter_leg_ran({"applied": False, "content_filter": {"x": 1}}) is False
    assert content_filter_leg_ran(
        {
            "applied": False,
            "content_filter": {"x": 1},
            "content_filter_applied": True,
            "reason": "selection disabled",
        }
    ) is False
    assert content_filter_leg_ran(
        {"applied": False, "content_filter": {"x": 1}, "content_filter_applied": True}
    ) is False
    # Positive controls: profile branch, and the documented no-profile branch.
    assert content_filter_leg_ran({"applied": True, "content_filter": {"x": 1}}) is True
    assert content_filter_leg_ran(
        {
            "applied": False,
            "content_filter": {"x": 1},
            "content_filter_applied": True,
            "reason": "no_frozen_anchor_profile_for_query",
        }
    ) is True

    # The two real bundles are exactly the two branches.
    de_span = load(BUNDLE_DE)["provenance"]["counter_evidence_span"]
    fr_span = load(BUNDLE_FR)["provenance"]["counter_evidence_span"]
    assert de_span["applied"] is True
    assert fr_span["applied"] is False
    assert fr_span["reason"] == "no_frozen_anchor_profile_for_query"
    assert fr_span["content_filter_applied"] is True
    assert fr_span["n_downgraded"] == 1
    assert content_filter_leg_ran(de_span) is True
    assert content_filter_leg_ran(fr_span) is True


# --------------------------------------------------------------------------- #
# 5. posture: no gate, no verdict, preserved deliverable still PASS
# --------------------------------------------------------------------------- #
def test_state_block_posture_and_no_gate():
    s = load(STATE)
    # Monotonic convention (same as test_cycle_50417281221 et al.): the
    # pointer names the executing cycle and advances on every run, so a later
    # cycle must not turn this test red.
    assert int(s["current_cycle_run_id"]) >= int(CYCLE)
    assert s["direction_version"] == 68
    assert s["continue_recommended"] is True
    for flag in (
        "human_gate_ready",
        "machine_gate_ready",
        "packet_admitted",
        "ready_for_owner_session",
    ):
        assert s[flag] is False, flag

    block = s[f"cycle_{CYCLE}_operational_resume"]
    # owner_decision_required lives on the cycle block's posture (top-level
    # state does not carry the key); it must be false there.
    assert block["posture"]["owner_decision_required"] is False
    assert block["run_id"] == CYCLE
    assert block["resumed_run_id"] == RUN
    assert block["predecessor_run_id"] == "50423852308"
    assert block["direction_version"] == 68
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted"] is False
    assert block["adjudication"]["verdict_written"] is False
    assert block["orchestration_failure_of_record"]["mechanism"] == "UNOBSERVED"
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["human_gate_ready"] is False

    # This lane never mints a gate or writes the audit namespace.
    for base in (ROOT / "results/audit", ROOT / "reports/audit"):
        hits = sorted(base.glob(f"**/*{CYCLE}*")) if base.is_dir() else []
        assert hits == [], hits

    # The report of record exists and states the fail-closed adjudication.
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert "UNADJUDICATED" in text
    assert CYCLE in text and RUN in text


def test_preserved_audit_ready_deliverable_still_passes():
    r = load(READINESS)
    assert r["run_id"] == "50417281221"
    assert r["overall_status"] == "PASS"
    assert r["failed_checks"] == []
    assert len(r["checks"]) == 10
    assert all(c["status"] == "PASS" for c in r["checks"])
    assert "not an audit" in r["claim_ceiling"]
