#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50429163967.

Resumes the persisted producer snapshot of run 50424126605 (head
3dc59e06515ddb2f13d59971d4590e41006c76ed, parent
73742b32d529f1108685e81a44975d45c64a3128, prior resume parent
ea1c2c7fcb1a84143d617151234b4b2663da8857) and makes it audit-ready without
re-deriving closed work.

Runs under the documented no-pytest runner (plain functions with asserts, no
fixtures). Executed after the freeze, the state repair and the verification
artifacts exist.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50429163967"
RESUMED = "50424126605"
SNAP_HEAD = "3dc59e06515ddb2f13d59971d4590e41006c76ed"
SNAP_PARENT = "73742b32d529f1108685e81a44975d45c64a3128"
PRIOR_PARENT = "ea1c2c7fcb1a84143d617151234b4b2663da8857"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
HYP_SHA = "06b403a1c0f3418c767cf481b0cc3a01cb3fbbb5118bf848d35c7731ed604b5a"
FRZ_SHA = "19122118e8286401d9d2f5d64eda2b75bd831986ccbb817086094633ffacf345"
ITEM1_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FROZEN = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
}
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/",
                  "state/evaluation.json")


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
    # snapshot_parent_2 carries a disclosed reference-sha typo in the frozen
    # record; the FREEZE_AMENDMENT_V1 corrects it additively and the freeze pair
    # itself is never rewritten (asserted below and by the amendment test).
    amend = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_AMENDMENT_V1.json")
    assert frz["snapshot_parent_2"] == amend["defect"]["as_frozen"]
    assert amend["defect"]["corrected"] == PRIOR_PARENT
    assert frz["expected_pin_mismatches"] == {}
    assert frz["snapshot_delta_path_count"] == 7
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert "evaluation/freeze_50429163967.py" in names
    # nothing claim-bearing may have been committed with the freeze
    assert not any("operational_resume_50424126605/" in n for n in names)
    assert not any("50429163967_recheck" in n for n in names)
    assert not any(n.startswith("reports/evaluation/") for n in names)


def test_freeze_amendment_discloses_the_reference_sha_typo() -> None:
    p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_AMENDMENT_V1.json"
    assert p.is_file()
    a = _load(p)
    assert a["amends"].endswith(f"{RUN}_FREEZE_V1.json")
    assert a["defect"]["as_frozen"] != a["defect"]["corrected"]
    assert a["defect"]["corrected"] == PRIOR_PARENT
    assert a["frozen_records_left_byte_unmodified"] == [
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"]
    # the amendment must not have rewritten the freeze pair
    assert _sha(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json") == FRZ_SHA


# ------------------------------------------------------------------ snapshot
def test_snapshot_delta_is_lane_scoped_and_additive() -> None:
    lines = _git("diff", "--name-status", SNAP_PARENT, SNAP_HEAD).splitlines()
    assert len(lines) == 7, lines
    for line in lines:
        status, _, path = line.partition("\t")
        assert status[0] in "AM", line
        assert path.startswith(ALLOW_PREFIXES), f"out of lane scope: {path}"
        assert not path.startswith("evaluation/frozen_bars/"), path
    rec = _load(OUT / f"snapshot_analysis_{RESUMED}.json")
    assert rec["delta_path_count"] == 7
    assert rec["delta_all_lane_scoped"] is True
    assert rec["delta_touches_frozen_bars"] is False
    assert rec["restore_claim_50415100084_report_byte_exact_vs_ea1c2c7f"] is True
    assert rec["state_twins_byte_identical_in_snapshot"] is True
    assert rec["state_pre_repair"]["missing_evidence_refs_count"] == 0


def test_prior_report_is_byte_unmodified() -> None:
    prior = "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md"
    assert _sha(REPO / prior) == _sha_at(SNAP_HEAD, prior)
    txt = (REPO / prior).read_text(encoding="utf-8")
    assert "`None`" in txt, "prior report no longer shows the defect being corrected"
    assert "NAMED CORRECTION" not in txt, "prior report was edited"


# ------------------------------------------------------------------ diagnosis
def test_diagnosis_is_audit_leg_and_gate_free() -> None:
    d = _load(OUT / "diagnosis.json")
    assert d["resumed_run_id"] == RESUMED
    assert d["produced_by_run_id"] == RUN
    assert d["no_verdict_no_gate_no_promotion"] is True
    assert d["posture"]["gate"] is None
    assert d["posture"]["serve_verdict_issued"] is False
    assert d["posture"]["owner_decision_required"] is False
    assert d["posture"]["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert d["team_job_all_steps_success"] is True
    leg = d["audit_leg"]
    assert leg["step5_independent_audit"]["conclusion"] == "failure"
    assert leg["step5_duration_s"] == 16
    assert leg["step6_conclusion"] == "skipped"
    assert leg["gate_authored"] is False
    assert leg["audit_branch_pushed"] is False
    est = d["mechanism"]["established"]
    assert any("20/20" in e for e in est)
    inf = " ".join(d["mechanism"]["inferred_not_established"])
    assert "403" in inf or "logs" in inf
    c = d["census_24"]
    assert c["runs"] == 24
    assert c["team_success"] == 20
    assert c["audit_step5_failure"] == 20
    assert c["audit_step6_skipped"] == 20
    assert c["integrate_skipped"] == 24


def test_orchestration_capture_matches_the_manifest() -> None:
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
    cen = REPO / (f"results/evaluation/orchestration/"
                  f"core_lane_audit_leg_census_{RUN}/census24.json")
    assert cen.is_file()
    assert len(_load(cen)) == 24


# ------------------------------------------------------------------ state repair
def test_state_counter_twins_and_resolution() -> None:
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


def test_d_b_count_correction_keeps_the_list() -> None:
    st = _load(REPO / "state/evaluation.json")
    assert st["evidence_refs_added_count_50424126605"] == 6
    lst = st["evidence_refs_added_by_50424126605"]
    assert len(lst) == 7, "the historical list must be retained verbatim"
    corr = st["evidence_refs_added_count_50424126605_correction"]
    assert corr["value_before"] == 7 and corr["value_after"] == 6
    assert corr["corrected_by_run_id"] == int(RUN)
    assert "50417858952_recheck.json" in corr["why"]
    assert corr["frozen_artifact_touched"] is False


def test_resume_block_posture_is_fully_closed() -> None:
    st = _load(REPO / "state/evaluation.json")
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["producing_run_id"] == int(RUN)
    assert blk["resumed_run_id"] == RESUMED
    assert blk["gate_verdict"] == "NOT_YET_DISCRIMINATING"
    assert blk["precondition_checks"] == {"P1": True, "P2": False, "P3": False}
    assert blk["direction_version"] == 68
    assert blk["cycle_status"] == "COMPLETE"
    assert blk["continue_recommended"] is False
    for flag in ("ready_for_owner_session", "machine_gate_ready",
                 "human_gate_ready", "owner_decision_required", "packet_admitted"):
        assert blk["posture"][flag] is False, flag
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
def test_report_carries_the_named_correction_and_no_gate() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    assert rep.is_file()
    txt = rep.read_text(encoding="utf-8")
    assert "NAMED CORRECTION OF RECORD" in txt
    for want in FROZEN.values():
        assert want in txt, "corrected pin sha missing from the report"
    assert "`None`" in txt, "the corrected defect must be quoted, not hidden"
    assert "NOT_YET_DISCRIMINATING" in txt
    assert "PENDING_INDEPENDENT_AUDIT" in txt
    assert "Posture flags all FALSE" in txt
    # the report must not claim a gate or a serve verdict
    low = txt.lower()
    assert "gate=pass" not in low
    assert "serve verdict issued" not in low.replace("no serve verdict issued", "")


# ------------------------------------------------------------------ verification
def test_verification_battery_is_all_green_post_repair() -> None:
    nested_pre = _load(OUT / f"nested_evidence_refs_{RESUMED}_pre.json")
    assert nested_pre["ok"] is False and nested_pre["n_missing"] == 0
    nested_post = _load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    assert nested_post["ok"] is True and nested_post["n_missing"] == 0
    nested_fin = _load(OUT / f"nested_evidence_refs_{RESUMED}_final.json")
    assert nested_fin["ok"] is True and nested_fin["n_missing"] == 0
    g_pre = _load(OUT / f"state_integrity_gate_{RUN}_pre.json")
    assert g_pre["verdict"] == "AT_LEAST_ONE_CHECK_FAILED"
    assert all("evidence_refs_n_matches" in c for c in g_pre["failed_checks"])
    for phase in ("post", "final"):
        g = _load(OUT / f"state_integrity_gate_{RUN}_{phase}.json")
        assert g["verdict"] == "ALL_CHECKS_PASS" and g["n_failed"] == 0, phase
    for phase in ("pre", "post", "final"):
        v = _load(OUT / f"state_validation_{RUN}_{phase}.json")
        assert v["passed"] is True and v["state_twins_byte_identical"] is True, phase
        w = _load(OUT / f"write_scope_{RUN}_{phase}.json")
        assert w["verdict"] == "PASS" and w["out_of_scope_paths"] == [], phase
        assert w["gate_file_authored"] is False, phase


def test_reused_shim_negative_preserved_and_positive_restored() -> None:
    pre = _load(OUT / f"test_shim_{RUN}.json")
    assert pre["verdict"] == "SHIM_FAIL"
    assert pre["n_failed"] == 1 and pre["n_passed"] == 12
    fails = [c for r in pre["results"] for c in r.get("cases", [])
             if c.get("status") == "FAIL"]
    assert fails and "evidence_refs_n_matches" in fails[0]["error"]
    post = _load(OUT / f"test_shim_{RUN}_post.json")
    assert post["verdict"] == "SHIM_PASS"
    assert post["n_passed"] == 13 and post["n_failed"] == 0
    cmp_ = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    assert cmp_["this_run_50429163967"]["n_passed"] == 13
    assert cmp_["pre_repair_shim"]["verdict"] == "SHIM_FAIL"


def test_item2_gate_wrapper_records_an_unmodified_instrument() -> None:
    w = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert w["instrument_unmodified"] is True
    assert w["instrument_sha256"] == \
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca"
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


def test_final_state_update_is_additive_and_twinned() -> None:
    assert (OUT / f"state_update_{RUN}_post.json").is_file()
    p = OUT / f"state_update_{RUN}_final.json"
    assert p.is_file()
    rec = _load(p)
    assert rec["twins_byte_identical"] is True
    assert rec["state_sha256"] == rec["twin_sha256"]
    assert rec["frozen_artifact_touched"] is False
    assert rec["posture_flags_changed"] is False
    assert rec["evidence_refs_n_after"] == rec["evidence_refs_len_before"] + \
        rec["n_refs_added_this_phase"]
    st = _load(REPO / "state/evaluation.json")
    assert st["evidence_refs_n"] == rec["evidence_refs_n_after"]
