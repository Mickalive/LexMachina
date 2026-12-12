"""Operational resume of run 48951438676 — audit-readiness pins.

Run 48951438676's TEAM job succeeded (the family-regeneration deliverable is
committed at snapshot head ``7f8dada4``), but its independent-audit agent
consumed the entire 2700 s work quantum before writing a gate, so the gate and
persist steps were skipped and no audit ref exists.  This test pins the facts an
auditor needs, using only committed bytes:

1. the audit-readiness dossier profile resolves for the resumed run and for the
   current resuming run (alias), and points at the run's own raw snapshot;
2. the resume diagnosis names the observed mechanism (quantum expiry on the
   AUDIT job, 2700 s / exit 78) and proves a committed delta with no gate;
3. the family-regeneration measurement the snapshot carries is intact and
   defect-free under the frozen predicates (REPORTED-ONLY);
4. the v68 D2 rejection/incumbent leg is visible in the regenerated bundle the
   family probe measures (before verified -> after downgraded ``pivot_absent``);
5. the posture stays fail-closed and the run stays UNADJUDICATED.

No frozen bar, threshold, rubric or serve verdict is touched here.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN = "48951438676"
RESUMING_RUN = "48957622780"
ORCH = ROOT / "results" / "product" / "orchestration"
FAMILY = (ROOT / "results" / "product" / "counter_content_family"
          / "CYCLE_48947297884.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice"
          / "20261024T142517Z" / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice"
         / "20261025T070356Z" / "rent-default.bundle.json")
D2 = "gr_gerichte_ERZ 2010 25"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _row(bundle: dict, decision_id: str) -> dict | None:
    return next((d for d in bundle.get("decisions") or []
                 if d.get("decision_id") == decision_id), None)


def test_profile_resolves_for_resumed_and_resuming_runs():
    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == RUN
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert Path(prof["raw"]).is_file()
    assert Path(prof["resume_diag"]).is_file()
    # the resuming run resolves to the same profile, never to another run's
    assert ar.select_profile(RESUMING_RUN) == prof


def test_resume_diagnosis_names_observed_audit_quantum_expiry():
    diag = _load(ORCH / f"CYCLE_{RUN}_resume_diagnosis.json")
    assert diag["run_id"] == RUN
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert orch["audit"]["gate_file_written"] is False
    # the audit step itself is the one that ran to the quantum
    assert orch["team"]["conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["independent_audit_step_seconds"] == pytest.approx(2705.0)


def test_durable_delta_is_committed_and_unadjudicated():
    diag = _load(ORCH / f"CYCLE_{RUN}_resume_diagnosis.json")
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 18
    assert delta["snapshot_head"] == "7f8dada4ee91a938b637acbaec424a00f4668ddf"
    assert delta["predecessor_head"] == (
        "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3")
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["gate_verdict"] is None


def test_family_regeneration_pins_are_intact_and_defect_free():
    cf = _load(FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 53
    assert totals["n_decisions"] == 5300
    assert totals["n_verified"] == 64
    assert totals["n_verified_defective"] == 0
    assert totals["defect_histogram"] == {
        "D1_empty_evidence": 0,
        "D2_letterhead_zone": 0,
        "D3_markup_residue": 0,
        "D4_language_marker_mismatch": 0,
    }
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"] is True
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True
    prov = cf["frozen_predicate_provenance"]
    assert prov["predicate_source_sha256"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")


def test_d2_before_after_shows_incumbent_downgraded_not_verified():
    before = _row(_load(BEFORE), D2)
    after = _row(_load(AFTER), D2)
    assert before is not None and after is not None
    assert before["counter_evidence_verified"] is True
    assert after["counter_evidence_verified"] is False
    assert after["counter_evidence_unevidenced_reason"] == "pivot_absent"
    for path in (BEFORE, AFTER):
        span = (_load(path).get("provenance") or {}).get(
            "counter_evidence_span") or {}
        assert span.get("applied") is True
        assert span.get("n_selected") == 0


def test_posture_stays_fail_closed():
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st.get("machine_gate_ready") is False
    assert st.get("packet_admitted") is False
    assert st.get("ready_for_owner_session") is False
