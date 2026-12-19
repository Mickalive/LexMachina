#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50413358031.

Resumes the persisted producer snapshot of run 50411380702 (head
9e358ab7d113198f8fa9119bebe43d91eecbbf77, parent
e9b1432f59e7a385be1a8314c0638243e57a1347) and makes it audit-ready.

Runs under the documented no-pytest runner (plain functions with asserts).
Executed after the remediation, state updates and post-validation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50413358031"
RESUMED = "50411380702"
SNAP_HEAD = "9e358ab7d113198f8fa9119bebe43d91eecbbf77"
SNAP_PARENT = "e9b1432f59e7a385be1a8314c0638243e57a1347"
OUT = REPO / "results/evaluation/operational_resume_50411380702"
ORCH = REPO / "results/evaluation/orchestration"
CAP = ORCH / f"{RUN}_github_api"
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")
PARENT_STATE_SHA = "6d9e8f50f0e07713c092b874e198c7d6657ebd70db3863aabdc8990b6e88bed6"
SNAPSHOT_STATE_SHA = "5e6cd4efd2f2d4bc206e7ff61d392bf637dfd1ba2d3d517c5c0a4970adfaf3d8"
ITEM1_NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM1_COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
ITEM3_RECORD_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"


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
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["run_id"] == RUN and frz["resumed_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAP_HEAD and frz["snapshot_parent"] == SNAP_PARENT
    assert frz["no_claiming_execution_yet"] is True
    assert frz["hypothesis_sha256"] == _sha(hyp_p)
    assert frz["n_pins"] == 30
    assert len(frz["pins_frozen_before_execution"]) == 30
    # freeze commit carried only the freeze pair, capture script and raw captures
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert not any("operational_resume_50411380702/" in n for n in names)
    assert not any("50413358031_recheck" in n for n in names)


def test_snapshot_analysis_and_defects() -> None:
    a = _load(OUT / f"snapshot_analysis_{RESUMED}.json")
    snap = a["snapshot"]
    assert snap["snapshot_head"] == SNAP_HEAD
    assert snap["snapshot_parent"] == SNAP_PARENT
    assert snap["head_is_resumed_snapshot_commit"] is True
    assert snap["n_delta_files"] == 11
    assert snap["origin_team_ref_matches_head"] is True
    assert snap["origin_audit_ref_present"] is False
    sa = a["state"]
    assert sa["parent_bytes_sha256"] == PARENT_STATE_SHA
    assert sa["head_bytes_sha256"] == SNAPSHOT_STATE_SHA
    assert sa["additive_only"] is True
    assert sa["keys_removed"] == [] and sa["evidence_refs_dropped"] == []
    assert sa["indent_unit_parent"] == 2 and sa["indent_unit_head"] == 1
    ids = set(a["defect_ids"])
    assert {"D1_STATE_WHOLE_FILE_RESERIALIZED", "D2_NO_GENERATOR_SCRIPTS_COMMITTED",
            "D3_NO_CONTRACT_TEST_COMMITTED",
            "D4_ARTIFACT_RUN_ID_IS_RESUMED_RUN_NOT_PRODUCING_RUN",
            "D5_STALE_STATE_HASH_CLAIM_IN_VERIFICATION", "D6_NESTED_REFS_CHECK_PARTIAL",
            "D7_AUDIT_LEG_FAILED_STEP5_NO_GATE"} <= ids
    items = a["items_1_3_4_5"]
    assert items["item1_note_match"] and items["item1_note_sha256"] == ITEM1_NOTE_SHA
    assert items["item1_companion_match"] and items["item1_companion_sha256"] == ITEM1_COMPANION_SHA
    assert items["item3_record_match"] and items["item3_record_sha256"] == ITEM3_RECORD_SHA


def test_state_format_repair_is_content_preserving() -> None:
    r = _load(OUT / f"state_format_repair_{RUN}.json")
    assert r["before_bytes_sha256"] == SNAPSHOT_STATE_SHA
    assert r["before_canonical_sha256"] == r["after_canonical_sha256"]
    assert r["canonical_content_preserved"] is True
    state = (REPO / "state/evaluation.json").read_bytes()
    twin = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert state == twin
    lines = state.decode("utf-8").splitlines()
    assert any(l.startswith('  "evidence_refs"') for l in lines)


def test_orchestration_diagnosis() -> None:
    d = _load(OUT / f"diagnosis_{RESUMED}.json")
    assert d["produced_by_run_id"] == RUN and d["resumed_snapshot_run_id"] == RESUMED
    assert d["resumed_run"]["id"] == int(RESUMED)
    assert d["resumed_run"]["conclusion"] == "failure"
    assert d["team_job"]["conclusion"] == "success"
    assert d["team_job"]["failed_steps"] == []
    assert d["team_job"]["all_completed_steps_success"] is True
    aj = d["audit_job"]
    assert aj["conclusion"] == "failure"
    assert aj["failed_step"] == "Independent audit"
    assert aj["failed_step_number"] == 5
    assert aj["failed_step_duration_s"] == 16
    assert len(aj["skipped_steps"]) == 2
    assert d["integrate_conclusion"] == "skipped"
    assert d["logs_http_status"] == 403
    assert d["logs_accessible"] is False
    dg = d["diagnosis"]
    assert dg["mechanism_observable"] is False
    assert dg["confidence"] == "INFERRED_FROM_PUBLIC_API_METADATA"
    assert dg["not_a_producer_validation_failure"] is True
    assert d["snapshot_delivered"]["origin_audit_ref_present"] is False
    assert d["valid_completed_work_preserved"]["preserved"] is True


def test_provenance_reconciliation() -> None:
    r = _load(OUT / f"provenance_reconciliation_{RESUMED}.json")
    i1 = r["issue_1_stale_state_hash"]
    assert i1["claimed_state_twins_sha256"] == PARENT_STATE_SHA
    assert i1["snapshot_committed_state_sha256"] == SNAPSHOT_STATE_SHA
    assert i1["claimed_equals_parent_bytes"] is True
    assert "STALE" in i1["verdict"]
    i2 = r["issue_2_gate_artifact_run_id"]
    assert i2["artifact_run_id_field"] == "50239776208"
    assert i2["freeze_run_id"] == "50239776208"
    assert "FROZEN_HYPOTHESIS" in i2["verdict"]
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
    assert w["produced_by_run_id"] == RUN
    assert w["freeze_run_id"] == "50239776208"
    assert w["instrument_run_id_field"] == "50239776208"
    assert w["instrument_unmodified"] is True
    assert w["identical_verdict_and_preconditions"] is True
    assert w["conditional_remeasure_executed"] is False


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
    for k in ("human_gate_ready", "machine_gate_ready", "owner_decision_required",
              "packet_admitted", "ready_for_owner_session"):
        assert state[k] is False
    upd = _load(OUT / f"state_update_{RESUMED}.json")
    assert upd["keys_removed"] == [] and upd["refs_removed"] == []
    assert "operational_resume_50411380702" in upd["keys_added"]
    block = state["operational_resume_50411380702"]
    assert block["run_id"] == RUN and block["resumed_run_id"] == RESUMED
    assert block["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    prefix = state["evidence_refs"][:upd["evidence_refs_before"]]
    prefix_sha = hashlib.sha256(
        json.dumps(prefix, ensure_ascii=False).encode()).hexdigest()
    assert prefix_sha == upd["evidence_refs_prefix_sha256"]
    assert state["operational_resume_history"][-1]["run_id"] == RUN
    # check refs added by this run all exist
    for r in upd["new_refs"]:
        assert (REPO / r).is_file(), r


def test_post_checks_pass() -> None:
    nr = _load(OUT / f"nested_evidence_refs_{RESUMED}_post.json")
    assert nr["n_missing"] == 0 and nr["ok"] is True
    assert nr["n_checked"] == nr["evidence_refs_len"]
    vs = _load(OUT / f"state_validation_{RUN}_post.json")
    assert vs["passed"] is True and vs["state_twins_byte_identical"] is True
    ws = _load(OUT / f"write_scope_{RUN}_final.json")
    assert ws["verdict"] == "PASS" and ws["n_out_of_scope"] == 0
    assert ws["forbidden_prefix_violations"] == []
    sig = _load(OUT / f"state_integrity_gate_{RUN}_post.json")
    assert sig["verdict"] == "ALL_CHECKS_PASS"
    v = _load(OUT / f"verification_{RESUMED}.json")
    assert v["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert v["all_boolean_checks_pass"] is True
    assert v["failed_boolean_checks"] == []
    assert v["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                            "owner_decision_required": False, "packet_admitted": False,
                            "ready_for_owner_session": False}


def test_report_and_no_auditor_namespace_writes() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    assert rep.is_file()
    text = rep.read_text(encoding="utf-8")
    assert RUN in text and RESUMED in text
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in text
    changed = _git("diff", "--name-only", SNAP_HEAD, "--").splitlines()
    for p in changed:
        assert p.startswith(ALLOW_PREFIXES), p
        assert not p.startswith("results/audit/") and not p.startswith("reports/audit/")
        assert not p.startswith(".github/")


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
    }
    for rel, want in pins.items():
        assert _sha(REPO / rel) == want, rel
    fp = _load(OUT / f"frozen_pins_{RESUMED}.json")
    assert fp["all_match"] is True and fp["n_pins"] == 30
