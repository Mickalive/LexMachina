#!/usr/bin/env python3
"""Contract test for evaluation run 50388500859 (OPERATIONAL_RESUME).

Executed AFTER this run's state update (the predecessor contract test
test_operational_resume_50385748159.py was executed before it).  Validates the
freeze-first pair, the snapshot verdict (the resumed run's OWN 48-path pack), the
LATE producer-leg failure diagnosis with wrapper LEX_MODEL_* annotations, the
control-plane chain-loop and wrapper unsigned-rc findings, the v68 item verdicts,
the additive-only state update, the posture flags and the auditor-namespace
invariants.  Runs under the documented no-pytest runner: plain functions with
asserts, no pytest-only constructs.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50388500859"
RESUMED = "50385748159"
PACK_AUTHOR_RUN = "50385748159"
SNAP_HEAD = "65980df38da13c77f73fb4a5f36351f6172aa74c"
SNAP_BASE = "1a7723b3478db52729755f5c32abd6abdfdac42c"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / f"results/evaluation/orchestration/{RUN}_github_api"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_freeze_pair_exists_and_is_pre_execution() -> None:
    hyp = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    frz = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert hyp["run_id"] == RUN and hyp["direction_version"] == 68
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert hyp["resumed_run_id"] == RESUMED
    assert hyp["pack_author_run_id"] == PACK_AUTHOR_RUN
    assert frz["no_claiming_execution_yet"] is True
    assert frz["hypothesis_file"].endswith(f"OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert frz["snapshot_manifest_files"] == 48
    assert frz["pack_carried_by_snapshot_files"] == 48
    assert frz["resumed_run_own_pack_files"] == 48
    assert frz["snapshot_local_vs_origin_team_ref_files"] == 0
    assert frz["controls"]["workflow_wrapper_byte_identical_across_dispatch_shas"] is True
    assert frz["controls"]["job_log_endpoint_http_403"] is True
    assert frz["controls"]["rate_limited_rest_captures"] == 0


def test_freeze_pins_still_match() -> None:
    hyp = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    intentionally_changed = {"state/evaluation.json",
                             "evaluation/state/evaluation.json"}
    for rel, want in hyp["pins_frozen_before_execution"].items():
        if rel in intentionally_changed:
            u = _load(OUT / f"state_update_{RUN}.json")
            assert u["state_sha256_before"] == want, "pre-update state sha mismatch"
            continue
        if rel.startswith("mount:"):
            p = Path(rel.split(":", 1)[1])
        else:
            p = REPO / rel
        assert p.is_file(), f"missing pinned input {rel}"
        assert _sha(p) == want, f"pin drift for {rel}"


def test_snapshot_verification_verdict() -> None:
    v = _load(OUT / f"snapshot_verification_{RUN}.json")
    assert v["verdict"] == "SNAPSHOT_VERIFIED_BYTE_EXACT"
    c = v["checks"]
    assert c["pins_all_match"] is True
    assert c["pack_all_git_exact"] is True
    assert c["pack_all_working_tree_exact"] is True
    assert c["state_twin_byte_identical"] is True
    assert c["snapshot_pack_complete"] is True
    assert c["resumed_run_pack_complete"] is True
    assert c["snapshot_matches_origin_team_ref"] is True
    assert c["resumed_run_own_pack_paths_count"] == 48
    assert c["snapshot_local_vs_origin_team_ref_paths_count"] == 0
    assert c["snapshot_local_vs_origin_team_ref_paths"] == []
    assert c["snapshot_carried_pack_paths_count"] == 48
    assert c["snapshot_carried_pack_commits_count"] == 3
    assert c["snapshot_carried_pack_author_run_id"] == PACK_AUTHOR_RUN
    assert c["snapshot_carried_pack_base"] == SNAP_BASE
    assert c["delta_base_in_auditor_namespace"] == []
    assert c["delta_base_in_lane_namespace_count"] == 48
    assert c["origin_resumed_team_ref_value"] == SNAP_HEAD
    assert c["origin_chain_predecessor_team_ref_value"] == SNAP_HEAD
    assert c["this_run_delta_out_of_scope"] == []
    assert c["origin_resumed_audit_ref_value"] is None
    assert c["snapshot_is_ancestor_of_lab_evaluation"] is False
    assert c["lab_evaluation_is_ancestor_of_snapshot"] is False
    assert c["origin_lab_evaluation_ref_value"].startswith("ad2568e6")
    assert v["workspace"]["upstream_matches_resumed_team_ref"] is True
    assert v["workflow_validations_reproduced_locally"]["state_predicate_pre"] is True
    assert v["workflow_validations_reproduced_locally"]["write_scope_pre"] is True
    assert len(v["workflow_validations_skipped_in_resumed_run"]) == 2


def test_rest_captures_manifest_is_complete() -> None:
    man = _load(ORCH / "MANIFEST.json")
    assert man["token_shaped_matches"] == 0
    assert any(c["http_status"] == 403 for c in man["captures"]), "403 job-log bodies kept"
    assert any(c["http_status"] == 200 for c in man["captures"])
    assert man["quota_wait"]["remaining_at_start"] >= 22
    html = [c for c in man["captures"] if str(c.get("source", "")).startswith("public")]
    assert len(html) >= 5, "public HTML run/job pages captured"
    for c in man["captures"]:
        p = ORCH / c["file"]
        assert p.is_file(), f"missing capture {c['file']}"
        if c["sha256"] is None:
            continue
        assert _sha(p) == c["sha256"], f"capture drift {c['file']}"


def test_diagnosis_failure_class_and_hypotheses() -> None:
    d = _load(OUT / f"diagnosis_{RUN}.json")
    assert d["H1"]["holds"] is True and d["H2"]["holds"] is True
    assert d["H3"]["holds"] is True and d["H4"]["holds"] is True
    assert d["H5"]["holds"] is True
    assert d["failure_classes"][0]["class"] == (
        "LATE_WORKED_AGENT_RC1_AT_PRODUCER_STEP6_AFTER_MODEL_AUTH_ROTATION")
    assert d["failure_classes"][1]["class"] == (
        "WORKFLOW_STATE_AND_WRITE_SCOPE_VALIDATIONS_SKIPPED_ON_LATE_FAILURE")
    assert d["failure_classes"][2]["class"] == "NO_VERDICT_NO_GATE_NO_PROMOTION"
    assert d["failure_classes"][3]["class"] == (
        "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE")
    assert d["failure_classes"][4]["class"] == (
        "AUTH_RE_LOG_WIDE_MATCH_UNSIGNED_RC_EXIT_NO_RETRY")
    h1 = d["H1"]["observed"]
    assert h1["team_step6_run_lane_cycle"]["duration_s"] == 902
    assert h1["team_step6_run_lane_cycle"]["conclusion"] == "failure"
    assert h1["team_job_conclusion"] == "failure"
    assert h1["team_step7_validate_state"]["conclusion"] == "skipped"
    assert h1["team_step8_clean_junk"]["conclusion"] == "success"
    assert h1["team_step9_write_scope"]["conclusion"] == "skipped"
    assert h1["team_step10_persist"]["conclusion"] == "success"
    assert h1["audit_job"]["conclusion"] == "skipped"
    assert h1["integrate_job"]["conclusion"] == "skipped"
    assert h1["resilience_job"]["conclusion"] == "success"
    assert len(h1["wrapper_lex_annotations_returned"]) == 2
    assert h1["team_annotations_returned"] == 3
    assert h1["n_annotations"] == 3
    assert h1["audit_annotations_returned"] == 0
    assert h1["team_annotations_returned"] == len(h1["annotations_returned"])
    assert d["verdict_of_resumed_run"] == "NONE_ISSUED_NO_GATE_NO_PROMOTION"
    assert d["log_evidence_available"] is False
    assert "PARTIALLY_OBSERVED" in d["failure_classes"][0]["mechanism"]
    assert "INFERRED" in d["failure_classes"][0]["mechanism"]


def test_producer_annotations_include_wrapper_auth_and_rotate() -> None:
    anns = _load(ORCH / "annotations_155450281982.json")
    msgs = [a.get("message", "") for a in anns]
    assert len(msgs) == 3, msgs
    assert any("exit code 1" in m for m in msgs)
    auth = [m for m in msgs if "LEX_MODEL_AUTH_FAILURE" in m]
    rot = [m for m in msgs if "LEX_MODEL_ROTATE" in m]
    assert len(auth) == 1 and "deepseek-v4.1-flash-free" in auth[0]
    assert len(rot) == 1 and "mimo-v2.6-flash-free" in rot[0]
    assert "pool_size=4" in rot[0]
    audit_anns = _load(ORCH / "annotations_155459741712.json")
    assert audit_anns == []


def test_workflow_and_wrapper_were_byte_identical_across_dispatches() -> None:
    doc = _load(ORCH / "workflow_wrapper_blob_shas.json")
    assert doc["byte_identical_across_dispatch_shas"] is True
    assert len(doc["shas"][".github/workflows/core-lane.yml"]) == 7
    assert len(doc["shas"][".github/scripts/run-ox-with-retry.sh"]) == 7
    d = _load(OUT / f"diagnosis_{RUN}.json")
    h5 = d["H5"]["observed"]
    assert h5["wrapper_sha256"] and len(h5["wrapper_sha256"]) == 64
    assert h5["auth_re_line"] is not None and h5["auth_re_line"] < 60
    assert h5["auth_failure_annotation_line"] is not None
    assert h5["model_rotate_line"] is not None
    assert h5["unsigned_rc_exit_line"] is not None
    assert h5["steps_7_9_skipped_while_8_10_success"] is True
    assert h5["job_logs_http_403"] is True


def test_dispatch_inputs_capture() -> None:
    d = _load(OUT / f"dispatch_inputs_{RUN}.json")
    assert d["run_id"] == RUN
    ev = d["event_inputs"]
    assert ev.get("lane") == "evaluation"
    assert str(ev.get("direction_version")) == "68"
    assert ev.get("resume_from_run_id") == RESUMED
    assert d["resume_from_run_id"] == RESUMED
    assert d["resume_input_matches_resumed_run"] is True
    assert d["branch_upstream"] == f"origin/cycle/core/evaluation/{RESUMED}/team"


def test_item1_unchanged_byte_exact() -> None:
    i = _load(OUT / f"item1_claim_recheck_{RUN}.json")
    assert i["verdict"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert i["falsifier_reexecuted_by_this_run"] is False
    assert i["re_measure_executed"] is False


def test_item2_precondition_gate_not_yet_discriminating_and_no_remeasure() -> None:
    i = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert i["exit_code"] == 0
    assert i["verdict"] == "NOT_YET_DISCRIMINATING"
    pre = i["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert i["conditional_remeasure_executed"] is False
    assert i["falsifier_d2_probe_174k_executed"] is False


def test_item3_record_untouched() -> None:
    i = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i["verdict"] == "ITEM3_RECORD_UNTOUCHED"
    assert i["edited_by_this_run"] is False
    assert i["matches"] is True


def test_reused_tests_match_prior_negative_counts() -> None:
    t = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert t["counts"]["n_passed"] == 16
    assert t["counts"]["n_failed"] == 3
    assert t["counts"]["n_unsupported"] == 5
    assert t["counts_match_prior"] is True
    assert t["negative_results_preserved"] is True
    assert t["pre_existing_failures_fixed_or_suppressed"] is False
    assert t["prior_contract_counts"] == {"n_passed": 19, "n_failed": 0,
                                          "n_unsupported": 0, "n_skipped": 0,
                                          "n_files": 1, "verdict": "SHIM_PASS"}
    assert t["prior_contract_matches_expected"] is True


def test_state_update_is_additive_only() -> None:
    u = _load(OUT / f"state_update_{RUN}.json")
    assert u["additive_only"] is True
    assert u["keys_removed"] == []
    assert u["keys_existing_modified"] == []
    assert u["new_evidence_paths_missing_on_disk"] == []
    assert u["twin_byte_identical"] is True
    assert u["accepted_run_id_unchanged"] is True
    assert u["direction_version_unchanged"] is True
    assert u["cycle_status_unchanged"] is True
    assert u["next_recommendation_unchanged"] is True
    expected_new = {f"operational_resume_{RUN}", f"state_sha256_before_{RUN}",
                    f"prior_next_recommendation_before_{RUN}",
                    f"resume_chain_head_before_{RUN}",
                    f"evidence_refs_added_by_{RUN}",
                    f"evidence_refs_added_count_{RUN}",
                    f"evidence_refs_total_before_{RUN}"}
    assert set(u["keys_added"]) == expected_new


def test_state_machine_readable_fields() -> None:
    s = _load(REPO / "state/evaluation.json")
    assert s["lane"] == "evaluation"
    assert s["direction_version"] == 68
    assert s["cycle_status"] != "INITIALIZED"
    assert s["evidence_tier"] == "ACCEPTED"
    entry = s[f"operational_resume_{RUN}"]
    assert entry["mode"] == "OPERATIONAL_RESUME"
    assert entry["resumed_run_id"] == RESUMED
    assert entry["resumed_snapshot_head"] == SNAP_HEAD
    assert entry["pack_author_run_id"] == PACK_AUTHOR_RUN
    assert entry["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert entry["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert entry["deliverables"]["item2"] == "NOT_YET_DISCRIMINATING"
    assert entry["deliverables"]["conditional_remeasure_executed"] is False
    assert entry["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                                "owner_decision_required": False, "packet_admitted": False,
                                "ready_for_owner_session": False}
    assert entry["dispatch_resume_from_run_id"] == RESUMED
    assert len(entry["workflow_validations_skipped_in_resumed_run"]) == 2
    assert entry["workflow_validations_reproduced"]["state_predicate_pre"] is True
    assert entry["orchestration_finding"]["team_step6_duration_s"] == 902
    assert len(entry["orchestration_finding"]["wrapper_lex_annotations_returned"]) == 2


def test_every_state_evidence_ref_resolves() -> None:
    s = _load(REPO / "state/evaluation.json")
    self_record = f"results/evaluation/orchestration/{RUN}_pytest_contract.json"
    missing = [p for p in s["evidence_refs"]
               if p != self_record and not (REPO / p).exists()]
    assert missing == [], missing[:10]
    assert self_record in s["evidence_refs"]


def test_state_twin_is_byte_identical() -> None:
    a = REPO / "state/evaluation.json"
    b = REPO / "evaluation/state/evaluation.json"
    assert _sha(a) == _sha(b)


def test_auditor_namespace_untouched() -> None:
    d = _load(OUT / f"auditor_namespace_disclosure_{RUN}.json")
    assert d["verdict"] == "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED"
    assert all(f["edited_by_this_run"] is False and f["deleted_by_this_run"] is False
               for f in d["files"])
    assert all(f["adopted_as_gate_verdict"] is False for f in d["files"])
    assert all(f["working_tree_matches_snapshot_head"] is True for f in d["files"])
    assert all(f["changed_in_resumed_run_pack"] is False for f in d["files"])
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO,
                         capture_output=True, text=True).stdout
    bad = [ln for ln in out.splitlines()
           if ln[3:].startswith(("reports/audit/", "results/audit/"))]
    assert bad == [], bad


def test_no_gate_or_promotion_authored_by_this_lane() -> None:
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO,
                         capture_output=True, text=True).stdout
    bad = [ln for ln in out.splitlines()
           if ln[3:].startswith("results/audit/evaluation/CYCLE_" + RUN)]
    assert bad == [], bad
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RUN}.md").exists()


def test_report_exists_and_states_claim_ceiling() -> None:
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    assert p.is_file(), "audit-ready report must exist"
    txt = p.read_text(encoding="utf-8")
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in txt
    assert "PENDING_INDEPENDENT_AUDIT" in txt
    assert "LATE_WORKED_AGENT_RC1_AT_PRODUCER_STEP6_AFTER_MODEL_AUTH_ROTATION" in txt
    assert "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE" in txt
    assert "AUTH_RE_LOG_WIDE_MATCH_UNSIGNED_RC_EXIT_NO_RETRY" in txt
    assert "NOT_YET_DISCRIMINATING" in txt
    assert "human_gate_ready=FALSE" in txt
    assert "no gate is issued by this lane" in txt
    assert "ad2568e6" in txt
