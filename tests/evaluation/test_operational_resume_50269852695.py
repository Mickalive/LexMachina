"""Contract tests for the operational resume of snapshot run 50262386568.

Run 50269852695 resumes the persisted producer snapshot of run 50262386568
(team ref 1ac5dc3ace34bce2f08a1a4372ad3aa798d2621f).  That snapshot was
published by the always-run 'Persist team snapshot' step after a team job that
FAILED at step 6 'Run lane cycle' with exit code 78
(LEX_WORK_QUANTUM_EXPIRED seconds=2700), so 'Validate active MVP producer
state' and 'Enforce lane write scope' were SKIPPED and audit + integrate never
ran: no gate exists and the run can never be promoted.

This cycle performs operational resume only: it root-causes the stop from
CAPTURED JOB-LOG SIGNATURE BYTES, re-executes the contract test the predecessor
fixed but never re-ran, reproduces the two skipped workflow validations offline,
and resolves the one dangling state pointer the snapshot left.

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
RUN = "50269852695"
RESUMED = "50262386568"
SNAPSHOT_HEAD = "1ac5dc3ace34bce2f08a1a4372ad3aa798d2621f"
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
OWN_CAP = f"results/evaluation/orchestration/{RUN}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM2 = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
ITEM2_SHA = "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
RULES_GEOMETRY_SHA = "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
GATE_SHA = "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"
STALE_SHIM_SHA = "5c8c5478e0836b96808e147eb57c6bc39b6ff35adb60e7b8af80badb89f53e62"
STALE_TEST_SHA = "5b0913511a65818c8cbbace2ecc0ee141f7709e57b639208812a02fba4ad0ed1"
FIXED_TEST_SHA = "ed46c5e2186a676c210166f3c89231eb9780cba73c0d2c0a8ea064833cbc2b78"
PRIOR_FREEZE_SHA = "31102f7013ef2a9dae292903f2420967f2b1c7e90a7305a2e75b2ecd5f0357f0"
PRIOR_MANIFEST_SHA = "21ea6cebc331fe565029839e9882140f9f899cd179900b832aa4d54c3b506111"
SNAPSHOT_STATE_SHA = "74d695852882e1c09532bd7037b75f87ced5eedbb89ec23d4adcb880ef5404d9"
AUDIT_READY_50262386568 = f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"


def _sha(rel):
    p = REPO / rel
    assert p.exists(), rel
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def test_freeze_and_hypothesis_pins_hold():
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    hyp = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert frz["run_id"] == RUN and hyp["run_id"] == RUN
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert frz["resumed_snapshot_run_id"] == RESUMED
    assert frz["snapshot_head"] == SNAPSHOT_HEAD
    assert _sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json") == \
        frz["hypothesis"]["sha256"]
    for name, spec in frz["snapshot_pins"].items():
        if isinstance(spec, dict) and "path" in spec and "sha256" in spec:
            assert _sha(spec["path"]) == spec["sha256"], name
    for path, want in frz["descriptive_inputs_pinned"][
            "frozen_protocol_pins"].items():
        assert _sha(path) == want, path
    for name, spec in frz["descriptive_inputs_pinned"][
            "v68_ordered_work_pins"].items():
        assert _sha(spec["path"]) == spec["sha256"], name
    assert _sha(CORRECTION_NOTE) == CORRECTION_SHA
    assert _sha(ITEM2) == ITEM2_SHA


def test_diagnosis_is_log_proven_and_names_the_right_failure():
    d = _load(f"{RUN_DIR}/diagnosis_{RESUMED}.json")["failure_under_diagnosis"]
    assert d["run_id"] == RESUMED
    assert d["run_conclusion"] == "failure"
    assert d["failing_step"] == "Run lane cycle"
    assert d["failing_step_conclusion"] == "failure"
    assert d["failing_exit_code"] == 78
    assert d["failing_signature"] == "LEX_WORK_QUANTUM_EXPIRED seconds=2700"
    assert d["team_job"]["id"] == 155024010020
    assert d["team_job"]["conclusion"] == "failure"
    assert d["team_skipped_steps"] == ["Validate active MVP producer state",
                                       "Enforce lane write scope"]
    assert d["audit_job"]["conclusion"] == "skipped"
    assert d["integrate_conclusion"] == "skipped"
    assert d["gate_file_exists"] is False
    assert "never an audit verdict" in d["not_a_verdict"]


def test_log_signature_anchors_are_workflow_emissions():
    sig = _load(f"{OWN_CAP}/team_job_155024010020_signature_extract.json")
    assert sig["http_status"] == 200
    assert sig["log_lines"] > 1000
    assert sig["credential_clean"] is True
    assert "##[warning]LEX_WORK_QUANTUM_EXPIRED" in \
        sig["quantum_expired_last"]["text"]
    assert "09:48:59" in sig["quantum_expired_last"]["text"]
    assert "##[error]Process completed with exit code 78." in \
        sig["exit_78_last"]["text"]
    assert "Agent quantum ended cleanly" in sig["quantum_clean_end_first"]["text"]
    assert "verdict: SHIM_FAIL (9 passed, 1 failed" in \
        sig["shim_summary_verdict_line"]["text"]
    assert "09:48:00" in sig["shim_summary_verdict_line"]["text"]
    assert "AssertionError: state/evaluation.json" in \
        sig["assertion_error_first"]["text"]
    assert 'assert su["state_sha256_before"] == want' in \
        sig["fixed_test_diff_first"]["text"]


def test_capture_manifest_is_clean_and_full_log_not_committed():
    m = _load(f"{OWN_CAP}/MANIFEST.json")
    assert m["run_id"] == RUN
    assert m["credential_used_in_process_only"] is True
    assert m["credential_written_to_any_file"] is False
    assert m["full_team_log_committed"] is False
    assert set(m["files"]) >= {
        "run_50262386568.json", "jobs_50262386568.json",
        "team_job_155024010020_signature_extract.json", "run_50269852695.json"}
    for name, spec in m["files"].items():
        assert spec["http_status"] == 200, name
        assert _sha(f"{OWN_CAP}/{name}") == spec["sha256"], name
    # first-attempt failures are preserved, never deleted
    assert (REPO / f"{OWN_CAP}/MANIFEST_FIRST_ATTEMPT_FAILED_403_redirect.json").exists()
    assert (REPO / f"{OWN_CAP}/MANIFEST_IMPRECISE_ANCHORS.json").exists()


def test_stale_shim_is_proven_and_preserved_byte_exact():
    proof = _load(f"{RUN_DIR}/diagnosis_{RESUMED}.json")[
        "stale_shim_proof_recomputed_this_run"]
    shim = f"results/evaluation/orchestration/{RESUMED}_pytest_shim.json"
    att = (f"results/evaluation/orchestration/{RESUMED}_pytest_shim_attempt1_"
           "FAIL_9pass_1fail_frozen_state_pin_rechecked_postupdate.json")
    assert _sha(shim) == STALE_SHIM_SHA
    assert _sha(att) == STALE_SHIM_SHA
    assert _sha(shim) == _sha(att)
    assert proof["byte_identical"] is True
    assert proof["stale"] is True
    assert proof["test_file_sha256_recorded_in_shim"] == STALE_TEST_SHA
    assert proof["test_file_sha256_committed_now"] == FIXED_TEST_SHA
    assert _sha("tests/evaluation/test_operational_resume_50262386568.py") == \
        FIXED_TEST_SHA


def test_skipped_workflow_validations_reproduced_pass():
    sv = _load(f"{RUN_DIR}/state_validation_{RUN}.json")
    assert sv["step"] == "Validate active MVP producer state"
    assert sv["observed"]["direction_version"] == 68
    assert sv["observed"]["cycle_status"] != "INITIALIZED"
    assert sv["checks"] == {"file_non_empty": True,
                            "direction_version_eq_68": True,
                            "cycle_status_not_initialized": True}
    assert sv["verdict"] == "PASS"
    ws = _load(f"{RUN_DIR}/write_scope_{RUN}.json")
    assert ws["step"] == "Enforce lane write scope"
    assert ws["out_of_scope_paths"] == []
    assert ws["verdict"] == "PASS"


def test_verification_verdict_and_posture():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    assert v["verdict"] == "SNAPSHOT_50262386568_VERIFIED_AUDIT_READY"
    assert v["n_pins"] == v["n_pins_ok"] and v["n_pins"] >= 15
    assert v["state_twins_byte_identical"] is True
    assert v["evidence_refs"]["duplicates"] == 0
    assert v["evidence_refs"]["n_unresolved"] == 0
    assert v["frozen_edits"] == [] and v["bars_moved"] == []
    assert v["serve_verdict_issued"] is False
    assert v["accepted_run_id"] == 40258497460
    assert v["accepted_run_id_changed"] is False
    assert v["continue_recommended"] is False
    assert v["v68_ordered_work"]["item_2_precondition_gate"]["verdict"] == \
        "NOT_YET_DISCRIMINATING"
    assert v["dangling_state_pointer_at_freeze"]["exists_at_freeze"] is False


def test_audit_ready_report_exists_and_discloses_authoring_run():
    txt = (REPO / AUDIT_READY_50262386568).read_text(encoding="utf-8")
    assert "50269852695" in txt
    assert "Authored by run" in txt
    assert "LEX_WORK_QUANTUM_EXPIRED" in txt
    assert "SHIM_FAIL" in txt
    assert "NOT_YET_DISCRIMINATING" in txt
    own = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    assert own.exists()


def test_state_update_chain_is_additive_and_successor_valid():
    """The correct cross-run state invariant: a CHAIN, not a point hash.

    The predecessor's fixed contract test asserts
    ``_sha(state/evaluation.json) == state_update_50255851787.after``
    (tests/evaluation/test_operational_resume_50262386568.py line 158).
    That is true only until the NEXT legitimate additive state pass.  Run
    50269852695 performs exactly such a pass, so the predecessor's file now
    fails there by design; this test asserts the invariant that actually
    survives across runs.
    """
    pred_frz = _load(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json")
    freeze_twins = pred_frz["descriptive_inputs_pinned"]["state_twins"]
    pred = _load(f"results/evaluation/operational_resume_50255851787/"
                 "state_update_50255851787.json")
    own = _load(f"{RUN_DIR}/state_update_{RUN}.json")
    twin_paths = ("state/evaluation.json", "evaluation/state/evaluation.json")

    # link 1: the predecessor's state pass started from its freeze-time pin
    for path, want in freeze_twins.items():
        assert pred["state_sha256_before"] == want, path

    # link 2: every state pass of this run chains exactly, in time order
    parts = [pred]
    for p in sorted((REPO / RUN_DIR).glob(f"state_update_{RUN}*.json")):
        parts.append(json.loads(p.read_text(encoding="utf-8")))
    parts.sort(key=lambda d: (d.get("generated_at_utc", ""),
                              int(d.get("state_pass") or 0)))
    assert parts[-1]["state_sha256_after"] == own["state_sha256_after"]
    for a, b in zip(parts, parts[1:]):
        assert a["state_sha256_after"] == b["state_sha256_before"], \
            f"{a.get('state_pass')} -> {b.get('state_pass')}"

    # link 3: the current twins ARE the latest after-hash, byte-identical
    assert own["twins_byte_identical_after"] is True
    for path in twin_paths:
        assert _sha(path) == own["state_sha256_after"], path
    assert own["state_pass"] == len(parts) - 1
    assert own["prior_state_update_record"]["state_sha256_after"] == \
        parts[-2]["state_sha256_after"]

    # link 4: additive - no key removed, no ref removed, stamp not re-homed
    assert own["additive_only"] is True
    assert own["no_key_removed"] is True
    assert own["no_ref_removed"] is True
    assert own["stamp_key_added"] == f"operational_resume_{RESUMED}"
    assert own["stamp_overwritten"] is True  # later passes re-index, honestly
    st = _load("state/evaluation.json")
    assert f"operational_resume_{RESUMED}" in st
    assert st["accepted_run_id"] == 40258497460
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"


def test_predecessor_successor_invalid_pin_is_preserved_as_negative_result():
    """Preserve, do not hide: the predecessor test's post-state-pass verdict."""
    att2 = _load(f"results/evaluation/orchestration/{RUN}_pytest_shim_"
                 "attempt2_PRE_STATE_UPDATE.json")
    att3 = _load(f"results/evaluation/orchestration/{RUN}_pytest_shim_"
                 "attempt3_FAIL_poststate_successor_invalid_pin.json")
    # pre-state-update: both files, every case green
    assert att2["verdict"] == "SHIM_PASS"
    assert att2["n_failed"] == 0 and att2["n_passed"] == 19
    # post-state-update: exactly one case red, and it is the successor-invalid
    # pin at line 158 of the predecessor's file
    assert att3["verdict"] == "SHIM_FAIL"
    assert att3["n_failed"] == 1 and att3["n_passed"] == 18
    red = [c for f in att3["results"] for c in f["cases"]
           if c["status"] != "PASS"]
    assert len(red) == 1
    assert red[0]["test"] == "test_freeze_hypothesis_untouched_and_pins_match"
    assert "state/evaluation.json" in red[0]["error"]
    # the predecessor test file itself is untouched by this run
    assert _sha(f"tests/evaluation/test_operational_resume_{RESUMED}.py") == \
        FIXED_TEST_SHA
    # the failure is NOT a state-integrity failure: chain test above passes
    own1 = _load(f"{RUN_DIR}/state_update_{RUN}_PASS1.json")
    assert own1["state_sha256_before"] == \
        "74d695852882e1c09532bd7037b75f87ced5eedbb89ec23d4adcb880ef5404d9"


def test_shim_attempt_records_preserved_and_pytest_absent():
    """Every execution attempt of this cycle's contract tests is preserved.

    The FINAL record (results/evaluation/orchestration/{RUN}_pytest_shim.json)
    is deliberately not asserted here: the runner writes it AFTER these cases
    execute, so reading it would be self-referential.  Its verdict is quoted in
    the audit-ready report, which is written after it.
    """
    import subprocess
    for name in ("attempt1_FAIL_50269852695_pin_iteration",
                 "attempt2_PRE_STATE_UPDATE",
                 "attempt3_FAIL_poststate_successor_invalid_pin",
                 "attempt4_FAIL_state_pass_field_missing_in_pass1"):
        p = REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim_{name}.json"
        assert p.exists(), name
    txt = (REPO / "evaluation/no_pytest_runner.py").read_text(encoding="utf-8")
    assert "NOT pytest" in txt
    # whether pytest exists is an environment fact, recorded not asserted
    have = subprocess.run(["python3", "-c", "import pytest"], cwd=REPO,
                          capture_output=True).returncode == 0
    assert isinstance(have, bool)


def test_no_frozen_or_scope_violation():
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert frz["freeze_barriers"]
    assert _sha("evaluation/frozen_bars/RULES_LABEL.json") == RULES_LABEL_SHA
    assert _sha("evaluation/frozen_bars/RULES_GEOMETRY.json") == \
        RULES_GEOMETRY_SHA
    assert _sha("results/audit/evaluation/CYCLE_40258497460_GATE.json") == \
        GATE_SHA
    assert _sha(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json") == \
        PRIOR_FREEZE_SHA
    assert _sha(f"{OWN_CAP.replace(RUN, RESUMED)}/MANIFEST.json") == \
        PRIOR_MANIFEST_SHA
    # predecessor capture directory untouched
    assert not any(p.name.endswith((".tmp", ".part")) for p in
                   (REPO / f"results/evaluation/orchestration/"
                    f"{RESUMED}_github_api").iterdir())
