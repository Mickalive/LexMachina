#!/usr/bin/env python3
"""Contract tests for operational-resume run 50332727115 (v68 evaluation lane).

Plain pytest-style tests executed under evaluation/no_pytest_runner.py (pytest is
absent in the producer image). No test mutates the repository, edits a frozen
artifact, or executes a benchmark/falsifier. The state-dependent cases run after
the additive state update of this run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50332727115"
RESUMED = "50323914367"
PRED = "50320794545"
SNAP_HEAD = "75e266a1922d7fdcb8a27209e0d0fbde9cddf289"
BASELINE_COMMIT = "161ff41e6a003f5792fec0a566163f14c911db58"

HYP_SHA = "da0fc2a835e918c1eab470c9587bc4622129976bd9d12444e414db61c99c1602"
FREEZE_SHA = "beff4067ee864ed45bb8e7aee528300d7f9159a86cc400716ff567b472ac3752"
STATE_AT_SNAPSHOT_SHA = "fdafb263db187991cd33e2b7ea6b3ca0a7566f0717516ebcd165914d59e14d46"
STATE_FINAL_SHA = "77c90d82ab90ddc729ec3e7c94ff01df030bcb9445332f818f7b3167ffddcee1"
BASELINE_STATE_SHA = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"

FROZEN_PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/no_pytest_runner.py":
        "c12097da9d910574380b32c5dafa371a3b24ec14ef2551d92bb9453b8ed57584",
}
REUSED_TEST_PINS = {
    "tests/evaluation/test_multilingual_counter_probe_validity.py":
        "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5",
    "tests/evaluation/test_mount_provenance_gate.py":
        "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd",
    "tests/evaluation/test_audit_correction_verification.py":
        "c81e1a5b91532e183f59870e898c85c4c8bacd2802190de8b31665b23f9befd5",
}
PRIOR_PINS = {
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/bypass_clause_correction/40113448025.json":
        "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json":
        "0752e3a901469683ace4212e89bbb0a2c557a750cd2bc094ca84396f0e5d7bed",
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json":
        "bd7c0ce5686804bcbb68c03f0598bc6fdfef186bc913697220892e6694425622",
    f"evaluation/operational_resume_{RESUMED}.py":
        "571cbd1187337b6eae01cb81dce27e1bc57be312ef3d880eb85a38434da07c95",
    f"tests/evaluation/test_operational_resume_{RESUMED}.py":
        "5a7d17702e8bcb1a925875cec90fb59afd183bd663874c6dfff19e76fa6c555f",
}


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_first_pair_and_pins():
    hyp_path = f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    freeze_path = f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    assert sha(hyp_path) == HYP_SHA
    assert sha(freeze_path) == FREEZE_SHA
    freeze = load(freeze_path)
    assert freeze["hypothesis"]["path"] == hyp_path
    assert freeze["hypothesis"]["sha256"] == HYP_SHA
    assert freeze["frozen_before_claim_bearing_execution"] is True
    assert freeze["commit_order"].startswith("This freeze pair is committed FIRST")
    assert freeze["resumed_snapshot_run_id"] == RESUMED
    assert freeze["resumed_snapshot_head"] == SNAP_HEAD
    assert freeze["mode"] == "OPERATIONAL_RESUME"
    assert freeze["direction_version"] == 68
    hyp = load(hyp_path)
    assert hyp["resumed_snapshot_run_id"] == RESUMED
    assert hyp["resumed_snapshot_head"] == SNAP_HEAD
    assert hyp["predecessor_run_id"] == PRED
    disclosed = " ".join(hyp["pre_freeze_probes_disclosed"])
    assert "BEFORE this hypothesis" in disclosed
    assert "0 token-shaped matches" in disclosed
    assert "before any claim-bearing artifact" in freeze["commit_order"]


def test_snapshot_preservation_and_prior_artifacts_unchanged():
    sv = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json")
    assert sv["verdict"] == "SNAPSHOT_PRESERVED_AND_VERIFIED"
    assert sv["head_parent_is_snapshot"] is True
    assert sv["verified_snapshot_head_via_head_parent"] == SNAP_HEAD
    assert sv["all_pins_match"] is True
    assert sv["state_at_snapshot"]["state_sha256"] == STATE_AT_SNAPSHOT_SHA
    assert sv["state_at_snapshot"]["twins_byte_identical"] is True
    assert sv["state_at_snapshot"]["keys"] == 251
    assert sv["state_at_snapshot"]["evidence_refs"] == 1258
    assert sv["baseline_state"]["commit"] == BASELINE_COMMIT
    assert sv["baseline_state"]["sha256"] == BASELINE_STATE_SHA
    assert sv["baseline_state"]["keys"] == 249
    assert sv["baseline_state"]["evidence_refs"] == 1230
    add = sv["additive_vs_baseline"]
    assert add["keys_added"] == [
        "operational_resume_50323914367", "state_sha256_before_50323914367"]
    assert add["keys_removed"] == []
    assert add["refs_removed_count"] == 0
    assert add["refs_added_count"] == 28
    delta = sv["snapshot_delta_from_baseline"]
    assert delta["n_paths"] == 43
    assert delta["out_of_scope_paths"] == []
    assert delta["state_twins_only_modified"] == [
        "evaluation/state/evaluation.json", "state/evaluation.json"]
    assert sv["missing_referenced_files_at_snapshot"] == [
        f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    ]
    for rel, pin in sv["prior_artifacts_present"].items():
        assert sha(rel) == pin, rel
    for rel, rec in sv["pinned_files"].items():
        assert rec["matches"] is True, rel
        assert sha(rel) == rec["pin"], rel


def test_diagnosis_quantum_expiry_and_wrapper_sha_correction():
    d = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert d["resumed_snapshot_run_id"] == RESUMED
    assert d["resumed_snapshot_head"] == SNAP_HEAD
    assert "QUANTUM-EXPIRY" in d["defect_class"]
    assert "OPERATIONAL" in d["defect_class"]
    assert "NOT an audit verdict" in d["what_this_is_not"]
    assert d["run_record"]["status"] == "completed"
    assert d["run_record"]["conclusion"] == "failure"
    assert d["run_record"]["updated_at"] == "2026-12-18T15:59:31Z"
    fl = d["failing_leg"]
    assert fl["job_id"] == 155233696733
    assert fl["step_number"] == 6
    assert fl["step"] == "Run lane cycle"
    assert fl["step_conclusion"] == "failure"
    assert fl["step_started_at"] == "2026-12-18T15:14:04Z"
    assert fl["step_completed_at"] == "2026-12-18T15:59:09Z"
    assert fl["step_duration_s"] == 2705
    assert fl["expected_quantum_s"] == 2700
    assert fl["step_overhead_over_quantum_s"] == 5
    assert fl["exit_code"] == 78
    assert "2705 s" in fl["duration_disclosure"]
    assert "exactly 2700" not in fl["failure_mechanism"]
    assert "2705 s" in fl["failure_mechanism"]
    assert fl["steps_skipped"] == [
        "Validate active MVP producer state", "Enforce lane write scope"]
    assert fl["persist_step"]["conclusion"] == "success"
    assert fl["job_log"]["http_status"] == 403
    assert fl["job_log"]["retrievable"] is False
    msgs = fl["annotation_messages"]
    assert "Process completed with exit code 78." in msgs
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2332" in msgs
    assert "Agent quantum ended cleanly; workflow must snapshot and resume rather than hang." in msgs
    w = d["wrapper_sha_verification"]
    assert w["raw_bytes_sha256"] == "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e"
    assert w["raw_matches_freeze_pin"] is True
    assert w["workflow_matches_freeze_pin"] is True
    assert w["stripped_bytes_sha256"] == "96a4de0d3a9fda78ff42dd84f3b26a9488cc28e3fc0ba3bf579731331100437b"
    assert w["prior_50323914367_diagnosis_recorded_sha"] == w["stripped_bytes_sha256"]
    assert w["prior_50323914367_diagnosis_matches_pin"] is False
    dev = d["freeze_prediction_deviations"]
    assert len(dev) == 1
    assert "2705" in dev[0]["observed"]
    assert "byte-exact" in dev[0]["disposition"]
    assert d["job_chain"]["team"]["conclusion"] == "failure"
    assert d["job_chain"]["audit"]["conclusion"] == "skipped"
    assert d["job_chain"]["integrate"]["conclusion"] == "skipped"
    assert d["job_chain"]["resilience"]["conclusion"] == "success"
    assert d["promotion_checks"]["audit_ref_present_for_resumed"] is False
    assert d["promotion_checks"]["accept_commits_for_resumed"] == []
    cls = d["classification"]
    assert any("2705 s" in x for x in cls["ESTABLISHED"])
    assert not any("exactly 2700" in x for x in cls["ESTABLISHED"])
    assert any("403" in x for x in cls["ESTABLISHED"])


def test_residual_defects_and_prior_artifact_preservation():
    r = load(f"results/evaluation/operational_resume_{RUN}/residual_defects_{RUN}.json")
    assert r["run_id"] == RUN
    assert r["resumed_snapshot_run_id"] == RESUMED
    assert r["n_defects"] == 5
    by_id = {x["id"]: x for x in r["defects"]}
    assert set(by_id) == {
        "D1_MISSING_REFERENCED_ARTIFACTS",
        "D2_NESTED_REFERENCE_ACCOUNTING",
        "D3_WRITE_SCOPE_FALSE_POSITIVE",
        "D4_STATE_SERIALIZATION_DRIFT",
        "D5_WRAPPER_SHA_FALSE_MISMATCH",
    }
    ev3 = by_id["D3_WRITE_SCOPE_FALSE_POSITIVE"]["evidence"]
    assert ev3["prior_write_scope_pre"]["passed"] is False
    assert ev3["prior_write_scope_post"]["passed"] is False
    mech = ev3["mechanical_reproduction"]
    assert mech["raw_porcelain_first_line"] == " M evaluation/operational_resume_50323914367.py"
    assert mech["after_line3_slice"] == "valuation/operational_resume_50323914367.py"
    assert mech["workflow_bash_line3_without_strip"] == "evaluation/operational_resume_50323914367.py"
    assert mech["recorded_phantom_matches"] is True
    assert "strip()" in mech["root_cause"]
    ov = ev3["prior_state_stamp_overclaim"]
    assert ov["value"] == "state predicate and write scope PASS pre and post"
    assert ov["actual_prior_write_scope_passed"] == {"pre": False, "post": False}
    ev5 = by_id["D5_WRAPPER_SHA_FALSE_MISMATCH"]["evidence"]
    assert ev5["raw_matches_freeze_pin"] is True
    assert ev5["prior_matches_freeze_pin"] is False
    assert ev5["prior_recorded_sha"] == ev5["stripped_text_sha256"]
    assert ev5["prior_contract_test_failing_case"] == (
        "test_diagnosis_classifies_audit_leg_and_discloses_log_limitation")
    # prior artifacts untouched, including the historical false write-scope records
    for rel, pin in r["prior_artifacts_left_unchanged"].items():
        assert sha(rel) == pin, rel
    ws_pre = load(f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RESUMED}_pre.json")
    assert ws_pre["passed"] is False
    assert ws_pre["out_of_scope_paths"] == [
        "valuation/operational_resume_50323914367.py"]
    prior_diag = load(f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json")
    assert prior_diag["annotation_evidence"]["wrapper_sha_matches_freeze_pin"] is False


def test_backfilled_prior_contract_closure_and_honest_negative():
    closure = load(f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json")
    assert closure["subject_run_id"] == RESUMED
    assert closure["status_at_snapshot"] == "ABSENT"
    assert closure["closed_by_run_id"] == RUN
    assert "no claim is made that it ran in 50323914367" in closure["provenance"]
    pt = closure["prior_run_contract_test"]
    assert pt["sha256"] == PRIOR_PINS[f"tests/evaluation/test_operational_resume_{RESUMED}.py"]
    assert pt["not_edited_by_this_run"] is True
    assert pt["executed_in_run"] == RUN
    assert pt["verdict"] == "SHIM_FAIL"
    assert pt["n_files"] == 1
    assert pt["n_files_failed"] == 1
    assert pt["n_cases_passed"] == 10
    assert pt["n_cases_failed"] == 2
    assert pt["n_cases_unsupported"] == 0
    names = {c["name"] for c in pt["failing_cases"]}
    assert names == {
        "test_diagnosis_classifies_audit_leg_and_discloses_log_limitation",
        "test_workflow_validations_reproduced_with_literal_jq",
    }
    assert "wrapper-sha" in pt["freeze_expectation_disclosure"]
    raw_path = f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json"
    raw = load(raw_path)
    assert raw["run_id"] == RUN
    assert raw["verdict"] == "SHIM_FAIL"
    assert sha(raw_path) == pt["shim_record_sha256"]
    assert "NEGATIVE RESULT PRESERVED" in closure["disposition"]
    # backfilled report carries provenance and does not pretend to be written in 50323914367
    rep = (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md").read_text(
        encoding="utf-8")
    assert "backfilled closure" in rep
    assert "Provenance:" in rep
    assert "2705 s" in rep
    assert "D5" in rep or "wrapper_sha_matches_freeze_pin" in rep
    assert "SHIM_FAIL" in rep
    assert "PENDING FINAL WRITE" not in rep


def test_item1_recheck_preserves_standing_record():
    for rel, pin in PRIOR_PINS.items():
        if rel in (
            "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "results/evaluation/bypass_clause_correction/40113448025.json",
            "results/evaluation/counter_authority_falsify_v68/68.json",
        ):
            assert sha(rel) == pin, rel
    rec = load(f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json")
    assert rec["verdict"] == (
        "ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED")
    assert rec["note"]["byte_exact"] is True
    assert rec["note"]["not_edited_by_this_run"] is True
    assert rec["falsifier_reexecuted"] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["frozen_edits"] == []
    assert rec["bars_moved"] == []
    b = rec["bundle_mount_recomputation"]
    assert b["byte_exact"] is True
    assert b["sha256"] == "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
    span = b["provenance_counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_candidates"] == 1
    assert span["n_selected"] == 0
    assert span["n_abstained"] == 1
    assert span["abstained_ids"] == ["gr_gerichte_ERZ 2010 25"]
    row = b["claims_population_row"]
    assert row["decision_id"] == "gr_gerichte_ERZ 2010 25"
    assert row["counter_evidence_verified"] is True
    assert rec["companion_instrument_40113448025"]["sha256"] == (
        "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086")
    assert rec["companion_instrument_40113448025"]["commit_attribution_gap_disclosed"] is True


def test_item2_gate_stays_not_yet_discriminating():
    g = load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert g["verdict"] == "NOT_YET_DISCRIMINATING"
    assert g["exit_code"] == 0
    pre = g["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert "EXECUTE_ITEM2 iff P1 AND P2 AND P3" in pre["decision_rule"]
    assert g["failed_controls"] == []
    assert all(v["holds"] for v in g["controls"].values())
    assert g["falsifier_reexecuted"] is False
    assert g["d2_path_scope_probe_reexecuted"] is False
    assert g["universal_174k_benchmark_rerun"] is False
    assert g["serve_verdict_issued"] is False
    assert g["run_id"] == "50239776208"  # content run id convention
    ex = load(f"results/evaluation/operational_resume_{RUN}/item2_gate_execution_{RUN}.json")
    assert ex["run_id"] == RUN
    assert ex["exit_code"] == 0
    assert ex["verdict"] == "NOT_YET_DISCRIMINATING"


def test_reused_tests_counts_match_prior_and_files_unchanged():
    for rel, pin in REUSED_TEST_PINS.items():
        assert sha(rel) == pin, rel
    rec = load(f"results/evaluation/orchestration/{RUN}_pytest_shim.json")
    assert rec["run_id"] == RUN
    assert rec["verdict"] == "SHIM_FAIL"
    assert rec["n_files"] == 3
    assert rec["n_passed"] == 16
    assert rec["n_failed"] == 3  # failed files
    assert rec["n_unsupported"] == 5
    per = {r["test_file"]: r for r in rec["results"]}
    assert (per["tests/evaluation/test_multilingual_counter_probe_validity.py"]["n_passed"],
            per["tests/evaluation/test_multilingual_counter_probe_validity.py"]["n_failed"],
            per["tests/evaluation/test_multilingual_counter_probe_validity.py"]["n_unsupported"]) == (6, 1, 1)
    assert (per["tests/evaluation/test_mount_provenance_gate.py"]["n_passed"],
            per["tests/evaluation/test_mount_provenance_gate.py"]["n_failed"],
            per["tests/evaluation/test_mount_provenance_gate.py"]["n_unsupported"]) == (8, 1, 4)
    assert (per["tests/evaluation/test_audit_correction_verification.py"]["n_passed"],
            per["tests/evaluation/test_audit_correction_verification.py"]["n_failed"],
            per["tests/evaluation/test_audit_correction_verification.py"]["n_unsupported"]) == (2, 2, 0)
    cmp_ = load(f"results/evaluation/operational_resume_{RUN}/reused_test_comparison_{RUN}.json")
    assert cmp_["counts_match_prior"] is True
    assert cmp_["negative_results_preserved"] is True
    assert cmp_["current"]["n_passed"] == 16
    assert cmp_["current"]["n_failed"] == 3
    assert cmp_["current"]["n_unsupported"] == 5


def test_workflow_validations_reproduced_literal_pre_post():
    pre = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre.json")
    post = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json")
    for tag, rec, state_sha in (
        ("pre", pre, STATE_AT_SNAPSHOT_SHA),
        ("post", post, STATE_FINAL_SHA),
    ):
        assert rec["passed"] is True, tag
        assert rec["exit_code"] == 0, tag
        assert rec["phase"] == tag
        assert rec["state_sha256"] == state_sha, tag
        assert "jq -e" in rec["command"]
        assert "--argjson dirv 68" in rec["command"]
        assert "(.direction_version // -1) == $dirv" in rec["command"]
        assert "jq-" in rec["jq_version"]
    for tag in ("pre", "post"):
        ws = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_{tag}.json")
        assert ws["passed"] is True, tag
        assert ws["out_of_scope_paths"] == [], tag
        assert ws["workflow_exit_code"] == 0, tag
        assert ws["workflow_exit_if_failed"] == 3
        for p in ws["paths"]:
            assert p.startswith(("evaluation/", "tests/evaluation/", "results/evaluation/",
                                 "reports/evaluation/", "data/evaluation/", "state/evaluation.json"))
    pre_ws = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json")
    assert pre_ws["n_paths"] == 1


def test_state_additive_canonical_twins_and_posture():
    a = (REPO / "state/evaluation.json").read_text(encoding="utf-8")
    b = (REPO / "evaluation/state/evaluation.json").read_text(encoding="utf-8")
    assert a == b
    assert hashlib.sha256(a.encode("utf-8")).hexdigest() == STATE_FINAL_SHA
    st = json.loads(a)
    # canonical serialization and baseline-first key order with appended additions
    assert a == json.dumps(st, indent=2, ensure_ascii=False) + "\n"
    assert list(st.keys())[:3] == [
        "accepted_run_id", "accepted_run_id_advance", "accepted_run_id_advance_40261335674"]
    assert list(st.keys())[-2:] == [
        "operational_resume_50332727115", "state_sha256_before_50332727115"]
    assert len(st) == 253
    assert len(st["evidence_refs"]) == 1288
    assert len(set(st["evidence_refs"])) == 1288
    for ref in st["evidence_refs"]:
        assert (REPO / ref).exists(), ref
    upd = load(f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json")
    assert upd["keys_before"] == 251
    assert upd["keys_after"] == 253
    assert upd["refs_before"] == 1258
    assert upd["refs_after"] == 1288
    assert upd["n_refs_added_this_run"] == 30
    assert upd["keys_removed_vs_snapshot"] == []
    assert upd["keys_removed_vs_baseline"] == []
    assert upd["refs_removed_vs_snapshot"] == []
    assert upd["refs_removed_vs_baseline"] == []
    assert upd["additive_only"] is True
    assert upd["twins_byte_identical"] is True
    assert upd["proposed_run_id"] == RUN
    assert "indent=2" in upd["serialization"]["format"]
    assert st["state_sha256_before_" + RUN] == STATE_AT_SNAPSHOT_SHA
    assert st["direction_version"] == 68
    assert st["cycle_status"] == "COMPLETE"
    assert st["continue_recommended"] is False
    assert st["evidence_tier"] == "ACCEPTED"
    assert st["accepted_run_id"] == 40258497460
    assert st["current_cycle_audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert st["proposed_run_id"] == RUN
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert st[flag] is False, flag
    stamp = st["operational_resume_" + RUN]
    assert stamp["resumed_snapshot_run_id"] == RESUMED
    assert stamp["resumed_snapshot_head"] == SNAP_HEAD
    assert stamp["freeze_first"] is True
    assert stamp["resumed_not_restarted"] is True
    assert stamp["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert "2705 s wall time" in stamp["promotion_failure_diagnosis"]
    assert "D5_wrapper_sha_false_mismatch" in stamp["residual_defects_closed_additively"]
    assert "0 keys removed" in stamp["state_repair"]
    # prior stamp preserved byte-for-byte in value (including its overclaim)
    prior_stamp = st["operational_resume_" + RESUMED]
    assert prior_stamp["workflow_validations_reproduced"] == (
        "state predicate and write scope PASS pre and post")
    assert prior_stamp["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"


def test_nested_evidence_refs_all_resolve_and_annotated_nonpaths():
    n = load(f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json")
    assert n["run_id"] == RUN
    assert n["state_sha256"] == STATE_FINAL_SHA
    assert n["verdict"] == "ALL_RESOLVE"
    assert n["n_unresolved_total"] == 0
    assert n["top_level"]["n"] == 1288
    assert n["top_level"]["n_unique"] == 1288
    assert n["top_level"]["duplicates"] == 0
    assert n["top_level"]["n_unresolved"] == 0
    assert n["top_level"]["unresolved"] == []
    assert n["nested"]["n_lists_seen"] >= 1
    assert n["nested"]["n_unresolved"] == 0
    assert n["nested"]["unresolved"] == []
    assert n["nested"]["n_non_path_values_ignored"] >= 7
    annotated = n["nested"]["annotated_historical_strings"]
    assert len(annotated) >= 7
    bases = {a["base_path"] for a in annotated}
    assert "results/evaluation/counter_authority_falsify_v68/68.json" in bases
    assert "evaluation/retrieval_gate/frozen_retrieval_benchmark.json" in bases


def test_public_rest_captures_manifest_and_no_credentials():
    base = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
    man = load(f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json")
    assert man["auth"].startswith("unauthenticated public GET only")
    assert man["github_state_written"] is False
    statuses = {}
    for e in man["entries"]:
        body = (base / e["file"]).read_bytes()
        assert hashlib.sha256(body).hexdigest() == e["sha256"]
        assert len(body) == e["n_bytes"]
        text = body.decode("utf-8", errors="replace")
        assert "ghp_" not in text and "ghs_" not in text and "github_pat_" not in text
        assert "AKIA" not in text
        statuses[e["file"]] = e["http_status"]
    assert len(man["entries"]) == 6
    assert statuses["job_logs_155233696733.json"] == 403
    assert statuses["run_50323914367.json"] == 200
    assert statuses["run_50332727115.json"] == 200
    assert sum(1 for v in statuses.values() if v == 200) == 5
    assert sum(e["token_shaped_matches"] for e in man["entries"]) == 0


def test_frozen_files_untouched_no_gate_no_forbidden_rerun():
    for rel, pin in FROZEN_PINS.items():
        assert sha(rel) == pin, rel
    for rel, pin in PRIOR_PINS.items():
        if rel in (
            "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "results/evaluation/bypass_clause_correction/40113448025.json",
            "results/evaluation/counter_authority_falsify_v68/68.json",
            f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
            f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
            f"evaluation/operational_resume_{RESUMED}.py",
            f"tests/evaluation/test_operational_resume_{RESUMED}.py",
        ):
            assert sha(rel) == pin, rel
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RUN}.md").exists()
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    d = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    assert d["promotion_checks"]["ls_remote_rc"] == 0
    assert not any("/audit" in line for line in d["promotion_checks"]["ls_remote"])
    s = load(f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json")
    assert s["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert s["twins_byte_identical"] is True
    assert s["frozen_bars_untouched"] is True
    assert s["standing_record_untouched"] is True
    assert s["item1_note_byte_exact"] is True
    assert s["item2_verdict"] == "NOT_YET_DISCRIMINATING"
    assert s["gate_authored_by_producer"] is False
    assert s["residual_defects_diagnosed"] == 5
    assert s["step6_wall_time_s"] == 2705
    assert s["wrapper_quantum_s"] == 2700
    assert s["freeze_prediction_deviation_disclosed"] is True
    assert s["posture"] == {
        "packet_admitted": False, "machine_gate_ready": False,
        "human_gate_ready": False, "ready_for_owner_session": False,
        "owner_decision_required": False}
    assert s["tests"]["reused_shim"]["verdict"] == "SHIM_FAIL"
    assert s["tests"]["reused_shim"]["n_passed"] == 16
    assert s["tests"]["prior_contract_negative"]["verdict"] == "SHIM_FAIL"
    assert s["tests"]["prior_contract_negative"]["n_cases_failed"] == 2
    assert s["tests"]["prior_contract_negative"]["negative_result_preserved"] is True
    rep = (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md").read_text(
        encoding="utf-8")
    assert "OPERATIONAL RESUME - run " + RUN in rep
    assert "2705 s wall time" in rep
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in rep
    assert "PENDING FINAL WRITE" not in rep
    assert "Owner" not in rep and "owner_decision_required" in rep
