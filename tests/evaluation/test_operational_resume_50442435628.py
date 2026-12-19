#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50442435628.

Resumes the persisted producer snapshot of run 50441026324 (head
206e3013ff65c356041e2cd166be1163ec22fdf7, sitting on 52673305 via d78ffe6c) and
makes it audit-ready without re-deriving closed work.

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
RUN = "50442435628"
RESUMED = "50441026324"
SNAP_HEAD = "206e3013ff65c356041e2cd166be1163ec22fdf7"
SNAP_PARENT = "52673305e4725dfd748a32954ff7a6e61947912c"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api_recheck"
CAP_SELF = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
HYP_SHA = "f22ae3b97b5c4ef57450d47b8b6d6bf145e49d168243010e15ba83580b9169d7"
FRZ_SHA = "dfae1c23c71539ec4b4ce8770ec458b72afcc779c0adc3196143912ea70ce229"
ITEM1_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
SNAP_STATE_SHA = "37bc4452bdcc6cdd020f2b471867fcc7b2117b1ebd19b17b74ce47c103540861"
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
    assert frz["snapshot_commit"] == SNAP_HEAD
    assert frz["snapshot_delta_base"] == SNAP_PARENT
    assert frz["pins_all_match"] is True
    assert frz["snapshot_delta_path_count"] == 60
    assert frz["snapshot_delta_out_of_lane_paths"] == []
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert f"evaluation/freeze_{RUN}.py" in names
    assert not any("operational_resume_" in n for n in names)
    assert not any(f"{RUN}_recheck" in n for n in names)
    assert not any(n.startswith("reports/evaluation/") for n in names)


# ------------------------------------------------------------------ snapshot
def test_snapshot_delta_is_honestly_recorded() -> None:
    lines = _git("diff", "--name-status", SNAP_PARENT, SNAP_HEAD).splitlines()
    assert len(lines) == 60, len(lines)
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
    rec = _load(OUT / f"snapshot_analysis_{RUN}.json")
    assert rec["delta_path_count"] == 60
    assert rec["delta_by_status"] == {"A": 58, "M": 2}
    assert rec["out_of_lane_paths"] == []
    assert rec["frozen_bar_touch_paths"] == []
    assert rec["audit_scope_writes"] == []
    assert rec["base_files_deleted_at_snapshot"] == []
    assert rec["changed_are_only_state_twins"] is True
    assert rec["origin_team_branch_equals_local_head"] is True
    assert rec["all_present_at_base_unchanged"] is True
    assert rec["all_worktree_equals_snapshot"] is True
    st = rec["state"]
    assert st["keys_before"] == 347 and st["keys_after"] == 352
    assert st["keys_removed"] == [] and st["refs_removed"] == []
    assert st["evidence_refs_before"] == 2057
    assert st["evidence_refs_after"] == 2114
    assert st["additive"] is True
    assert st["twins_byte_identical"] is True
    assert st["state_sha256_at_snapshot"] == SNAP_STATE_SHA


def test_prior_reports_are_byte_unmodified() -> None:
    for rel, want in {
        "reports/evaluation/OPERATIONAL_RESUME_50439579123_AUDIT_READY.md":
            "b3a88cf8cd1c2a6dbfb60a4dac6fde5345326941084658590fd517009080c493",
        "reports/evaluation/OPERATIONAL_RESUME_50438642752_AUDIT_READY.md":
            "2b68e433fe41973a2b2813657112e464a487ca8f3f3e3ffd5258bb78d8aeb010",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
            ITEM1_SHA,
        "results/evaluation/counter_authority_falsify_v68/68.json": ITEM3_SHA,
        "results/evaluation/operational_resume_50438642752/final_checks_50439579123.json":
            "4016e2225191945918086e83fa7debf0b503817cf23ac25f0040bc088d5912f6",
        "results/evaluation/operational_resume_50439579123/final_checks_50441026324.json":
            "17ecaf2efb842eb2b4084727878edaeaf42d93de5f38d7831c11fcc0dde18b39",
    }.items():
        assert _sha(REPO / rel) == want, rel
        assert _sha(REPO / rel) == _sha_at(SNAP_HEAD, rel), rel


# ------------------------------------------------------------------ diagnosis
def test_diagnosis_is_audit_step5_and_snapshot_verified() -> None:
    d = _load(OUT / "diagnosis.json")
    assert d["resumed_run_id"] == RESUMED
    assert d["produced_by_run_id"] == RUN
    assert d["verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert d["run"]["conclusion"] == "failure"
    assert d["team_job_all_steps_success"] is True
    assert d["integrate_skipped"] is True
    assert d["resilience_success"] is True
    assert d["no_audit_branch_on_origin"] is True
    assert d["no_audit_gate_authored"] is True
    assert d["jobs"]["team"]["conclusion"] == "success"
    assert d["jobs"]["audit"]["conclusion"] == "failure"
    assert d["jobs"]["integrate"]["conclusion"] == "skipped"
    assert d["jobs"]["resilience"]["conclusion"] == "success"
    s5 = d["audit_step5"]
    assert s5["name"] == "Independent audit"
    assert s5["conclusion"] == "failure"
    assert s5["audit_steps_6_and_7_skipped"] is True
    msgs = " ".join(a.get("message", "") for a in s5["annotations"])
    assert "exit code 1" in msgs, msgs
    rc = d["root_cause_analysis_bounded"]
    assert rc["wrapper"]["generic_failure_branch_line"] == [248]
    assert rc["audit_step_command_refs"]["line_audit_agent"]
    assert rc["model_slot_at_run_time"]["audit_slot"]["selected_model"] == (
        "opencode/mimo-v2.6-flash-free")
    assert rc["observed_elapsed_seconds_step5"] == 16.0


def test_orchestration_captures_match_manifests() -> None:
    m = _load(CAP / "MANIFEST.json")
    assert m["produced_by_run_id"] == RUN
    assert m["resumed_snapshot_run_id"] == RESUMED
    assert m["source"] == "public_github_rest_api_unauthenticated_read_only"
    assert all(v == 200 for v in m["http_codes"].values())
    for f in ("run.json", "jobs.json", "annotations.json",
              "commit_51d306c.json", "model_health_at_freeze.json"):
        assert (CAP / f).is_file(), f
    run = _load(CAP / "run.json")
    assert run["id"] == int(RESUMED) and run["conclusion"] == "failure"
    jobs = {j["name"]: j for j in _load(CAP / "jobs.json")["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    ann = _load(CAP / "annotations.json")
    assert any("exit code 1" in (a.get("message") or "") for a in ann)
    c51 = _load(CAP / "commit_51d306c.json")
    assert c51["sha"].startswith("51d306ca4b52c6d8ea1200c306cfb33e44e487ac")
    ms = _load(CAP_SELF / "MANIFEST.json")
    assert ms["produced_by_run_id"] == RUN
    assert (CAP_SELF / "run_at_capture.json").is_file()
    # the snapshot's own self-capture directory is preserved byte-exact
    for f in ("MANIFEST.json", "run_at_capture.json"):
        rel = f"results/evaluation/orchestration/{RESUMED}_github_api/{f}"
        assert _sha(REPO / rel) == _sha_at(SNAP_HEAD, rel), rel


def test_preserved_snapshot_verification_is_green() -> None:
    v = _load(OUT / f"preserved_snapshot_verification_{RUN}.json")
    assert v["verification_only"] is True
    assert v["measurement_rerun"] is False
    assert v["all_pass"] is True
    assert v["n_checks"] == 8 and v["n_failed"] == 0
    assert v["failed_checks"] == []
    by_id = {c["id"]: c["ok"] for c in v["checks"]}
    for cid in ("snapshot_is_origin_team_branch_head",
                "snapshot_delta_paths_preserved_in_worktree",
                "snapshot_verification_36_green",
                "snapshot_final_checks_36_green",
                "snapshot_claim_bearing_artifacts_byte_identical",
                "snapshot_diagnosis_and_delta_claims",
                "snapshot_report_carries_key_claims",
                "snapshot_item2_recheck_preserved"):
        assert by_id[cid] is True, cid
    f = _load(REPO / ("results/evaluation/operational_resume_50439579123/"
                      f"final_checks_{RESUMED}.json"))
    assert f["all_pass"] is True and f["n_checks"] == 36 and f["n_failed"] == 0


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
    assert st["owner_decision_required"] is False
    assert st["accepted_run_id"] == 40258497460


def test_state_update_is_additive_and_preserves_prior_blocks() -> None:
    old = json.loads(subprocess.run(
        ["git", "show", f"{SNAP_HEAD}:state/evaluation.json"], cwd=REPO,
        capture_output=True, text=True).stdout)
    st = _load(REPO / "state/evaluation.json")
    assert [k for k in old if k not in st] == []
    old_refs = set(old["evidence_refs"])
    new_refs = set(st["evidence_refs"])
    assert old_refs <= new_refs, "a prior evidence_ref was removed"
    assert st["evidence_refs_added_count_50422558661"] == 6
    assert len(st["evidence_refs_added_by_50422558661"]) == 7
    assert "operational_resume_50439579123" in st
    assert "operational_resume_50438642752" in st
    assert "operational_resume_50437017118" in st
    assert st[f"evidence_refs_added_count_{RUN}"] == len(
        st[f"evidence_refs_added_by_{RUN}"])
    assert set(st[f"evidence_refs_added_by_{RUN}"]) <= new_refs


def test_resume_block_posture_is_fully_closed() -> None:
    st = _load(REPO / "state/evaluation.json")
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["producing_run_id"] == int(RUN)
    assert blk["resumed_run_id"] == RESUMED
    assert blk["resumed_snapshot_commit"] == SNAP_HEAD
    assert blk["diagnosis_verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert blk["gate_verdict"] == "NOT_YET_DISCRIMINATING"
    assert blk["precondition_checks"] == {"P1": True, "P2": False, "P3": False}
    assert blk["direction_version"] == 68
    assert blk["cycle_status"] == "COMPLETE"
    assert blk["continue_recommended"] is False
    assert blk["accepted_run_id"] == 40258497460
    assert blk["no_serve_verdict_issued"] is True
    assert blk["no_frozen_bar_touched"] is True
    assert blk["no_audit_gate_authored"] is True
    assert blk["audit_step5_failure"] is True
    assert blk["team_success"] is True
    assert blk["integrate_skipped"] is True
    assert blk["resilience_success"] is True
    for flag in ("ready_for_owner_session", "machine_gate_ready",
                 "human_gate_ready", "owner_decision_required",
                 "packet_admitted", "serve_verdict_issued"):
        assert blk["posture"][flag] is False, flag


# ------------------------------------------------------------------ ordered items
def test_ordered_items_and_frozen_pins() -> None:
    i1 = _load(OUT / f"item1_claim_reverification_{RUN}.json")
    assert i1["verdict"] == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
    assert i1["all_checks_ok"] is True
    assert all(c["ok"] for c in i1["checks"])
    assert i1["no_edit_of_correction_report"] is True
    assert _sha(REPO / "reports/evaluation/"
                "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == ITEM1_SHA
    i2 = _load(OUT / f"item2_claim_recheck_{RUN}.json")
    assert i2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert i2["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert i2["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert i2["identical_verdict_and_preconditions"] is True
    assert i2["conditional_remeasure_executed"] is False
    assert i2["falsifier_rerun"] is False
    assert i2["universal_174k_benchmark_rerun"] is False
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i3["byte_stable"] is True and i3["observed_sha256"] == ITEM3_SHA
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    assert i4["triggered"] is False
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i5["status"] == "NO_REDERIVATION"
    assert i5["forbidden_rederivation_paths"] == []
    fp = _load(OUT / f"frozen_pins_{RUN}.json")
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
    assert RESUMED in txt
    assert RUN in txt
    assert "36/36" in txt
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
    repro = w_pre[f"snapshot_{RESUMED}_step9_reproduction"]
    assert repro["verdict"] == "PASS"
    assert repro["out_of_scope_paths"] == []
    assert repro["delta_path_count"] == 60


def test_reused_shim_is_green_and_counts_match() -> None:
    assert not (OUT / f"test_shim_{RUN}.json").exists()
    for phase in ("post", "final"):
        s = _load(OUT / f"test_shim_{RUN}_{phase}.json")
        assert s["verdict"] == "SHIM_PASS", phase
        assert s["n_passed"] == 13 and s["n_failed"] == 0, phase
    cmp_ = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    assert cmp_[f"this_run_{RUN}"]["n_passed"] == 13
    assert cmp_[f"predecessor_{RESUMED}"]["n_passed"] == 13


def test_item2_gate_wrapper_records_an_unmodified_instrument() -> None:
    w = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert w["instrument_unmodified"] is True
    assert w["instrument_sha256"] == (
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")
    assert w["identical_verdict_and_preconditions"] is True
    assert w["verdict"] == "NOT_YET_DISCRIMINATING"
    assert w["out"] == (
        f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert (REPO / w["out"]).is_file()
    assert _sha(REPO / w["out"]) == w["out_sha256"]
    assert w["conditional_remeasure_executed"] is False
    assert w["falsifier_rerun"] is False
    assert w["synthetic_standin"] is False
    assert w["universal_174k_benchmark_rerun"] is False
    assert w["frozen_bar_moved"] is False
    assert w["frozen_edit"] is False
    assert w["serve_verdict_issued"] is False


def test_prior_deliverable_records_are_preserved_green() -> None:
    # prior preserved 21/21 verification of 50437017118 and the current
    # snapshot's 36/36 verification/final_checks of 50439579123 stay green
    v21 = _load(REPO / ("results/evaluation/operational_resume_50433486525/"
                        "verification_50437017118.json"))
    f21 = _load(REPO / ("results/evaluation/operational_resume_50433486525/"
                        "final_checks_50437017118.json"))
    assert v21["all_pass"] is True and v21["n_checks"] == 21
    assert v21["n_failed"] == 0 and all(c["ok"] for c in v21["checks"])
    assert f21["all_pass"] is True and f21["n_checks"] == 21
    assert f21["n_failed"] == 0 and f21["failed_checks"] == []
    v36 = _load(REPO / ("results/evaluation/operational_resume_50439579123/"
                        f"verification_{RESUMED}.json"))
    f36 = _load(REPO / ("results/evaluation/operational_resume_50439579123/"
                        f"final_checks_{RESUMED}.json"))
    assert v36["all_pass"] is True and v36["n_checks"] == 36
    assert v36["n_failed"] == 0
    assert f36["all_pass"] is True and f36["n_checks"] == 36
    assert f36["n_failed"] == 0 and f36["failed_checks"] == []
    assert _sha(REPO / ("results/evaluation/operational_resume_50439579123/"
                        f"final_checks_{RESUMED}.json")) == _sha_at(
        SNAP_HEAD, "results/evaluation/operational_resume_50439579123/"
                   f"final_checks_{RESUMED}.json")
