"""Operational resume 52443274584: diagnose 52441893761, repair attribution, preserve bytes.

The persisted snapshot of run ``52441893761`` (commit ``1a25eca0``) carried a
valid test-only repair of the cache-manifest provenance tests first committed
by run ``52435642216`` (commit ``3b0cc97b``), but its audit job died inside the
``Independent audit`` step after ~16 s before writing any gate.  The snapshot
also mislabelled itself as run ``52435642216``, left ``current_cycle_run_id``
at the stale string ``"52431781119"``, and never recorded state blocks for the
work carried in ``3b0cc97b``.

This test pins the resume's repairs fail-closed:

* the resumed snapshot is diagnosed as committed work, UNADJUDICATED, with the
  audit mechanism explicitly unobserved (no invented cause, no gate);
* ``current_cycle_run_id`` names the executing run as an integer, posture and
  the accepted pointer stay valid and fail-closed;
* state blocks correctly attribute ``52441893761`` / ``52435642216`` /
  ``52426788442`` and ``run_history`` covers the chain without minting PASS;
* historical reports keep their committed bytes; corrections live in new
  reports;
* no producer-minted gate exists for any run in the chain.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product.state_contract import accepted_pointer_evidence  # noqa: E402

RUN_ID = "52443274584"
RESUMED = "52441893761"
PREDECESSOR = "52435642216"
COUNTER_RUN = "52426788442"
CACHE_REFRESH_RUN = "52433654893"
CHAIN = (COUNTER_RUN, CACHE_REFRESH_RUN, PREDECESSOR, RESUMED, RUN_ID)

STATE = ROOT / "state" / "product.json"
DIAG = (ROOT / "results" / "product" / "orchestration"
        / f"CYCLE_{RESUMED}_resume_diagnosis.json")
AUDIT_READINESS = (ROOT / "results" / "product" / "audit_readiness"
                   / f"CYCLE_{RUN_ID}_audit_readiness.json")
CORRECTION_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
RESUME_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"

# Byte pins for reports that predate this resume and must stay append-only.
HISTORICAL_REPORTS = {
    ROOT / "reports" / "product" / "CYCLE_52435642216.md":
        "7d3d4a2fc52ae656ea99c739df6bd3942030afd20f29c402fd6941140ec911dd",
    ROOT / "reports" / "product" / "CYCLE_52426788442.md":
        "128990d976d49bfdac90c61f7495f1f466e2c43b299fc458294923077ef6cf94",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_diagnosis_records_valid_committed_delta_and_unobserved_audit_failure():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["resumed_by_run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["snapshot"]["team_ref_head"].startswith("1a25eca0")
    assert diag["snapshot"]["predecessor_commit"].startswith("3b0cc97b")
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    assert orch["mechanism"]["mechanism_unobserved"] is True
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 3
    assert any("test_cache_snapshot_provenance_52435642216.py" in p
               for p in delta["changed_paths"])
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED" and adj["accepted"] is False
    assert adj["gate_verdict"] is None and adj["gate_file_present"] is False


def test_state_attributes_executing_run_and_backfills_chain_without_promotion():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] >= int(RUN_ID)
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])
    assert st.get("owner_decision_required", False) is False

    # Corrected block names the executing run and its resumed snapshot.
    assert "cycle_52435642216_operational_resume" not in st
    blk = st["cycle_52441893761_operational_resume"]
    assert blk["run_id"] == int(RESUMED)
    assert blk["resumed_snapshot"]["run_id"] == int(PREDECESSOR)
    assert blk["resumed_snapshot"]["commit"].startswith("3b0cc97b")
    assert "UNADJUDICATED" in blk["adjudication"]
    assert blk["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert blk[flag] is False

    # Backfilled blocks for work whose commit never updated state.
    ce = st["cycle_52426788442_counter_emphasis"]
    assert ce["run_id"] == int(COUNTER_RUN)
    assert ce["adjudication"].startswith("UNADJUDICATED")
    assert "backfilled" in ce["provenance"].lower()
    refreeze = st["cycle_52435642216_cache_refreeze"]
    assert refreeze["run_id"] == int(PREDECESSOR)
    assert refreeze["verification_reproduced_by"] == int(RUN_ID)
    assert refreeze["adjudication"].startswith("UNADJUDICATED")
    cur = st[f"cycle_{RUN_ID}_operational_resume"]
    assert cur["run_id"] == int(RUN_ID)
    assert cur["resumed_snapshot"]["run_id"] == int(RESUMED)
    assert cur["orchestration_diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json")

    # Chain present in run_history; none carries a PASS gate.
    hist = {str(row.get("run_id")): row for row in st.get("run_history") or []}
    for run in CHAIN:
        assert run in hist, run
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()
    assert "UNADJUDICATED" in hist[RESUMED]["summary"]

    # Accepted pointer is valid both halves and is not a chain run.
    ev = accepted_pointer_evidence(st, ROOT)
    assert ev["problems"] == []
    accepted_run = str(st["accepted_run_id"]).replace("CYCLE_", "")
    assert accepted_run not in CHAIN


def test_no_producer_minted_gate_or_audit_ref_for_chain():
    for run in CHAIN + (RESUMED, PREDECESSOR):
        gate = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{run}_GATE.json")
        assert not gate.exists(), gate
    # The resumed run's own diagnosis must not claim a gate.
    diag = _load(DIAG)
    assert (diag["orchestration"]["audit"]["gate_file_written"] is False)
    assert diag["adjudication"]["gate_file_present"] is False


def test_historical_reports_are_byte_preserved_and_corrections_are_additive():
    for path, expected in HISTORICAL_REPORTS.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == expected, path
    correction = CORRECTION_REPORT.read_text(encoding="utf-8")
    assert RESUMED in correction and PREDECESSOR in correction
    assert "UNADJUDICATED" in correction
    resume = RESUME_REPORT.read_text(encoding="utf-8")
    assert RUN_ID in resume and RESUMED in resume
    assert "UNADJUDICATED" in resume
    assert "human_gate_ready=false" in resume


def test_audit_readiness_dossier_is_present_and_green():
    art = _load(AUDIT_READINESS)
    assert art["run_id"] == RUN_ID
    assert art["resumed_run_id"] == RESUMED
    assert art["direction_version"] == 68
    assert art["overall_status"] == "PASS"
    assert art["failed_checks"] == []
    checks = {c["id"]: c for c in art["checks"]}
    for required in ("state_contract", "posture", "resumed_diagnosis",
                     "historical_integrity", "verification", "cycle_test",
                     "audit_artifact_ownership"):
        assert required in checks, required
        assert checks[required]["status"] == "PASS", (required, checks[required])
    assert art["posture"]["human_gate_ready"] is False
    assert art["posture"]["machine_gate_ready"] is False
    assert art["posture"]["continue_recommended"] is True
