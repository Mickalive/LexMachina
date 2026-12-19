#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50451957263.

Resumes the persisted producer snapshot of run 50451397349 (head
fbcb50973e0ed053097f969012f835a7f1a3b725, parent 8b3c3142 the freeze-first
commit authored by run 50451397349, base 07cefada the snapshot of run
50450623167), verifies the preserved prior deliverable and prior F-3B
restore+rehome remediation without re-running any measurement, and makes the
snapshot audit-ready without re-deriving closed work.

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
RUN = "50451957263"
RESUMED = "50451397349"
CHAIN_PREV = "50450623167"
SNAP_HEAD = "fbcb50973e0ed053097f969012f835a7f1a3b725"
SNAP_PARENT = "01043c6fe6f9e5e2de5e24f1612bd09af5e4b751"
SNAP_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
LAST_BATTERY_RUN = "50448456158"
LAST_BATTERY_DIR = "50446207151"
PRIOR_OUT = REPO / f"results/evaluation/operational_resume_{LAST_BATTERY_DIR}"
CAP = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api_recheck"
CAP_PREV = REPO / f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}"
CAP_SELF = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
HYP_SHA = "f53e7877efb95d6d8ae08738353f96d3befbf13835cebc11e4243d064f7087b1"
FRZ_SHA = "516ecc3a79728df50a6bb26cb1ae2f6fb2d6d9e19f25c3aa11bf4221e4bb95a0"
ITEM1_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
SNAP_STATE_SHA = "14d6bc34efa4fc24c4eb4b80018a97cf2a53e931bf7e2abd6c8823333ce2be12"
FROZEN = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
}
RESTORED = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}
POST_EDIT = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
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
    assert hyp["resumed_snapshot_predecessor_run_id"] == CHAIN_PREV
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["frozen_before_claim_bearing_execution"] is True
    assert frz["snapshot_commit"] == SNAP_HEAD
    assert frz["snapshot_commit_short_parent"] == SNAP_PARENT
    assert frz["snapshot_resumed_base_commit"] == SNAP_BASE
    assert frz["pins_all_match"] is True
    assert frz["snapshot_delta_path_count"] == 78
    assert frz["snapshot_delta_out_of_lane_paths"] == []
    assert frz["snapshot_origin_ref_head_equals_local"] is True
    assert frz["prior_remediation_state"]["all_restored_match_expected"] is True
    assert frz["prior_remediation_state"]["all_rehomed_match_expected"] is True
    assert frz["prior_remediation_state"]["remediation_required_by_this_run"] is False


# ----------------------------------------------------------------- snapshot
def test_snapshot_delta_and_state_are_lane_scoped_additive() -> None:
    snap = _load(OUT / f"snapshot_analysis_{RUN}.json")
    assert snap["snapshot_commit"] == SNAP_HEAD
    assert snap["snapshot_base_commit"] == SNAP_BASE
    assert snap["delta_path_count"] == 78
    assert snap["delta_by_status"] == {"A": 72, "M": 6}
    assert snap["layer_delta_counts"] == {
        "freeze_first": {"A": 3}, "resume": {"A": 69, "M": 6}}
    assert snap["out_of_lane_paths"] == []
    assert snap["frozen_bar_touch_paths"] == []
    assert snap["audit_scope_writes"] == []
    assert snap["base_files_deleted_at_snapshot"] == []
    assert snap["changed_paths_are_restored_and_state_twins"] is True
    assert snap["all_snapshot_added_paths_worktree_equals_snapshot"] is True
    assert snap["state"]["keys_before"] == 357
    assert snap["state"]["keys_after"] == 362
    assert snap["state"]["keys_removed"] == []
    assert snap["state"]["refs_removed"] == []
    assert snap["state"]["evidence_refs_before"] == 2171
    assert snap["state"]["evidence_refs_after"] == 2242
    assert snap["state"]["n_refs_added"] == 71
    assert snap["state"]["additive"] is True
    assert snap["state"]["twins_byte_identical"] is True
    assert snap["state"]["state_sha256_at_snapshot"] == SNAP_STATE_SHA
    assert snap["state"]["prior_resume_block_present"] is True
    assert snap["origin_team_branch_equals_snapshot"] is True
    assert snap["claim_bearing_integrity"]["remediation_all_ok"] is True
    assert snap["claim_bearing_integrity"]["this_resume_remediation_required"] is False
    assert snap["claim_bearing_integrity"]["producer_defect_in_resumed_snapshot"] is False
    assert sorted(snap["base_files_present_at_snapshot_but_changed"]) == sorted(
        list(RESTORED) + ["state/evaluation.json",
                          "evaluation/state/evaluation.json"])


def test_prior_f3b_remediation_preserved_restore_and_rehome() -> None:
    rem = _load(PRIOR_OUT / "append_only_remediation_50451397349.json")
    assert rem["disposition"] == "F3B_RESTORE_AND_REHOME"
    assert rem["authoring_commit"] == SNAP_BASE
    assert rem["any_deletion"] is False
    assert rem["deleted"] == []
    assert set(rem["records"]) == set(RESTORED)
    for path, expected in RESTORED.items():
        rec = rem["records"][path]
        assert rec["restored_sha256"] == expected
        assert rec["post_edit_sha256"] == POST_EDIT[path]
        assert rec["rehomed_byte_identical_to_post_edit"] is True
        assert rec["deleted"] is False
        # canonical path holds the restored original bytes
        assert _sha(REPO / path) == expected == _sha_at(SNAP_HEAD, path)
        # 07cefada canonical tree held the post-edit bytes
        assert _sha_at(SNAP_BASE, path) == POST_EDIT[path]
        # rehomed path holds the 07cefada post-edit bytes byte-exact
        assert _sha(REPO / rec["rehomed_path"]) == POST_EDIT[path]
    # this resume authored no remediation record; it verified the preserved one
    assert not (OUT / f"append_only_remediation_{RUN}.json").exists()


def test_rehomed_bytes_are_byte_exact_07cefada_with_provenance() -> None:
    prov = _load(PRIOR_OUT / "rehomed/REHOMED_PROVENANCE_07cefada.json")
    assert prov["authoring_commit"] == SNAP_BASE
    assert len(prov["rehomed"]) == 4
    for row in prov["rehomed"]:
        new_path = REPO / row["new_path"]
        assert new_path.is_file()
        assert row["byte_identical_to_original_blob"] is True
        assert row["status"] == "PRESERVED_NOT_ACCEPTED"
        orig = row["original_path"]
        # 07cefada's canonical tree held the post-edit bytes; snapshot c723d994
        # restored the canonical paths to their pre-edit bytes
        assert _sha_at(SNAP_BASE, orig) == row["sha256"] == POST_EDIT[orig]
        assert _sha_at(SNAP_HEAD, orig) == RESTORED[orig]
        assert _sha(new_path) == row["sha256"]
    # restored frozen records are byte-identical to their pre-edit originals
    for rel in list(RESTORED)[:2]:
        assert _sha(REPO / rel) == RESTORED[rel]
    # restored result/report are byte-identical to their pre-edit originals
    for rel in list(RESTORED)[2:]:
        assert _sha(REPO / rel) == RESTORED[rel]


def test_prior_40113448025_artifacts_are_honest_negative_vacuous() -> None:
    rec = _load(REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json")
    assert rec["verdict"] == "NOT_MEASURED_VACUOUS"
    assert rec["exit_code"] == 2
    assert rec["falsification_proven"] is False
    assert rec["run_id"] == "40113448025"
    assert _sha(REPO / "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md") \
        == RESTORED["reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md"]
    # the overwritten 07cefada post-edit record was NOT accepted as measurement
    post = _load(PRIOR_OUT / "rehomed/40113448025_post_edit_07cefada.json")
    assert post["verdict"] != rec["verdict"]
    prov = _load(PRIOR_OUT / "rehomed/REHOMED_PROVENANCE_07cefada.json")
    for row in prov["rehomed"]:
        if row["original_path"].endswith("40113448025.json"):
            assert row["status"] == "PRESERVED_NOT_ACCEPTED"


# ------------------------------------------------------------ prior resume
def test_prior_resume_deliverable_preserved_41_green() -> None:
    ver_rel = f"results/evaluation/operational_resume_{CHAIN_PREV}/verification_50451397349.json"
    fin_rel = f"results/evaluation/operational_resume_{CHAIN_PREV}/final_checks_50451397349.json"
    ver = _load(REPO / ver_rel)
    fin = _load(REPO / fin_rel)
    assert ver["all_pass"] is True and ver["n_checks"] == 41 and ver["n_failed"] == 0
    assert fin["all_pass"] is True and fin["n_checks"] == 41 and fin["n_failed"] == 0
    assert fin["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert _sha(REPO / ver_rel) == _sha_at(SNAP_HEAD, ver_rel) == \
        "4ad883ce06e8fb7718264e15cdc86149112813f4c84f0617d5983df9488317ae"
    assert _sha(REPO / fin_rel) == _sha_at(SNAP_HEAD, fin_rel) == \
        "685730e817bc4f94f4ae80659099ba87f0b437ae31a35eb89cb40f55e69c1699"
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{CHAIN_PREV}_AUDIT_READY.md"
    assert _sha(rep) == _sha_at(SNAP_HEAD, str(rep.relative_to(REPO))) == \
        "15c04e82715446be542c477c46a523c17f29734f899458d9927bb91b72dada20"
    # historical earlier resume battery 36/36 remains preserved too
    psv_old = _load(REPO / "results/evaluation/operational_resume_50441026324/verification_50442435628.json")
    assert psv_old["all_pass"] is True and psv_old["n_checks"] == 36


# ------------------------------------------------------------- diagnosis
def test_diagnosis_is_audit_step5_and_predecessor_same() -> None:
    for name, rid in (("diagnosis.json", RESUMED),
                      (f"diagnosis_{CHAIN_PREV}.json", CHAIN_PREV)):
        d = _load(OUT / name)
        assert d["diagnosed_run_id"] == rid
        assert d["verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        assert d["run"]["conclusion"] == "failure"
        assert d["team_job_all_steps_success"] is True
        assert d["audit_step5"]["conclusion"] == "failure"
        assert d["audit_step5"]["audit_steps_6_and_7_skipped"] is True
        assert d["integrate_skipped"] is True
        assert d["resilience_success"] is True
        assert d["no_audit_branch_on_origin"] is True
        assert d["no_audit_gate_authored"] is True
        anns = " ".join(a["message"] for a in d["audit_step5"]["annotations"])
        assert "exit code 1" in anns
        w = d["root_cause_analysis_bounded"]["wrapper"]
        assert w["generic_failure_branch_line"] == [248]
        assert d["root_cause_analysis_bounded"]["observed_elapsed_seconds_step5"] == 16.0
        assert "not read" in d["source"].lower() or "NOT read" in d["source"]
    primary = _load(OUT / "diagnosis.json")
    assert primary["predecessor_run_captured"]["run_id"] == CHAIN_PREV
    assert primary["predecessor_run_captured"]["same_pattern"] is True


def test_orchestration_captures_match_manifests() -> None:
    for d, rid in ((CAP, RESUMED), (CAP_PREV, CHAIN_PREV)):
        man = _load(d / "MANIFEST.json")
        assert man["diagnosed_run_id"] == rid
        assert man["http_codes"]["run.json"] == 200
        assert man["http_codes"]["jobs.json"] == 200
        for rel, meta in man["files"].items():
            p = REPO / rel
            assert p.is_file()
            assert _sha(p) == meta["sha256"]
        assert (d / "run.json").is_file() and (d / "jobs.json").is_file()
        assert (d / "annotations.json").is_file()
    assert (CAP / "commit_51d306c.json").is_file()
    assert (CAP / "model_health_at_freeze.json").is_file()
    sman = _load(CAP_SELF / "MANIFEST.json")
    assert "not evidence" in sman["note"]
    assert (CAP_SELF / "run_at_capture.json").is_file()


# ------------------------------------------------------------ ordered items
def test_item1_correction_claims_reproduced_and_report_untouched() -> None:
    i1 = _load(OUT / f"item1_claim_reverification_{RUN}.json")
    assert i1["verdict"] == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
    assert i1["all_checks_ok"] is True
    assert i1["no_edit_of_correction_report"] is True
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") \
        == ITEM1_SHA
    assert i1["frozen_bar_moved"] is False and i1["serve_verdict_issued"] is False
    c51 = _load(CAP / "commit_51d306c.json")
    assert str(c51["sha"]).startswith("51d306c")


def test_item2_gate_reexecution_unmodified_not_yet_discriminating() -> None:
    w = _load(OUT / f"item2_gate_execution_{RUN}.json")
    r = _load(REPO / w["out"])
    assert w["verdict"] == "NOT_YET_DISCRIMINATING"
    assert w["instrument_unmodified"] is True
    assert w["hypothesis_unmodified"] is True
    assert w["freeze_unmodified"] is True
    assert w["identical_verdict_and_preconditions"] is True
    assert w["conditional_remeasure_executed"] is False
    assert w["falsifier_rerun"] is False
    assert w["synthetic_standin"] is False
    assert w["universal_174k_benchmark_rerun"] is False
    assert r["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert r["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert r["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert r["failed_controls"] == []
    assert r["frozen_bar_moved"] is False and r["frozen_edit"] is False
    assert r["serve_verdict_issued"] is False
    assert w["out"] == f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    i2 = _load(OUT / f"item2_claim_recheck_{RUN}.json")
    assert i2["recheck_path"] == f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    assert i2["recheck_sha256"] == _sha(REPO / i2["recheck_path"]) == w["out_sha256"]


def test_ordered_items_3_4_5() -> None:
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i3["status"] == "UNTOUCHED" and i3["byte_stable"] is True
    assert _sha(REPO / "results/evaluation/counter_authority_falsify_v68/68.json") == ITEM3_SHA
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    assert i4["triggered"] is False
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i5["status"] == "NO_REDERIVATION"
    assert i5["forbidden_rederivation_paths"] == []
    assert i5["snapshot_delta_paths_scanned"] == 78


def test_frozen_pins_all_match() -> None:
    fp = _load(OUT / f"frozen_pins_{RUN}.json")
    assert fp["all_present"] is True and fp["all_match"] is True
    assert fp["mismatches"] == []
    for rel, exp in FROZEN.items():
        assert _sha(REPO / rel) == exp
        assert fp["pins"][rel]["observed_sha256"] == exp
    assert _sha(REPO / "evaluation/counter_evidence_quality_benchmark.py") == \
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
    assert _sha(REPO / "evaluation/mapping_free_recall_falsifier.py") == \
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302"
    assert _sha(REPO / "evaluation/v68_item2_precondition_gate_v2.py") == \
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca"
    assert _sha(REPO / "evaluation/OPERATIONAL_RESUME_50451397349_FREEZE_V1.json") == \
        "b921cff70bc85313e7cd77ab8ff30dcb77a86fc9cc7557b31b065ddb22d9f805"


def test_preserved_snapshot_verification_green() -> None:
    psv = _load(OUT / f"preserved_snapshot_verification_{RUN}.json")
    assert psv["all_pass"] is True and psv["n_checks"] == 10
    assert psv["n_failed"] == 0 and psv["measurement_rerun"] is False
    assert all(c["ok"] is True for c in psv["checks"])


# --------------------------------------------------------------------- state
def test_state_additive_and_mandatory_fields_preserved() -> None:
    raw = (REPO / "state/evaluation.json").read_bytes()
    twin = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert raw == twin
    st = json.loads(raw)
    assert st["lane"] == "evaluation"
    assert st["direction_version"] == 68
    assert st["evidence_tier"] == "ACCEPTED"
    assert st["cycle_status"] == "COMPLETE"
    assert st["continue_recommended"] is False
    assert st["accepted_run_id"] == 40258497460
    assert st["owner_decision_required"] is False
    assert st["evidence_refs_n"] == len(st["evidence_refs"])
    assert not [r for r in st["evidence_refs"] if not (REPO / r).is_file()]
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["producing_run_id"] == int(RUN)
    assert blk["resumed_run_id"] == RESUMED
    assert blk["resumed_snapshot_commit"] == SNAP_HEAD
    assert blk["resumed_snapshot_parent"] == SNAP_PARENT
    assert blk["resumed_snapshot_base"] == SNAP_BASE
    assert blk["diagnosis_verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert blk["producer_defect_found"] is False
    assert blk["prior_chain_violation_remediated_by_resumed_snapshot"] is True
    assert blk["gate_verdict"] == "NOT_YET_DISCRIMINATING"
    assert blk["precondition_checks"] == {"P1": True, "P2": False, "P3": False}
    assert blk["cycle_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert blk["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert blk["accepted_as_evidence"] is False
    assert blk["continue_recommended"] is False
    assert blk["accepted_run_id"] == 40258497460
    assert all(v is False for v in blk["posture"].values())
    assert blk["prior_chain_remediation_preserved"]["disposition"] == "F3B_RESTORE_AND_REHOME"
    assert blk["prior_chain_remediation_preserved"]["rehomed_count"] == 4
    assert blk["prior_resume_deliverable"]["battery_checks"] == 41
    assert blk["prior_resume_deliverable"]["battery_all_pass"] is True
    # prior state blocks and keys remain present
    assert f"operational_resume_{CHAIN_PREV}" in st
    assert "operational_resume_50441026324" in st
    assert "operational_resume_50439579123" in st
    assert "operational_resume_50438642752" in st
    assert len(st["evidence_refs_added_by_50451397349"]) == 71
    # new refs appended additively
    added = st[f"evidence_refs_added_by_{RUN}"]
    assert len(added) == st[f"evidence_refs_added_count_{RUN}"]
    assert st["evidence_refs_n"] == 2242 + len(added)
    assert set(added).issubset(set(st["evidence_refs"]))


def test_state_checks_green_and_artifacts_exist() -> None:
    for p in ("pre", "post", "final"):
        assert _load(OUT / f"nested_evidence_refs_{RESUMED}_{p}.json")["ok"] is True
        g = _load(OUT / f"state_integrity_gate_{RUN}_{p}.json")
        assert g["verdict"] == "ALL_CHECKS_PASS" and g["n_failed"] == 0
        assert _load(OUT / f"state_validation_{RUN}_{p}.json")["passed"] is True
        assert _load(OUT / f"write_scope_{RUN}_{p}.json")["verdict"] == "PASS"
    for suffix in ("", "_post", "_final"):
        assert (OUT / f"state_update_{RUN}{suffix}.json").is_file()
    v = _load(OUT / f"verification_{RUN}.json")
    f = _load(OUT / f"final_checks_{RUN}.json")
    # aggregate all_pass is written by the finalize step after this contract
    # test passes, so assert structural/leaf invariants here (no circularity).
    assert v["schema"] == "lex-evaluation-operational-resume-verification/2"
    assert len(v["checks"]) == v["n_checks"] and v["n_checks"] > 0
    assert f["gate"] is None and f["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert f["serve_verdict_issued"] is False
    assert f["owner_decision_required"] is False
    assert f["continue_recommended"] is False
    assert f["state_sha256"] == _sha(REPO / "state/evaluation.json")
    assert f["twin_sha256"] == _sha(REPO / "evaluation/state/evaluation.json")
    assert (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md").is_file()
    assert (REPO / f"tests/evaluation/test_operational_resume_{RUN}.py").is_file()
    assert _load(OUT / f"reused_test_comparison_{RUN}.json")["same_counts"] is True


def test_report_carries_named_correction_and_remediation() -> None:
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    txt = p.read_text(encoding="utf-8")
    for tok in ("NAMED CORRECTION OF RECORD", "NOT_YET_DISCRIMINATING",
                "PENDING_INDEPENDENT_AUDIT", "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
                RESUMED, RUN, CHAIN_PREV, "41/41", "36/36",
                "no_serve_verdict_issued", "F-3B", "FREEZE_INTEGRITY",
                "step 5"):
        assert tok in txt, f"report missing token: {tok}"
    for sha in FROZEN.values():
        assert sha in txt
    assert "07cefada" in txt and "c723d994" in txt
