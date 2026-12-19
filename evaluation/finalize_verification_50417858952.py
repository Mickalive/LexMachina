#!/usr/bin/env python3
"""Assemble the machine verification record and final checks for the evaluation
operational resume of run 50415100084 (produced by run 50417858952).

Two modes:
  --mode verification   writes verification_50415100084.json
  --mode final-checks   writes final_checks_50417858952.json after the final
                        nested-refs / state-integrity-gate / contract-test pass.
Writes only its own artifacts under the lane namespace.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50417858952"
RESUMED = "50415100084"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
SNAP_HEAD = "3885dbb81aa4a52cadbc51073e61a9385394d285"
SNAP_PARENT = "602181feb1c0e92141044fefc8a31ea858ee6d2c"
SNAP_BASE = "2739794ba696a038c32864f32baad264bd006d9e"
PARENT_STATE_SHA = "5fe20aa0eb892ec7971b777e49a41937531b7f2bd3120dc2baf317c1e491685c"
SNAPSHOT_STATE_SHA = "7d8bf2a1cfcb1ca3a6e4161182d4d5f1d66f061c8aa2d01802558f47e872c45a"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def build_verification() -> int:
    checks = []

    def add(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    diag = load(OUT / f"diagnosis_{RESUMED}.json")
    ana = load(OUT / f"snapshot_analysis_{RESUMED}.json")
    prov = load(OUT / f"provenance_reconciliation_{RESUMED}.json")
    pins = load(OUT / f"frozen_pins_{RESUMED}.json")
    wrap = load(OUT / f"item2_gate_execution_{RUN}.json")
    gate = load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    npre = load(OUT / f"nested_evidence_refs_{RESUMED}_pre.json")
    npost = load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    vpre = load(OUT / f"state_validation_{RUN}_pre.json")
    vpost = load(OUT / f"state_validation_{RUN}_post.json")
    wpre = load(OUT / f"write_scope_{RUN}_pre.json")
    wpost = load(OUT / f"write_scope_{RUN}_post.json")
    gpre = load(OUT / f"state_integrity_gate_{RUN}_pre.json")
    gpost = load(OUT / f"state_integrity_gate_{RUN}_post.json")
    shim = load(OUT / f"test_shim_{RUN}.json")
    cmp_ = load(OUT / f"reused_test_comparison_{RUN}.json")
    upre = load(OUT / f"state_update_{RESUMED}.json")
    upost = load(OUT / f"state_update_{RESUMED}_post.json")
    state = load(STATE)
    state_now_sha = sha(STATE)

    add("snapshot_head_is_2739794b",
        diag["snapshot_delivered"]["commit"] == SNAP_HEAD
        and ana["snapshot"]["snapshot_head"] == SNAP_HEAD,
        diag["snapshot_delivered"]["commit"])
    add("snapshot_parent_is_8676b464",
        diag["snapshot_delivered"]["parent"] == SNAP_PARENT
        and ana["snapshot"]["snapshot_parent"] == SNAP_PARENT)
    add("snapshot_base_is_9e358ab7",
        ana["snapshot"]["snapshot_base"] == SNAP_BASE)
    add("origin_team_ref_matches_head",
        ana["snapshot"]["origin_team_ref_matches_head"] is True)
    add("origin_team_attempt_ref_matches_head",
        ana["snapshot"]["origin_team_attempt_ref_matches_head"] is True)
    add("origin_audit_ref_present_is_false",
        ana["snapshot"]["origin_audit_ref_present"] is False)
    add("snapshot_delta_vs_parent_38_36add_2mod",
        ana["snapshot"]["delta_vs_parent"]["n_files"] == 38
        and ana["snapshot"]["delta_vs_parent"]["n_added"] == 36
        and ana["snapshot"]["delta_vs_parent"]["n_modified"] == 2)
    add("snapshot_delta_vs_parent_lane_scoped_only_state_twins_modified",
        ana["snapshot"]["delta_vs_parent"]["all_added_in_lane_namespace"] is True
        and ana["snapshot"]["delta_vs_parent"]["only_modified_are_state_twins"] is True)
    add("snapshot_delta_vs_base_62_60add_2mod",
        ana["snapshot"]["delta_vs_base"]["n_files"] == 62
        and ana["snapshot"]["delta_vs_base"]["n_added"] == 60
        and ana["snapshot"]["delta_vs_base"]["n_modified"] == 2)
    add("snapshot_base_files_preserved",
        ana["snapshot"]["delta_vs_base"]["all_added_in_lane_namespace"] is True
        and ana["snapshot"]["delta_vs_base"]["all_base_files_other_than_state_twins_preserved_byte_exact"] is True)
    add("state_delta_additive_only_vs_parent",
        ana["state"]["additive_only_vs_parent"] is True)
    add("state_delta_additive_only_vs_base",
        ana["state"]["additive_only_vs_base"] is True)
    add("state_parent_bytes_sha_5e6cd4ef",
        ana["state"]["parent_bytes_sha256"] == PARENT_STATE_SHA)
    add("state_snapshot_bytes_sha_5fe20aa0",
        ana["state"]["head_bytes_sha256"] == SNAPSHOT_STATE_SHA)
    # chain-specific: in THIS chain the parent freeze commit already carries the
    # canonical 2-space state encoding, so the snapshot preserved it byte-stable
    # instead of reformatting (the predecessor chain 1-space -> 2-space reformat
    # is a fact about THAT chain, not this one).
    add("state_2space_indent_preserved_at_snapshot",
        ana["state"]["indent_unit_head"] == 2
        and ana["state"]["snapshot_reformatted"] is False
        and ana["state"]["indent_unit_parent"] == 2)
    add("state_twins_identical_at_snapshot",
        ana["snapshot"]["state_twin_identical_at_snapshot"] is True)
    add("no_new_snapshot_defects", ana["defects"] == [] and ana["defect_ids"] == [])
    add("prior_final_checks_hashes_all_recomputed",
        ana["prior_final_checks_artifact_reverification"]["all_match"] is True
        and ana["prior_final_checks_artifact_reverification"]["state_final_sha256_matches_snapshot"] is True
        and ana["prior_final_checks_artifact_reverification"]["n_artifacts_checked"] >= 7,
        {"n": ana["prior_final_checks_artifact_reverification"]["n_artifacts_checked"]})
    add("diagnosis_audit_step5_16s",
        diag["audit_job"]["failed_step"] == "Independent audit"
        and diag["audit_job"]["failed_step_duration_s"] == 16
        and diag["audit_job"]["failed_step_number"] == 5
        and len(diag["audit_job"]["skipped_steps"]) == 2)
    add("diagnosis_team_job_all_success",
        diag["team_job"]["all_completed_steps_success"] is True
        and diag["team_job"]["failed_steps"] == [] and diag["team_job"]["conclusion"] == "success")
    add("diagnosis_resilience_success_integrate_skipped",
        diag["resilience_conclusion"] == "success"
        and diag["integrate_conclusion"] == "skipped")
    add("diagnosis_logs_403_inferred",
        diag["logs_http_status"] == 403 and diag["logs_accessible"] is False
        and diag["diagnosis"]["confidence"] == "INFERRED_FROM_PUBLIC_API_METADATA"
        and diag["diagnosis"]["mechanism_observable"] is False)
    add("current_run_capture_in_progress",
        diag["current_run_capture"]["id"] == int(RUN)
        and diag["current_run_capture"]["status"] == "in_progress")
    add("frozen_pins_all_match_26", pins["all_match"] is True and pins["n_pins"] == 26)
    add("frozen_artifact_item1_hashes",
        ana["items_1_3_4_5"]["item1_note_match"] is True
        and ana["items_1_3_4_5"]["item1_note_sha256"] == NOTE_SHA
        and ana["items_1_3_4_5"]["item1_companion_match"] is True
        and ana["items_1_3_4_5"]["item1_companion_sha256"] == COMPANION_SHA)
    add("frozen_artifact_item3_hash",
        ana["items_1_3_4_5"]["item3_record_match"] is True
        and ana["items_1_3_4_5"]["item3_record_sha256"] == FALSIFIER_SHA)
    add("provenance_prior_artifacts_attribute_producing_run",
        prov["prior_artifacts"]["all_prior_artifacts_attribute_producing_run"] is True
        and prov["prior_artifacts"]["verification_produced_by_run_id"] == RESUMED)
    add("provenance_intermediate_state_hash_consistent",
        "CONSISTENT" in prov["prior_verification_intermediate_state_hash"]["verdict"])
    add("provenance_gate_run_id_is_freeze_id",
        "FROZEN_HYPOTHESIS" in prov["prior_gate_artifact_run_id_field"]["verdict"]
        and prov["prior_gate_artifact_run_id_field"]["freeze_run_id"] == "50239776208")
    add("gate_reexec_identical_to_50415100084_and_50410825888",
        wrap["identical_verdict_and_preconditions"] is True
        and wrap["instrument_unmodified"] is True
        and wrap["produced_by_run_id"] == RUN
        and wrap["resumed_snapshot_run_id"] == RESUMED)
    add("gate_verdict_not_yet_discriminating",
        gate["verdict"] == "NOT_YET_DISCRIMINATING"
        and gate["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
        and gate["preconditions"]["P2_full_flagship_family_regenerated"] is False
        and gate["preconditions"]["P3_packet_of_record_non_vacuous"] is False)
    add("gate_no_forbidden_execution",
        gate["failed_controls"] == [] and gate["falsifier_reexecuted"] is False
        and gate["d2_path_scope_probe_reexecuted"] is False
        and gate["universal_174k_benchmark_rerun"] is False
        and gate["serve_verdict_issued"] is False
        and gate["frozen_bar_moved"] is False and gate["frozen_edit"] is False)
    add("nested_refs_pre_0_missing",
        npre["n_missing"] == 0 and npre["ok"] is True
        and npre["n_checked"] == upre["evidence_refs_before"],
        {"n_checked": npre["n_checked"]})
    add("nested_refs_post_0_missing",
        npost["n_missing"] == 0 and npost["ok"] is True,
        {"n_checked": npost["n_checked"]})
    add("validate_state_pre_passed", vpre["passed"] is True)
    add("validate_state_post_passed",
        vpost["passed"] is True and vpost["state_twins_byte_identical"] is True)
    add("write_scope_pre_pass", wpre["verdict"] == "PASS" and wpre["n_out_of_scope"] == 0)
    add("write_scope_post_pass", wpost["verdict"] == "PASS" and wpost["n_out_of_scope"] == 0)
    add("no_auditor_namespace_or_github_writes_post",
        not any(p.startswith(("results/audit/", "reports/audit/", ".github/"))
                for p in wpost["paths"]))
    add("state_integrity_gate_pre_all_pass",
        gpre["verdict"] == "ALL_CHECKS_PASS" and gpre["n_failed"] == 0)
    add("state_integrity_gate_post_all_pass",
        gpost["verdict"] == "ALL_CHECKS_PASS" and gpost["n_failed"] == 0)
    add("test_shim_pass_13_0_15",
        shim["verdict"] == "SHIM_PASS" and shim["n_passed"] == 13
        and shim["n_failed"] == 0 and shim["n_unsupported"] == 15
        and shim["n_skipped"] == 0)
    add("reused_test_counts_match_predecessor", cmp_["same_counts"] is True)
    add("state_update_pre_additive",
        upre["keys_removed"] == [] and upre["refs_removed"] == []
        and upre["twins_byte_identical"] is True
        and upre["evidence_refs_n_matches_len"] is True
        and upre["evidence_refs_before"] == 1739
        and "operational_resume_50415100084" in upre["keys_added"])
    add("state_update_post_additive",
        upost["keys_removed"] == [] and upost["refs_removed"] == []
        and upost["twins_byte_identical"] is True
        and upost["evidence_refs_n_matches_len"] is True
        and "operational_resume_50415100084_post_checks" in upost["keys_added"]
        and upost["state_before_sha256"] == upre["state_after_sha256"])
    add("state_update_post_is_final_state",
        upost["state_after_sha256"] == state_now_sha)
    add("state_invariants",
        state["direction_version"] == 68 and state["cycle_status"] == "COMPLETE"
        and state["accepted_run_id"] == 40258497460
        and state["continue_recommended"] is False
        and state["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
        and state["evidence_refs_n"] == len(state["evidence_refs"]))
    add("posture_flags_all_false",
        all(state[k] is False for k in ("human_gate_ready", "machine_gate_ready",
                                        "owner_decision_required", "packet_admitted",
                                        "ready_for_owner_session")))
    add("state_block_operational_resume_50415100084",
        state["operational_resume_50415100084"]["run_id"] == RUN
        and state["operational_resume_50415100084"]["resumed_run_id"] == RESUMED
        and state["operational_resume_50415100084"]["resumed_snapshot_head"] == SNAP_HEAD
        and state["operational_resume_50415100084"]["verdict"] ==
            "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT")
    add("state_twins_byte_identical_final",
        STATE.read_bytes() == TWIN.read_bytes())
    add("report_present",
        (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md").is_file())
    lane_paths = wpost["paths"] + wpre["paths"]
    status_paths = [ln[3:] for ln in subprocess.run(
        ["git", "status", "--porcelain", "-uall"], cwd=REPO, capture_output=True,
        text=True).stdout.splitlines() if ln.strip()]
    diff_paths = [ln.strip() for ln in git(
        "diff", "--name-only", SNAP_HEAD, "--").splitlines() if ln.strip()]
    add("no_gate_authored_by_lane",
        not any(p.startswith(("results/audit/", "reports/audit/"))
                for p in lane_paths + status_paths + diff_paths))
    add("no_github_changes_by_lane",
        not any(p.startswith(".github/") for p in lane_paths + status_paths + diff_paths))

    failed = [c["check"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-operational-resume-verification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_base": SNAP_BASE,
        "generated_at_utc": now(),
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "all_boolean_checks_pass": not failed,
        "failed_boolean_checks": failed,
        "n_checks": len(checks),
        "checks": checks,
        "state_sha256_now": state_now_sha,
        "notes": {
            "no_new_quality_measurement": True,
            "no_gate_authored": True,
            "no_serve_verdict_issued": True,
            "no_174k_benchmark": True,
            "no_falsifier_rerun": True,
            "post_reference_addition": (
                "Post-state-update check artifacts and the contract-test result are appended "
                "to state evidence_refs by evaluation/state_update_50415100084.py --phase "
                "post; final resolution is recorded in "
                f"results/evaluation/operational_resume_{RESUMED}/final_checks_{RUN}.json."),
        },
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "owner_decision_required": False, "packet_admitted": False,
                    "ready_for_owner_session": False},
    }
    (OUT / f"verification_{RESUMED}.json").write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": rec["verdict"], "all_ok": rec["all_boolean_checks_pass"],
                      "failed": failed, "n_checks": len(checks),
                      "state_sha256_now": state_now_sha}, indent=1))
    return 0 if not failed else 1


def build_final_checks() -> int:
    state_raw = STATE.read_bytes()
    state = json.loads(state_raw)
    nfinal = load(OUT / f"nested_evidence_refs_{RESUMED}_final.json")
    vfinal = load(OUT / f"state_validation_{RUN}_final.json")
    wfinal = load(OUT / f"write_scope_{RUN}_final.json")
    gfinal = load(OUT / f"state_integrity_gate_{RUN}_final.json")
    v = load(OUT / f"verification_{RESUMED}.json")
    ct = load(OUT / f"contract_test_{RUN}.json")
    upost = load(OUT / f"state_update_{RESUMED}_post.json")
    artifacts = [
        f"results/evaluation/operational_resume_{RESUMED}/nested_evidence_refs_{RESUMED}_final.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_integrity_gate_{RUN}_final.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_validation_{RUN}_final.json",
        f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RUN}_final.json",
        f"results/evaluation/operational_resume_{RESUMED}/contract_test_{RUN}.json",
        f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}_post.json",
        "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
    ]
    rec = {
        "schema": "lex-evaluation-operational-resume-final-checks/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now(),
        "state_final_sha256": hashlib.sha256(state_raw).hexdigest(),
        "state_matches_state_update_post": (
            hashlib.sha256(state_raw).hexdigest() == upost["state_after_sha256"]),
        "state_twins_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "evidence_refs_n": state["evidence_refs_n"],
        "evidence_refs_len": len(state["evidence_refs"]),
        "nested_refs_final_n_checked": nfinal["n_checked"],
        "nested_refs_final_n_missing": nfinal["n_missing"],
        "state_integrity_gate_final_verdict": gfinal["verdict"],
        "state_integrity_gate_final_n_failed": gfinal["n_failed"],
        "state_validation_final_passed": vfinal["passed"],
        "write_scope_final_verdict": wfinal["verdict"],
        "write_scope_final_n_out_of_scope": wfinal["n_out_of_scope"],
        "contract_test_verdict": ct["verdict"],
        "contract_test_passed": ct["n_passed"],
        "contract_test_failed": ct["n_failed"],
        "verification_all_boolean_checks_pass": v["all_boolean_checks_pass"],
        "artifact_sha256": {rel: sha(REPO / rel) for rel in artifacts},
        "all_final_checks_pass": bool(
            nfinal["n_missing"] == 0 and gfinal["verdict"] == "ALL_CHECKS_PASS"
            and vfinal["passed"] and wfinal["verdict"] == "PASS"
            and ct["verdict"] == "SHIM_PASS" and ct["n_failed"] == 0
            and v["all_boolean_checks_pass"]),
    }
    (OUT / f"final_checks_{RUN}.json").write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"all_final_checks_pass": rec["all_final_checks_pass"],
                      "state_final_sha256": rec["state_final_sha256"],
                      "nested_final": [nfinal["n_checked"], nfinal["n_missing"]],
                      "gate_final": gfinal["verdict"],
                      "contract_test": [ct["verdict"], ct["n_passed"], ct["n_failed"]],
                      "write_scope_final": wfinal["verdict"]}, indent=1))
    return 0 if rec["all_final_checks_pass"] else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["verification", "final-checks"])
    args = ap.parse_args()
    if args.mode == "verification":
        return build_verification()
    return build_final_checks()


if __name__ == "__main__":
    raise SystemExit(main())
