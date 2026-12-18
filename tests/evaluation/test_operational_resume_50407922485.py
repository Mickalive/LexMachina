#!/usr/bin/env python3
"""Contract test for evaluation run 50407922485 (OPERATIONAL_RESUME).

Resumes the persisted producer snapshot of run 50406971436 (head
098b3bc64f24d180974faaec272ecc7a7bb9991f, parent
cc21969245b7fb55910228909ff833c3ffb4e597).  Executed AFTER this run's
remediation, state update and post-validation; validates the freeze-first pair,
the snapshot verification and scratch-run relocation/restoration, the observed
orchestration failure, the v68 item dispositions, the additive state update,
the reused test counts, the report, and the auditor/control-plane invariants.

Runs under the documented no-pytest runner: plain functions with asserts, no
pytest-only constructs.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50407922485"
RESUMED = "50406971436"
SNAP_HEAD = "098b3bc64f24d180974faaec272ecc7a7bb9991f"
SNAP_PARENT = "cc21969245b7fb55910228909ff833c3ffb4e597"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
ORCH_ROOT = REPO / "results/evaluation/orchestration"
SCRATCH = REPO / f"results/evaluation/_scratch_namespaced/{RESUMED}"
STATE_BEFORE_SHA = "7a502c2e118e23f4ca95cbd0807db50cff0c5a7c21bd208c386ac7c5875c7cf4"
PRE_REWRITE_REPORT_SHA = "e914ccab381e8a3b4f7d0ae0803157d074732311211fdfd6278404b668ace294"
OVERRUN_REPORT_SHA = "7501554a619e5b3c724b2bfbcddc69af4d8ea8e1dcedc13e7e921b778df309d5"
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")
SCRATCH_SHAS = {
    "test_local.json":
        "fdaa50c8760f3ff5844f4ca87626398117f10ffa34c1a26077d28f99717d2727",
    "test_local_leg1_served_baseline.json":
        "00a1553a9da9bd0e4b3e37100d36dd624eb410d41f9b888f0008698fe3c8a5a4",
    "test_local_leg2_hostile_geometry.json":
        "c0554920cfd257369e04f77db0be91a582794050fa29000379e93257cff2d947",
}


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def test_freeze_pair_exists_and_is_pre_execution() -> None:
    hyp_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    frz_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    assert hyp_p.is_file() and frz_p.is_file()
    hyp = _load(hyp_p)
    frz = _load(frz_p)
    assert hyp["run_id"] == RUN and hyp["resumed_run_id"] == RESUMED
    assert hyp["resumed_snapshot_head"] == SNAP_HEAD
    assert hyp["resumed_snapshot_parent"] == SNAP_PARENT
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["run_id"] == RUN and frz["resumed_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAP_HEAD
    assert frz["snapshot_parent"] == SNAP_PARENT
    assert frz["no_claiming_execution_yet"] is True
    pins = frz["pins_frozen_before_execution"]
    assert len(pins) == 21
    assert frz["hypothesis_file"] == (
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    # freeze commit carried the freeze pair and captures, no claim-bearing
    # operational-resume record
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert not any(n.startswith("results/evaluation/operational_resume_")
                   for n in names), "claim record committed with freeze"
    assert not any("50407922485_recheck" in n for n in names)
    # pins match except the four remediated scratch paths and state twins,
    # which are verified separately
    remediated = set(SCRATCH_SHAS) | {
        "results/evaluation/minimal_ret_ca_benchmark/" + k for k in SCRATCH_SHAS}
    remediated |= {"reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md",
                   "state/evaluation.json", "evaluation/state/evaluation.json"}
    for rel, want in pins.items():
        if rel in remediated:
            continue
        p = Path(rel.split(":", 1)[1]) if rel.startswith("mount:") else REPO / rel
        assert _sha(p) == want, rel


def test_snapshot_verification_and_scratch_relocation() -> None:
    v = _load(OUT / f"verification_{RUN}.json")
    assert v["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert v["all_boolean_checks_pass"] is True
    assert v["failed_boolean_checks"] == []
    assert len(v["checks"]) == 41
    snap = v["snapshot"]
    assert snap["snapshot_head"] == SNAP_HEAD
    assert snap["snapshot_parent"] == SNAP_PARENT
    assert snap["snapshot_head_parent_matches"] is True
    assert snap["origin_team_ref_matches_head"] is True
    assert snap["origin_audit_ref_present"] is False
    assert snap["state_twin_identical_at_snapshot"] is True
    assert snap["state_sha256_at_snapshot"] == STATE_BEFORE_SHA
    delta = {d["path"]: d for d in snap["delta"]}
    assert len(delta) == 4
    assert delta["reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md"]["sha256"] == OVERRUN_REPORT_SHA
    for name, sha in SCRATCH_SHAS.items():
        rel = f"results/evaluation/minimal_ret_ca_benchmark/{name}"
        assert delta[rel]["sha256"] == sha
    # scratch JSONs left the claim-bearing tree, preserved byte-exact
    for name, sha in SCRATCH_SHAS.items():
        assert not (REPO / f"results/evaluation/minimal_ret_ca_benchmark/{name}").exists()
        assert _sha(SCRATCH / name) == sha
    # overwritten historical report restored byte-exact to parent bytes
    rep = REPO / "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md"
    assert _sha(rep) == PRE_REWRITE_REPORT_SHA
    assert rep.read_bytes() == subprocess.run(
        ["git", "show", f"{SNAP_PARENT}:reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md"],
        cwd=REPO, capture_output=True).stdout
    assert _sha(SCRATCH / "RETRIEVAL_CA_BENCHMARK_test_local.md") == OVERRUN_REPORT_SHA
    rel = _load(SCRATCH / "RELOCATION_RECORD.json")
    assert rel["preserved_byte_exact"] is True
    assert rel["originals_deleted"] is False
    assert rel["frozen_edits"] is False
    assert len(rel["items"]) == 4
    assert all(i["byte_identical"] for i in rel["items"])
    # inherited documentation discrepancy disclosed, instrument not edited
    s = v["scratch_run_analysis"]
    assert s["run_id_in_record"] == "test_local"
    assert s["is_github_run_id"] is False
    assert s["generated_inside_team_step6_window"] is True
    assert s["verdict"] == "BENCHMARK_VALID_NO_FALSIFICATION"
    assert s["falsification_proven"] is True
    assert s["matches_frozen_served_packet_dir"] is True
    assert "38839347028" in s["served_packet_dir_recorded"]
    assert s["all_bundle_shas_match_expected"] is True
    disc = s["inherited_instrument_documentation_discrepancy"]
    assert disc["docstring_claims_packet_of_record"] == "39319405429"
    assert disc["actual_packet_id"] == "38839347028"


def test_orchestration_diagnosis() -> None:
    d = _load(OUT / f"diagnosis_{RESUMED}.json")
    assert d["H1"]["holds"] is True
    assert d["H2"]["holds"] is True
    o = d["H1"]["observed"]
    team = o["team_job"]
    assert team["id"] == 155523586090
    assert team["conclusion"] == "success"
    assert team["all_main_steps_success"] is True
    assert team["step6_run_lane_cycle_duration_s"] == 256
    assert team["step7_validate_active_mvp_producer_state"] == "success"
    assert team["step9_enforce_lane_write_scope"] == "success"
    assert team["step10_persist_team_snapshot"] == "success"
    audit = o["audit_job"]
    assert audit["id"] == 155526142677
    assert audit["conclusion"] == "failure"
    assert audit["step5_independent_audit"]["conclusion"] == "failure"
    assert audit["step5_independent_audit"]["duration_s"] == 15
    assert audit["step6_enforce_audit_scope_and_read_gate"] == "skipped"
    assert audit["step7_persist_audit_snapshot"] == "skipped"
    assert audit["annotations"] == ["Process completed with exit code 1."]
    assert audit["team_job_annotations"] == []
    assert audit["job_log_endpoint_http_status"] == 403
    assert o["integrate_job"]["conclusion"] == "skipped"
    assert o["resilience_job"]["conclusion"] == "success"
    assert o["resumed_run"]["id"] == 50406971436
    assert o["resumed_run"]["run_number"] == 36847
    assert o["resumed_run"]["conclusion"] == "failure"
    assert "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5" in d["failure_classes"]
    assert "SCRATCH_RUN_CONTAMINATION_IN_PRODUCER_SNAPSHOT" in d["failure_classes"]
    assert "INFERRED" in d["mechanism_confidence"]
    assert d["verdict"] == "NO_VERDICT_NO_GATE_NO_PROMOTION"


def test_v68_item_dispositions() -> None:
    i1 = _load(OUT / f"item1_claim_recheck_{RESUMED}.json")
    assert i1["status"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert all(i1["checks"].values())
    assert i1["note"]["sha256"] == (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d")
    assert i1["companion"]["sha256"] == (
        "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086")
    assert i1["companion"]["verdict"] == "CORRECTION_NOT_CONFIRMED"
    assert i1["companion"]["failed_claims"] == [
        "CC6_accepted_code_path_file_line", "CC7_51d306c_diff_provenance"]
    assert i1["companion"]["measurement_unchanged"] is True
    assert i1["companion"]["falsifier_reexecuted"] is False
    assert i1["falsifier_reexecuted"] is False
    assert i1["read_only_restatement_cc3_cc4"]["bundle_sha256_matches_recorded"] is True
    assert i1["read_only_restatement_cc3_cc4"]["matches_companion_CC4"] is True
    assert i1["read_only_restatement_cc3_cc4"]["span_n_selected_observed"] == 0
    assert i1["read_only_restatement_cc3_cc4"]["span_abstention_reasons_observed"] == {
        "pivot_absent": 1}

    i2 = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert i2["exit_code"] == 0
    assert i2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i2["preconditions"] == {
        "P1_rejection_incumbent_leg_landed": True,
        "P2_full_flagship_family_regenerated": False,
        "P3_packet_of_record_non_vacuous": False,
    }
    assert i2["all_controls_hold"] is True
    assert i2["failed_controls"] == []
    assert i2["conditional_remeasure_executed"] is False
    assert i2["falsifier_reexecuted_in_output"] is False
    assert i2["d2_path_scope_probe_reexecuted_in_output"] is False
    assert i2["universal_174k_benchmark_rerun_in_output"] is False
    gate = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gate["exit_code"] == 0
    assert gate["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert gate["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert gate["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    rel16 = gate["set_relation_REQUIREMENT_16"]["per_role"]["server/served"]
    assert rel16["frozen"] == 4 and rel16["post_repair"] == 3 and rel16["deficit"] == 1
    assert all(v["holds"] is True for v in gate["controls"].values())
    assert gate["failed_controls"] == []
    assert gate["frozen_edit"] is False
    assert gate["serve_verdict_issued"] is False

    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i3["status"] == "ITEM3_RECORD_UNTOUCHED"
    assert i3["byte_exact"] is True
    assert i3["sha256"] == (
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e")
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    assert i4["status"] == "ITEM4_REPORT_ONLY"
    assert i4["triggered"] is False
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i5["status"] == "ITEM5_HONOURED"
    assert all(i5[k] is False for k in (
        "conditional_item2_remeasure_executed", "standing_falsifier_reexecuted",
        "d2_path_scope_probe_reexecuted", "universal_174k_benchmark_rerun",
        "frozen_bar_rubric_threshold_or_verdict_contract_edited",
        "same_question_successor_cycle_run", "gate_authored"))


def test_state_update_additive_and_validations() -> None:
    u = _load(OUT / f"state_update_{RUN}.json")
    assert u["keys_removed"] == []
    assert u["refs_removed"] == []
    assert u["state_before_sha256"] == STATE_BEFORE_SHA
    assert u["evidence_refs_before"] == 1604
    assert u["evidence_refs_added"] == 37
    assert u["evidence_refs_after"] == 1641
    assert u["keys_before"] == 294
    assert u["keys_after"] == 298
    assert u["evidence_refs_n_matches_len"] is True
    assert u["twins_byte_identical"] is True
    assert u["twin_sha256"] == u["state_after_sha256"]
    assert set(u["existing_keys_modified"]) == {
        "evidence_refs", "evidence_refs_n", "next_recommendation",
        "operational_resume_history"}
    assert set(u["keys_added"]) == {
        f"evidence_refs_added_by_{RUN}", f"evidence_refs_added_count_{RUN}",
        f"network_calls_this_resume_kind_{RUN}", f"operational_resume_{RUN}"}
    s = _load(REPO / "state/evaluation.json")
    assert _sha(REPO / "state/evaluation.json") == _sha(
        REPO / "evaluation/state/evaluation.json")
    assert _sha(REPO / "state/evaluation.json") == u["state_after_sha256"]
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert s["accepted_run_id"] == 40258497460
    assert s["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert s["continue_recommended"] is False
    for k in ("human_gate_ready", "machine_gate_ready", "owner_decision_required",
              "packet_admitted", "ready_for_owner_session"):
        assert s[k] is False, k
    assert s["evidence_refs_n"] == len(s["evidence_refs"]) == 1641
    missing = [r for r in s["evidence_refs"] if not (REPO / r).is_file()]
    assert missing == [], missing
    e = s[f"operational_resume_{RUN}"]
    assert e["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert e["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert e["deliverables"]["item2"] == "NOT_YET_DISCRIMINATING"
    assert e["v68_item2_recheck"] == (
        "results/evaluation/v68_item2_precondition_gate/50407922485_recheck.json")
    assert e["deliverables"]["conditional_remeasure_executed"] is False
    assert all(v is False for v in e["posture"].values())
    assert s["operational_resume_history"][-1]["run_id"] == RUN
    assert s["next_recommendation"].endswith(
        "posture flags false, owner_decision_required false.")

    post = _load(OUT / f"state_validation_{RUN}_post.json")
    assert post["passed"] is True and post["exit_code"] == 0
    assert post["state_twins_byte_identical"] is True
    assert post["state_sha256"] == u["state_after_sha256"]
    nested = _load(OUT / f"nested_evidence_refs_{RUN}_post.json")
    assert nested["verdict"] == "ALL_RESOLVE"
    assert nested["top_level"]["n_unresolved"] == 0
    assert nested["nested"]["n_unresolved"] == 0
    ig = _load(OUT / f"state_integrity_gate_{RUN}_post.json")
    assert ig["verdict"] == "ALL_CHECKS_PASS"
    assert ig["exit_code"] == 0 and ig["n_failed"] == 0
    for phase in ("post", "final"):
        ws = _load(OUT / f"write_scope_{RUN}_{phase}.json")
        assert ws["verdict"] == "PASS", phase
        assert ws["out_of_scope_paths"] == []
        assert ws["forbidden_prefix_violations"] == []


def test_reused_tests_and_rest_capture_manifest() -> None:
    reused = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert reused["pytest_available_in_image"] is False
    assert reused["counts_match_prior_resume_50403325012"] is True
    assert reused["totals"] == {
        "files": 3, "passed": 13, "failed": 0, "skipped": 0, "unsupported": 15}
    assert reused["negative_results_preserved"] is True
    shim = _load(ORCH_ROOT / f"{RUN}_pytest_shim.json")
    assert shim["verdict"] == "SHIM_PASS"
    assert shim["n_passed"] == 13 and shim["n_failed"] == 0
    assert shim["n_unsupported"] == 15 and shim["n_skipped"] == 0
    man = _load(ORCH / "MANIFEST.json")
    assert man["run_id"] == RUN and man["resumed_run_id"] == RESUMED
    for name, sha in man["files"].items():
        p = ORCH / name
        assert p.is_file(), name
        assert _sha(p) == sha, name
    logs = _load(ORCH / "logs_probe_audit_155526142677.json")
    assert logs["_http_status"] == 403
    refs = (ORCH / f"remote_refs_{RESUMED}.txt").read_text(encoding="utf-8")
    assert f"{SNAP_HEAD}\trefs/heads/cycle/core/evaluation/{RESUMED}/team" in refs
    assert f"/{RESUMED}/audit" not in refs


def test_report_and_auditor_namespace_untouched() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    text = rep.read_text(encoding="utf-8")
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in text
    assert "human_gate_ready=false" in text.lower()
    assert "no gate is authored" in text.lower() or "no gate authored" in text.lower()
    changed = set()
    for ln in _git("status", "--porcelain", "-uall").splitlines():
        if ln.strip():
            changed.add(ln[3:])
    for ln in _git("diff", "--name-only", SNAP_HEAD, "HEAD").splitlines():
        if ln.strip():
            changed.add(ln.strip())
    assert not [p for p in changed if p.startswith(("reports/audit/", "results/audit/"))]
    assert not [p for p in changed if p.startswith(".github/")]
    out_scope = [p for p in changed if not p.startswith(ALLOW_PREFIXES)]
    assert out_scope == [], out_scope
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
