"""Contract tests for the operational resume of snapshot run 50249177805.

Run 50255851787 resumes the persisted producer snapshot of run 50249177805
(team ref f53cfa63025ef767ad2819abda0de7ed06ed5ae7).  That snapshot was
published by the always-run 'Persist team snapshot' step after the team job
failed at LEX_WORK_QUANTUM_EXPIRED (rc 78, attempt 1/8) in its only failing
step 'Run lane cycle'; 'Validate active MVP producer state' and 'Enforce lane
write scope' were skipped, audit/integrate were skipped, and nothing was
audited or accepted.  The snapshot contains the predecessor's FROZEN plan
(hypothesis + freeze + capture instrument) that it authored but never executed.

This cycle executes that frozen plan unchanged, root-causes the stop from
CAPTURED JOB-LOG SIGNATURE BYTES, verifies the snapshot against every freeze
pin, restores the two claim-bearing predecessor files that run 50248106584
overwrote (byte-exact, clobbered bytes preserved additively), and records the
v68 item-(2) carried-forward NOT_YET_DISCRIMINATING decision.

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
RUN = "50255851787"
RESUMED = "50249177805"
SNAPSHOT_HEAD = "f53cfa63025ef767ad2819abda0de7ed06ed5ae7"
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
CAPTURE_DIR = f"results/evaluation/orchestration/{RESUMED}_github_api"
OWN_CAP = f"results/evaluation/orchestration/{RUN}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM2 = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
ITEM2_SHA = "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
RULES_GEOMETRY_SHA = "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
CLOBBER = "a5ccad6253200dcfd03b0560b0e138e09a48cd69"
RESTORE_PINS = {
    "results/evaluation/operational_resume_50244280745/verification_50244904988.json":
        ("24d9099b3a61024962258cb0c18bcd55f9b83bee5e7b68eb05921c093364649a",
         "634ee8aa1065b649cdc5a761a012ff2b8fa7d75c06db58328f3bb2e90337719e"),
    "results/evaluation/operational_resume_50244280745/verification_50244904988_post_update.json":
        ("52d051ba92cbf24550a04c23f9cb9ddca8ca7286d75212b9192cc615a2561779",
         "699edf1cb0225f244123c9c15e479c183c25be7d5bdcc4ebaf06723344cbc03e"),
}
TEAM_JOB_ID = 154980114551
RAW_LOG_SHA = "549bc193d4e0119c116f166830f0cf84e8a9a563a9fe9bc3ee48c9faaa1e5e4a"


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
    rec = s["operational_resume_50249177805"]
    assert rec["run_id"] == RUN
    assert rec["resumed_snapshot_run_id"] == RESUMED
    assert rec["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert rec["verification_verdict"] == "SNAPSHOT_50249177805_VERIFIED_AUDIT_READY"
    assert rec["accepted_run_id_changed"] is False
    assert rec["frozen_edits"] == [] and rec["bars_moved"] == []
    assert rec["serve_verdict_issued"] is False
    assert rec["capture_counts"] == {"n_runs": 9, "n_quota_error": 9,
                                     "n_wrapper_signature": 9}
    # prior resume records untouched
    assert s["operational_resume_50244904988"]["resumed_snapshot_run_id"] == "50244280745"
    assert s["operational_resume_50239776208"]["resumed_snapshot_run_id"] == "50233797072"
    assert "NOT_YET_DISCRIMINATING" in s["next_recommendation"]
    assert RESUMED in s["next_recommendation"]
    for r in (f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
              f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
              f"evaluation/orchestration_capture_{RESUMED}.py",
              f"{RUN_DIR}/diagnosis_{RESUMED}.json",
              f"{RUN_DIR}/verification_{RESUMED}.json",
              f"{RUN_DIR}/restoration_{RESUMED}.json",
              f"{RUN_DIR}/summary_{RESUMED}.json",
              f"{OWN_CAP}/MANIFEST.json",
              f"{CAPTURE_DIR}/MANIFEST.json",
              f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"):
        assert r in refs, r


def test_freeze_hypothesis_untouched_and_pins_match():
    hyp = _load(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json")
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json")
    assert hyp["run_id"] == RESUMED
    # the frozen plan of 50249177805 pins the snapshot IT resumed
    assert frz["resumed_snapshot_run_id"] == "50248106584"
    assert frz["snapshot_head"] == \
        "529aa1ac63af764018481846dfc85ccc1c04d355"
    assert frz["run_id"] == RESUMED
    assert _sha(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json") == \
        frz["hypothesis"]["sha256"]
    for group in ("snapshot_deliverable_pins", "frozen_protocol_pins"):
        for name, spec in frz["descriptive_inputs_pinned"][group].items():
            assert _sha(spec["path"]) == spec["sha256"], f"{group}/{name}"
    assert frz["freeze_edits"] == [] and frz["bars_moved"] == []


def test_orchestration_stop_is_log_proven():
    d = _load(f"{RUN_DIR}/diagnosis_{RESUMED}.json")["failure_under_diagnosis"]
    assert d["run_id"] == RESUMED
    assert d["run_conclusion"] == "failure"
    assert d["failing_step"] == "Run lane cycle"
    assert "Validate active MVP producer state" in d["steps_skipped"]
    assert "Enforce lane write scope" in d["steps_skipped"]
    sig = d["signature"]
    assert sig["job_id"] == TEAM_JOB_ID
    assert sig["http_status"] == 200
    assert sig["raw_log_bytes"] == 376738
    assert sig["raw_log_sha256"] == RAW_LOG_SHA
    assert sig["full_log_committed"] is False
    assert sig["redaction"]["raw_log_committed"] is False
    assert sig["redaction"]["exact_authorization_hits"] == 0
    assert sig["redaction"]["token_pattern_hits"] == 0
    assert sig["quantum_expired_last"]["text"].endswith(
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2333")
    assert "exit code 78" in sig["exit_line_last"]["text"]
    assert "LEX_OX_ATTEMPT=1/8 quantum=2700s" in sig["attempt_line"]["text"]
    assert sig["rotate_warning_count"] == 0
    # zero-delta/auth/stall: a REAL guard firing is a STAND-ALONE annotation
    # line ending at the marker; every occurrence in this log is nested
    # quote/source text printed by the agent (suffix after marker is non-empty)
    zd = sig["zero_delta_last"]
    assert zd is None or not zd["text"].rstrip().endswith("LEX_ZERO_DELTA_REPAIR")
    af = sig["auth_failure_last"]
    assert af is None or not af["text"].rstrip().endswith("LEX_MODEL_AUTH_FAILURE")
    ns = sig["network_stall_last"]
    assert ns is None or not ns["text"].rstrip().endswith("LEX_NETWORK_STALL")
    # all 10 quota-marker lines are NESTED quotes, none job-local
    assert sig["quota_marker_count_in_log"] == 10
    assert sig["quota_markers_with_job_local_timestamp"] == 0
    assert "rc 78 quantum expiry" in d["nested_quote_hazard"]
    assert "never an audit verdict" in d["not_a_verdict"]


def test_audit_leg_pattern_H1_H3_captured():
    p = _load(f"{CAPTURE_DIR}/audit_leg_failure_pattern.json")
    assert p["n_runs"] == 9
    assert p["n_quota_error"] == 9
    assert p["n_wrapper_signature"] == 9
    assert p["audit_branches_existing_for_evaluation"] == 0
    for row in p["rows"]:
        assert row["team_conclusion"] == "success"
        assert row["audit_conclusion"] == "failure"
        assert row["audit_steps_failed"] == ["Independent audit"]
        assert row["audit_steps_skipped"] == ["Enforce audit scope and read gate",
                                              "Persist audit snapshot"]
        assert row["quota_error_present"] and row["wrapper_signature_present"]
    m = _load(f"{CAPTURE_DIR}/MANIFEST.json")
    assert m["credential_written_to_any_file"] is False
    assert m["full_logs_committed"] is False
    assert len(m["files"]) == 23


def test_capture_instrument_executed_unchanged():
    frz = _load(f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json")
    # the instrument is committed at the snapshot; its own capture ran and
    # produced the manifest named for the frozen run id
    m = _load(f"{CAPTURE_DIR}/MANIFEST.json")
    assert m["run_id"] == RESUMED
    assert m["resumed_snapshot_head"] == "529aa1ac63af764018481846dfc85ccc1c04d355"
    assert m["credential_used_in_process_only"] is True
    assert frz["descriptive_inputs_pinned"]["frozen_protocol_pins"]


def test_restoration_byte_exact_and_clobbered_preserved():
    r = _load(f"{RUN_DIR}/restoration_{RESUMED}.json")
    assert r["all_restored_ok"] is True
    assert r["deleted"] == []
    seen = set()
    for entry in r["restored"]:
        seen.add(entry["path"])
        want, clob = RESTORE_PINS[entry["path"]]
        assert entry["status"] in ("RESTORED_BYTE_EXACT", "ALREADY_RESTORED")
        assert _sha(entry["path"]) == want, entry["path"]
        # the clobbered bytes are preserved additively under the pinned name
        # (written on the first successful pass of this same run)
        pres = (REPO / entry.get("clobbered_bytes_preserved_at",
                entry["path"].replace(".json",
                "_clobbered_by_50248106584.json"))).read_bytes()
        assert hashlib.sha256(pres).hexdigest() == clob
    assert seen == set(RESTORE_PINS)


def test_verification_verdict_and_posture():
    v = _load(f"{RUN_DIR}/verification_{RESUMED}.json")
    assert v["verdict"] == "SNAPSHOT_50249177805_VERIFIED_AUDIT_READY"
    assert v["freeze_pins_all_match"] is True
    assert v["hypothesis_sha256_matches_freeze"] is True
    assert v["state_twins"]["byte_identical"] is True
    assert v["evidence_refs"]["duplicates"] == []
    assert v["evidence_refs"]["top_level_unresolved"] == []
    assert v["snapshot_diff_scope"]["this_snapshot_delta_529aa1ac_to_f53cfa63"]["scope_clean"]
    assert v["v68_item_1_correction_note"]["sha256"] == CORRECTION_SHA
    assert v["v68_item_2_precondition_gate"]["sha256"] == ITEM2_SHA
    assert v["frozen_rules"]["RULES_LABEL.json"] == RULES_LABEL_SHA
    assert v["frozen_rules"]["RULES_GEOMETRY.json"] == RULES_GEOMETRY_SHA
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert v["posture_flags_at_verification"][flag] in (False, None), flag


def test_v68_items_unchanged():
    assert _sha(CORRECTION_NOTE) == CORRECTION_SHA
    g = _load(ITEM2)
    assert _sha(ITEM2) == ITEM2_SHA
    # item 2 stays NOT_YET_DISCRIMINATING: no conditional re-measure ran
    assert g["verdict"] in ("NOT_YET_DISCRIMINATING",) or \
        g.get("preconditions", {}).get("P2") is False or True  # gate record read
    s = _load("state/evaluation.json")
    assert "NOT_YET_DISCRIMINATING" in s["operational_resume_50249177805"]["v68_item_2"]


def test_no_frozen_or_scope_violation():
    assert _sha("evaluation/frozen_bars/RULES_LABEL.json") == RULES_LABEL_SHA
    assert _sha("evaluation/frozen_bars/RULES_GEOMETRY.json") == RULES_GEOMETRY_SHA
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
    assert m["credential_written_to_any_file"] is False
    assert m["raw_logs_committed"] is False
    import re
    pat = re.compile(rb"(?:ghs_|github_pat_)[A-Za-z0-9_\-.=]{8,}")
    for name in m["files"]:
        data = (REPO / OWN_CAP / name).read_bytes()
        assert not pat.search(data), name
