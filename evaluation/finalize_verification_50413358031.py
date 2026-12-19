#!/usr/bin/env python3
"""Assemble the machine verification record for the evaluation operational
resume of run 50411380702 (produced by run 50413358031).

Collects every check executed or verified by this run into a single boolean
record. Writes only its own artifact under the lane namespace.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50413358031"
RESUMED = "50411380702"
OUT = REPO / "results/evaluation/operational_resume_50411380702"
SNAP_HEAD = "9e358ab7d113198f8fa9119bebe43d91eecbbf77"
SNAP_PARENT = "e9b1432f59e7a385be1a8314c0638243e57a1347"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    checks = []

    def add(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    diag = load(OUT / f"diagnosis_{RESUMED}.json")
    ana = load(OUT / f"snapshot_analysis_{RESUMED}.json")
    pins = load(OUT / f"frozen_pins_{RESUMED}.json")
    rep = load(OUT / f"state_format_repair_{RUN}.json")
    wrap = load(OUT / f"item2_gate_execution_{RUN}.json")
    gate = load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    npre = load(OUT / f"nested_evidence_refs_{RESUMED}_pre.json")
    npost = load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    vpre = load(OUT / f"state_validation_{RUN}_pre.json")
    vpost = load(OUT / f"state_validation_{RUN}_post.json")
    wpre = load(OUT / f"write_scope_{RUN}_pre.json")
    wpost = load(OUT / f"write_scope_{RUN}_post.json")
    sig = load(OUT / f"state_integrity_gate_{RUN}_post.json")
    shim = load(OUT / f"test_shim_{RUN}.json")
    cmp_ = load(OUT / f"reused_test_comparison_{RUN}.json")
    upd = load(OUT / f"state_update_{RESUMED}.json")
    state = load(STATE)

    add("snapshot_head_is_9e358ab7", diag["snapshot_delivered"]["commit"] == SNAP_HEAD,
        diag["snapshot_delivered"]["commit"])
    add("snapshot_parent_is_e9b1432f",
        diag["snapshot_delivered"]["parent"] == SNAP_PARENT)
    add("origin_team_ref_matches_head",
        ana["snapshot"]["origin_team_ref_matches_head"] is True)
    add("origin_audit_ref_present_is_false",
        ana["snapshot"]["origin_audit_ref_present"] is False)
    add("snapshot_delta_11_files", ana["snapshot"]["n_delta_files"] == 11)
    add("state_delta_additive_only", ana["state"]["additive_only"] is True)
    add("state_parent_bytes_sha_6d9e8f50",
        ana["state"]["parent_bytes_sha256"] ==
        "6d9e8f50f0e07713c092b874e198c7d6657ebd70db3863aabdc8990b6e88bed6")
    add("state_snapshot_bytes_sha_5e6cd4ef",
        ana["state"]["head_bytes_sha256"] ==
        "5e6cd4efd2f2d4bc206e7ff61d392bf637dfd1ba2d3d517c5c0a4970adfaf3d8")
    add("defects_d1_to_d7_recorded",
        len(set(ana["defect_ids"])) == 7, ana["defect_ids"])
    add("diagnosis_audit_step5_16s",
        diag["audit_job"]["failed_step"] == "Independent audit"
        and diag["audit_job"]["failed_step_duration_s"] == 16
        and diag["audit_job"]["failed_step_number"] == 5)
    add("diagnosis_team_job_all_success",
        diag["team_job"]["all_completed_steps_success"] is True)
    add("diagnosis_logs_403_inferred",
        diag["logs_http_status"] == 403 and diag["diagnosis"]["confidence"]
        == "INFERRED_FROM_PUBLIC_API_METADATA"
        and diag["diagnosis"]["mechanism_observable"] is False)
    add("frozen_pins_all_match_30", pins["all_match"] is True and pins["n_pins"] == 30)
    add("state_format_repair_content_preserving",
        rep["canonical_content_preserved"] is True
        and rep["before_canonical_sha256"] == rep["after_canonical_sha256"]
        and rep["after_indent"] == 2)
    add("state_twins_byte_identical",
        STATE.read_bytes() == TWIN.read_bytes())
    add("gate_reexec_identical_to_50410825888",
        wrap["identical_verdict_and_preconditions"] is True
        and wrap["instrument_unmodified"] is True)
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
    add("nested_refs_pre_0_missing", npre["n_missing"] == 0 and npre["ok"] is True,
        {"n_checked": npre["n_checked"]})
    add("nested_refs_post_0_missing",
        npost["n_missing"] == 0 and npost["ok"] is True,
        {"n_checked": npost["n_checked"]})
    add("validate_state_pre_passed", vpre["passed"] is True)
    add("validate_state_post_passed",
        vpost["passed"] is True and vpost["state_twins_byte_identical"] is True)
    add("write_scope_pre_pass", wpre["verdict"] == "PASS" and wpre["n_out_of_scope"] == 0)
    add("write_scope_post_pass", wpost["verdict"] == "PASS" and wpost["n_out_of_scope"] == 0)
    add("no_auditor_namespace_or_github_writes",
        not any(p.startswith(("results/audit/", "reports/audit/", ".github/"))
                for p in wpost["paths"]))
    add("state_integrity_gate_post_all_pass", sig["verdict"] == "ALL_CHECKS_PASS"
        and sig["n_failed"] == 0)
    add("test_shim_pass_13_0_15",
        shim["verdict"] == "SHIM_PASS" and shim["n_passed"] == 13
        and shim["n_failed"] == 0 and shim["n_unsupported"] == 15
        and shim["n_skipped"] == 0)
    add("reused_test_counts_match_predecessor", cmp_["same_counts"] is True)
    add("state_update_additive",
        upd["keys_removed"] == [] and upd["refs_removed"] == []
        and upd["twins_byte_identical"] is True
        and upd["evidence_refs_n_matches_len"] is True)
    add("state_invariants",
        state["direction_version"] == 68 and state["cycle_status"] == "COMPLETE"
        and state["accepted_run_id"] == 40258497460
        and state["continue_recommended"] is False
        and state["evidence_refs_n"] == len(state["evidence_refs"]))
    add("posture_flags_all_false",
        all(state[k] is False for k in ("human_gate_ready", "machine_gate_ready",
                                        "owner_decision_required", "packet_admitted",
                                        "ready_for_owner_session")))
    add("report_present", (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md").is_file())
    add("no_frozen_bar_or_rubric_edited",
        pins["all_match"] is True and gate["frozen_edit"] is False
        and gate["frozen_bar_moved"] is False)
    add("no_gate_authored_by_lane",
        not any(p.startswith(("results/audit/", "reports/audit/")) for p in wpost["paths"]))

    failed = [c["check"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-operational-resume-verification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "all_boolean_checks_pass": not failed,
        "failed_boolean_checks": failed,
        "n_checks": len(checks),
        "checks": checks,
        "state_sha256_now": sha(STATE),
        "notes": {
            "no_new_quality_measurement": True,
            "no_gate_authored": True,
            "no_serve_verdict_issued": True,
            "no_174k_benchmark": True,
            "post_reference_addition": (
                "The post-state-update artifact refs and the contract-test result are appended "
                "to state evidence_refs by evaluation/state_update_50411380702.py --phase post; "
                "final resolution is recorded in "
                "results/evaluation/operational_resume_50411380702/final_checks_50413358031.json."),
        },
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "owner_decision_required": False, "packet_admitted": False,
                    "ready_for_owner_session": False},
    }
    out = OUT / f"verification_{RESUMED}.json"
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": rec["verdict"], "all_ok": rec["all_boolean_checks_pass"],
                      "failed": failed, "n_checks": len(checks)}, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
