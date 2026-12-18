"""Cycle 50191816347 - operational resume of persisted producer snapshot 50184554708.

Pinned facts (see reports/product/CYCLE_50191816347.md):

1. Run 50184554708's TEAM job was stopped by the workflow's own 2700 s work
   quantum at "Run lane cycle" after 2706.0 s (public annotations:
   LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2618, exit code 78).  Producer
   state validation and lane write scope were SKIPPED, the always-run persist
   step published the already-complete 10-file delta 74421c6a over 7f9f2d7e,
   audit and integrate were skipped by the workflow condition, no audit ref
   exists and the run is UNADJUDICATED.  Mechanism OBSERVED from annotations,
   never inferred (logs endpoint 403).
2. The snapshot's own deliverable re-derives to PASS from committed bytes.
3. The v68 rejection/incumbent leg is measured over the WHOLE shipped bundle
   population: zero regenerated-path violations, two disclosed pre-filter
   abstention residues, and the accepted sound row retained as verified.
4. No gate is minted, no auditor-namespace path written, no frozen artifact
   edited, no bundle byte rewritten, no acceptance/serve/human-gate claim.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import abstention_invariant_scan as ais  # noqa: E402
from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50191816347"
RESUMED = "50184554708"
PREDECESSOR = "50181613221"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED}_run_jobs_raw.json"
AUDIT_DIAG = ORCH / f"CYCLE_{RESUMED}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{RESUMED}_resume_diagnosis.json"
SNAPSHOT_DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
                    / f"CYCLE_{RESUMED}_audit_readiness.json")
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
INVARIANT = (ROOT / "results" / "product" / "abstention_invariant"
             / f"CYCLE_{RUN_ID}.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
SNAPSHOT_REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED}.md"
STATE = ROOT / "state" / "product.json"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_50155721607.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 1. the orchestration failure, observed
# --------------------------------------------------------------------------- #

def test_raw_snapshot_observes_team_quantum_expiry_and_skipped_audit():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert steps["Run lane cycle"]["conclusion"] == "failure"
    # The two producer-validation steps never ran: that is why the snapshot
    # must be validated by the resume rather than by the workflow.
    assert steps["Validate active MVP producer state"]["conclusion"] == "skipped"
    assert steps["Enforce lane write scope"]["conclusion"] == "skipped"
    assert steps["Persist team snapshot"]["conclusion"] == "success"
    msgs = [a["message"] for rows in raw["annotations"].values() for a in rows]
    assert "Process completed with exit code 78." in msgs
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2618" in msgs
    assert raw["logs_endpoint_status"] == 403


def test_audit_step_diagnosis_classifies_observed_quantum_expiry():
    diag = _load(AUDIT_DIAG)
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert diag["team"]["failed_step"] == "Run lane cycle"
    assert diag["team"]["failed_step_seconds"] == 2706.0
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["team"]["producer_state_validation_ran"] is False
    assert diag["team"]["write_scope_step_ran"] is False
    assert diag["audit"]["conclusion"] == "skipped"
    assert diag["audit"]["gate_file_written"] is False
    mech = diag["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert mech["annotations_available"] is True
    adj = diag["adjudication"]
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False


def test_resume_diagnosis_records_committed_delta_and_unadjudicated():
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 10
    assert delta["snapshot_head"].startswith("74421c6a")
    assert delta["predecessor_head"].startswith("7f9f2d7e")
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False


# --------------------------------------------------------------------------- #
# 2. the persisted snapshot's deliverable re-derives to PASS
# --------------------------------------------------------------------------- #

def test_snapshot_dossier_re_derives_to_pass():
    dossier = _load(SNAPSHOT_DOSSIER)
    assert dossier["run_id"] == RESUMED
    assert dossier["resumed_run_id"] == PREDECESSOR
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert SNAPSHOT_REPORT.is_file()


def test_profile_is_registered_for_this_run():
    prof = ar.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "observed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 10
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert (ROOT / prof["cycle_test"]).is_file()
    assert Path(prof["abstention_invariant_artifact"]).is_file()
    # The resumed snapshot keeps its own profile for the 50181613221 diagnosis.
    old = ar.select_profile(RESUMED)
    assert old["resumed_run_id"] == PREDECESSOR
    assert old["mechanism_kind"] == "signature_audit_step"
    # Opt-in only: profiles that never opted in must not grow the new check.
    assert "abstention_invariant_artifact" not in ar.select_profile(PREDECESSOR)


# --------------------------------------------------------------------------- #
# 3. population measurement of the v68 rejection/incumbent leg
# --------------------------------------------------------------------------- #

def test_population_scan_finds_no_regenerated_path_violation():
    art = _load(INVARIANT)
    assert art["schema"] == "product-abstention-invariant-scan/2"
    totals = art["totals"]
    assert totals["n_unreadable"] == 0
    assert totals["n_bundles_scanned"] == 157
    assert totals["n_post_filter_bundles"] == 58
    assert totals["n_pre_filter_bundles"] == 99
    # The leg itself: nothing produced on the fixed path leaves a defective
    # incumbent verified, on the abstention path or otherwise.
    assert totals["n_post_filter_verified_defective"] == 0
    assert totals["n_post_filter_abstained_verified_defective"] == 0
    assert art["post_filter_verified_defective"] == []
    assert art["post_filter_abstained_verified_defective"] == []
    # Historical residue is disclosed, never rewritten.
    assert totals["n_pre_filter_verified_defective"] == 75
    assert totals["n_abstained_verified_defective_bundles"] == 2
    assert totals["n_abstained_sound_retained"] == 10
    assert art["records"], "the scan must publish per-bundle records"


def test_population_scan_set_relations_are_computed_not_counted():
    art = _load(INVARIANT)
    rel = art["set_relations"]
    pinned = {
        "results/product/offline_slice/20261024T130306Z/"
        "rent-default.bundle.json",
        "results/product/offline_slice/20261024T142517Z/"
        "rent-default.bundle.json",
    }
    assert set(rel["abstention_violating_set"]) == pinned
    assert set(rel["abstention_pinned_reference_set"]) == pinned
    assert rel["abstention_intersection"] == sorted(pinned)
    assert rel["abstention_violating_not_pinned"] == []
    assert rel["abstention_pinned_not_violating"] == []
    # the accepted sound row is the only abstained-but-sound retention class:
    # every retained entry names bstger_SK.2023.49, the pinned representative
    # bundle is present, and nothing pinned is missing.  The other nine
    # entries are OTHER bundles of the same fixture query - they are published
    # as "not pinned" rather than silently collapsed into the reference.
    sound = rel["abstained_sound_set"]
    assert len(sound) == 10
    assert all(s.endswith("#bstger_SK.2023.49") for s in sound)
    assert rel["abstained_sound_pinned_not_found"] == []
    assert len(rel["abstained_sound_intersection"]) == 1
    assert len(rel["abstained_sound_not_pinned"]) == 9
    # every remaining verified-defective bundle is pre-filter
    assert not set(rel["content_violating_post_filter"])
    assert len(rel["content_violating_pre_filter"]) == 75


def test_frozen_predicates_are_reused_not_re_derived():
    art = _load(INVARIANT)
    assert art["invariants"]["predicate_source_sha256"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
    assert art["invariants"]["predicate_source"].startswith(
        "product.query.counter_evidence_span")
    assert "no serve" in art["claim_ceiling"] or "no legal" in art["claim_ceiling"]


def test_scan_is_reproducible_in_memory_and_fail_closed():
    fresh = ais.scan()
    art = _load(INVARIANT)
    for key in ("totals", "set_relations", "post_filter_verified_defective",
                "pre_filter_residue", "abstained_sound_retained"):
        assert fresh[key] == art[key], key
    assert fresh["totals"]["n_post_filter_verified_defective"] == 0
    assert fresh["totals"]["n_post_filter_abstained_verified_defective"] == 0


# --------------------------------------------------------------------------- #
# 4. dossier, report, state
# --------------------------------------------------------------------------- #

def test_current_dossier_is_bounded_and_independent_checks_pass():
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == RESUMED
    assert dossier["direction_version"] == 68
    assert dossier["resumed_run"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert dossier["resumed_run"]["failed_job"] == "team"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    by_id = {c["id"]: c["status"] for c in dossier["checks"]}
    # "cycle_test" is deliberately absent: this test file IS the cycle test,
    # so asserting its own status from inside it would be circular (the
    # predecessor cycle made the same deliberate omission).  Its status is
    # asserted by the generator instead.
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "abstention_invariant",
                "progressive_smoke", "mvp_core_tests",
                "audit_namespace"):
        assert by_id.get(cid) == "PASS", cid
    # the opt-in check is published as a claim too
    claims = {c["id"]: c for c in dossier["claims"]}
    assert claims["C9"]["check"] == "abstention_invariant"
    assert claims["C9"]["artifacts"]
    assert dossier["budget"]["budget_ok"] is True


def test_report_and_state_blocks_exist():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for needle in ("50191816347", "50184554708",
                   "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE",
                   "OBSERVED_QUANTUM_EXPIRED", "LEX_WORK_QUANTUM_EXPIRED",
                   "UNADJUDICATED", "157", "content_filter",
                   "bstger_SK.2023.49", "no bundle byte"):
        assert needle.lower() in text.lower(), needle
    state = _load(STATE)
    assert "cycle_50191816347_operational_resume" in state
    assert state["direction_version"] == 68
    assert state["current_cycle_run_id"] == int(RUN_ID)
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    block = state["cycle_50191816347_operational_resume"]
    assert block["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert block["durable_delta"]["changed_files"] == 10
    assert block["validation_repairs"]["gate_minted"] is False
    assert block["validation_repairs"]["audit_namespace_written"] is False
    assert block["validation_repairs"]["bundle_bytes_rewritten"] is False
    assert any(h["run_id"] == int(RUN_ID) for h in state["run_history"])


def test_v68_family_pin_is_unchanged():
    cf = _load(CONTENT_FAMILY)
    fp = cf["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 58
    assert fp["n_decisions"] == 5800
    assert fp["n_verified"] == 76
    assert fp["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert cf["ordered_work_2_success_rule"]["met"] is True


def test_no_gate_minted_for_resumed_or_current_run():
    for run_id in (RESUMED, RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run_id}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run_id}.md").exists()
