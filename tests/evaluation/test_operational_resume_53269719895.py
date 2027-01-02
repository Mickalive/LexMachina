"""Contract tests for operational-resume run 53269719895 (resume of 53265135439).

Read-only structural tests over the committed deliverables of this run: the
rc-78 quantum-expiry diagnosis, stored log excerpt integrity, the additive
state surgery (including the correction of the stale 667 claim), preserved
pre-existing negatives, and reused test-suite parity. No benchmark is run,
no state is mutated, no network call is made.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from evaluation.state_update_53269719895 import NEW_REFS

REPO = Path(__file__).resolve().parents[2]
RUN_ID = "53269719895"
PRIOR = "53265135439"
BASE = "6824c9c6"


def _json(rel: str) -> dict:
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_diagnosis_record_consistent():
    d = _json("results/evaluation/orchestration/"
              f"{RUN_ID}_orchestration_failure_diagnosis_{PRIOR}.json")
    assert d["diagnosed_run"] == 53265135439
    assert d["failure_class"] == "TEAM_JOB_QUANTUM_EXPIRED_RC78_NO_AUDIT_NO_GATE"
    assert d["all_consistency_checks_pass"] is True
    assert d["team_job_failure"]["parsed_markers"]["failure_exit_code"] == 78
    assert d["team_job_failure"]["parsed_markers"]["snapshot_commit_short"] == BASE
    assert d["audit_job_outcome"]["conclusion"] == "skipped"
    assert d["audit_job_outcome"]["gate_file_exists"] is False
    assert d["jobs"]["integrate"]["conclusion"] == "skipped"
    assert d["jobs"]["team"]["conclusion"] == "failure"


def test_stored_excerpts_match_index_digests():
    idx = _json(f"results/evaluation/orchestration/audit_logs_{RUN_ID}/"
                "team_log_excerpt_index.json")
    assert len(idx["excerpts"]) == 2
    for e in idx["excerpts"]:
        p = REPO / e["stored_excerpt"]
        assert p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest() == \
            e["stored_excerpt_sha256"]
        assert e["full_log_bytes"] > 0 and len(e["full_log_sha256"]) == 64


def test_state_is_additive_and_validated():
    s = _json("state/evaluation.json")
    assert s["evidence_refs_n"] == len(s["evidence_refs"])
    assert s["evidence_refs_n"] > 669
    assert f"operational_resume_{RUN_ID}" in s
    assert f"operational_resume_{PRIOR}" in s
    # prior next_recommendation preserved verbatim under the prior key
    prior_nr = s[f"prior_next_recommendation_before_{PRIOR}"]
    assert isinstance(prior_nr, str) and prior_nr.startswith(
        f"CURRENT RUN {PRIOR} ")
    assert s["next_recommendation"].startswith(f"CURRENT RUN {RUN_ID} ")
    # correction of the stale 667 claim is recorded, old prose preserved
    blk = s[f"operational_resume_{RUN_ID}"]
    corr = blk["state_claim_correction"]
    assert corr["stale_prose_claim_evidence_refs"] == "634 -> 667"
    assert corr["actual_committed_evidence_refs"] == 669
    assert corr["prior_block_and_report_left_untouched"] is True
    assert "634 -> 667" in s[f"operational_resume_{PRIOR}"][
        "producer_work_preserved"]


def test_state_identity_and_posture_flags_unchanged():
    s = _json("state/evaluation.json")
    assert s["direction_version"] == 68
    assert s["accepted_run_id"] == 40258497460
    assert s["github_run"] == 50370939399
    assert s["proposed_run_id"] == 50370939399
    assert s["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert s["cycle_status"] == "COMPLETE"
    assert s["continue_recommended"] is False
    assert s["owner_decision_required"] is False
    assert s["human_gate_ready"] is False
    assert s["machine_gate_ready"] is False
    assert s["packet_admitted"] is False
    assert s.get("serve_verdict_issued") in (False, None)


def test_all_new_refs_exist_and_are_resolvable():
    s = _json("state/evaluation.json")
    missing = [r for r in NEW_REFS if not (REPO / r).is_file()]
    assert missing == []
    absent_from_state = [r for r in NEW_REFS if r not in s["evidence_refs"]]
    assert absent_from_state == []


def test_reused_tests_parity_with_prior_run():
    cur = _json(f"results/evaluation/orchestration/"
                f"{RUN_ID}_reused_tests_multiling_prov.json")
    prev = _json(f"results/evaluation/orchestration/"
                 f"{PRIOR}_reused_tests_multiling_prov.json")
    assert cur["totals"] == prev["totals"]
    assert cur["totals"] == {"n_passed": 107, "n_failed": 4,
                             "n_skipped": 0, "n_unsupported": 6}
    assert cur["disclosure_clobber_restore"]["restored_to_committed_bytes"] is True


def test_lane_suite_shim_same_failures_as_prior():
    cur = _json(f"results/evaluation/orchestration/{RUN_ID}_final_lane_suite.json")
    prev = _json(f"results/evaluation/orchestration/{PRIOR}_final_lane_suite.json")
    assert (cur["n_passed"], cur["n_failed"], cur["n_skipped"],
            cur["n_unsupported"]) == (prev["n_passed"], prev["n_failed"],
                                      prev["n_skipped"], prev["n_unsupported"])
    cur_failed = [r["test_file"] for r in cur["results"] if r["n_failed"]]
    prev_failed = [r["test_file"] for r in prev["results"] if r["n_failed"]]
    assert cur_failed == prev_failed


def test_stdlib_lane_suite_green():
    cur = _json(f"results/evaluation/orchestration/"
                f"{RUN_ID}_final_lane_suite_stdlib_only.json")
    assert cur["overall_pass"] is True
    assert cur["n_failed"] == 0 and cur["n_passed"] == cur["n_checks"]


def test_state_integrity_gate_passes():
    cur = _json(f"results/evaluation/orchestration/{RUN_ID}_state_integrity.json")
    assert cur["verdict"] == "ALL_CHECKS_PASS"
    assert cur["exit_code"] == 0 and cur["n_failed"] == 0


def test_nested_refs_guard_only_known_false_positive():
    cur = _json(f"results/evaluation/orchestration/"
                f"{RUN_ID}_nested_evidence_refs.json")
    assert cur["n_top_level_unresolved"] == 0
    assert cur["n_unresolved"] == 1
    u = cur["unresolved"][0]
    assert u["json_path"] == "$.validation_50370939399.claim_ceiling"
    assert u["token"] == "state/report"


def test_item2_gate_reused_unchanged_and_still_not_discriminating():
    gate = _json("results/evaluation/v68_item2_precondition_gate/53265135439.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gate["exit_code"] == 0
    p = gate["preconditions"]
    assert p["P1_rejection_incumbent_leg_landed"] is True
    assert p["P2_full_flagship_family_regenerated"] is False
    assert p["P3_packet_of_record_non_vacuous"] is False
    assert gate["product_mount_head"].startswith("a01720e9")
    assert not (REPO / f"results/evaluation/v68_item2_precondition_gate/"
                       f"{RUN_ID}.json").is_file()
    s = _json("state/evaluation.json")
    gr = s[f"operational_resume_{RUN_ID}"]["gate_record_reused"]
    assert gr["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gr["reexecuted_this_run"] is False


def test_no_claim_or_verdict_promotion_in_this_run():
    s = _json("state/evaluation.json")
    blk = s[f"operational_resume_{RUN_ID}"]
    assert blk["frozen_bars_touched"] is False
    assert blk["serve_verdict_issued"] is False
    assert blk["owner_decision_raised"] is False
    assert blk["item1_status"].startswith("DISCHARGED")
