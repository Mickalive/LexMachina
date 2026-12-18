#!/usr/bin/env python3
"""Contract test for evaluation run 50397468847 (OPERATIONAL_RESUME).

Resumes the persisted producer snapshot of run 50388500859 (head
0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c, parent
65980df38da13c77f73fb4a5f36351f6172aa74c).  Executed AFTER this run's state
restoration; validates the freeze-first pair, the observed audit-leg failure,
the executable falsification of the producer's replacement instrument, the
byte-exact repair (restored accepted instrument + additively restored state),
the v68 item verdicts, the reused tests, the posture flags and the
auditor-namespace invariants.

Runs under the documented no-pytest runner: plain functions with asserts, no
pytest-only constructs.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50397468847"
RESUMED = "50388500859"
SNAP_HEAD = "0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c"
SNAP_PARENT = "65980df38da13c77f73fb4a5f36351f6172aa74c"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
ORCH_ROOT = REPO / "results/evaluation/orchestration"
ACCEPTED_INSTRUMENT_SHA = (
    "70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167")
PRODUCER_INSTRUMENT_SHA = (
    "a4119924078ffda752582c17ca4318963309aaa0d82a154a85a4d7cf10aceb64")
STATE_OVERWRITE_SHA = (
    "a232720677583e5e2770306b32ae11175e43ed47fdc0662b5f83dda24071fa5d")
STATE_TWIN_BEFORE_SHA = (
    "d5b3fda4ba83c7e17734652ff3fad1132969542b0a97cc9d6996b0a9da247c48")
FREEZE_PAIR = (
    REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
)
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def test_freeze_pair_exists_and_is_pre_execution() -> None:
    for p in FREEZE_PAIR:
        assert p.is_file(), f"missing freeze-first file {p}"
    frz = _load(FREEZE_PAIR[1])
    assert frz["run_id"] == RUN
    assert frz["resumed_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAP_HEAD
    assert frz["snapshot_parent"] == SNAP_PARENT
    assert frz["no_claiming_execution_yet"] is True
    assert len(frz["pins_frozen_before_execution"]) == 21
    # freeze commit carries the freeze pair and the raw captures, and NO
    # claim-bearing measurement record
    log = _git("log", "--format=%H", "--diff-filter=A", "--",
               f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split()
    assert log, "freeze file was never committed"
    freeze_commit = log[-1]
    names = _git("show", "--name-only", "--format=", freeze_commit).splitlines()
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json" in names
    assert f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json" in names
    assert not any(n.startswith("results/evaluation/operational_resume_")
                   for n in names), "claim-bearing record committed with freeze"
    assert not any("item2_precondition_gate" in n for n in names)
    # every freeze pin matched at resume start (recorded pre-repair)
    sv = _load(OUT / f"snapshot_verification_{RUN}.json")
    assert sv["checks"]["pins_all_match"] is True
    # after repair, only the three intended paths differ from the freeze pins
    pins = frz["pins_frozen_before_execution"]
    changed = sorted(
        rel for rel, want in pins.items()
        if not rel.startswith("mount:") and _sha(REPO / rel) != want)
    assert changed == sorted([
        "evaluation/minimal_ret_ca_benchmark.py",
        "evaluation/state/evaluation.json",
        "state/evaluation.json",
    ]), changed
    for rel, want in pins.items():
        if rel.startswith("mount:"):
            assert _sha(Path(rel.split(":", 1)[1])) == want, rel


def test_snapshot_verification_and_producer_delta() -> None:
    sv = _load(OUT / f"snapshot_verification_{RUN}.json")
    c = sv["checks"]
    assert sv["verdict"] == "SNAPSHOT_VERIFIED_WITH_DISCLOSED_PRODUCER_OVERWRITE"
    assert c["snapshot_manifest_files"] == 48
    assert c["snapshot_files_match_manifest"] == 47
    assert len(c["snapshot_mismatches"]) == 1
    assert c["snapshot_mismatches"][0]["path"] == "state/evaluation.json"
    assert c["snapshot_mismatches"][0]["working_tree_sha256"] == STATE_OVERWRITE_SHA
    assert c["origin_resumed_team_ref_value"] == SNAP_HEAD
    assert c["origin_resumed_team_ref_matches_snapshot_head"] is True
    assert c["origin_resumed_audit_ref_value"] is None
    assert c["producer_delta_out_of_scope"] == []
    assert c["producer_delta_paths_count"] > 0
    assert c["state_twin_matches_accepted_pin"] is True
    assert c["prerepair_prior_contract"]["n_passed"] == 16
    assert c["prerepair_accepted_instrument_test_statuses"][0]["status"] == "IMPORT_ERROR"


def test_diagnosis_observed_audit_failure() -> None:
    d = _load(OUT / f"diagnosis_{RUN}.json")
    assert d["H1"]["holds"] is True
    assert d["H2"]["holds"] is True
    assert d["H3"]["holds"] is True
    assert d["H4"]["holds"] is True
    obs = d["H1"]["observed"]
    assert obs["team_job"]["id"] == 155459875503
    assert obs["team_job"]["conclusion"] == "success"
    assert all(s["conclusion"] == "success" for s in obs["team_job"]["steps"])
    assert obs["team_step6_run_lane_cycle"]["duration_s"] == 3110
    assert obs["audit_job"]["id"] == 155490217416
    assert obs["audit_job"]["conclusion"] == "failure"
    assert obs["audit_step5_independent_audit"]["conclusion"] == "failure"
    assert obs["audit_step5_independent_audit"]["duration_s"] == 16
    assert obs["audit_step6_enforce_scope_gate"]["conclusion"] == "skipped"
    assert obs["audit_step7_persist_audit"]["conclusion"] == "skipped"
    assert obs["integrate_job"]["conclusion"] == "skipped"
    assert obs["resilience_job"]["conclusion"] == "success"
    assert obs["audit_annotations"] == ["Process completed with exit code 1."]
    assert obs["wrapper_lex_annotations_in_audit"] == []
    assert len(obs["wrapper_lex_annotations_in_team"]) == 3
    assert obs["job_log_endpoint_http_status"] == [403, 403]
    assert d["failure_classes"][0]["class"] == "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5"
    assert "INFERRED" in d["failure_classes"][0]["mechanism"]
    assert d["verdict_of_resumed_run"] == "NONE_ISSUED_NO_GATE_NO_PROMOTION"


def test_instrument_falsification_and_repair() -> None:
    f = _load(OUT / f"instrument_falsification_{RUN}.json")
    assert f["verdict"] == "PRODUCER_INSTRUMENT_INVALID_NOT_FROZEN_PREDICATES"
    assert f["n_rows"] == 66
    assert f["frozen_predicate_histogram"] == {"D2_letterhead_zone": 2}
    assert f["frozen_rows_with_defects"] == 2
    assert f["frozen_sound_rows"] == 64
    assert f["producer_predicate_histogram"] == {
        "D2_letterhead_zone": 23, "D3_markup_residue": 25,
        "D4_language_marker_mismatch": 57}
    assert f["producer_rows_with_defects"] == 66
    assert f["producer_sound_rows"] == 0
    assert f["producer_committed_measurement"]["n_verified"] == 66
    assert f["producer_committed_measurement"]["n_defective"] == 105
    assert f["producer_replay"]["exit_code"] == 1
    assert f["producer_replay"]["measurement_matches_committed"] is True
    assert f["disagreement_count"] == 64
    b = f["bstger_SK_2023_49"]
    assert b["occurrences"] == 9
    assert b["frozen_defects_any"] is False
    assert b["producer_flags_any"] is True
    # repair: accepted instrument restored byte-exact; replacement re-homed
    assert _sha(REPO / "evaluation/minimal_ret_ca_benchmark.py") == ACCEPTED_INSTRUMENT_SHA
    probe = REPO / "evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py"
    assert _sha(probe) == PRODUCER_INSTRUMENT_SHA
    r = _load(OUT / f"rehomed_producer_instrument_{RESUMED}.json")
    assert r["verdict"] == "INSTRUMENT_RESTORED_AND_OVERWRITES_REHOMED"
    assert r["deleted_anything"] is False
    assert r["restored"]["byte_identical_to_parent_blob"] is True
    assert r["rehomed_producer_instrument"]["byte_identical_to_original_blob"] is True
    assert r["rehomed_overwritten_state"]["byte_identical_to_original_blob"] is True
    ow = REPO / ("results/evaluation/state_overwrite_50388500859/"
                 "state_evaluation_as_written_0ea1dd7e.json")
    assert _sha(ow) == STATE_OVERWRITE_SHA


def test_items_v68_verdicts() -> None:
    i1 = _load(OUT / f"item1_claim_recheck_{RUN}.json")
    assert i1["verdict"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert i1["falsifier_reexecuted_by_this_run"] is False
    i2 = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert i2["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert i2["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert i2["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert i2["conditional_remeasure_executed"] is False
    assert i2["falsifier_d2_probe_174k_executed"] is False
    assert all(i2["controls_holds"].values()), i2["controls_holds"]
    assert i2["product_mount_head"].startswith("fe3e1030")
    gate = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i3["verdict"] == "ITEM3_RECORD_UNTOUCHED"
    assert i3["edited_by_this_run"] is False
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    assert i4["verdict"] == "ITEM4_REPORT_ONLY"
    assert all(v is False for v in i4["posture_flags"].values())
    assert i4["gate_authored"] is False
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i5["verdict"] == "ITEM5_HONOURED"
    assert i5["conditional_remeasure_executed"] is False


def test_reused_and_accepted_tests() -> None:
    reused = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert reused["counts"]["n_passed"] == 16
    assert reused["counts"]["n_failed"] == 3
    assert reused["counts"]["n_unsupported"] == 5
    assert reused["counts"]["n_files"] == 3
    assert reused["counts_match_prior"] is True
    assert reused["negative_results_preserved"] is True
    acc = _load(OUT / f"accepted_instrument_test_comparison_{RUN}.json")
    assert acc["verdict"] == "ACCEPTED_INSTRUMENT_TEST_RESTORED"
    assert acc["pre_repair"] == "IMPORT_ERROR"
    assert acc["import_error_gone"] is True
    assert acc["post_restore"]["n_failed"] == 0
    assert acc["post_restore"]["n_passed"] >= 4
    prior = _load(ORCH_ROOT / f"{RUN}_prior_contract_execution.json")
    assert prior["verdict"] == "SHIM_PASS"
    assert prior["n_passed"] == 19
    assert prior["n_failed"] == 0


def test_state_update_is_additive_only() -> None:
    u = _load(OUT / f"state_update_{RUN}.json")
    assert u["verdict"] == "STATE_RESTORED_ADDITIVELY_FROM_TWIN"
    assert u["additive_only"] is True
    assert u["keys_removed"] == []
    assert u["keys_existing_modified"] == []
    assert u["new_evidence_paths_missing_on_disk"] == []
    assert u["twin_byte_identical"] is True
    assert u["accepted_run_id_unchanged"] is True
    assert u["direction_version_unchanged"] is True
    assert u["cycle_status_unchanged"] is True
    assert u["next_recommendation_unchanged"] is True
    assert u["keys_base"] == 285
    assert u["keys_after"] == 293
    assert u["evidence_refs_before"] == 1539
    assert u["evidence_refs_after"] == 1589
    assert u["state_sha256_before"] == STATE_OVERWRITE_SHA
    assert set(u["keys_added"]) == {
        f"operational_resume_{RUN}", f"state_sha256_before_{RUN}",
        f"prior_next_recommendation_before_{RUN}",
        f"resume_chain_head_before_{RUN}",
        f"evidence_refs_added_by_{RUN}",
        f"evidence_refs_added_count_{RUN}",
        f"evidence_refs_total_before_{RUN}",
        "state_overwrite_50388500859",
    }


def test_state_machine_readable_fields_and_refs() -> None:
    s = _load(REPO / "state/evaluation.json")
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert s["accepted_run_id"] == 40258497460
    assert s["evidence_tier"] == "ACCEPTED"
    assert s["owner_decision_required"] is False
    assert "evidence_refs_count" not in s
    e = s[f"operational_resume_{RUN}"]
    assert e["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert e["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert e["deliverables"]["item2"] == "NOT_YET_DISCRIMINATING"
    assert e["deliverables"]["conditional_remeasure_executed"] is False
    assert e["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                            "owner_decision_required": False,
                            "packet_admitted": False,
                            "ready_for_owner_session": False}
    ow = s["state_overwrite_50388500859"]
    assert ow["keys_before"] == 285 and ow["keys_as_overwritten"] == 16
    assert ow["keys_removed"] == 269
    assert ow["evidence_refs_before"] == 1539
    assert ow["evidence_refs_as_overwritten"] == 28
    assert ow["evidence_refs_removed"] == 1511
    assert ow["overwritten_evidence_refs_count_field"] == 1541
    assert len(ow["overwritten_missing_refs"]) == 5
    assert ow["sha_before_overwrite"] == STATE_TWIN_BEFORE_SHA
    assert ow["sha_as_overwritten"] == STATE_OVERWRITE_SHA
    assert _sha(REPO / "state/evaluation.json") == _sha(
        REPO / "evaluation/state/evaluation.json")
    missing = [r for r in s["evidence_refs"] if not (REPO / r).exists()]
    assert missing == [], missing
    nested = _load(OUT / f"nested_evidence_refs_{RUN}.json")
    assert nested["verdict"] == "ALL_EVIDENCE_REFS_RESOLVE"
    assert nested["unresolved_count"] == 0
    assert nested["nested_all_resolve"] is True


def test_rest_captures_manifest_is_complete() -> None:
    man = _load(ORCH / "MANIFEST.json")
    assert man["token_shaped_matches"] == 0
    assert len(man["captures"]) == 12
    for c in man["captures"]:
        p = ORCH / c["file"]
        assert p.is_file(), c["file"]
        assert _sha(p) == c["sha256"], c["file"]
    assert any(c["http_status"] == 403 and c["file"].startswith("joblog_")
               for c in man["captures"])
    assert sum(1 for c in man["captures"] if c["http_status"] == 200) == 8
    live = _load(ORCH / "live_recheck_annotations_155450281982.json")
    assert len(live) == 3
    assert any("LEX_MODEL_AUTH_FAILURE" in a["message"] for a in live)
    assert any("LEX_MODEL_ROTATE" in a["message"] for a in live)
    jobs = _load(ORCH / f"jobs_{RESUMED}.json")["jobs"]
    by = {j["name"]: j for j in jobs}
    assert by["team"]["conclusion"] == "success"
    assert by["audit"]["conclusion"] == "failure"
    run = _load(ORCH / f"run_{RESUMED}.json")
    assert run["conclusion"] == "failure"


def test_report_and_correction_exist_and_state_claim_ceiling() -> None:
    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    corr = REPO / "reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md"
    assert rep.is_file() and corr.is_file()
    text = rep.read_text(encoding="utf-8")
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in text
    assert "no gate is issued by this lane" in text
    assert "human_gate_ready=FALSE" in text
    ctext = corr.read_text(encoding="utf-8")
    assert "REPORT-ONLY" in ctext
    assert "UNREPRODUCED" in ctext


def test_auditor_namespace_and_control_plane_untouched() -> None:
    changed = set()
    st = _git("status", "--porcelain", "-uall")
    for ln in st.splitlines():
        if ln.strip():
            changed.add(ln[3:])
    diff = _git("diff", "--name-only", SNAP_HEAD, "HEAD")
    for ln in diff.splitlines():
        if ln.strip():
            changed.add(ln.strip())
    bad_audit = [p for p in changed
                 if p.startswith("reports/audit/") or p.startswith("results/audit/")]
    bad_github = [p for p in changed if p.startswith(".github/")]
    out_scope = [p for p in changed if not p.startswith(ALLOW_PREFIXES)]
    assert bad_audit == []
    assert bad_github == []
    assert out_scope == [], out_scope
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
