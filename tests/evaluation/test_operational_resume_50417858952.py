#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50417858952.

Resumes the persisted producer snapshot of run 50415100084 (head
3885dbb81aa4a52cadbc51073e61a9385394d285, parent
602181feb1c0e92141044fefc8a31ea858ee6d2c, base
2739794ba696a038c32864f32baad264bd006d9e) and makes it audit-ready without
re-deriving closed work.

Runs under the documented no-pytest runner (plain functions with asserts).
Executed after remediation, state updates and verification artifacts.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50417858952"
RESUMED = "50415100084"
SNAP_HEAD = "3885dbb81aa4a52cadbc51073e61a9385394d285"
SNAP_PARENT = "602181feb1c0e92141044fefc8a31ea858ee6d2c"
SNAP_BASE = "2739794ba696a038c32864f32baad264bd006d9e"
OUT = REPO / "results/evaluation/operational_resume_50415100084"
CAP = REPO / "results/evaluation/orchestration/50417858952_github_api"
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")
PARENT_STATE_SHA = "5fe20aa0eb892ec7971b777e49a41937531b7f2bd3120dc2baf317c1e491685c"
SNAPSHOT_STATE_SHA = "7d8bf2a1cfcb1ca3a6e4161182d4d5f1d66f061c8aa2d01802558f47e872c45a"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def test_freeze_pair_is_pre_execution() -> None:
    hyp_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    frz_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    assert hyp_p.is_file() and frz_p.is_file()
    hyp = _load(hyp_p)
    frz = _load(frz_p)
    assert hyp["run_id"] == RUN and hyp["resumed_run_id"] == RESUMED
    assert hyp["resumed_snapshot_head"] == SNAP_HEAD
    assert hyp["resumed_snapshot_parent"] == SNAP_PARENT
    assert hyp["resumed_snapshot_base"] == SNAP_BASE
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["run_id"] == RUN and frz["resumed_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAP_HEAD and frz["snapshot_parent"] == SNAP_PARENT
    assert frz["snapshot_base"] == SNAP_BASE
    assert frz["no_claiming_execution_yet"] is True
    assert frz["hypothesis_sha256"] == _sha(hyp_p)
    assert frz["n_pins"] == 26
    assert len(frz["pins_frozen_before_execution"]) == 26
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert "evaluation/orchestration_capture_50417858952.py" in names
    assert "results/evaluation/orchestration/50417858952_github_api/MANIFEST.json" in names
    assert not any("operational_resume_50415100084/" in n for n in names)
    assert not any("50417858952_recheck" in n for n in names)


def test_snapshot_analysis_delta_and_prior_state() -> None:
    a = _load(OUT / f"snapshot_analysis_{RESUMED}.json")
    snap = a["snapshot"]
    assert snap["snapshot_head"] == SNAP_HEAD
    assert snap["snapshot_parent"] == SNAP_PARENT
    assert snap["snapshot_base"] == SNAP_BASE
    assert snap["head_is_resumed_snapshot_commit"] is True
    assert snap["parent_is_head_parent"] is True
    assert snap["delta_vs_parent"]["n_files"] == 38
    assert snap["delta_vs_parent"]["n_added"] == 36
    assert snap["delta_vs_parent"]["n_modified"] == 2
    assert snap["delta_vs_parent"]["all_added_in_lane_namespace"] is True
    assert snap["delta_vs_parent"]["only_modified_are_state_twins"] is True
    assert snap["delta_vs_base"]["n_files"] == 62
    assert snap["delta_vs_base"]["n_added"] == 60
    assert snap["delta_vs_base"]["n_modified"] == 2
    assert snap["delta_vs_base"]["all_base_files_other_than_state_twins_preserved_byte_exact"] is True
    assert snap["origin_team_ref_matches_head"] is True
    assert snap["origin_team_attempt_ref_matches_head"] is True
    assert snap["origin_audit_ref_present"] is False
    assert snap["state_twin_identical_at_snapshot"] is True
    assert snap["state_sha256_at_snapshot"] == SNAPSHOT_STATE_SHA
    sa = a["state"]
    assert sa["parent_bytes_sha256"] == PARENT_STATE_SHA
    assert sa["head_bytes_sha256"] == SNAPSHOT_STATE_SHA
    assert sa["additive_only_vs_parent"] is True
    assert sa["additive_only_vs_base"] is True
    assert sa["keys_removed_vs_parent"] == []
    assert sa["evidence_refs_dropped_vs_parent"] == []
    assert sa["keys_parent"] == 307 and sa["keys_head"] == 313
    assert sa["evidence_refs_parent"] == 1692 and sa["evidence_refs_head"] == 1739
    assert sa["indent_unit_parent"] == 2 and sa["indent_unit_head"] == 2
    assert sa["snapshot_reformatted"] is False
    assert a["defects"] == [] and a["defect_ids"] == []
    assert len(a["prior_snapshot_defects_already_remediated_in_snapshot"]) == 7
    rv = a["prior_final_checks_artifact_reverification"]
    assert rv["all_match"] is True and rv["state_final_sha256_matches_snapshot"] is True
    assert rv["n_artifacts_checked"] >= 7
    items = a["items_1_3_4_5"]
    assert items["item1_note_match"] is True and items["item1_note_sha256"] == NOTE_SHA
    assert items["item1_companion_match"] is True and items["item1_companion_sha256"] == COMPANION_SHA
    assert items["item3_record_match"] is True and items["item3_record_sha256"] == FALSIFIER_SHA
    assert "NOT_TRIGGERED" in items["item4_report_only"]
    assert items["item5_no_same_question_rederivation"] == "HONOURED"


def test_orchestration_diagnosis() -> None:
    d = _load(OUT / f"diagnosis_{RESUMED}.json")
    assert d["produced_by_run_id"] == RUN and d["resumed_snapshot_run_id"] == RESUMED
    assert d["resumed_run"]["id"] == int(RESUMED)
    assert d["resumed_run"]["conclusion"] == "failure"
    assert d["resumed_run"]["head_sha"] == "7bbe7588aeccc79b8cb870ae1c4de1cf2a058d96"
    assert d["team_job"]["id"] == 155550996265
    assert d["team_job"]["conclusion"] == "success"
    assert d["team_job"]["failed_steps"] == []
    assert d["team_job"]["all_completed_steps_success"] is True
    assert "Validate active MVP producer state" in d["team_job"]["steps"]
    assert "Enforce lane write scope" in d["team_job"]["steps"]
    assert "Persist team snapshot" in d["team_job"]["steps"]
    aj = d["audit_job"]
    assert aj["id"] == 155559837850 and aj["conclusion"] == "failure"
    assert aj["failed_step"] == "Independent audit"
    assert aj["failed_step_number"] == 5
    assert aj["failed_step_duration_s"] == 16
    assert len(aj["skipped_steps"]) == 2
    assert d["integrate_conclusion"] == "skipped"
    assert d["resilience_conclusion"] == "success"
    assert d["logs_http_status"] == 403 and d["logs_accessible"] is False
    assert d["current_run_capture"]["id"] == int(RUN)
    assert d["current_run_capture"]["status"] == "in_progress"
    dg = d["diagnosis"]
    assert dg["class"] == "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED"
    assert dg["mechanism_observable"] is False
    assert dg["confidence"] == "INFERRED_FROM_PUBLIC_API_METADATA"
    assert dg["not_a_producer_validation_failure"] is True
    assert dg["not_a_product_defect"] is True
    assert d["snapshot_delivered"]["commit"] == SNAP_HEAD
    assert d["snapshot_delivered"]["origin_audit_ref_present"] is False
    assert d["valid_completed_work_preserved"]["preserved"] is True
    # raw captures backing the diagnosis exist
    assert _load(CAP / "run_50415100084.json")["payload"]["conclusion"] == "failure"
    assert _load(CAP / "logs_probe_155559837850_audit.json")["_http_status"] == 403
    assert (CAP / "remote_refs_50415100084.txt").is_file()


def test_cross_lane_audit_leg_sample() -> None:
    # NEW this run: the audit-leg failure is lane-agnostic (12-run cross-lane sample).
    p = CAP / "audit_leg_history_sample.json"
    assert p.is_file()
    s = _load(p)
    assert s["sample_size"] == 12 and len(s["runs"]) == 12
    assert s["list_http_status"] == 200
    ids = [r["run_id"] for r in s["runs"]]
    assert RESUMED in [str(i) for i in ids]
    team_ok_audit_fail = [r for r in s["runs"]
                          if any(j["name"] == "team" and j["conclusion"] == "success"
                                 for j in r["jobs"])
                          and any(j["name"] == "audit" and j["conclusion"] == "failure"
                                  and "Independent audit" in j["failed_steps"]
                                  for j in r["jobs"])]
    assert len(team_ok_audit_fail) == 9, len(team_ok_audit_fail)
    lanes = {("product" if "product" in r["name"] else "evaluation")
             for r in team_ok_audit_fail}
    assert lanes == {"evaluation", "product"}, lanes
    prod = [r for r in team_ok_audit_fail if "product" in r["name"]]
    eval_ = [r for r in team_ok_audit_fail if "product" not in r["name"]]
    assert len(prod) == 3 and len(eval_) == 6
    team_leg_failures = [r for r in s["runs"]
                         if any(j["name"] == "team" and j["conclusion"] == "failure"
                                for j in r["jobs"])]
    assert len(team_leg_failures) == 3
    assert all(r["run_conclusion"] == "failure" for r in s["runs"])


def test_provenance_reconciliation() -> None:
    r = _load(OUT / f"provenance_reconciliation_{RESUMED}.json")
    assert r["prior_artifacts"]["verification_produced_by_run_id"] == RESUMED
    assert r["prior_artifacts"]["all_prior_artifacts_attribute_producing_run"] is True
    assert "CONSISTENT" in r["prior_verification_intermediate_state_hash"]["verdict"]
    assert r["prior_verification_intermediate_state_hash"]["snapshot_state_sha256"] == SNAPSHOT_STATE_SHA
    g = r["prior_gate_artifact_run_id_field"]
    assert g["artifact_run_id_field"] == "50239776208"
    assert g["freeze_run_id"] == "50239776208"
    assert "FROZEN_HYPOTHESIS" in g["verdict"]
    assert r["prior_final_checks_hashes_recomputed_at_snapshot"]["all_match"] is True
    assert r["prior_state_format"]["verdict"] == "TWO_SPACE_CANONICAL_AT_SNAPSHOT"
    assert r["state_integrity_gate_indent_check_coverage_observation"]["spec_edited"] is False


def test_item2_precondition_gate() -> None:
    g = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert g["verdict"] == "NOT_YET_DISCRIMINATING"
    p = g["preconditions"]
    assert p["P1_rejection_incumbent_leg_landed"] is True
    assert p["P2_full_flagship_family_regenerated"] is False
    assert p["P3_packet_of_record_non_vacuous"] is False
    assert g["failed_controls"] == []
    assert g["falsifier_reexecuted"] is False
    assert g["d2_path_scope_probe_reexecuted"] is False
    assert g["universal_174k_benchmark_rerun"] is False
    assert g["frozen_bar_moved"] is False and g["frozen_edit"] is False
    assert g["serve_verdict_issued"] is False
    assert g["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                            "owner_decision_required": False, "packet_admitted": False,
                            "ready_for_owner_session": False}
    w = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert w["produced_by_run_id"] == RUN and w["resumed_snapshot_run_id"] == RESUMED
    assert w["freeze_run_id"] == "50239776208"
    assert w["instrument_run_id_field"] == "50239776208"
    assert w["instrument_unmodified"] is True
    assert w["identical_verdict_and_preconditions"] is True
    assert w["conditional_remeasure_executed"] is False
    assert w["falsifier_rerun"] is False


def test_state_update_additive_and_invariants() -> None:
    state = _load(REPO / "state/evaluation.json")
    twin = _load(REPO / "evaluation/state/evaluation.json")
    assert state == twin
    assert (REPO / "state/evaluation.json").read_bytes() == (
        REPO / "evaluation/state/evaluation.json").read_bytes()
    assert state["direction_version"] == 68
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is False
    assert state["accepted_run_id"] == 40258497460
    assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    for k in ("human_gate_ready", "machine_gate_ready", "owner_decision_required",
              "packet_admitted", "ready_for_owner_session"):
        assert state[k] is False
    upre = _load(OUT / f"state_update_{RESUMED}.json")
    upost = _load(OUT / f"state_update_{RESUMED}_post.json")
    assert upre["state_before_sha256"] == SNAPSHOT_STATE_SHA
    assert upre["keys_removed"] == [] and upre["refs_removed"] == []
    assert upre["evidence_refs_before"] == 1739
    assert "operational_resume_50415100084" in upre["keys_added"]
    assert upost["keys_removed"] == [] and upost["refs_removed"] == []
    assert upost["state_before_sha256"] == upre["state_after_sha256"]
    assert upost["state_after_sha256"] == _sha(REPO / "state/evaluation.json")
    assert "operational_resume_50415100084_post_checks" in upost["keys_added"]
    block = state["operational_resume_50415100084"]
    assert block["run_id"] == RUN and block["resumed_run_id"] == RESUMED
    assert block["resumed_snapshot_head"] == SNAP_HEAD
    assert block["resumed_snapshot_parent"] == SNAP_PARENT
    assert block["resumed_snapshot_base"] == SNAP_BASE
    assert block["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert block["diagnosis_class"] == "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED"
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    # prefix preservation at both additive phases
    pref1 = state["evidence_refs"][:upre["evidence_refs_before"]]
    assert hashlib.sha256(json.dumps(pref1, ensure_ascii=False).encode()).hexdigest() == \
        upre["evidence_refs_prefix_sha256"]
    pref2 = state["evidence_refs"][:upost["evidence_refs_before"]]
    assert hashlib.sha256(json.dumps(pref2, ensure_ascii=False).encode()).hexdigest() == \
        upost["evidence_refs_prefix_sha256"]
    assert state["operational_resume_history"][-1]["run_id"] == RUN
    assert state["operational_resume_history"][-1]["resumed_snapshot_run_id"] == RESUMED
    # pre-phase refs exist and post-check block registered
    for r in upre["new_refs"]:
        assert (REPO / r).is_file(), r
    assert state["operational_resume_50415100084_post_checks"]["run_id"] == RUN


def test_post_checks_and_verification() -> None:
    npre = _load(OUT / f"nested_evidence_refs_{RESUMED}_pre.json")
    npost = _load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    assert npre["n_missing"] == 0 and npre["ok"] is True and npre["n_checked"] == 1739
    assert npost["n_missing"] == 0 and npost["ok"] is True
    assert npost["state_twins_byte_identical"] is True
    vpre = _load(OUT / f"state_validation_{RUN}_pre.json")
    vpost = _load(OUT / f"state_validation_{RUN}_post.json")
    assert vpre["passed"] is True and vpost["passed"] is True
    assert vpost["state_twins_byte_identical"] is True
    wpre = _load(OUT / f"write_scope_{RUN}_pre.json")
    wpost = _load(OUT / f"write_scope_{RUN}_post.json")
    assert wpre["verdict"] == "PASS" and wpre["n_out_of_scope"] == 0
    assert wpost["verdict"] == "PASS" and wpost["n_out_of_scope"] == 0
    assert wpost["forbidden_prefix_violations"] == []
    gpre = _load(OUT / f"state_integrity_gate_{RUN}_pre.json")
    gpost = _load(OUT / f"state_integrity_gate_{RUN}_post.json")
    assert gpre["verdict"] == "ALL_CHECKS_PASS" and gpre["n_failed"] == 0
    assert gpost["verdict"] == "ALL_CHECKS_PASS" and gpost["n_failed"] == 0
    v = _load(OUT / f"verification_{RESUMED}.json")
    assert v["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert v["all_boolean_checks_pass"] is True
    assert v["failed_boolean_checks"] == []
    assert v["produced_by_run_id"] == RUN and v["resumed_snapshot_run_id"] == RESUMED
    assert v["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                            "owner_decision_required": False, "packet_admitted": False,
                            "ready_for_owner_session": False}


def test_reused_test_shim_matches_predecessor() -> None:
    shim = _load(OUT / f"test_shim_{RUN}.json")
    assert shim["verdict"] == "SHIM_PASS"
    assert shim["n_files"] == 3 and shim["n_passed"] == 13
    assert shim["n_failed"] == 0 and shim["n_skipped"] == 0
    assert shim["n_unsupported"] == 15 and shim["n_absent"] == 0
    cmp_ = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    assert cmp_["this_run_50417858952"] == cmp_["predecessor_50415100084"]


def test_report_and_no_auditor_namespace_writes() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    assert rep.is_file()
    text = rep.read_text(encoding="utf-8")
    assert RUN in text and RESUMED in text
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in text
    assert SNAP_HEAD[:8] in text
    # tracked delta since snapshot: only additions (freeze set) or state twins
    for ln in _git("diff", "--name-status", SNAP_HEAD, "--").splitlines():
        if not ln.strip():
            continue
        st, path = ln.split("\t", 1)
        if st == "M":
            assert path in ("state/evaluation.json", "evaluation/state/evaluation.json"), path
        else:
            assert st == "A", (st, path)
            assert path.startswith(ALLOW_PREFIXES), path
        assert not path.startswith(("results/audit/", "reports/audit/", ".github/"))
    assert _git("diff", "--name-only", "--diff-filter=D", SNAP_HEAD, "--").strip() == ""
    porcelain = _git("status", "--porcelain", "-uall")
    for ln in porcelain.splitlines():
        if not ln.strip():
            continue
        p = ln[3:]
        assert p.startswith(ALLOW_PREFIXES), p
        assert not p.startswith(("results/audit/", "reports/audit/", ".github/")), p
    assert not any(p.startswith(("results/audit/", "reports/audit/", ".github/"))
                   for p in porcelain_paths(porcelain))
    wpost = _load(OUT / f"write_scope_{RUN}_post.json")
    assert not any(p.startswith(("results/audit/", "reports/audit/"))
                   for p in wpost["paths"])


def porcelain_paths(porcelain: str) -> list[str]:
    return [ln[3:] for ln in porcelain.splitlines() if ln.strip()]


def test_frozen_inputs_untouched() -> None:
    pins = {
        "evaluation/frozen_bars/RULES_LABEL.json":
            "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
        "evaluation/frozen_bars/RULES_GEOMETRY.json":
            "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json":
            "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
        "evaluation/counter_evidence_quality_benchmark.py":
            "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
        "evaluation/minimal_ret_ca_benchmark.py":
            "70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167",
        "evaluation/v68_item2_precondition_gate_v2.py":
            "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
        "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json":
            "c82387766e4ab08c007fb4139f05639591b9b4bc036e2ecc47c7d599884eb668",
    }
    for rel, want in pins.items():
        assert _sha(REPO / rel) == want, rel
    fp = _load(OUT / f"frozen_pins_{RESUMED}.json")
    assert fp["all_match"] is True and fp["n_pins"] == 26
    assert fp["evaluated_before_this_run_state_update"] is True
    # item-1 note, companion and item-3 falsification record untouched
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == NOTE_SHA
    assert _sha(REPO / "results/evaluation/bypass_clause_correction/40113448025.json") == COMPANION_SHA
    assert _sha(REPO / "results/evaluation/counter_authority_falsify_v68/68.json") == FALSIFIER_SHA
    # previous claim-bearing resume artifacts unchanged at snapshot HEAD
    assert _git("diff", "--name-only", SNAP_HEAD, "--",
                "results/evaluation/operational_resume_50413358031").strip() == ""
    assert _git("diff", "--name-only", SNAP_HEAD, "--",
                "reports/evaluation/OPERATIONAL_RESUME_50413358031_AUDIT_READY.md").strip() == ""


def test_prior_snapshot_verification_preserved() -> None:
    prior_v = _load(REPO / "results/evaluation/operational_resume_50413358031/verification_50413358031.json")
    assert prior_v["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert prior_v["produced_by_run_id"] == RESUMED
    assert prior_v["all_boolean_checks_pass"] is True
    prior_fc = _load(REPO / "results/evaluation/operational_resume_50413358031/final_checks_50415100084.json")
    assert prior_fc["state_final_sha256"] == SNAPSHOT_STATE_SHA
    assert _sha(REPO / "results/evaluation/operational_resume_50413358031/verification_50413358031.json") == \
        "58d6e2b3421aafd9212ea5533d1e0fdcf388b7b0bc291428f1b458008212d179"
    assert _sha(REPO / "results/evaluation/operational_resume_50413358031/final_checks_50415100084.json") == \
        "5a73008551e8f37e47819976fbce0d1771a381b5b4e171337568e46bd61438ff"
    assert _sha(REPO / "results/evaluation/operational_resume_50413358031/contract_test_50415100084.json") == \
        "4349054213d6b6bfcf41e694219f564190fae97b6f6493970246757e6a5c6e95"
    assert prior_fc["state_integrity_gate_final_verdict"] == "ALL_CHECKS_PASS"
