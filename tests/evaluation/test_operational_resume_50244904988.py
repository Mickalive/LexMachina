"""Contract tests for the operational resume of snapshot run 50244280745.

Run 50244904988 resumes the persisted producer snapshot of run 50244280745
(team ref 1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96).  That snapshot was
published by the always-run 'Persist team snapshot' step after the team job
conclusion failed on the wrapper's zero-delta guard (rc 67) in its only failing
step 'Run lane cycle'; 'Validate active MVP producer state' and 'Enforce lane
write scope' were skipped, and audit/integrate were skipped.  This cycle
root-causes the failure from CAPTURED JOB-LOG SIGNATURE BYTES, verifies the
persisted snapshot (byte-identical to predecessor run 50239776208's verified
snapshot), preserves predecessor work and v68 item-(1), re-executes the
committed predecessor contract suite unchanged, and records the v68 item-(2)
carried-forward NOT_YET_DISCRIMINATING decision.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest
absent in the producer image) and under pytest where available.  Every
assertion reads committed bytes or captured API/log metadata; no
benchmark/falsifier/D2 probe/174k run is performed and no frozen file is
edited.
"""
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50244904988"
RESUMED = "50244280745"
PREDECESSOR = "50239776208"
SNAPSHOT_HEAD = "1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}
STATE_PIN = "0e71d2eadef353df9b89731b76e2387455823e8ab1db589eaf6cef37a2b693d7"
EVIDENCE_REFS_AT_FREEZE = 1013
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
CAPTURE_DIR = f"results/evaluation/orchestration/{RUN}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
PRED_PACK = "results/evaluation/operational_resume_50233797072"
ITEM2_PRED = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
ITEM2_SHA = "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2"


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _sha(rel):
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def _git(*args):
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60, check=False)
    return r.stdout


def test_state_twins_additive_stamp_and_prior_preserved():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b, "state twins must be byte-identical"
    s = json.loads(a)
    assert s["direction_version"] == 68
    assert s["cycle_status"] != "INITIALIZED"
    assert s["accepted_run_id"] == 40258497460
    assert s["continue_recommended"] is False
    refs = s["evidence_refs"]
    assert s["evidence_refs_n"] == len(refs)
    assert len(refs) == len(set(refs)), "evidence_refs must not contain duplicates"
    # additive stamp of this run, without overwriting earlier resume records
    assert s["github_run_advance_50244904988"] == RUN
    assert s["resumed_run_id_previous_50244904988"] == RESUMED
    assert s["state_sha256_before_50244904988"] == STATE_PIN
    assert s["evidence_refs_total_before_50244904988"] == EVIDENCE_REFS_AT_FREEZE
    assert "prior_next_recommendation_before_50244904988" in s
    assert len(s["evidence_refs_added_by_50244904988"]) >= 25
    for r in s["evidence_refs_added_by_50244904988"]:
        assert r in refs, r
    rec = s["operational_resume_50244904988"]
    assert rec["resumed_snapshot_run_id"] == RESUMED
    assert rec["snapshot_head"] == SNAPSHOT_HEAD
    assert rec["diagnosis"] == "ZERO_DELTA_GUARD_RC67_UNDER_LEX_REQUIRE_DELTA"
    assert rec["diagnosis_confidence"] == "LOG_PROVEN"
    assert "No auditor verdict exists" in rec["not_a_verdict"]
    assert RESUMED in s["next_recommendation"]
    assert "NOT_YET_DISCRIMINATING" in s["next_recommendation"]
    # every prior resume record remains untouched
    old = s["operational_resume_50239776208"]
    assert old["resumed_snapshot_run_id"] == "50233797072"
    assert old["diagnosis"] == "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78"
    older = s["operational_resume_50233797072"]
    assert older["resumed_snapshot_run_id"] == "50229837146"
    assert older["diagnosis"] == "AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT"
    assert s["resumed_run_id_previous_50239776208"] == "50233797072"
    assert s["github_run_advance_50239776208"] == PREDECESSOR
    assert s["prior_next_recommendation_before_50239776208"]
    # core refs of this run are present in state
    for r in (f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
              f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
              f"{RUN_DIR}/verification_{RUN}.json",
              f"{RUN_DIR}/write_scope_{RUN}.json",
              f"{RUN_DIR}/{RUN}_nested_evidence_refs.json",
              f"{RUN_DIR}/state_integrity_gate_{RUN}.json",
              f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json"):
        assert r in refs, r


def test_orchestration_failure_root_cause_is_log_proven():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h1 = v["H1"]
    assert h1["diagnosis"] == "ZERO_DELTA_GUARD_RC67_UNDER_LEX_REQUIRE_DELTA"
    assert h1["diagnosis_confidence"] == "LOG_PROVEN"
    assert h1["run_conclusion"] == "failure"
    assert str(h1["run_head_sha"]).startswith("3ce2de33")
    tj = h1["team_job"]
    assert tj["id"] == 154964080138
    assert tj["conclusion"] == "failure"
    assert tj["failed_steps"] == ["Run lane cycle"]
    assert tj["run_lane_cycle_step_conclusion"] == "failure"
    assert tj["validate_state_step_conclusion"] == "skipped"
    assert tj["write_scope_step_conclusion"] == "skipped"
    assert tj["clean_junk_step_conclusion"] == "success"
    assert tj["persist_snapshot_step_conclusion"] == "success"
    assert h1["audit_job"]["id"] == 154966037892
    assert h1["audit_job"]["conclusion"] == "skipped"
    assert h1["integrate_job"]["id"] == 154966038246
    assert h1["integrate_job"]["conclusion"] == "skipped"
    assert h1["resilience_job"]["id"] == 154966036600
    assert h1["resilience_job"]["conclusion"] == "success"
    assert h1["no_audit_ref"] is True
    assert h1["no_gate_file"] is True
    assert h1["not_audit_verdict"] is True
    assert h1["not_write_scope_failure"] is True
    assert h1["not_mvp_state_validation_failure"] is True
    assert h1["not_work_quantum_expiry"] is True
    assert h1["not_provider_quota_team_death"] is True
    assert h1["not_product_defect"] is True
    assert h1["not_evaluation_lane_defect"] is True
    assert h1["unauthenticated_team_log_probe_http_status"] == 403
    lines = h1["log"]["signature_lines"]
    assert lines["resume_from_env_last"]["line_no"] == 270
    assert "RESUME_FROM: 50239776208" in lines["resume_from_env_last"]["text"]
    assert lines["require_delta_exports_present"] is True
    assert lines["require_delta_export_last"]["line_no"] == 259
    assert "export LEX_REQUIRE_DELTA=1" in lines["require_delta_export_last"]["text"]
    assert lines["zero_delta_error_last"]["line_no"] == 2708
    assert "##[error]LEX_ZERO_DELTA_REPAIR" in lines["zero_delta_error_last"]["text"]
    assert lines["exit_67_last"]["line_no"] == 2709
    assert "Process completed with exit code 67." in lines["exit_67_last"]["text"]
    assert lines["working_tree_clean_last"]["line_no"] == 2739
    assert "nothing to commit, working tree clean" in \
        lines["working_tree_clean_last"]["text"]
    assert lines["branch_switched_last"]["line_no"] == 2737
    assert f"cycle/core/evaluation/{RESUMED}/team" in lines["branch_switched_last"]["text"]
    assert lines["quoted_work_quantum_warning_count"] == 6
    assert lines["quoted_work_quantum_max_line"] == 2694
    assert lines["quoted_work_quantum_lines_before_final_signature"] is True
    assert lines["quoted_exit_78_count"] == 4
    assert lines["provider_usage_limit_count"] == 0
    assert "LEX_ZERO_DELTA_REPAIR" in lines["last_two_step_outcome_lines"][0]
    assert "exit code 67" in lines["last_two_step_outcome_lines"][1]
    assert h1["log"]["source_log_sha256"] == \
        "8e75e3070944ff6db079ae99ff74ab29dc97890663734a795e96280917251758"
    assert h1["log"]["source_log_bytes"] == 272322
    assert h1["log"]["source_log_line_count"] == 2784
    assert h1["log"]["credential_material_absent"] is True
    assert h1["log"]["full_bytes_committed"] is False
    assert h1["annotations"]["real_failure_signature_present"] is True
    assert h1["annotations"]["quoted_predecessor_warning_annotation_present"] is True
    # predecessor audit-leg context (provider usage limit -> why this resume chain)
    pred = h1["predecessor_audit_context"]
    assert pred["audit_job_id"] == 154963573105
    assert pred["audit_job_conclusion"] == "failure"
    assert pred["log_sha256"] == \
        "998b26fa1058183ee99343772b9b810b8c2676cb130ea252b16d22084ed37937"
    assert pred["provider_usage_limit_present"] is True
    assert pred["agent_failed_rc1_present"] is True


def test_capture_manifest_and_no_credential_material():
    m = _load(f"{CAPTURE_DIR}/MANIFEST.json")
    assert str(m["run_id"]) == RUN
    assert str(m["resumed_run_id"]) == RESUMED
    assert m["snapshot_head"] == SNAPSHOT_HEAD
    files = m["files"]
    assert files[f"run_{RESUMED}.json"]["http_status"] == 200
    assert files[f"run_{RESUMED}.json"]["sha256"] == \
        "f0380dc702de79f31bd97a15d8ee072e681f8ad66631f98841313e33d2f51104"
    assert files[f"jobs_{RESUMED}.json"]["http_status"] == 200
    assert files[f"jobs_{RESUMED}.json"]["sha256"] == \
        "b8e7fc66f4463e8f62243bddf15e5727eb22e773e7e466ccd8a829cbe10baece"
    assert files["logs_probe_team_job_154964080138_unauth.txt"]["http_status"] == 403
    assert files["annotations_team_job_154964080138.json"]["http_status"] == 200
    assert files["team_job_154964080138_run50244280745_signature_extract.json"]["sha256"] == \
        "00167af89ceb80b5dae0f7b368f9da0eea10d6c6c7a0fba77f056d3a991a69fa"
    assert any(l.get("http_status") == 403 for l in m["limitations"])
    run = _load(f"{CAPTURE_DIR}/run_{RESUMED}.json")
    run = run.get("workflow_run", run)
    assert run["id"] == 50244280745
    assert run["conclusion"] == "failure"
    jobs = {j["name"]: j for j in _load(f"{CAPTURE_DIR}/jobs_{RESUMED}.json")["jobs"]}
    assert jobs["team"]["id"] == 154964080138
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
    ext = _load(f"{CAPTURE_DIR}/team_job_154964080138_run50244280745_signature_extract.json")
    assert ext["schema"] == "lex-evaluation-team-job-log-signature-extract/1"
    assert str(ext["run_id"]) == RUN and str(ext["resumed_run_id"]) == RESUMED
    assert ext["job_id"] == 154964080138
    assert ext["log"]["full_bytes_committed"] is False
    assert ext["log"]["credential_material_absent"] is True
    # no credential material may be persisted in any captured byte
    for p in (REPO / CAPTURE_DIR).iterdir():
        if p.is_file():
            raw = p.read_bytes()
            assert b"ghs_" not in raw and b"github_pat_" not in raw, p.name


def test_v68_item1_correction_preserved_not_rederived():
    s = _load("state/evaluation.json")
    assert CORRECTION_NOTE in s["evidence_refs"]
    assert (REPO / CORRECTION_NOTE).is_file()
    assert _sha(CORRECTION_NOTE) == CORRECTION_SHA
    assert _load(f"{RUN_DIR}/verification_{RUN}.json")["H4"]["v68_item1"][
        "sha_matches_pin"] is True


def test_v68_item2_carried_forward_not_yet_discriminating():
    g = _load(ITEM2_PRED)
    assert _sha(ITEM2_PRED) == ITEM2_SHA
    assert g["schema"] == "lex-evaluation-v68-item2-precondition-gate/2"
    assert g["verdict"] == "NOT_YET_DISCRIMINATING"
    assert g["exit_code"] == 0
    assert g["failed_controls"] == []
    pre = g["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    assert "EXECUTE_ITEM2 iff P1 AND P2 AND P3" in pre["decision_rule"]
    assert g["set_relation_REQUIREMENT_16"]["deficit_roles"] == {"server/served": 1}
    assert g["set_relation_REQUIREMENT_16"]["superset"] is False
    assert g["set_relation_REQUIREMENT_16"]["per_role"]["server/served"] == {
        "frozen": 4, "post_repair": 3, "satisfied": False, "deficit": 1}
    pkt = g["packet_of_record"]
    assert pkt["verdict"] == "VACUOUS_NO_COUNTER_CANDIDATES"
    assert pkt["n_scored_counter_candidates_total"] == 0
    assert g["product_mount_head"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
    assert g["falsifier_reexecuted"] is False
    assert g["d2_path_scope_probe_reexecuted"] is False
    assert g["universal_174k_benchmark_rerun"] is False
    assert g["frozen_edit"] is False
    assert g["frozen_bar_moved"] is False
    assert g["serve_verdict_issued"] is False
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    assert v["H3"]["decision"] == "NOT_YET_DISCRIMINATING"
    assert v["H3"]["conditional_re_measure_executed"] is False
    assert v["H3"]["falsifier_reexecuted"] is False
    assert v["H3"]["d2_path_scope_probe_reexecuted"] is False
    assert v["H3"]["synthetic_stand_in"] is False
    assert v["H3"]["product_mount_unchanged"] is True


def test_predecessor_pack_preserved_byte_identically():
    assert _sha(f"{PRED_PACK}/verification_50239776208.json") == \
        "f4d22c802bc08f33cbe997b05ffe6eb5bd74849a737023d328196fe92705f023"
    assert _sha(f"{PRED_PACK}/verification_50239776208_post_update.json") == \
        "ccdc1a8c988e2979bd570f10daf11caf08ecf5a43045241b8570caf2d87a8d81"
    assert _sha(f"{PRED_PACK}/summary_50239776208.json") == \
        "bbb7ccdc94aaee771f056320bf3feb4da0fbcd14e9e6cd333c7fc1292a9d4d11"
    assert _load(f"{PRED_PACK}/summary_50239776208.json")["summary_verdict"] == \
        "SNAPSHOT_50233797072_VERIFIED_AUDIT_READY"
    assert _sha("reports/evaluation/OPERATIONAL_RESUME_50239776208_AUDIT_READY.md") == \
        "d98def77de7fed3ade0c875fcc1ee77daecfcc3a5527048d04e8739da96b723b"
    assert _sha("results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json") == \
        "65d5698f533eac827bd2c41843ac716f66ec2c2ff0a945d059f9154590359ec3"
    reuse = _load("results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json")
    assert reuse["multilingual_provenance_totals"] == {
        "n_passed": 43, "n_failed": 1, "n_skipped": 0, "n_unsupported": 4}
    assert reuse["no_benchmark_rerun"] is True and reuse["no_frozen_edit"] is True
    assert _sha("results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json") == \
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0"


def test_predecessor_contract_suite_reexecuted_unchanged():
    r = _load(f"results/evaluation/orchestration/{RUN}_recheck_predecessor_contract.json")
    assert r["verdict"] == "SHIM_PASS"
    assert r["n_passed"] == 12 and r["n_failed"] == 0
    assert r["n_unsupported"] == 0 and r["n_absent"] == 0
    assert r["n_files"] == 1
    assert r["pytest_available"] is False
    assert r["results"][0]["test_file"] == \
        "tests/evaluation/test_operational_resume_50239776208.py"
    assert r["results"][0]["n_passed"] == 12
    assert r["results"][0]["n_failed"] == 0
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    assert v["H4"]["predecessor_contract_suite_recheck"]["verdict"] == "SHIM_PASS"
    assert v["H4"]["predecessor_contract_suite_recheck"]["n_passed"] == 12


def test_verification_records_present_and_pass():
    pre = _load(f"{RUN_DIR}/verification_{RUN}.json")
    post = _load(f"{RUN_DIR}/verification_{RUN}_post_update.json")
    for v in (pre, post):
        assert v["schema"] == "lex-evaluation-operational-resume/1"
        assert v["run_id"] == RUN and v["resumed_snapshot_run_id"] == RESUMED
        assert v["verdict"] == f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
        assert v["exit_code"] == 0
        assert v["failed_checks"] == []
        assert all(v["checks"].values())
        assert v["H1"]["diagnosis"] == "ZERO_DELTA_GUARD_RC67_UNDER_LEX_REQUIRE_DELTA"
        assert v["H3"]["decision"] == "NOT_YET_DISCRIMINATING"
        assert v["no_benchmark_falsifier_d2_or_174k_run"] is True
        assert v["no_model_inference_call"] is True
        assert v["frozen_edit"] is False
        assert v["bar_moved"] is False
        assert v["serve_verdict_issued"] is False
        assert v["posture_unchanged"] is True
        assert v["H2"]["head_is_snapshot"] is True
        assert v["H2"]["twins_byte_identical"] is True
        assert v["H2"]["freeze_input_pins_all_hold"] is True
        assert v["H2"]["predecessor_pack"]["verdict_ok"] is True
        assert v["H2"]["product_mount"]["head_matches_pin"] is True
        assert v["H2"]["product_mount"]["clean_worktree"] is True
        assert v["H2"]["product_mount"]["state_product_json_matches_pin"] is True
        assert v["H2"]["product_mount"]["leg_module_matches_pin"] is True
        assert v["H2"]["nested_refs_baseline"]["top_level_missing_n"] == 0
        assert v["H2"]["nested_refs_baseline"]["within_baseline"] is True
        assert v["H4"]["frozen_hashes"]["RULES_LABEL_ok"] is True
        assert v["H4"]["frozen_hashes"]["RULES_GEOMETRY_ok"] is True
        assert v["H4"]["frozen_hashes"]["instrument_ok"] is True
        assert v["H4"]["v68_item1"]["sha_matches_pin"] is True
        assert v["H4"]["predecessor_contract_suite_recheck"]["verdict"] == "SHIM_PASS"
    assert pre["phase"] == "pre" and post["phase"] == "post"
    assert pre["H2"]["state_sha256"] == STATE_PIN
    assert pre["H2"]["state_update_record_present"] is False
    assert pre["H2"]["evidence_refs_n_field"] == EVIDENCE_REFS_AT_FREEZE
    assert post["H2"]["state_update_record_present"] is True
    assert post["H2"]["state_sha256"] != STATE_PIN
    assert post["H2"]["evidence_refs_n_field"] == post["H2"]["evidence_refs_len"]


def test_integrity_gates_and_nested_refs_pass():
    for name in (f"state_integrity_gate_{RUN}.json",
                 f"state_integrity_gate_{RUN}_post_update.json"):
        g = _load(f"{RUN_DIR}/{name}")
        assert g["verdict"] == "ALL_CHECKS_PASS", name
        assert g["failed"] == [], name
        assert g["n_passed"] == g["n_checks"], name
    for name in (f"{RUN}_nested_evidence_refs.json",
                 f"{RUN}_nested_evidence_refs_post_update.json"):
        n = _load(f"{RUN_DIR}/{name}")
        assert n["n_top_level_unresolved"] == 0, name
        assert n["top_level_unresolved"] == [], name
        assert n["n_unresolved"] <= 6, name
        assert n["resolution_counts"].get("UNRESOLVED", 0) <= 6, name
    for name in (f"{RUN}_nested_evidence_refs_wrapper.json",
                 f"{RUN}_nested_evidence_refs_post_update_wrapper.json"):
        w = _load(f"{RUN_DIR}/{name}")
        assert w["verdict"] == "UNRESOLVED_REFS_PRESENT"
        assert w["duplicates_n"] == 0
        assert w["within_baseline"] is True
        assert w["instrument_exit_code"] == 1
        assert w["top_level_unresolved_n"] == 0


def test_write_scope_pre_pass():
    ws = _load(f"{RUN_DIR}/write_scope_{RUN}.json")
    assert ws["verdict"] == "SCOPE_CHECK_PASS"
    assert ws["out_of_scope"] == []
    assert ws["snapshot_head_is_resume_base"] is True
    for p in ws["changed_paths"]:
        assert (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
                or p.startswith("results/evaluation/")
                or p.startswith("reports/evaluation/")
                or p == "state/evaluation.json"), p


def test_no_claim_bearing_artifact_mutated_in_tracked_tree():
    existed = set(_git("ls-tree", "-r", "--name-only", SNAPSHOT_HEAD).splitlines())
    out = _git("diff", "--name-only", SNAPSHOT_HEAD).splitlines()
    allowed = set(STATE_FILES)
    illegal = [p for p in out if p.strip() and p in existed and p not in allowed]
    assert illegal == [], illegal
    for protected in (".github", "state/model_health.json",
                      "state/factory_direction.json",
                      "evaluation/frozen_bars",
                      "evaluation/counter_evidence_quality_benchmark.py",
                      "results/audit/evaluation/CYCLE_40258497460_GATE.json",
                      "results/evaluation/v68_item2_precondition_gate/50239776208.json",
                      "evaluation/OPERATIONAL_RESUME_50239776208_FREEZE_V1.json"):
        changed = _git("diff", "--name-only", SNAPSHOT_HEAD, "--", protected).strip()
        assert changed == "", (protected, changed)
    for path, sha in (
            ("evaluation/frozen_bars/RULES_LABEL.json",
             "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"),
            ("evaluation/frozen_bars/RULES_GEOMETRY.json",
             "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"),
            ("evaluation/counter_evidence_quality_benchmark.py",
             "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"),
            ("results/audit/evaluation/CYCLE_40258497460_GATE.json",
             "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964")):
        assert _sha(path) == sha, path
    gate = _load("results/audit/evaluation/CYCLE_40258497460_GATE.json")
    assert gate["gate"] == "PASS"
    assert gate["safe_to_integrate"] is True
    assert gate["required_fixes"] == []


def test_no_gate_no_serve_no_posture_change():
    s = _load("state/evaluation.json")
    for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
              "owner_decision_required", "packet_admitted"):
        assert s.get(k) is False, k
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert s.get("audit_status") in (None, "PENDING_INDEPENDENT_AUDIT")
    assert s["accepted_run_id"] == 40258497460
    assert s["continue_recommended"] is False
    assert (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md").is_file()


def test_state_update_record_consistent():
    u = _load(f"{RUN_DIR}/state_update_{RUN}.json")
    s = _load("state/evaluation.json")
    assert u["state_sha256_before_this_run"] == STATE_PIN
    assert u["state_sha256_after_this_run"] == \
        hashlib.sha256((REPO / "state/evaluation.json").read_bytes()).hexdigest()
    assert u["twins_byte_identical_after_write"] is True
    assert u["evidence_refs_total_before"] == EVIDENCE_REFS_AT_FREEZE
    assert u["evidence_refs_total_after"] == s["evidence_refs_n"]
    assert u["evidence_refs_added_count"] == len(u["evidence_refs_added"])
    assert u["evidence_refs_added"] == s["evidence_refs_added_by_50244904988"]
    assert u["prior_operational_resume_preserved"] == "50233797072"
    assert u["prior_resumed_run_id_field_preserved"] == "50233797072"
    assert u["prior_next_recommendation_preserved"] is True
