#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50439579123.

Resumes the persisted producer snapshot of run 50438642752 (head
cf93415551312c927df78bd5406d1b12cad70fba, parent
bf00525bb925522bf7286d1c0d51a01b81ee6da9, prior battery parent
8ec7ff447308be612fc172c8506c1cc68e7feaf6) and makes it audit-ready without
re-deriving closed work.

Runs under the documented no-pytest runner (plain functions with asserts, no
fixtures). Executed after the freeze, diagnosis, captures, battery and report
exist.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50439579123"
RESUMED = "50438642752"
PRIOR = "50437017118"
SNAP_HEAD = "cf93415551312c927df78bd5406d1b12cad70fba"
SNAP_PARENT = "bf00525bb925522bf7286d1c0d51a01b81ee6da9"
PRIOR_PARENT = "8ec7ff447308be612fc172c8506c1cc68e7feaf6"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
CAP_PRIOR = REPO / f"results/evaluation/orchestration/{PRIOR}_github_api"
HYP_SHA = "482d1cc7b144036a7ae1f38843f5dcf87db5738942feeabd488af8e07838fcb6"
FRZ_SHA = "e0ec7ded95ae6eeea2e4876ed1277b5ffead5cff576f4343b5b15fed7ef1177b"
ITEM1_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
SNAP_STATE_SHA = "ffb6aaac11b1c468a698d6b8486b84c751fc4b73e63cf9a64e0b92568a359f19"
FROZEN = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
}


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def _sha_at(commit: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


# ------------------------------------------------------------------ freeze
def test_freeze_pair_is_pre_execution_and_byte_stable() -> None:
    hyp_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    frz_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    assert hyp_p.is_file() and frz_p.is_file()
    assert _sha(hyp_p) == HYP_SHA, "hypothesis mutated after freeze"
    assert _sha(frz_p) == FRZ_SHA, "freeze record mutated after freeze"
    hyp = _load(hyp_p)
    frz = _load(frz_p)
    assert hyp["produced_by_run_id"] == RUN
    assert hyp["resumed_snapshot_run_id"] == RESUMED
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["frozen_before_claim_bearing_execution"] is True
    assert frz["no_claim_bearing_execution_before_this_record"] is True
    assert frz["snapshot_commit"] == SNAP_HEAD
    assert frz["snapshot_parent"] == SNAP_PARENT
    assert frz["snapshot_parent_2"] == PRIOR_PARENT
    assert not (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_AMENDMENT_V1.json").exists()
    assert frz["expected_pin_mismatches"] == {}
    assert frz["snapshot_delta_path_count"] == 7
    assert frz["snapshot_delta_out_of_lane_paths"] == []
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert f"evaluation/freeze_{RUN}.py" in names
    # nothing claim-bearing may have been committed with the freeze
    assert not any("operational_resume_" in n for n in names)
    assert not any(f"{RUN}_recheck" in n for n in names)
    assert not any(n.startswith("reports/evaluation/") for n in names)


# ------------------------------------------------------------------ snapshot
def test_snapshot_delta_is_honestly_recorded() -> None:
    lines = _git("diff", "--name-status", SNAP_PARENT, SNAP_HEAD).splitlines()
    assert len(lines) == 7, lines
    out_of_lane = []
    for line in lines:
        status, _, path = line.partition("\t")
        assert status[0] in "AM", line
        assert not path.startswith("evaluation/frozen_bars/"), path
        if not (path.startswith(("evaluation/", "tests/evaluation/",
                                 "results/evaluation/", "reports/evaluation/",
                                 "data/evaluation/"))
                or path == "state/evaluation.json"):
            out_of_lane.append(path)
    assert out_of_lane == [], out_of_lane
    rec = _load(OUT / f"snapshot_analysis_{RESUMED}.json")
    assert rec["delta_path_count"] == 7
    assert rec["delta_all_lane_scoped"] is True
    assert rec["delta_out_of_lane_paths"] == []
    assert rec["delta_touches_frozen_bars"] is False
    assert rec["claim_bearing_byte_stability_all_hold"] is True
    assert rec["state_twins_byte_identical_in_snapshot"] is True
    assert rec["state_sha256_at_snapshot"] == SNAP_STATE_SHA
    assert rec["state_delta_analysis"]["keys_before"] == 340
    assert rec["state_delta_analysis"]["keys_after"] == 343
    assert rec["state_delta_analysis"]["evidence_refs_n_before"] == 1992
    assert rec["state_delta_analysis"]["evidence_refs_n_after"] == 1997
    assert rec["state_delta_analysis"]["state_change_is_additive"] is True
    assert rec["state_health_at_snapshot"]["missing_evidence_refs_count"] == 0
    assert rec["state_health_at_snapshot"]["n_counter_matches_len"] is True


def test_prior_reports_are_byte_unmodified() -> None:
    for rel, want in {
        "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md":
            "241e999b68213ffb32ff832d0257711a250e069d8c11d2234f458989db849941",
        "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md":
            "fd06cb60124de8acaf95202c57b10f75bf9a6b45aaba05969977cfe105e647f4",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
            ITEM1_SHA,
        "results/evaluation/counter_authority_falsify_v68/68.json": ITEM3_SHA,
        "results/evaluation/operational_resume_50433486525/verification_50437017118.json":
            "7d7f3d021674bdb5df09e39c4251fdd2030feda57eeb8e6855bc718ddee963c7",
        "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json":
            "3669f20eef94f190b9d22f7e4381fd9b689be1f08afbc41a920896a58b1fbc1f",
    }.items():
        assert _sha(REPO / rel) == want, rel
        assert _sha(REPO / rel) == _sha_at(SNAP_HEAD, rel), rel


# ------------------------------------------------------------------ diagnosis
def test_diagnosis_is_audit_step5_and_prior_deliverable_verified() -> None:
    d = _load(OUT / "diagnosis.json")
    assert d["resumed_run_id"] == RESUMED
    assert d["produced_by_run_id"] == RUN
    assert d["no_verdict_no_gate_no_promotion"] is True
    assert d["posture"]["gate"] is None
    assert d["posture"]["serve_verdict_issued"] is False
    assert d["posture"]["owner_decision_required"] is False
    assert d["posture"]["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert d["run"]["conclusion"] == "failure"
    assert d["team_job_steps"]["Run lane cycle"] == "success"
    assert d["team_job_steps"]["Validate active MVP producer state"] == "success"
    assert d["team_job_steps"]["Enforce lane write scope"] == "success"
    assert d["team_job_steps"]["Persist team snapshot"] == "success"
    assert d["audit_job_steps"]["Independent audit"] == "failure"
    assert d["audit_job_steps"]["Enforce audit scope and read gate"] == "skipped"
    assert d["audit_job_steps"]["Persist audit snapshot"] == "skipped"
    leg = d["failure_leg"]
    assert leg["step"] == "5 Independent audit"
    assert leg["conclusion"] == "failure"
    assert leg["team_job"] == "success"
    assert leg["audit_job"] == "failure"
    assert leg["integrate_job"] == "skipped"
    assert leg["resilience_job"] == "success"
    assert leg["step6_enforce_audit_scope"] == "skipped"
    assert leg["step7_persist_audit_snapshot"] == "skipped"
    assert leg["gate_authored"] is False
    assert leg["audit_branch_pushed"] is False
    assert leg["origin_team_branch_exists"] is True
    assert leg["origin_team_branch_matches_snapshot"] is True
    assert leg["origin_audit_branch_exists"] is False
    msgs = " ".join(a.get("message", "") for a in leg["audit_job_annotations"])
    assert "exit code 1" in msgs, msgs
    est = " ".join(d["mechanism"]["established"])
    assert "50438642752" in est and "exit code 1" in est
    inf = " ".join(d["mechanism"]["inferred_not_established"])
    assert "403" in inf or "logs" in inf
    assert "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE" in d["mechanism"]["verdict"]

    pv = d["prior_run_50437017118_verification"]
    assert pv["all_snapshot_claims_match_capture"] is True
    assert pv["snapshot_verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert all(v for v in pv["snapshot_claims_match_capture"].values()
               if isinstance(v, bool))
    c = d["census_inherited"]
    assert c["runs"] == 24
    assert c["team_success"] == 20
    assert c["audit_step5_fast_fail_when_team_success"] == 20
    assert c["integrate_skipped"] == 24


def test_orchestration_captures_match_manifests() -> None:
    m = _load(CAP / "MANIFEST.json")
    assert m["run_id"] == int(RESUMED)
    assert m["produced_by_run_id"] == int(RUN)
    assert m["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in m["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    assert (CAP / "jobs.json").is_file()
    assert (CAP / "annotations.json").is_file()
    assert (CAP / "run.json").is_file()

    mp = _load(CAP_PRIOR / "MANIFEST.json")
    assert mp["run_id"] == int(PRIOR)
    assert mp["produced_by_run_id"] == int(RUN)
    assert mp["run"]["conclusion"] == "failure"
    jobs_p = {j["name"]: j for j in mp["jobs"]}
    assert jobs_p["team"]["conclusion"] == "success"
    assert jobs_p["audit"]["conclusion"] == "failure"
    assert jobs_p["integrate"]["conclusion"] == "skipped"
    assert jobs_p["resilience"]["conclusion"] == "success"
    assert (CAP_PRIOR / "jobs.json").is_file()
    assert (CAP_PRIOR / "annotations.json").is_file()

    cen = REPO / (f"results/evaluation/orchestration/"
                  f"core_lane_audit_leg_census_{RUN}/census24.json")
    src = REPO / ("results/evaluation/orchestration/"
                  "core_lane_audit_leg_census_50433486525/census24.json")
    assert cen.is_file() and len(_load(cen)) == 24
    assert _sha(cen) == _sha(src) == (
        "f604eb6ccd2a33952fda9e84ed7cad0daf89441209d6246d59b854ee373a7cb9")


def test_preserved_snapshot_verification_is_green() -> None:
    v = _load(OUT / f"preserved_snapshot_verification_{RUN}.json")
    assert v["verification_only"] is True
    assert v["measurement_rerun"] is False
    assert v["all_pass"] is True
    assert v["n_checks"] == 10 and v["n_failed"] == 0
    assert v["failed_checks"] == []
    by_id = {c["id"]: c["ok"] for c in v["checks"]}
    assert by_id["preserved_pack_index_16_all_match"] is True
    assert by_id["preserved_verification_21_green"] is True
    assert by_id["preserved_final_checks_21_green"] is True
    assert by_id["preserved_verification_posture_closed"] is True
    assert by_id["historical_inconsistency_preserved_byte_exact"] is True
    hist = _load(REPO / ("results/evaluation/operational_resume_50433486525/"
                         "resume_50437017118_summary.json"))
    assert hist["no_serve_verdict_issued"] is False


# ------------------------------------------------------------------ state
def test_state_twins_and_resolution() -> None:
    raw = (REPO / "state/evaluation.json").read_bytes()
    twin = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert raw == twin, "state twins diverged"
    st = json.loads(raw)
    refs = st["evidence_refs"]
    assert st["evidence_refs_n"] == len(refs)
    missing = [r for r in refs if not (REPO / r).is_file()]
    assert missing == [], missing[:5]
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert st["continue_recommended"] is False
    assert st["accepted_run_id"] == 40258497460


def test_d_b_count_correction_keeps_the_list() -> None:
    st = _load(REPO / "state/evaluation.json")
    assert st["evidence_refs_added_count_50422558661"] == 6
    assert len(st["evidence_refs_added_by_50422558661"]) == 7
    corr = st["evidence_refs_added_count_50422558661_correction"]
    assert corr["value_before"] == 7 and corr["value_after"] == 6
    assert corr["corrected_by_run_id"] == 50424126605
    assert corr["frozen_artifact_touched"] is False
    assert st[f"evidence_refs_added_count_{RUN}"] == len(
        st[f"evidence_refs_added_by_{RUN}"])
    assert "operational_resume_50437017118" in st


def test_resume_block_posture_is_fully_closed() -> None:
    st = _load(REPO / "state/evaluation.json")
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["producing_run_id"] == int(RUN)
    assert blk["resumed_run_id"] == RESUMED
    assert blk["diagnosis_verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert blk["gate_verdict"] == "NOT_YET_DISCRIMINATING"
    assert blk["precondition_checks"] == {"P1": True, "P2": False, "P3": False}
    assert blk["direction_version"] == 68
    assert blk["cycle_status"] == "COMPLETE"
    assert blk["continue_recommended"] is False
    assert blk["no_serve_verdict_issued"] is True
    assert blk["no_frozen_bar_touched"] is True
    for flag in ("ready_for_owner_session", "machine_gate_ready",
                 "human_gate_ready", "owner_decision_required",
                 "packet_admitted", "serve_verdict_issued"):
        assert blk["posture"][flag] is False, flag
    assert st["owner_decision_required"] is False
    assert st[f"evidence_refs_added_count_{RUN}"] >= 1


# ------------------------------------------------------------------ ordered items
def test_ordered_items_and_frozen_pins() -> None:
    i1 = _load(OUT / f"item1_claim_recheck_{RUN}.json")
    assert i1["byte_stable"] is True and i1["observed_sha256"] == ITEM1_SHA
    i2 = _load(OUT / f"item2_claim_recheck_{RUN}.json")
    assert i2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert i2["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert i2["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert i2["conditional_remeasure_executed"] is False
    assert i2["falsifier_rerun"] is False
    assert i2["universal_174k_benchmark_rerun"] is False
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i3["byte_stable"] is True and i3["observed_sha256"] == ITEM3_SHA
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    assert i4["triggered"] is False and i4["status"].startswith("NOT_TRIGGERED")
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i5["status"] == "NO_REDERIVATION" and i5["forbidden_rederivation_paths"] == []
    fp = _load(OUT / f"frozen_pins_{RESUMED}.json")
    assert fp["all_present"] is True and fp["all_match"] is True
    assert fp["frozen_edit"] is False
    for rel, want in FROZEN.items():
        assert _sha(REPO / rel) == want, rel


# ------------------------------------------------------------------ report claims
def test_report_carries_correction_and_no_gate() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    assert rep.is_file()
    txt = rep.read_text(encoding="utf-8")
    assert "NAMED CORRECTION OF RECORD" in txt
    for want in FROZEN.values():
        assert want in txt, "frozen pin sha missing from the report"
    assert "NOT_YET_DISCRIMINATING" in txt
    assert "PENDING_INDEPENDENT_AUDIT" in txt
    assert "posture flags false" in txt.lower()
    assert "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE" in txt
    assert "step 5" in txt.lower()
    assert "no serve verdict issued" in txt.lower()
    assert "no_serve_verdict_issued" in txt
    assert "50437017118" in txt
    assert "21/21" in txt
    low = txt.lower()
    assert "gate=pass" not in low
    assert "serve verdict issued" not in low.replace("no serve verdict issued", "")


# ------------------------------------------------------------------ verification
def test_verification_battery_is_all_green() -> None:
    nested_pre = _load(OUT / f"nested_evidence_refs_{RESUMED}_pre.json")
    assert nested_pre["ok"] is True and nested_pre["n_missing"] == 0
    nested_post = _load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    assert nested_post["ok"] is True and nested_post["n_missing"] == 0
    nested_fin = _load(OUT / f"nested_evidence_refs_{RESUMED}_final.json")
    assert nested_fin["ok"] is True and nested_fin["n_missing"] == 0
    g_pre = _load(OUT / f"state_integrity_gate_{RUN}_pre.json")
    assert g_pre["verdict"] == "ALL_CHECKS_PASS" and g_pre["n_failed"] == 0
    for phase in ("post", "final"):
        g = _load(OUT / f"state_integrity_gate_{RUN}_{phase}.json")
        assert g["verdict"] == "ALL_CHECKS_PASS" and g["n_failed"] == 0, phase
    for phase in ("pre", "post", "final"):
        v = _load(OUT / f"state_validation_{RUN}_{phase}.json")
        assert v["passed"] is True and v["state_twins_byte_identical"] is True, phase
        w = _load(OUT / f"write_scope_{RUN}_{phase}.json")
        assert w["verdict"] == "PASS" and w["out_of_scope_paths"] == [], phase
        assert w["gate_file_authored"] is False, phase
    w_pre = _load(OUT / f"write_scope_{RUN}_pre.json")
    repro = w_pre["snapshot_50438642752_step9_reproduction"]
    assert repro["verdict"] == "PASS"
    assert repro["out_of_scope_paths"] == []
    assert repro["delta_path_count"] == 7


def test_reused_shim_is_green_and_counts_match() -> None:
    assert not (OUT / f"test_shim_{RUN}.json").exists()
    for phase in ("post", "final"):
        s = _load(OUT / f"test_shim_{RUN}_{phase}.json")
        assert s["verdict"] == "SHIM_PASS", phase
        assert s["n_passed"] == 13 and s["n_failed"] == 0, phase
    cmp_ = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    assert cmp_[f"this_run_{RUN}"]["n_passed"] == 13
    assert cmp_[f"predecessor_50433486525"]["n_passed"] == 13


def test_item2_gate_wrapper_records_an_unmodified_instrument() -> None:
    w = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert w["instrument_unmodified"] is True
    assert w["instrument_sha256"] == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")
    assert w["identical_verdict_and_preconditions"] is True
    assert w["conditional_remeasure_executed"] is False
    assert w["falsifier_rerun"] is False
    assert w["synthetic_standin"] is False
    assert w["universal_174k_benchmark_rerun"] is False
    assert w["frozen_bar_moved"] is False
    assert w["frozen_edit"] is False
    assert w["serve_verdict_issued"] is False
    out = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert out["verdict"] == "NOT_YET_DISCRIMINATING"


def test_state_update_post_is_additive_and_twinned() -> None:
    p = OUT / f"state_update_{RUN}_post.json"
    assert p.is_file()
    rec = _load(p)
    assert rec["twins_byte_identical"] is True
    assert rec["state_sha256"] == rec["twin_sha256"]
    assert rec["frozen_artifact_touched"] is False
    assert rec["posture_flags_changed"] is False
    assert rec["evidence_refs_n_after"] == rec["evidence_refs_len_before"] + \
        rec["n_refs_added_this_phase"]
    st = _load(REPO / "state/evaluation.json")
    assert st["evidence_refs_n"] >= rec["evidence_refs_n_after"]
