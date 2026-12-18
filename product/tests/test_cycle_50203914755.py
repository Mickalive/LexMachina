"""Cycle 50203914755 - operational resume (no gate / no audit ref, unobserved).

Pinned facts (see reports/product/CYCLE_50203914755.md):

1. Run 50203914755 has a team snapshot ref
   origin/cycle/core/product/50203914755/team at 68344cbb ("product cycle
   50203914755 repair 0") carrying the 50200162149 operational-resume package
   (6 files over 6ee1f0f8). There is NO audit ref, NO gate file in any ref,
   and NO accept commit on origin/lab/product for this run.
2. GitHub Actions jobs/annotations/logs API was unavailable from the execution
   environment (403/rate limit), so job/step outcomes and failure mechanism are
   UNOBSERVED. No cause is invented; this is not a product/evidence defect.
3. This resume captures a ref-level snapshot + diagnosis, registers a bounded
   audit-readiness profile, and makes no gate, no serve verdict and no
   acceptance claim. The preserved delta points at the audit-ready 50191816347
   deliverable.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50203914755"
PREDECESSOR = "50200162149"
SNAPSHOT_HEAD = "68344cbb60496414ffad96401dc083d49fc19acd"
PREDECESSOR_HEAD = "6ee1f0f80dd5a82265d62b40dc6a89612f959d98"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
PREDECESSOR_REPORT = ROOT / "reports" / "product" / f"CYCLE_{PREDECESSOR}.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 1. ref-level orchestration facts, observed
# --------------------------------------------------------------------------- #

def test_ref_snapshot_shows_team_ref_no_audit_no_gate():
    raw = _load(RAW)
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == RUN_ID
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_head"] == SNAPSHOT_HEAD
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["jobs_api_available"] is False
    assert raw["annotations_available"] is False
    assert raw["logs_available"] is False


def test_resume_diagnosis_is_unobserved_no_gate():
    diag = _load(DIAG)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "NO_GATE_NO_AUDIT_REF_UNOBSERVED"
    assert orch["team"]["team_snapshot_present"] is True
    assert orch["team"]["snapshot_head"] == SNAPSHOT_HEAD
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["cause_observed"] is False
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is False
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["gate_minted"] is False
    assert adj["product_defect"] is False
    assert adj["audit"]["audit_ref_present"] is False


def test_committed_delta_mapping_is_explicit():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 6
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_snapshot_head"] == PREDECESSOR_HEAD
    assert "product/audit_readiness.py" in delta["files"]
    assert "state/product.json" in delta["files"]
    assert "reports/product/CYCLE_50200162149.md" in delta["files"]
    # commit message named 50203914755 while artifacts are 50200162149; mapping recorded
    assert "50203914755" in delta["note"] and "50200162149" in delta["note"]


# --------------------------------------------------------------------------- #
# 2. preserved predecessor evidence remains readable
# --------------------------------------------------------------------------- #

def test_predecessor_report_and_diagnosis_preserved():
    assert PREDECESSOR_REPORT.is_file()
    pred = _load(ORCH / f"CYCLE_{PREDECESSOR}_audit_step_diagnosis.json")
    assert pred["adjudication"]["status"] == "UNADJUDICATED"
    assert pred["adjudication"]["product_defect"] is False
    assert pred["orchestration"]["mechanism"]["status"] == "UNOBSERVED"


def test_predecessor_audit_ready_dossier_still_readable():
    dossier = _load(ROOT / "results/product/audit_readiness/CYCLE_50191816347_audit_readiness.json")
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []


# --------------------------------------------------------------------------- #
# 3. audit-readiness profile registered and bounded
# --------------------------------------------------------------------------- #

def test_profile_registered_and_fail_closed():
    profile = ar.select_profile(RUN_ID)
    assert profile["resumed_run_id"] == RUN_ID
    assert profile["predecessor_run_id"] == PREDECESSOR
    assert profile["mechanism_kind"] == "unobserved_no_gate"
    assert profile["delta_kind"] == "committed"
    assert profile["exit_code"] is None
    assert profile["quantum_seconds"] is None
    assert profile["changed_files"] == 6
    assert profile["content_family"].name == "CYCLE_50155721607.json"
    assert (ROOT / profile["cycle_test"]).is_file()
    assert (ROOT / profile["current_report"]).is_file()
    # AMENDMENT (product cycle 50209752502): the 50207346275 alias this
    # snapshot registered was promoted to its own profile when the next
    # resume diagnosed 50207346275's audit-step failure.  The promotion must
    # still point back at this run as its predecessor; if the alias still
    # exists it must resolve to this profile as before.
    nxt = ar.PROFILES.get("50207346275") or {}
    if "alias_of" in nxt:
        alias = ar.select_profile("50207346275")
        assert alias["resumed_run_id"] == RUN_ID
    else:
        assert nxt.get("resumed_run_id") == "50207346275"
        assert nxt.get("predecessor_run_id") == RUN_ID
    # fail-closed for unknown run
    try:
        ar.select_profile("99999999999")
    except SystemExit:
        pass
    else:  # pragma: no cover
        raise AssertionError("unknown run id must not inherit a profile")


def test_audit_readiness_profile_core_checks_pass():
    ar.PROFILE = ar.select_profile(RUN_ID)
    for name in ("check_state_contract", "check_posture", "check_resumed_diagnosis", "check_claim_artifacts"):
        r = getattr(ar, name)()
        assert r["status"] == "PASS", (name, r)


# --------------------------------------------------------------------------- #
# 4. state + scope honesty
# --------------------------------------------------------------------------- #

def test_state_block_records_unadjudicated_no_posture_change():
    state = _load(STATE)
    block = state["cycle_50203914755_operational_resume"]
    assert block["adjudication"] == "UNADJUDICATED"
    assert block["product_defect"] is False
    assert block["mechanism"]["status"] == "UNOBSERVED"
    assert block["mechanism"]["cause_observed"] is False
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    # no posture change
    assert state["continue_recommended"] is True
    assert state.get("human_gate_ready") is not True


def test_no_audit_namespace_files_written_by_this_producer():
    audit_results = list((ROOT / "results" / "audit" / "product").glob(f"*{RUN_ID}*"))
    audit_reports = list((ROOT / "reports" / "audit" / "product").glob(f"*{RUN_ID}*"))
    assert audit_results == []
    assert audit_reports == []


def test_report_claim_ceiling_is_non_acceptance():
    text = REPORT.read_text(encoding="utf-8")
    lower = text.lower()
    assert "unadjudicated" in lower
    assert "unobserved" in lower
    assert "no acceptance" in lower or "no gate" in lower
    assert "human-gate readiness" in lower or "human gate readiness" in lower
    for forbidden in ["ready_for_owner_session=true", "human_gate_ready=true", "serve_recommendation: allow"]:
        assert forbidden.lower() not in lower
