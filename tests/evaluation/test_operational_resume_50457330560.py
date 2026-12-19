#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50457330560.

Resumes the persisted producer snapshot of run 50456253190 (head
4d6fea8c500f4418f99b9cb3ca6d1a849df28df1, parent 0e28d8f2 the persisted
snapshot of run 50451957263, base fbcb5097 the persisted snapshot of run
50451397349, chain base ad18aed3 last completed battery 50448456158), verifies
the preserved bytes and inherited verification claims without re-running any
measurement, and closes inherited evidence_refs omissions additively.

Runs under the documented no-pytest runner (plain functions with asserts).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50457330560"
RESUMED = "50456253190"
CHAIN_PREV = "50451957263"
SNAP_HEAD = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAP_PARENT = "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a"
SNAP_BASE = "fbcb50973e0ed053097f969012f835a7f1a3b725"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP_PREV = REPO / f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}"
CAP_SELF = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
HYP_SHA = "0c8f90b03c23ad4a6ceecfa4cb0057591bb3b63ae7b201a04409774c9932960b"
FRZ_SHA = "da57f0ad87be1adae5b4a6242423cb9fbac84d73f8f71df871e3b6c7aa56a679"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
V68_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FALSIFIER_SHA = "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f"
SNAP_REPORT_SHA = "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc"
SNAP_JSON_SHA = "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911"
SNAP_STATE_SHA = "efc2b795b140d396060f8364be62d0e8559d3798ffa3f8351e60863ad1d24f52"
GATE_SHA = "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6"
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
FROZEN_BARS = {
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
    assert _sha(hyp_p) == HYP_SHA
    assert _sha(frz_p) == FRZ_SHA
    frz = _load(frz_p)
    assert frz["frozen_before_claim_bearing_verification"] is True
    assert frz["snapshot_commit"] == SNAP_HEAD
    assert frz["snapshot_commit_short_parent"] == SNAP_PARENT
    assert frz["snapshot_resumed_base_commit"] == SNAP_BASE
    assert frz["pins_all_match"] is True
    assert frz["snapshot_delta_path_count"] == 72
    assert frz["snapshot_delta_out_of_lane_paths"] == []
    assert frz["snapshot_origin_ref_head_equals_local"] is True
    assert frz["prior_remediation_state"]["all_restored_match_expected"] is True
    assert frz["prior_remediation_state"]["all_rehomed_match_expected"] is True
    assert frz["prior_remediation_state"]["remediation_required_by_this_run"] is False


# ------------------------------------------------------------ preservation
def test_snapshot_preserved_16_checks_green() -> None:
    psv = _load(OUT / f"preserved_snapshot_verification_{RUN}.json")
    assert psv["all_pass"] is True and psv["n_checks"] == 16
    assert psv["n_failed"] == 0 and psv["failed_checks"] == []
    assert psv["measurement_rerun"] is False
    assert psv["snapshot_commit"] == SNAP_HEAD
    assert all(c["ok"] is True for c in psv["checks"])
    assert _sha_at(SNAP_HEAD, "state/evaluation.json") == SNAP_STATE_SHA
    assert _load(REPO / "state/evaluation.json")["evidence_refs_n"] == len(
        _load(REPO / "state/evaluation.json")["evidence_refs"])


def test_predecessor_battery_preserved_and_incomplete_honestly() -> None:
    prev = REPO / "results/evaluation/operational_resume_50451397349"
    for name in ("frozen_pins_50451957263.json",
                 "preserved_snapshot_verification_50451957263.json",
                 "snapshot_report_claim_verification_50451957263.json",
                 "item1_claim_reverification_50451957263.json",
                 "item2_gate_execution_50451957263.json",
                 "item3_record_check_50451957263.json",
                 "item4_report_only_50451957263.json",
                 "item5_no_rederivation_50451957263.json"):
        p = prev / name
        assert p.is_file()
        assert _sha(p) == _sha_at(SNAP_HEAD, str(p.relative_to(REPO)))
    assert not (prev / "verification_50451957263.json").exists()
    assert not (prev / "final_checks_50451957263.json").exists()
    prior = _load(REPO / "results/evaluation/operational_resume_50446207151/verification_50448456158.json")
    assert prior["all_pass"] is True and prior["n_checks"] == 41
    for rel, exp in RESTORED.items():
        assert _sha(REPO / rel) == exp == _sha_at(SNAP_HEAD, rel)
    assert _sha(REPO / "results/audit/evaluation/CYCLE_50450623167_GATE.json") == GATE_SHA


# --------------------------------------------------------------- diagnosis
def test_diagnosis_both_runs_from_fresh_captures() -> None:
    d = _load(OUT / "diagnosis.json")
    p = _load(OUT / f"diagnosis_{CHAIN_PREV}.json")
    assert d["verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert d["resumed_run_id"] == RESUMED and d["diagnosed_run_id"] == RESUMED
    assert d["jobs"]["team"]["conclusion"] == "success"
    assert d["jobs"]["audit"]["conclusion"] == "failure"
    assert "Process completed with exit code 1." in str(d)
    assert p["verdict"] == "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"
    assert p["jobs"]["team"]["conclusion"] == "failure"
    assert p["jobs"]["audit"]["conclusion"] == "skipped"
    assert "LEX_WORK_QUANTUM_EXPIRED" in str(p)
    assert "exit code 78" in str(p)
    assert (CAP_SELF / "jobs.json").is_file()
    assert (CAP_PREV / "jobs.json").is_file()
    assert (CAP_PREV / "commit_51d306c.json").is_file()


# ------------------------------------------------------------- v68 items
def test_item1_correction_claims_reproduced_and_report_untouched() -> None:
    i1 = _load(OUT / f"item1_claim_reverification_{RUN}.json")
    assert i1["verdict"] == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
    assert i1["all_checks_ok"] is True and i1["n_checks"] == 8
    assert i1["n_failed"] == 0 and i1["failed_checks"] == []
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == CORRECTION_SHA
    api = _load(CAP_PREV / "commit_51d306c.json")
    assert api["sha"].startswith("51d306c")


def test_item2_gate_not_yet_discriminating() -> None:
    ex = _load(OUT / f"item2_gate_execution_{RUN}.json")
    g = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert ex["all_ok"] is True and ex["instrument_used_unmodified"] is True
    assert ex["verdict"] == "NOT_YET_DISCRIMINATING"
    assert g["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert g["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert g["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert g["failed_controls"] == []
    assert g["falsifier_reexecuted"] is False and g["frozen_bar_moved"] is False
    rel = g["set_relation_REQUIREMENT_16"]["per_role"]["server/served"]
    assert rel == {"frozen": 4, "post_repair": 3, "satisfied": False, "deficit": 1}


def test_v68_items_3_4_5_hold() -> None:
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i3["all_ok"] is True and i3["record_sha256"] == V68_SHA
    assert i3["verdict"] == "PRODUCT_FALSIFIED"
    assert i3["superseding_pre_registered_falsification_found"] is False
    assert i3["smallest_executable_falsifier_sha256"] == FALSIFIER_SHA
    assert i4["status"] == "NOT_TRIGGERED" and i4["paths_quoting_the_counts"] == []
    assert i5["all_ok"] is True and i5["cycle_class"] == "OPERATIONAL_RESUME"
    assert i5["re_derived_closed_work"] is False and i5["closed_work_artifacts_touched"] == []


# ----------------------------------------------------- inherited report
def test_inherited_snapshot_report_claims_corrected_not_edited() -> None:
    rep = REPO / "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md"
    js = REPO / "results/evaluation/operational_resume_50451957263/verification_50456253190.json"
    assert _sha(rep) == SNAP_REPORT_SHA == _sha_at(SNAP_HEAD, str(rep.relative_to(REPO)))
    assert _sha(js) == SNAP_JSON_SHA == _sha_at(SNAP_HEAD, str(js.relative_to(REPO)))
    c = _load(OUT / f"snapshot_report_claim_verification_{RUN}.json")
    assert c["n_claims"] == 23
    assert c["status_counts"] == {"VERIFIED": 15, "CORRECTED": 3,
                                  "QUALIFIED": 3, "MATERIAL_OMISSION": 2}
    ids = {x["id"]: x["status"] for x in c["claims"]}
    assert ids["C01_snapshot_commit_full_sha"] == "CORRECTED"
    assert ids["C07_snapshot_commit_file_count_48_vs_70"] == "CORRECTED"
    assert ids["C10_state_evidence_refs_n_2281_vs_2369"] == "CORRECTED"
    assert ids["C06_diagnosis_exit_1_only_vs_quantum_exit_78"] == "QUALIFIED"
    assert ids["C22_material_omission_added_files_absent_from_evidence_refs"] == "MATERIAL_OMISSION"
    assert c["report_under_verification"]["edited_by_this_run"] is False


def test_frozen_pins_all_match() -> None:
    fp = _load(OUT / f"frozen_pins_{RUN}.json")
    assert fp["all_present"] is True and fp["all_match"] is True
    assert fp["n_pins"] == 43 and fp["mismatches"] == [] and fp["missing"] == []
    for rel, exp in FROZEN_BARS.items():
        assert _sha(REPO / rel) == exp


def test_reused_test_shim_and_comparison() -> None:
    for suffix in ("post", "final"):
        s = _load(OUT / f"test_shim_{RUN}_{suffix}.json")
        assert s["verdict"] == "SHIM_PASS" and s["n_failed"] == 0
        assert s["n_passed"] == 13 and s["n_unsupported"] == 15
    cmp_ = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    pre = _load(OUT / f"test_shim_{RUN}_pre.json")
    assert pre["verdict"] == "SHIM_FAIL" and pre["n_failed"] == 1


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
    assert v["schema"] == "lex-evaluation-operational-resume-verification/2"
    assert len(v["checks"]) == v["n_checks"] and v["n_checks"] > 0
    assert f["gate"] is None and f["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert f["serve_verdict_issued"] is False
    assert f["owner_decision_required"] is False
    assert f["continue_recommended"] is False
    assert f["state_sha256"] == _sha(REPO / "state/evaluation.json")
    assert f["twin_sha256"] == _sha(REPO / "evaluation/state/evaluation.json")
    assert _load(OUT / f"reused_test_comparison_{RUN}.json")["same_counts"] is True
    st = _load(REPO / "state/evaluation.json")
    assert st["direction_version"] == 68 and st["cycle_status"] == "COMPLETE"
    assert st["accepted_run_id"] == 40258497460
    assert st["continue_recommended"] is False
    assert st.get("owner_decision_required") is False
    for k in ("ready_for_owner_session", "machine_gate_ready", "human_gate_ready",
              "owner_decision_required", "packet_admitted"):
        assert st.get(k) is False
    assert "serve_verdict_issued" not in st
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["cycle_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert blk["accepted_as_evidence"] is False
    assert all(v is False for v in blk["posture"].values())
    refs = st["evidence_refs"]
    assert st["evidence_refs_n"] == len(refs)
    assert all((REPO / r).is_file() for r in refs)
    # inherited omissions closed additively
    for p in ("reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
              "results/evaluation/operational_resume_50451957263/verification_50456253190.json",
              "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
              "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json",
              "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json",
              "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json",
              "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json"):
        assert p in refs, p
    # prior state untouched additively
    assert "operational_resume_50451397349" in st
    assert "operational_resume_50446207151" in st
    assert st["evidence_refs_added_count_50451957263"] == 63


def test_report_carries_corrections_and_bounded_hold() -> None:
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    txt = p.read_text(encoding="utf-8")
    for tok in ("NAMED CORRECTION OF RECORD", "NOT_YET_DISCRIMINATING",
                "PENDING_INDEPENDENT_AUDIT", "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
                RESUMED, RUN, CHAIN_PREV, "41/41", "16/16", "43/43",
                "no_serve_verdict_issued", "step 5", "F-3B", "FREEZE_INTEGRITY",
                "48", "2281", "2369", "exit 78", "LEX_WORK_QUANTUM_EXPIRED",
                "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a"):
        assert tok in txt, f"report missing token: {tok}"
    assert "39965089504" not in txt
    for sha in FROZEN_BARS.values():
        assert sha in txt, f"report missing frozen bar sha: {sha}"
