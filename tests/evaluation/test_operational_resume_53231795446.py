"""Contract tests for operational-resume verification run 53231795446.

The run resumes the persisted producer snapshot d1cb3dc5 of run 53229679985
(v68 item-(2) operational precondition gate: NOT_YET_DISCRIMINATING; P1
landed; server/served 3 vs frozen 4; packet-of-record vacuous).  Run
53229679985's producer team job succeeded end to end while its independent
audit job failed fast at step 'Independent audit' (16s, exit code 1, no audit
ref/gate).  These tests pin the operational-resume invariants:

T1  the freeze record pins the hypothesis bytes and every frozen input;
T2  the hypothesis carries the operational-only claim ceiling and posture;
T3  pure helper contracts for job/step lookup and time deltas;
T4  the replay comparison can exclude only timestamp/elapsed and the
    environment-dependent requirement-4 object-presence field - never a
    decision-bearing field;
T5  the committed delivered result of run 53229679985 keeps its bytes and its
    NOT_YET_DISCRIMINATING decision;
T6  the diagnosis record (once written) classifies an orchestration fast
    failure, not quantum expiry, producer defect or gate verdict;
T7  the snapshot-integrity record (once written) confirms preservation;
T8  the deliverable-verification record (once written) confirms the fresh
    replay reproduces every decision-bearing field;
T9  fail-closed posture, accepted run identity and audit-gate absence stand;
T10 the additive state block (once written) records AUDIT_READY_PENDING with
    no new measurement.

NON-WEAKENING CONTRACT: this file adds no bar, threshold, verdict contract or
quality claim; it runs no benchmark and no standing falsifier.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from evaluation import operational_resume_53231795446 as O

RUN = "53231795446"
RESUMED = "53229679985"
OUT = f"results/evaluation/operational_resume_{RUN}"
SNAPSHOT = "d1cb3dc5a37f14e5a500f0ed64af734fce8d2f3e"


def _load(rel: str) -> dict:
    return json.loads((_REPO / rel).read_text(encoding="utf-8"))


def _sha256(rel: str) -> str:
    return hashlib.sha256((_REPO / rel).read_bytes()).hexdigest()


def test_t1_freeze_record_pins_hypothesis_and_every_frozen_input():
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    hyp = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert frz["lane"] == "evaluation"
    assert frz["run_id"] == int(RUN)
    assert frz["resumed_run_id"] == int(RESUMED)
    assert frz["direction_version"] == 68
    assert frz["frozen_before_verification_records_written"] is True
    assert frz["hypothesis_sha256"] == _sha256(
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert frz["hypothesis_sha256"] == _sha256(frz["hypothesis_path"])
    assert hyp["frozen_before_verification_execution"] is True
    assert frz["resume_base"]["snapshot_commit"] == SNAPSHOT
    bad = [rel for rel, exp in frz["frozen_input_hashes"].items()
           if _sha256(rel) != exp]
    assert not bad, f"frozen input hashes drifted: {bad}"
    for flag in ("no_frozen_edit", "no_bar_movement", "no_new_measurement",
                 "no_new_same_question_cycle", "no_standing_falsifier_rerun",
                 "no_universal_174k_rerun", "no_serve_verdict"):
        assert frz[flag] is True, flag


def test_t2_hypothesis_carries_operational_only_ceiling_and_posture():
    hyp = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert hyp["lane"] == "evaluation"
    assert hyp["run_id"] == int(RUN)
    assert hyp["resumed_run_id"] == int(RESUMED)
    assert hyp["direction_version"] == 68
    assert hyp["claim_bearing_new_measurement"] is False
    assert hyp["owner_decision_required"] is False
    assert hyp["no_serve_verdict"] is True
    assert hyp["no_new_same_question_cycle"] is True
    assert hyp["no_universal_174k_rerun"] is True
    assert hyp["no_standing_falsifier_rerun"] is True
    assert hyp["no_frozen_bar_movement"] is True
    for key in ("H1_diagnosis_orchestration_audit_failure",
                "H2_snapshot_and_prior_artifacts_preserved",
                "H3_deliverable_verification_reproduces_decision",
                "H4_state_scope_and_tests",
                "H5_posture_unchanged"):
        assert key in hyp["hypotheses"], key
    h1 = hyp["hypotheses"]["H1_diagnosis_orchestration_audit_failure"]
    assert "NOT work-quantum expiry" in h1["statement"]
    assert "NOT a gate verdict" in h1["statement"]


def test_t3_job_step_and_time_helpers():
    assert O.secs_between("2027-01-02T01:49:02Z",
                          "2027-01-02T01:49:18Z") == 16.0
    assert O.secs_between(None, "2027-01-02T01:49:18Z") is None
    jobs = {"jobs": [
        {"name": "team", "conclusion": "success", "steps": []},
        {"name": "audit", "conclusion": "failure", "steps": [
            {"name": "Independent audit", "conclusion": "failure"},
            {"name": "Persist audit snapshot", "conclusion": "skipped"},
        ]},
    ]}
    assert O._job(jobs, "audit")["conclusion"] == "failure"
    assert O._step(O._job(jobs, "audit"), "Independent audit")["conclusion"] \
        == "failure"
    assert O._failing_step(O._job(jobs, "audit"))["name"] \
        == "Independent audit"
    assert O._job(jobs, "absent") == {}


def test_t4_replay_allowlist_excludes_no_decision_bearing_field():
    assert O.ALLOWED_REPLAY_DIFF == {"generated_at_utc", "elapsed_s",
                                     "requirement4_both_halves"}
    assert "verdict" not in O.ALLOWED_REPLAY_DIFF
    assert "preconditions" not in O.ALLOWED_REPLAY_DIFF
    assert "set_relation_REQUIREMENT_16" not in O.ALLOWED_REPLAY_DIFF
    assert "failed_controls" not in O.ALLOWED_REPLAY_DIFF
    # environment-dependent requirement-4 fields are disjoint from the
    # decision-bearing halves
    assert not (set(O.R4_DECISION_KEYS) & set(O.R4_ENV_KEYS))
    for key in ("accepted_cycle_pointer_in_product_state",
                "accepted_commit_pointer_in_product_state",
                "expected_cycle_pointer", "expected_commit_pointer"):
        assert key in O.R4_DECISION_KEYS


def test_t5_prior_deliverable_result_bytes_and_decision_unchanged():
    rel = f"results/evaluation/v68_item2_precondition_gate/{RESUMED}.json"
    assert _sha256(rel) == (
        "dd64db873a798dc154be39b8e5001fb1921070b3f76853e27f8513a6a03c96f5")
    res = _load(rel)
    assert res["verdict"] == "NOT_YET_DISCRIMINATING"
    assert res["exit_code"] == 0
    pre = res["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    sr = res["set_relation_REQUIREMENT_16"]
    assert sr["superset"] is False
    assert sr["deficit_roles"] == {"server/served": 1}
    assert sr["per_role"]["server/served"]["frozen"] == 4
    assert sr["per_role"]["server/served"]["post_repair"] == 3
    assert res["post_repair_inventory"]["n_bundles"] == 52
    assert res["packet_of_record"]["n_scored_counter_candidates_total"] == 0
    assert res["failed_controls"] == []
    assert res["falsifier_reexecuted"] is False
    assert res["universal_174k_benchmark_rerun"] is False


def test_t6_diagnosis_record_classifies_orchestration_fast_failure():
    path = _REPO / OUT / f"diagnosis_{RESUMED}.json"
    if not path.is_file():
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["verdict"] == "DIAGNOSIS_CONFIRMED"
    assert d["n_failed"] == 0
    assert d["classification"] == "ORCHESTRATION_AUDIT_STEP_FAST_FAILURE"
    checks = {c["check"]: c for c in d["checks"]}
    assert all(c["passed"] for c in d["checks"])
    assert checks["audit_step_fast_failure_under_60s"]["audit_step_seconds"] \
        == 16.0
    assert checks["not_work_quantum_expiry"]["passed"] is True
    assert checks["no_audit_branch_for_resumed_run"]["passed"] is True
    assert checks["no_audit_gate_for_resumed_run"]["passed"] is True
    assert checks["logs_endpoint_unavailable_403"]["passed"] is True
    assert checks["team_job_success"]["passed"] is True
    assert checks["all_producer_steps_success"]["passed"] is True
    assert d["why_not_quantum"]["wrapper_quantum_seconds"] == 2700
    assert d["network_call_disclosure"]["no_network_calls"] is False


def test_t7_snapshot_integrity_record_confirms_preservation():
    path = _REPO / OUT / f"snapshot_integrity_{RUN}.json"
    if not path.is_file():
        return
    s = json.loads(path.read_text(encoding="utf-8"))
    assert s["verdict"] == "SNAPSHOT_INTEGRITY_VERIFIED"
    assert s["n_failed"] == 0
    assert all(c["passed"] for c in s["checks"])
    assert s["snapshot_commit"] == SNAPSHOT
    pins = s["pinned_artifact_rows"]
    assert pins and all(r["match"] for r in pins)
    assert s["frozen_bars"]["match"] is True


def test_t8_deliverable_verification_replay_reproduces_decision():
    path = _REPO / OUT / f"deliverable_verification_{RUN}.json"
    if not path.is_file():
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["verdict"] == "DELIVERABLE_VERIFIED"
    assert d["n_failed"] == 0
    assert all(c["passed"] for c in d["checks"])
    r = d["verification_replay"]
    assert r["verdict"] == "NOT_YET_DISCRIMINATING"
    assert r["exit_code"] == 0
    assert r["exit_code_from_record"] == 0
    assert r["unexpected_differing_fields"] == []
    assert set(r["differing_fields"]) <= set(O.ALLOWED_REPLAY_DIFF)
    assert all(r["decision_fields"].values())
    assert r["requirement4_decision_halves_equal"] is True
    assert r["record"].startswith(OUT + "/")
    assert d["prior_deliverable"]["verdict"] == "NOT_YET_DISCRIMINATING"
    assert d["prior_deliverable"]["set_relation"]["superset"] is False
    assert d["prior_deliverable"]["post_repair_inventory_n"] == 52
    assert d["prior_deliverable"]["packet_counter_candidates"] == 0


def test_t9_posture_and_audit_gate_absence_stand():
    state = _load("state/evaluation.json")
    lane = _load("evaluation/state/evaluation.json")
    for st in (state, lane):
        assert st["direction_version"] == 68
        assert st["accepted_run_id"] == 40258497460
        assert st["accepted_as_evidence"] is False
        assert st["continue_recommended"] is False
        for flag in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                     "ready_for_owner_session", "owner_decision_required"):
            assert st[flag] is False, flag
    assert not (_REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (_REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()


def test_t10_operational_resume_state_block_if_present():
    state = _load("state/evaluation.json")
    block = state.get(f"operational_resume_{RUN}")
    if block is None:
        return
    assert block["status"] == "AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert block["failure_class"] == "ORCHESTRATION_AUDIT_STEP_FAST_FAILURE"
    assert block["operational_only"] is True
    assert block["claim_bearing_new_measurement"] is False
    assert block["accepted_as_evidence"] is False
    assert block["deliverable"]["verdict"] == "NOT_YET_DISCRIMINATING"
    assert block["deliverable"]["P1_rejection_incumbent_leg_landed"] is True
    assert block["deliverable"]["P2_full_flagship_family_regenerated"] is False
    assert block["deliverable"]["P3_packet_of_record_non_vacuous"] is False
    assert block["deliverable"]["replay_verdict"] == "NOT_YET_DISCRIMINATING"
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "ready_for_owner_session", "owner_decision_required",
                 "packet_admitted", "accepted_as_evidence",
                 "new_same_question_cycle", "universal_174k_rerun",
                 "standing_falsifier_rerun", "continue_recommended"):
        assert block["posture"][flag] is False, flag
    assert block["posture"]["item_2"] == "NOT_YET_DISCRIMINATING"


def test_t11_nested_refs_guard_record_clean_if_present():
    path = _REPO / OUT / "nested_refs" / f"{RUN}_nested_evidence_refs.json"
    if not path.is_file():
        return
    r = json.loads(path.read_text(encoding="utf-8"))
    assert r["verdict"] == "NESTED_REFS_RESOLVED"
    assert r["exit_code"] == 0
    assert r["n_unresolved"] == 0
    assert r["n_top_level_unresolved"] == 0
    assert r["n_ref_shaped_values_total"] > r["n_top_level_evidence_refs"]


def test_t12_pre_hygiene_negative_result_and_guard_change_preserved():
    pre = _load(
        f"{OUT}/nested_refs/53231795446_nested_evidence_refs_pre_guard_hygiene.json")
    assert pre["verdict"] == "UNRESOLVED_REFS_PRESENT"
    assert pre["n_unresolved"] == 2
    assert [u["token"] for u in pre["unresolved"]] == \
        ["state/report", "state/report"]
    change = _load(
        f"{OUT}/guard_hygiene/nested_evidence_refs_guard_change.json")
    assert change["before_sha256"] != change["after_sha256"]
    assert change["after_sha256"] == \
        _sha256("evaluation/nested_evidence_refs_guard.py")
    assert change["before_sha256"] == _sha256(
        f"{OUT}/guard_hygiene/nested_evidence_refs_guard_pre_53231795446.py")
    src = (_REPO / "evaluation/nested_evidence_refs_guard.py").read_text(
        encoding="utf-8")
    assert '"claim_ceiling"' in src
    assert '"required_fixes_source"' in src
