"""Contract tests for the operational resume of snapshot run 50255851787.

Run 50262386568 resumes the persisted producer snapshot of run 50255851787
(team ref 1618c87fc3ac29ed6f46b234689ab28f9df2fc75).  That snapshot was
published by the always-run 'Persist team snapshot' step after a GREEN team job
(every step succeeded, including 'Validate active MVP producer state' and
'Enforce lane write scope'), but the run concluded failure because the AUDIT
job died at step 'Independent audit' (exit 1) on the OpenCode free-usage quota
at attempt 1/8; the audit-scope and persist-audit-snapshot steps were skipped,
so no gate file and no /audit ref exist and the run can never be promoted.

This cycle performs operational resume only: root-causes the audit-leg stop
from CAPTURED JOB-LOG SIGNATURE BYTES, verifies the snapshot against every
freeze pin, and closes the two audit-readiness gaps the snapshot left (nested
evidence-ref resolution, durable write-scope record) additively.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest
absent in the producer image) and under pytest where available.  Every
assertion reads committed bytes or captured API/log metadata; no
benchmark/falsifier/D2 probe/174k run is performed and no frozen file is
edited.
"""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50262386568"
RESUMED = "50255851787"
SNAPSHOT_HEAD = "1618c87fc3ac29ed6f46b234689ab28f9df2fc75"
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
OWN_CAP = f"results/evaluation/orchestration/{RUN}_github_api"
FROZEN_CAP = "results/evaluation/orchestration/50249177805_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM2 = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
ITEM2_SHA = "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
RULES_GEOMETRY_SHA = "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
GATE_SHA = "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"
FROZEN_PATTERN_SHA = "8ecb795c876cd227ad3344020bb2d274971c65657c871bd20c82775ec9ff4922"
FROZEN_MANIFEST_SHA = "bfea38b168433482efca66102da2858585db3794b90ca30ca0b9221ab7ff5b7c"
AUDIT_LOG_SHA = "e111b5707c02190e7d6f9d239b11b7cc252de318fa049c24573b73d56fc5c6dd"
AUDIT_JOB_ID = 155023250915
TEAM_JOB_ID = 155002114500
WRAPPER_SHA = "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e"
RESTORE_PINS = {
    "results/evaluation/operational_resume_50244280745/verification_50244904988.json":
        "24d9099b3a61024962258cb0c18bcd55f9b83bee5e7b68eb05921c093364649a",
    "results/evaluation/operational_resume_50244280745/verification_50244904988_post_update.json":
        "52d051ba92cbf24550a04c23f9cb9ddca8ca7286d75212b9192cc615a2561779",
    "results/evaluation/operational_resume_50244280745/verification_50244904988_clobbered_by_50248106584.json":
        "634ee8aa1065b649cdc5a761a012ff2b8fa7d75c06db58328f3bb2e90337719e",
    "results/evaluation/operational_resume_50244280745/verification_50244904988_post_update_clobbered_by_50248106584.json":
        "699edf1cb0225f244123c9c15e479c183c25be7d5bdcc4ebaf06723344cbc03e",
}


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _sha(rel):
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def test_state_twins_stamp_and_prior_records_preserved():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b, "state twins must be byte-identical"
    s = json.loads(a)
    assert s["direction_version"] == 68
    assert s["cycle_status"] == "COMPLETE"
    assert s["accepted_run_id"] == 40258497460
    assert s["continue_recommended"] is False
    refs = s["evidence_refs"]
    assert len(refs) == len(set(refs)), "evidence_refs must not contain duplicates"
    assert not [r for r in refs if not (REPO / r).exists()], "unresolved refs"
    rec = s["operational_resume_50255851787"]
    assert rec["run_id"] == RUN
    assert rec["executed_by_run"] == RUN
    assert rec["resumed_snapshot_run_id"] == RESUMED
    assert rec["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert rec["verification_verdict"] == "SNAPSHOT_50255851787_VERIFIED_AUDIT_READY"
    assert rec["accepted_run_id_changed"] is False
    assert rec["frozen_edits"] == [] and rec["bars_moved"] == []
    assert rec["serve_verdict_issued"] is False
    assert rec["capture_counts"] == {
        "combined_n_runs": 10, "combined_n_quota_error": 10,
        "audit_branches_existing_for_evaluation": 0, "audit_log_sha256": AUDIT_LOG_SHA}
    # prior resume records untouched (additive stamp only)
    assert s["operational_resume_50249177805"]["resumed_snapshot_run_id"] == "50249177805"
    assert s["operational_resume_50249177805"]["verification_verdict"] == \
        "SNAPSHOT_50249177805_VERIFIED_AUDIT_READY"
    assert s["operational_resume_50244904988"]["resumed_snapshot_run_id"] == "50244280745"
    assert "NOT_YET_DISCRIMINATING" in s["next_recommendation"]
    assert RESUMED in s["next_recommendation"]
    for r in (f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
              f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
              f"evaluation/orchestration_capture_{RUN}.py",
              f"evaluation/operational_resume_{RUN}.py",
              f"{RUN_DIR}/diagnosis_{RESUMED}.json",
              f"{RUN_DIR}/verification_{RESUMED}.json",
              f"{RUN_DIR}/write_scope_{RESUMED}.json",
              f"{RUN_DIR}/state_update_{RESUMED}.json",
              f"{RUN_DIR}/summary_{RESUMED}.json",
              f"{OWN_CAP}/MANIFEST.json",
              f"{OWN_CAP}/audit_job_{AUDIT_JOB_ID}_signature_extract.json",
              f"{OWN_CAP}/audit_leg_failure_pattern_EXTENSION.json",
              f"{OWN_CAP}/quota_regex_test.json",
              f"{OWN_CAP}/run_step_table.json",
              f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
              f"results/evaluation/orchestration/{RUN}_nested_evidence_refs_shallow_clone_negative.json",
              f"results/evaluation/orchestration/{RUN}_nested_evidence_refs_shallow_clone_NEGATIVE_WRAPPER.json",
              f"tests/evaluation/test_operational_resume_{RUN}.py"):
        assert r in refs, r
    # the report and the shim record are indexed by state pass 2 (they are
    # written after this stamp exists: the shim asserts the stamp, the report
    # cites the shim verdict); the stamp names both as nested refs that must
    # resolve by guard time.
    assert rec["audit_ready_report"] == \
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    assert rec["pytest_shim"].startswith(
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json")
    assert rec["state_pass"] in (1, 2)
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert s.get(flag) in (False, None), flag


def test_freeze_hypothesis_untouched_and_pins_match():
    hyp = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert hyp["run_id"] == RUN
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["run_id"] == RUN
    assert frz["resumed_snapshot_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAPSHOT_HEAD
    assert _sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json") == \
        frz["hypothesis"]["sha256"]
    for name, spec in frz["snapshot_pins"].items():
        if name == "restored_verification_files":
            for path, want in spec.items():
                assert _sha(path) == want, path
        elif isinstance(spec, dict) and "path" in spec and "sha256" in spec:
            assert _sha(spec["path"]) == spec["sha256"], name
    desc = frz["descriptive_inputs_pinned"]
    # The freeze pins the state as it was AT FREEZE TIME (pre-stamp). The
    # additive state pass legitimately changed both twins afterwards, so the
    # pin is checked against the recorded pre-update sha in the state_update
    # record, and the current twins are checked byte-identical to each other.
    # (Attempt 1 of this test wrongly re-checked the pin against the
    # post-update file and failed 9/1; that record is preserved as
    # ..._attempt1_FAIL_9pass_1fail_frozen_state_pin_rechecked_postupdate.json.)
    su = _load(f"{RUN_DIR}/state_update_{RESUMED}.json")
    for path, want in desc["state_twins"].items():
        assert su["state_sha256_before"] == want, path
        assert _sha(path) == su["state_sha256_after"], path
    assert _sha("state/evaluation.json") == _sha("evaluation/state/evaluation.json")
    for name, spec in desc["v68_ordered_work_pins"].items():
        assert _sha(spec["path"]) == spec["sha256"], name
    for path, want in desc["frozen_protocol_pins"].items():
        assert _sha(path) == want, path
    for path, want in desc["prior_instruments_READONLY"].items():
        assert _sha(path) == want, path


def test_orchestration_stop_is_log_proven():
    d = _load(f"{RUN_DIR}/diagnosis_{RESUMED}.json")["failure_under_diagnosis"]
    assert d["run_id"] == RESUMED
    assert d["run_conclusion"] == "failure"
    assert d["failing_step"] == "Independent audit"
    assert d["team_job"]["id"] == TEAM_JOB_ID
    assert d["team_job"]["conclusion"] == "success"
    assert d["team_failed_steps"] == []
    assert d["team_skipped_steps"] == []
    assert d["audit_job"]["id"] == AUDIT_JOB_ID
    assert d["audit_job"]["conclusion"] == "failure"
    assert d["audit_failed_steps"] == ["Independent audit"]
    assert d["audit_skipped_steps"] == ["Enforce audit scope and read gate",
                                        "Persist audit snapshot"]
    assert d["integrate_conclusion"] == "skipped"
    sig = d["signature"]
    assert sig["job_id"] == AUDIT_JOB_ID
    assert sig["log_bytes"] == 26541
    assert sig["log_lines"] == 280
    assert sig["log_sha256"] == AUDIT_LOG_SHA
    assert sig["full_log_committed"] is False
    assert sig["credential_clean"] is True
    assert sig["quota_marker_count"] == 1
    assert "LEX_OX_ATTEMPT=1/8 quantum=2700s" in sig["attempt_line_first"]["text"]
    assert "Free usage limit reached" in sig["quota_error_first"]["text"]
    assert "09:02:42" in sig["quota_error_first"]["text"]
    assert "exit code 1" in sig["exit_line_last"]["text"]
    assert "without transient/auth signature" in sig["wrapper_signature_main_last"]["text"]
    assert sig["wrapper_signature_legacy_last"] is None
    assert sig["quantum_expired_count"] == 0
    assert sig["auth_failure_count"] == 0
    assert sig["network_stall_count"] == 0
    assert "never an audit verdict" in d["not_a_verdict"]
    assert "no gate file exists" in d["not_a_verdict"]


def test_audit_leg_pattern_extension_H3():
    ext = _load(f"{OWN_CAP}/audit_leg_failure_pattern_EXTENSION.json")
    assert ext["extends_read_only_record"]["sha256"] == FROZEN_PATTERN_SHA
    assert ext["source_record_opened_for_write"] is False
    # the frozen nine-row record itself is untouched
    assert _sha(f"{FROZEN_CAP}/audit_leg_failure_pattern.json") == FROZEN_PATTERN_SHA
    assert _sha(f"{FROZEN_CAP}/MANIFEST.json") == FROZEN_MANIFEST_SHA
    row = ext["new_row"]
    assert row["run_id"] == 50255851787
    assert row["team_conclusion"] == "success"
    assert row["audit_conclusion"] == "failure"
    assert row["audit_failed_steps"] == ["Independent audit"]
    assert row["audit_skipped_steps"] == ["Enforce audit scope and read gate",
                                          "Persist audit snapshot"]
    assert row["integrate_conclusion"] == "skipped"
    assert row["quota_error_present"] is True
    assert "Free usage limit reached" in row["quota_error_line"]["text"]
    assert "exit code 1" in row["exit_line"]["text"]
    assert row["wrapper_signature_main_present"] is True
    assert row["wrapper_signature_legacy_present"] is False
    comb = ext["combined_population"]
    assert comb["n_runs"] == 10
    assert comb["n_quota_error"] == 10
    assert 50255851787 in comb["run_ids"]
    assert ext["audit_branches_existing_for_evaluation"] == 0
    assert ext["resumed_team_ref_present"] is True


def test_quota_regex_test_executed_H2():
    rt = _load(f"{OWN_CAP}/quota_regex_test.json")
    assert rt["wrapper_sha256"] == WRAPPER_SHA
    assert rt["wrapper_source"] == \
        "git show origin/main:.github/scripts/run-ox-with-retry.sh"
    assert "Free usage limit reached" in rt["quota_sentence_tested"]
    for name in ("NETWORK_RE", "AUTH_RE"):
        t = rt["tests"][name]
        assert t["present"] is True, name
        assert t["matches_quota_sentence"] is False, name
        assert t["matched_text"] is None, name
    assert rt["conclusion"].startswith("quota sentence matches NEITHER regex")


def test_verification_verdict_and_posture():
    v = _load(f"{RUN_DIR}/verification_{RESUMED}.json")
    assert v["verdict"] == "SNAPSHOT_50255851787_VERIFIED_AUDIT_READY"
    assert v["freeze_pins_all_match"] is True
    assert len(v["freeze_pins"]) >= 20
    assert not [p for p in v["freeze_pins"] if not p["match"]]
    assert v["hypothesis_sha256_matches_freeze"] is True
    assert v["state_twins"]["byte_identical"] is True
    assert v["state_twins"]["matches_freeze_pin"] is True
    assert v["evidence_refs"]["duplicates"] == []
    assert v["evidence_refs"]["top_level_unresolved"] == []
    assert v["evidence_refs"]["n"] == v["evidence_refs"]["n_at_freeze"]
    scope = v["snapshot_diff_scope"]["delta_f53cfa63_to_1618c87f"]
    assert scope["scope_clean"] is True, scope["out_of_scope"]
    assert scope["n_paths"] == 43
    assert all(v["prior_restorations_still_byte_exact"].values())
    assert v["v68_item_1_correction_note"]["sha256"] == CORRECTION_SHA
    assert v["v68_item_2_precondition_gate"]["sha256"] == ITEM2_SHA
    assert v["v68_item_2_precondition_gate"]["recorded_verdict"] == \
        "NOT_YET_DISCRIMINATING"
    assert v["frozen_rules"]["RULES_LABEL.json"] == RULES_LABEL_SHA
    assert v["frozen_rules"]["RULES_GEOMETRY.json"] == RULES_GEOMETRY_SHA
    assert v["accepted_gate"]["sha256"] == GATE_SHA
    cap = v["capture_H1_H3"]
    assert cap["audit_log_sha256"] == AUDIT_LOG_SHA
    assert cap["audit_log_sha256_matches_expected"] is True
    assert cap["quota_marker_count"] == 1
    assert cap["combined_n_runs"] == 10
    assert cap["combined_n_quota_error"] == 10
    assert cap["credential_written_to_any_file"] is False
    assert cap["full_logs_committed"] is False
    assert cap["frozen_instrument_reexecuted"] is False
    assert cap["predecessor_capture_dir_opened_for_write"] is False
    assert cap["quota_regex_test"] == {"NETWORK_RE_matches": False,
                                       "AUTH_RE_matches": False}
    assert v["accepted_run_id"] == 40258497460
    assert v["cycle_status"] == "COMPLETE"
    assert v["continue_recommended"] is False
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert v["posture_flags_at_verification"][flag] in (False, None), flag


def test_write_scope_record_clean():
    w = _load(f"{RUN_DIR}/write_scope_{RESUMED}.json")
    assert w["scope_clean"] is True, w["out_of_scope_paths"]
    assert w["out_of_scope_paths"] == []
    assert w["control_plane_edits"] == []
    assert w["baseline_head"] == SNAPSHOT_HEAD
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "state/evaluation.json")
    for p in w["paths"]:
        assert p.startswith(allowed) or p == "state/evaluation.json", p


def test_v68_items_unchanged():
    assert _sha(CORRECTION_NOTE) == CORRECTION_SHA
    assert _sha(ITEM2) == ITEM2_SHA
    g = _load(ITEM2)
    assert g["verdict"] == "NOT_YET_DISCRIMINATING"
    s = _load("state/evaluation.json")
    assert "NOT_YET_DISCRIMINATING" in s["operational_resume_50255851787"]["v68_item_2"]
    assert "b10eeb3a" in s["operational_resume_50255851787"]["v68_item_1"]
    # no conditional re-measure, no falsifier, no D2 probe in this run's record
    assert s["operational_resume_50255851787"]["frozen_edits"] == []
    assert s["operational_resume_50255851787"]["bars_moved"] == []


def test_no_frozen_or_scope_violation():
    assert _sha("evaluation/frozen_bars/RULES_LABEL.json") == RULES_LABEL_SHA
    assert _sha("evaluation/frozen_bars/RULES_GEOMETRY.json") == RULES_GEOMETRY_SHA
    assert _sha(f"{FROZEN_CAP}/audit_leg_failure_pattern.json") == FROZEN_PATTERN_SHA
    import subprocess
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO,
                         capture_output=True, text=True, timeout=60).stdout
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
    for line in out.splitlines():
        p = line[3:]
        assert p == "" or p.startswith(allowed), f"out of scope: {p}"


def test_own_capture_manifest_clean():
    m = _load(f"{OWN_CAP}/MANIFEST.json")
    assert m["run_id"] == RUN
    assert m["resumed_snapshot_run_id"] == RESUMED
    assert m["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert m["credential_used_in_process_only"] is True
    assert m["credential_written_to_any_file"] is False
    assert m["full_logs_committed"] is False
    assert m["frozen_instrument_reexecuted"] is False
    assert m["predecessor_capture_dir_opened_for_write"] is False
    assert len(m["files"]) == 11
    import re
    pat = re.compile(rb"(?:ghs_|github_pat_)[A-Za-z0-9_\-.=]{8,}")
    for name in m["files"]:
        data = (REPO / OWN_CAP / name).read_bytes()
        assert not pat.search(data), name
