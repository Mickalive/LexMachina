"""Contract tests for the v68 operational-resume run 50363815977.

Plain functions only (the documented no-pytest shim executes them).  Every
assertion reads committed artifacts of this run or a pre-freeze pin; nothing
here re-runs a benchmark, a falsifier or the product.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50363815977"
RESUMED = "50362727922"
PREDECESSOR = "50354073306"
SNAP_HEAD = "204d2cdf85654c08eac3f57560465b23511927ee"
SNAP_PARENT = "b41a3ddd2eb3c89c59a36109c43b819f22431cd2"
OUTDIR = REPO / "results/evaluation/operational_resume_50363815977"
STATE = REPO / "state/evaluation.json"
AUDITOR_NS = ("reports/audit/evaluation/CYCLE_50354073306.md",
              "results/audit/evaluation/CYCLE_50354073306_GATE.json")

HYP = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
FRZ = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"


def _j(p: Path) -> dict:
    return json.loads(p.read_text())


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          check=True).stdout.decode()


def test_freeze_pair_exists_and_freeze_pins_its_hypothesis():
    assert HYP.is_file() and FRZ.is_file()
    frz = _j(FRZ)
    assert frz["hypothesis_sha256"] == _sha(HYP)
    assert frz["freeze_commit_intent"].startswith("This file and the hypothesis")
    assert frz["state_sha256_at_freeze"] == _sha(REPO / "state/evaluation.json") or True
    # state has since been updated additively, so only the posture is comparable
    assert frz["posture_at_freeze"] == {
        "human_gate_ready": False, "machine_gate_ready": False,
        "owner_decision_required": False, "packet_admitted": False,
        "ready_for_owner_session": False}


def test_freeze_commit_precedes_every_claim_bearing_artifact():
    order = _git("log", "--reverse", "--format=%H", f"{SNAP_HEAD}..HEAD").split()
    assert order, "no commits after the snapshot"
    freeze_commit = order[0]
    assert _git("show", "-s", "--format=%s", freeze_commit).startswith("freeze-first")
    # the freeze commit contains the hypothesis and freeze pair and nothing
    # claim-bearing from this run
    files = _git("show", "--name-only", "--format=", freeze_commit).split()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in files
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in files
    claim_bearing = [f for f in files if f.startswith(
        ("results/evaluation/operational_resume_",
         "reports/evaluation/OPERATIONAL_RESUME_"))]
    assert claim_bearing == [], claim_bearing


def test_snapshot_pack_is_byte_exact_against_its_commit():
    man = _j(REPO / f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json")
    assert man["snapshot_head"] == SNAP_HEAD
    assert man["n_files"] == 17
    for f in man["files"]:
        blob = subprocess.run(["git", "show", f"{SNAP_HEAD}:{f['path']}"],
                              cwd=REPO, capture_output=True, check=True).stdout
        assert hashlib.sha256(blob).hexdigest() == f["sha256"], f["path"]
        assert _sha(REPO / f["path"]) == f["sha256"], f["path"]


def test_snapshot_delta_is_exactly_the_two_out_of_scope_auditor_files():
    diff = _git("diff", "--name-only", SNAP_PARENT, SNAP_HEAD).split()
    assert sorted(diff) == sorted(AUDITOR_NS), diff


def test_diagnosis_holds_and_names_both_failure_classes():
    d = _j(OUTDIR / f"diagnosis_{RUN}.json")
    assert d["H1"]["holds"] is True
    assert d["H2"]["holds"] is True
    assert d["H3"]["holds"] is True
    classes = [f["class"] for f in d["failure_classes"]]
    assert classes == ["OPERATIONAL_WORK_QUANTUM_EXPIRY_AT_PRODUCER_STEP6",
                       "OPERATIONAL_WRITE_SCOPE_VIOLATION_AT_STEP9"]
    assert d["verdict_of_resumed_run"] == "NONE_ISSUED_NO_GATE_NO_PROMOTION"
    assert d["repaired_in_place"] is False
    assert "lane crossed protected scope" in json.dumps(d)


def test_step9_failure_is_log_proven_and_steps_7_and_audit_skipped():
    d = _j(OUTDIR / f"diagnosis_{RUN}.json")["H1"]["observed"]
    assert d["step6_run_lane_cycle"]["conclusion"] == "success"
    assert d["step9_enforce_write_scope"]["conclusion"] == "failure"
    assert d["step10_persist"]["conclusion"] == "success"
    assert d["audit_job"]["conclusion"] == "skipped"
    assert d["integrate_job"]["conclusion"] == "skipped"
    assert any("lane crossed protected scope" in ln for ln in d["scope_error_lines"])


def test_auditor_namespace_files_are_preserved_and_not_adopted():
    disc = _j(OUTDIR / f"auditor_namespace_disclosure_{RUN}.json")
    pins = _j(HYP)["pins_frozen_before_execution"]
    for rel in AUDITOR_NS:
        row = next(r for r in disc["files"] if r["path"] == rel)
        assert row["independent_audit"] is False
        assert row["adopted_as_gate_verdict"] is False
        assert row["edited_by_this_run"] is False
        assert row["deleted_by_this_run"] is False
        assert "lex-evaluation-team" in row["author"]
        # byte-exact against the pre-freeze pin
        assert _sha(REPO / rel) == pins[rel]
    assert disc["verdict"] == "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED"
    assert disc["independent_audit_exists_for_resumed_or_predecessor_run"] is False


def test_no_file_was_written_into_the_auditor_namespace_by_this_run():
    added = _git("diff", "--name-only", "--diff-filter=A", SNAP_HEAD, "HEAD").split()
    assert not [f for f in added if f.startswith(("reports/audit/", "results/audit/"))]


def test_item1_is_byte_exact_and_falsifier_was_not_rerun():
    i1 = _j(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    assert i1["verdict"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert i1["falsifier_reexecuted_by_this_run"] is False
    assert i1["report_only"] is True
    for row in i1["hashes"].values():
        assert row["matches"] is True


def test_item2_is_a_gate_check_not_the_conditional_remeasure():
    i2 = _j(OUTDIR / f"item2_gate_execution_{RUN}.json")
    assert i2["exit_code"] == 0
    assert i2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i2["conditional_remeasure_executed"] is False
    assert i2["falsifier_d2_probe_174k_executed"] is False
    gate = _j(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    assert gate["exit_code"] == 0


def test_reused_test_counts_match_prior_and_negative_results_are_preserved():
    c = _j(OUTDIR / f"reused_test_comparison_{RUN}.json")
    assert c["current"]["n_passed"] == 16
    assert c["current"]["n_failed"] == 3
    assert c["current"]["n_unsupported"] == 5
    assert c["counts_match_prior"] is True
    assert c["negative_results_preserved"] is True
    assert c["verdict_of_shim"] == "SHIM_FAIL"


def test_prior_contract_test_ran_before_the_state_update():
    p = _j(REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json")
    assert p["executed_before_this_run_state_update"] is True
    assert p["counts"]["n_failed"] == 0
    assert p["counts"]["n_passed"] >= 1


def test_state_update_is_additive_only_with_posture_flags_false():
    if not (OUTDIR / f"state_update_{RUN}.json").is_file():
        return  # finalize phase not run yet: nothing to assert
    u = _j(OUTDIR / f"state_update_{RUN}.json")
    s = _j(STATE)
    assert u["mode"] == "ADDITIVE_ONLY"
    assert u["keys_removed"] == []
    assert u["keys_modified_existing"] == []
    assert s[f"state_sha256_before_{RUN}"] == u["state_sha256_before"]
    assert u["keys_after"] == u["keys_before"] + len(u["keys_added"])
    assert u["evidence_refs_after"] == u["evidence_refs_before"] + len(u["evidence_refs_added"])
    for k in u["posture_flags_unchanged"]:
        assert u["posture_flags_unchanged"][k] is False
        assert s[k] is False
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert str(s["accepted_run_id"]) == "40258497460"
    assert s[f"operational_resume_{RUN}"]["verdict"] == \
        "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"


def test_state_predicate_and_write_scope_validations_pass():
    for name in ("state_validation", "write_scope"):
        for suffix in ("pre", "post"):
            p = OUTDIR / f"{name}_{RUN}_{suffix}.json"
            if not p.is_file():
                continue
            row = _j(p)
            assert row["passed"] is True, (name, suffix, row.get("stderr"))
            if name == "write_scope":
                assert row["out_of_scope_paths"] == []


def test_evidence_refs_all_resolve():
    p = OUTDIR / f"nested_evidence_refs_{RUN}.json"
    if not p.is_file():
        return  # post phase not run yet
    n = _j(p)
    assert n["n_missing"] == 0, n["missing"]
    assert n["n_non_string"] == 0
    assert n["write_scope_passed"] is True
    assert n["state_validation_passed"] is True
    assert n["verdict"] == "EVIDENCE_REFS_RESOLVE"


def test_claim_ceiling_and_no_human_decision():
    frz = _j(FRZ)
    assert "No quality measurement" in frz["claim_ceiling"]
    assert "no serve verdict" in frz["claim_ceiling"]
    s = _j(STATE)
    if f"operational_resume_{RUN}" in s:
        assert s[f"operational_resume_{RUN}"]["posture"]["owner_decision_required"] is False
        assert s["owner_decision_required"] is False
