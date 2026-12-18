"""Contract tests for the operational resume of snapshot run 50233797072.

Run 50239776208 resumes the persisted producer snapshot of run 50233797072
(team ref b0762128917c18916ab68dacffe9de2faa62727f).  That snapshot was
published by the always-run 'Persist team snapshot' step after the team job
conclusion failed on work-quantum expiry (rc 78) in its only failing step
'Run lane cycle'; 'Validate active MVP producer state' and 'Enforce lane
write scope' were skipped, and audit/integrate were skipped.  This cycle
root-causes the failure from CAPTURED JOB-LOG SIGNATURE BYTES, finishes the
interrupted TEST-ONLY repair of the lane's predecessor contract suite
(preserving the draft record and the prior SHIM_FAIL artifact), reuses the
committed multilingual/provenance suites, and records the v68 item-(2)
precondition decision with a pre-frozen v2 gate (v1 preserved unmodified).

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
RUN = "50239776208"
RESUMED = "50233797072"
SNAPSHOT_HEAD = "b0762128917c18916ab68dacffe9de2faa62727f"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}
STATE_PIN = "3279d61c30e8831d0dd9f252625c37551094376d249ec36de9d81181e006cc36"
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
CAPTURE_DIR = f"results/evaluation/orchestration/{RUN}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
TEST_UNDER_REPAIR = "tests/evaluation/test_operational_resume_50233797072.py"
TEST_SHA_AT_SNAPSHOT = "745dd7bb2b37acef485810f8e94e7ce01f6bb0495e110029846b17e60595e95d"
TEST_SHA_REPAIRED = "fd0fda0db2ea19b1607a69bece6b9d766f120c41ec38c877d373651a1a5d2d18"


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
    assert s["github_run_advance_50239776208"] == RUN
    assert s["resumed_run_id_previous_50239776208"] == RESUMED
    assert s["state_sha256_before_50239776208"] == STATE_PIN
    assert s["evidence_refs_total_before_50239776208"] == 968
    assert "prior_next_recommendation_before_50239776208" in s
    assert len(s["evidence_refs_added_by_50239776208"]) >= 30
    for r in s["evidence_refs_added_by_50239776208"]:
        assert r in refs, r
    rec = s["operational_resume_50239776208"]
    assert rec["resumed_snapshot_run_id"] == RESUMED
    assert rec["snapshot_head"] == SNAPSHOT_HEAD
    assert rec["diagnosis"] == "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78"
    assert rec["diagnosis_confidence"] == "LOG_PROVEN"
    assert "No auditor verdict exists" in rec["not_a_verdict"]
    assert "50233797072" in s["next_recommendation"]
    assert "NOT_YET_DISCRIMINATING" in s["next_recommendation"]
    # every prior resume record remains untouched
    old = s["operational_resume_50233797072"]
    assert old["resumed_snapshot_run_id"] == "50229837146"
    assert old["diagnosis"] == "AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT"
    assert s["resumed_run_id_previous_50233797072"] == "50229837146"
    assert s["github_run_advance_50233797072"] == "50233797072"
    assert s["prior_next_recommendation_before_50233797072"]
    # core refs of this run are present in state
    for r in (f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
              f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
              f"{RUN_DIR}/verification_{RUN}.json",
              f"{RUN_DIR}/state_integrity_gate_{RUN}.json",
              f"{RUN_DIR}/write_scope_{RUN}.json",
              f"{RUN_DIR}/{RUN}_nested_evidence_refs.json",
              f"results/evaluation/v68_item2_precondition_gate/{RUN}.json"):
        assert r in refs, r


def test_orchestration_failure_root_cause_is_log_proven():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h1 = v["H1"]
    assert h1["diagnosis"] == "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78"
    assert h1["diagnosis_confidence"] == "LOG_PROVEN"
    assert h1["run_conclusion"] == "failure"
    assert str(h1["run_head_sha"]).startswith("8eb365d6")
    tj = h1["team_job"]
    assert tj["id"] == 154929849215
    assert tj["conclusion"] == "failure"
    assert tj["failed_steps"] == ["Run lane cycle"]
    assert tj["run_lane_cycle_step_conclusion"] == "failure"
    assert tj["validate_state_step_conclusion"] == "skipped"
    assert tj["write_scope_step_conclusion"] == "skipped"
    assert tj["clean_junk_step_conclusion"] == "success"
    assert tj["persist_snapshot_step_conclusion"] == "success"
    assert h1["audit_job"]["id"] == 154949189153
    assert h1["audit_job"]["conclusion"] == "skipped"
    assert h1["integrate_job"]["id"] == 154949189963
    assert h1["integrate_job"]["conclusion"] == "skipped"
    assert h1["resilience_job"]["id"] == 154949188338
    assert h1["resilience_job"]["conclusion"] == "success"
    assert h1["no_audit_ref"] is True
    assert h1["no_gate_file"] is True
    assert h1["not_audit_verdict"] is True
    assert h1["not_write_scope_failure"] is True
    assert h1["not_mvp_state_validation_failure"] is True
    assert h1["not_zero_delta_repair"] is True
    assert h1["not_provider_quota_team_death"] is True
    assert h1["not_product_defect"] is True
    assert h1["not_evaluation_lane_defect"] is True
    assert h1["unauthenticated_team_log_probe_http_status"] == 403
    # actual final signature cluster (last matching lines), not nested quotes
    lines = h1["log"]["signature_lines"]
    assert lines["attempt"]["line_no"] == 272
    assert "LEX_OX_ATTEMPT=1/8 quantum=2700s" in lines["attempt"]["text"]
    assert lines["model_pool_first"]["line_no"] == 271
    assert lines["warning"]["line_no"] == 5864
    assert lines["warning"]["text"].endswith(
        "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400")
    assert lines["exit_78"]["line_no"] == 5866
    assert "##[error]Process completed with exit code 78." in lines["exit_78"]["text"]
    post = _load(f"{RUN_DIR}/verification_{RUN}_post_update.json")
    plines = post["H1"]["log"]["signature_lines"]
    assert plines["warning"]["line_no"] == 5864
    assert plines["clean_end"]["line_no"] == 5865
    assert "Agent quantum ended cleanly; workflow must snapshot and resume" in \
        plines["clean_end"]["text"]
    assert plines["exit_78"]["line_no"] == 5866
    # direct capture: signature extract + its source-log metadata
    ext = _load(f"{CAPTURE_DIR}/team_job_154929849215_run50233797072_signature_extract.json")
    assert ext["schema"] == "lex-evaluation-team-job-log-signature-extract/1"
    assert str(ext["run_id"]) == RUN and str(ext["resumed_run_id"]) == RESUMED
    assert ext["job_id"] == 154929849215
    meta = ext["log"]
    assert meta["sha256"] == \
        "1a19d44622e25d0b3a408b82f9e50c8f2e46db2c003b74fa22ab49ef2b2a3062"
    assert meta["bytes"] == 527609
    assert meta["line_count"] == 5980
    assert meta["credential_material_absent"] is True
    assert meta["full_bytes_committed"] is False
    assert ext["signature_lines"]["work_quantum_expired"][-1]["line_no"] == 5864
    assert ext["signature_lines"]["quantum_ended_warning"][-1]["line_no"] == 5865
    assert ext["signature_lines"]["exit_78"][-1]["line_no"] == 5866
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400" in \
        ext["signature_lines"]["work_quantum_expired"][-1]["text"]
    assert "Process completed with exit code 78." in \
        ext["signature_lines"]["exit_78"][-1]["text"]


def test_capture_manifest_and_no_credential_material():
    m = _load(f"{CAPTURE_DIR}/MANIFEST.json")
    assert str(m["run_id"]) == RUN
    assert str(m["resumed_run_id"]) == RESUMED
    assert m["snapshot_head"] == SNAPSHOT_HEAD
    files = m["files"]
    assert files["run_50233797072.json"]["http_status"] == 200
    assert files["run_50233797072.json"]["sha256"] == \
        "85caaebf3199a2b6de6955d3ddc6fbf7997898587a24eb9e991ee5c7d661a3cd"
    assert files["jobs_50233797072.json"]["sha256"] == \
        "c5c235551891bbd85334a1f5577c8847bc93751271615ca55ea7b3c9f074fe8d"
    assert files["logs_probe_team_job_154929849215_unauth.txt"]["http_status"] == 403
    assert files["logs_probe_team_job_154929849215_unauth.txt"]["sha256"] == \
        "eb33485d28599807605118a29221fdfd58c48e041a1ad2aba74ae9c70646e289"
    assert files["team_job_154929849215_run50233797072_signature_extract.json"]["sha256"] == \
        "683e714134643b8638694c5dc64d5c05f472997401a079b64e57eb6593117fb5"
    assert any(l.get("http_status") == 403 for l in m["limitations"])
    # direct run/jobs capture assertions
    run = _load(f"{CAPTURE_DIR}/run_50233797072.json")
    run = run.get("workflow_run", run)
    assert run["id"] == 50233797072
    assert run["conclusion"] == "failure"
    jobs = {j["name"]: j for j in _load(f"{CAPTURE_DIR}/jobs_50233797072.json")["jobs"]}
    assert jobs["team"]["id"] == 154929849215
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"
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
    assert _load(f"{RUN_DIR}/verification_{RUN}.json")["H2"]["v68_item1"][
        "sha_matches_freeze_pin"] is True


def test_v68_item2_v2_gate_not_yet_discriminating_and_v1_preserved():
    g = _load(f"results/evaluation/v68_item2_precondition_gate/{RUN}.json")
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
    assert str(pkt["root"]).endswith("/39319405429/questions")
    assert pkt["root_present"] is True
    # C1 split stated BEFORE execution: both halves hold
    ctrl = g["controls"]
    assert ctrl["C1a_execution_stability"]["holds"] is True
    assert ctrl["C1b_hypothesis_currency_at_freeze"]["holds"] is True
    assert set(ctrl["C1a_execution_stability"].keys()) >= {"holds", "detail"}
    assert set(ctrl["C1b_hypothesis_currency_at_freeze"].keys()) >= {"holds", "detail"}
    assert g["pins_before"]["all_match"] is True
    assert g["pins_before"] == g["pins_after"]
    assert len(g["pins_before"]["checks"]) == 18
    assert g["product_mount_head"] == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
    assert g["hypothesis"]["sha256"] == \
        "2df1311679196709c44fa9421af6480bce032e7692c8b446f53e816ae65362fb"
    assert g["freeze"]["sha256"] == \
        "775e7623bdbd54ea64dea79d16e96378d85830ba5fe915f5ade84dbd322431b6"
    assert _sha(g["hypothesis"]["path"]) == g["hypothesis"]["sha256"]
    assert _sha(g["freeze"]["path"]) == g["freeze"]["sha256"]
    assert _sha("evaluation/v68_item2_precondition_gate_v2.py") == \
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca"
    # nothing executed / moved / served
    assert g["falsifier_reexecuted"] is False
    assert g["d2_path_scope_probe_reexecuted"] is False
    assert g["universal_174k_benchmark_rerun"] is False
    assert g["frozen_edit"] is False
    assert g["frozen_bar_moved"] is False
    assert g["serve_verdict_issued"] is False
    assert g["network_calls"] == 0
    assert all(v is False for v in g["posture"].values())
    # v1 gate artifacts are preserved unmodified; rerun reproduces its failure
    assert _sha(f"results/evaluation/v68_item2_precondition_gate/{RESUMED}.json") == \
        "6a40c5e2a168840ef3f4421ff51a6f3c944b61de81e0485fc1b851d93aa0051a"
    v1 = _load(f"results/evaluation/v68_item2_precondition_gate/{RESUMED}.json")
    assert v1["verdict"] == "INTEGRITY_FAILURE"
    assert v1["failed_controls"] == ["C1_frozen_family_pins_match"]
    assert _sha("evaluation/v68_item2_precondition_gate.py") == \
        "9c2b78c84abc02c06fd1e0ae6a7dcd5116086621d575369e51f18e17699ed3d2"
    assert _sha("evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json") == \
        "116230f0530f11b3dcf8763da374956d3fae12c34f61be2105df910ef01ccf5e"
    assert _sha(f"results/evaluation/v68_item2_precondition_gate/{RESUMED}_C1_pin_diagnosis.json") == \
        "7cc8646e24c7be0f5c85a5c87e43ff8bc8f4ba202fe69cbdee4d7c79f1ae4008"
    diag = _load(f"results/evaluation/v68_item2_precondition_gate/{RESUMED}_C1_pin_diagnosis.json")
    assert diag["mismatching_pin_n"] == 1
    assert diag["no_frozen_edit"] is True and diag["no_bar_moved"] is True
    assert _sha(f"results/evaluation/v68_item2_precondition_gate/{RUN}_v1_as_written_reexec.json") == \
        "5549f3a0df97d510fba122c8eab88636409ccd3009b1d6c32db8f3d146c3c81c"
    reexec = _load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_v1_as_written_reexec.json")
    assert reexec["verdict"] == "INTEGRITY_FAILURE"
    assert reexec["failed_controls"] == ["C1_frozen_family_pins_match"]


def test_predecessor_pack_and_clobbered_file_preserved():
    pred = "results/evaluation/operational_resume_50229837146"
    assert _sha(f"{pred}/summary_50233797072.json") == \
        "80ea193e9b6fe4db06510beb47c062c55be91aaa1804a43896e6d433fbc4c353"
    assert _sha(f"{pred}/verification_50233797072.json") == \
        "d800e530efb49aa4c7705a721acecaf29df53b4963d0f70f1174990c2fd8af86"
    assert _sha(f"{pred}/verification_50233797072_post_update.json") == \
        "e2c2ed8d6fbe09988d9c13b4d4ea239695a7b0e129b3cff6e63c30bbefec3b9c"
    assert _sha(f"{pred}/50233797072_nested_evidence_refs.json") == \
        "eef12b6d5a7d6239d8cc64f157e5fac0008ed0ba06c03d2202672b856abd0f09"
    assert _sha(f"{pred}/50233797072_nested_evidence_refs_post_update.json") == \
        "3fa5376579ca9c22f3fcc72c1737d61b97d5eebd28a581a3311c9758dc1330d8"
    assert _sha(f"{pred}/state_integrity_gate_50233797072.json") == \
        "0bf75e7da6bb06b4ab8964ae48016f1b30349e3c4e118af90caaa0aed59f46ba"
    assert _sha(f"{pred}/state_integrity_gate_50233797072_post_update.json") == \
        "b98e905491a80a24f6b58c924ad0718886f875ac9556483b9138ec544ef4f1bd"
    assert _sha(f"{pred}/write_scope_50233797072.json") == \
        "21d6507dbdc3fff2813908dba2aded36b253b284f714a5f8c32dffff898c3ef0"
    assert _load(f"{pred}/summary_50233797072.json")["summary_verdict"] == \
        "SNAPSHOT_50229837146_VERIFIED_AUDIT_READY"
    assert (REPO / "reports/evaluation/OPERATIONAL_RESUME_50233797072_AUDIT_READY.md").is_file()
    # the prior run's SHIM_FAIL record and the restored clobber-target stay byte-identical
    assert _sha("results/evaluation/orchestration/50233797072_contract_recheck.json") == \
        "a39c328d5f7d733971b25429b2192147e68e0ed55436a7503ac65a40501be337"
    assert _sha("results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json") == \
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0"
    assert _sha("results/evaluation/disclosure_provenance_crosscheck/50239776208_local_reexec.json") == \
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0"
    assert _sha("results/evaluation/orchestration/50233797072_reused_tests_multiling_prov.json") == \
        "54333bda76ad7bfa18bbcd99d0ae7b3a5f0225c6123b59300a6e4de5ea91b74b"


def test_reused_suites_and_contract_repair_v2():
    # repaired test bytes: snapshot blob vs worktree
    blob = subprocess.run(
        ["git", "show", f"{SNAPSHOT_HEAD}:{TEST_UNDER_REPAIR}"],
        cwd=REPO, capture_output=True, check=True).stdout
    assert hashlib.sha256(blob).hexdigest() == TEST_SHA_AT_SNAPSHOT
    assert _sha(TEST_UNDER_REPAIR) == TEST_SHA_REPAIRED
    # v2 repair record + new recheck, draft v1 preserved byte-identically
    assert _sha(f"results/evaluation/orchestration/{RUN}_contract_repair_record.json") == \
        "bd17dac4c5f720e7b001a44fd2a440a9fade13041e5e1a288c6d58410a691176"
    assert _sha(f"results/evaluation/orchestration/{RUN}_contract_recheck_50233797072.json") == \
        "34b97d34a4f27e0abde8df4838cbf629984354c5672d93f5d31583169e869fd9"
    assert _sha(f"results/evaluation/orchestration/{RUN}_contract_repair_record_v2.json") == \
        "d75197387534e0f31dc3d65edfebe5701f70c9935861020198318283968fbc92"
    assert _sha(f"results/evaluation/orchestration/{RUN}_contract_recheck_50233797072_v2.json") == \
        "9963f003aaae233169644295b3acf8c325b3027b5bba54da3ecba638e7a91a3c"
    assert _sha(f"results/evaluation/orchestration/{RUN}_contract_recheck_50233797072_v2_runlog.json") == \
        "79fdb844af2ff8d14e1515dc375600a9ad036cff4254b7c2296643f455d6fae1"
    draft = _load(f"results/evaluation/orchestration/{RUN}_contract_repair_record.json")
    v2 = _load(f"results/evaluation/orchestration/{RUN}_contract_repair_record_v2.json")
    assert draft["target_sha256_at_snapshot"] == \
        "f26e6d657a8aee712f237b444de92938e8b6fe925383efb92687c9c6e43e3b3d"
    assert v2["schema"] == "lex-evaluation-test-only-contract-repair/2"
    assert v2["target_sha256_at_snapshot"] == TEST_SHA_AT_SNAPSHOT
    assert v2["target_sha256_before_this_invocation"] == TEST_SHA_REPAIRED
    assert v2["target_sha256_repaired"] == TEST_SHA_REPAIRED
    assert v2["target_changed"] is True
    assert v2["snapshot_source"] == f"git show HEAD:{TEST_UNDER_REPAIR}"
    assert v2["snapshot_plus_repairs_reproduces_worktree"] is True
    sup = v2["supersedes_draft_record"]
    assert sup["sha256"] == \
        "bd17dac4c5f720e7b001a44fd2a440a9fade13041e5e1a288c6d58410a691176"
    assert sup["preserved_unmodified"] is True
    assert sup["draft_recheck_sha256"] == \
        "34b97d34a4f27e0abde8df4838cbf629984354c5672d93f5d31583169e869fd9"
    assert "provenance_defect" in sup and "correction" in sup
    assert [r["id"] for r in v2["repairs"]] == [
        "R1_nested_refs_key_names", "R2_predecessor_pack_directory",
        "R3_post_update_verification_filename",
        "R4_reused_test_comparison_semantics",
        "R5_reused_test_failure_key_and_subobject"]
    assert v2["n_repairs"] == 5
    assert v2["prior_recheck_preserved_unmodified"] is True
    assert v2["prior_recheck_verdict"] == "SHIM_FAIL"
    assert v2["prior_recheck_sha256_after"] == \
        "a39c328d5f7d733971b25429b2192147e68e0ed55436a7503ac65a40501be337"
    assert v2["test_only_repair"] is True
    assert v2["assertions_weakened"] is False
    assert v2["claim_bearing_artifacts_edited"] == []
    rk = v2["recheck"]
    assert rk["verdict"] == "SHIM_PASS"
    assert rk["n_passed"] == 12 and rk["n_failed"] == 0
    assert rk["n_unsupported"] == 0 and rk["returncode"] == 0
    assert rk["sha256"] == \
        "9963f003aaae233169644295b3acf8c325b3027b5bba54da3ecba638e7a91a3c"
    # reuse record: multilingual tuples match predecessor exactly; only the
    # repaired suite moves; pre-existing failures stay labelled
    assert _sha(f"results/evaluation/orchestration/{RUN}_reused_tests_multiling_prov.json") == \
        "65d5698f533eac827bd2c41843ac716f66ec2c2ff0a945d059f9154590359ec3"
    d = _load(f"results/evaluation/orchestration/{RUN}_reused_tests_multiling_prov.json")
    assert d["prior_50233797072_per_file_all_match"] is True
    cmp = d["prior_50233797072_per_file_comparison"]
    assert isinstance(cmp, dict) and len(cmp) == 5, sorted(cmp)
    assert all(v["match"] is True for v in cmp.values())
    assert d["multilingual_provenance_totals"] == {
        "n_passed": 43, "n_failed": 1, "n_skipped": 0, "n_unsupported": 4}
    assert d["resume_contract_prior_50233797072_deltas"] == {
        TEST_UNDER_REPAIR: {
            "prior": [6, 6, 0], "now": [12, 0, 0], "match": False,
            "delta": {"passed": 6, "failed": -6, "unsupported": 0}}}
    assert d["resume_contract_prior_50233797072_unchanged_match"] is True
    assert d["resume_contract_totals"] == {
        "n_passed": 67, "n_failed": 6, "n_skipped": 0, "n_unsupported": 0}
    assert d["disclosure_clobber_restore"]["restored_to_committed_bytes"] is True
    assert d["no_benchmark_rerun"] is True and d["no_frozen_edit"] is True
    failed = [r["test_file"] for r in d["multilingual_provenance"]["per_file"]
              if int(r.get("n_failed") or 0) > 0]
    assert failed == ["tests/evaluation/test_mount_provenance_gate.py"]
    assert [r["test_file"] for r in d["resume_contract"]["per_file"]
            if int(r.get("n_failed") or 0) > 0], \
        "pre-existing resume-contract failures disclosed"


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
        assert v["H1"]["diagnosis"] == "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78"
        assert v["H4"]["decision"] == "NOT_YET_DISCRIMINATING"
        assert v["H4"]["conditional_re_measure_executed"] is False
        assert v["H4"]["falsifier_reexecuted"] is False
        assert v["H4"]["d2_path_scope_probe_reexecuted"] is False
        assert v["no_benchmark_falsifier_d2_or_174k_run"] is True
        assert v["no_model_inference_call"] is True
        assert v["frozen_edit"] is False
        assert v["bar_moved"] is False
        assert v["serve_verdict_issued"] is False
        assert v["posture_unchanged"] is True
        assert v["H2"]["head_is_snapshot"] is True
        assert v["H2"]["twins_byte_identical"] is True
        assert v["H2"]["freeze_input_pins_all_hold"] is True
        assert v["H2"]["v68_item2"]["ok"] is True
        assert v["H2"]["v68_item2"]["verdict"] == "NOT_YET_DISCRIMINATING"
        assert v["H2"]["v68_item2"]["deficit_roles"] == {"server/served": 1}
        assert v["H2"]["v68_item2"]["packet_of_record"]["verdict"] == \
            "VACUOUS_NO_COUNTER_CANDIDATES"
        assert v["H2"]["contract_repair"]["ok"] is True
        assert v["H2"]["predecessor_pack"]["verdict_ok"] is True
        assert v["H2"]["v68_item1"]["sha_matches_freeze_pin"] is True
        assert v["H2"]["product_mount"]["head_prefix_ok"] is True
        assert v["H2"]["nested_refs_guard"]["top_level_unresolved_n"] == 0
        assert v["H2"]["nested_refs_guard"]["within_baseline"] is True
    assert pre["phase"] == "pre" and post["phase"] == "post"
    assert pre["H2"]["state_sha256"] == STATE_PIN
    assert pre["H2"]["state_update_record_present"] is False
    assert pre["H2"]["evidence_refs_n_field"] == 968
    assert post["H2"]["state_update_record_present"] is True
    assert post["H2"]["state_sha256"] != STATE_PIN
    assert post["H2"]["evidence_refs_n_field"] == post["H2"]["evidence_refs_len"]
    assert post["H2"]["evidence_refs_n_field"] >= 998


def test_integrity_gates_and_write_scope_pass():
    for name in (f"state_integrity_gate_{RUN}.json",
                 f"state_integrity_gate_{RUN}_post_update.json"):
        g = _load(f"{RUN_DIR}/{name}")
        assert g["verdict"] == "ALL_CHECKS_PASS", name
        assert g["failed"] == [], name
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
        # canonical guard exits 1 for UNRESOLVED_REFS_PRESENT while counts remain
        # within the recorded 6/0 baseline (matches run 50233797072 wrappers)
        assert w["instrument_exit_code"] == 1
        assert w["top_level_unresolved_n"] == 0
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
    allowed = set(STATE_FILES) | {TEST_UNDER_REPAIR}
    illegal = [p for p in out if p.strip() and p in existed and p not in allowed]
    assert illegal == [], illegal
    for protected in (".github", "state/model_health.json",
                      "state/factory_direction.json",
                      "evaluation/frozen_bars",
                      "evaluation/counter_evidence_quality_benchmark.py",
                      "results/audit/evaluation/CYCLE_40258497460_GATE.json",
                      "results/evaluation/v68_item2_precondition_gate/50233797072.json",
                      "evaluation/OPERATIONAL_RESUME_50233797072_FREEZE_V1.json"):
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
    assert u["evidence_refs_total_before"] == 968
    assert u["evidence_refs_total_after"] == s["evidence_refs_n"]
    assert u["evidence_refs_added_count"] == len(u["evidence_refs_added"])
    assert u["evidence_refs_added"] == s["evidence_refs_added_by_50239776208"]
    assert u["prior_operational_resume_preserved"] == "50229837146"
    assert u["prior_resumed_run_id_field_preserved"] == "50229837146"
    assert u["prior_next_recommendation_preserved"] is True
