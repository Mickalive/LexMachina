"""Contract tests for the operational resume of snapshot run 50229837146.

Run 50233797072 resumes the persisted producer snapshot of run 50229837146
(team ref 3815f35521ff4667299aca75c7ac76a488d067c1), which was left without an
independent audit because the audit job failed at step 'Independent audit'
(exit code 1) after the team job had already succeeded and persisted its
snapshot.  This cycle root-causes that failure from CAPTURED JOB LOG BYTES
(provider free-usage limit, not an auditor verdict).

No pytest import: executable under evaluation/no_pytest_runner.py (pytest absent
in the producer image) and under pytest where available. Every assertion reads
committed bytes or captured API/log metadata; no benchmark/falsifier/probe is
run and no frozen file is edited.
"""
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50233797072"
RESUMED = "50229837146"
SNAPSHOT_HEAD = "3815f35521ff4667299aca75c7ac76a488d067c1"
STATE_FILES = {"state/evaluation.json", "evaluation/state/evaluation.json"}
RUN_DIR = f"results/evaluation/operational_resume_{RESUMED}"
CAPTURE_DIR = f"results/evaluation/orchestration/{RUN}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"


def _load(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def _sha(rel):
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def test_state_twins_byte_identical_and_self_consistent():
    a = (REPO / "state/evaluation.json").read_bytes()
    b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    assert a == b, "state twins must be byte-identical"
    s = json.loads(a)
    assert s["direction_version"] == 68
    assert s["cycle_status"] != "INITIALIZED"
    assert s["continue_recommended"] is False
    assert s["accepted_run_id"] == 40258497460
    refs = s["evidence_refs"]
    assert s["evidence_refs_n"] == len(refs)
    assert len(refs) == len(set(refs)), "evidence_refs must not contain duplicates"


def test_orchestration_failure_root_cause_is_log_proven():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h1 = v["H1"]
    assert h1["diagnosis"] == "AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT"
    assert h1["diagnosis_confidence"] == "LOG_PROVEN"
    assert h1["run_conclusion"] == "failure"
    assert h1["team_job"]["conclusion"] == "success"
    assert h1["team_job"]["failed_steps"] == []
    assert h1["team_job"]["validate_state_step_conclusion"] == "success"
    assert h1["team_job"]["write_scope_step_conclusion"] == "success"
    assert h1["team_job"]["persist_snapshot_step_conclusion"] == "success"
    assert h1["audit_job"]["conclusion"] == "failure"
    assert h1["audit_job"]["failed_steps"] == ["Independent audit"]
    assert h1["audit_job"]["enforce_gate_step_conclusion"] == "skipped"
    assert h1["audit_job"]["persist_audit_step_conclusion"] == "skipped"
    assert h1["integrate_job"]["conclusion"] == "skipped"
    assert h1["resilience_job"]["conclusion"] == "success"
    # no audit ref and no gate file: provider death is NOT an auditor verdict
    assert h1["no_audit_ref"] is True
    assert h1["no_gate_file"] is True
    assert h1["not_audit_verdict"] is True
    assert h1["not_work_quantum_failure"] is True
    assert h1["not_write_scope_failure"] is True
    assert h1["not_mvp_state_validation_failure"] is True
    assert h1["not_zero_delta_repair"] is True
    # both captured audit-job logs must quote the full provider-limit signature
    assert len(h1["log_evidence"]) == 2
    for name, ev in h1["log_evidence"].items():
        assert "LEX_MODEL_POOL" in (ev["pool_line"] or ""), name
        assert "Free usage limit" in (ev["limit_line"] or ""), name
        assert "rc=1" in (ev["rc_line"] or ""), name
        assert "exit code 1" in (ev["exit_line"] or ""), name
        assert ev["sha256"] and ev["line_count"] > 100


def test_audit_log_bytes_captured_and_pinned():
    m = _load(f"{CAPTURE_DIR}/MANIFEST.json")
    names = set(m["files"])
    assert "audit_job_154929357097_run50229837146.log" in names
    assert "audit_job_154916407440_run50226896931.log" in names
    assert m["files"]["audit_job_154929357097_run50229837146.log"]["http_status"] == 200
    # the unauthenticated 403 limitation itself still stands and is recorded
    probe = m["files"]["logs_probe_job_audit_154929357097_unauth.txt"]
    assert probe["http_status"] == 403
    assert any(l.get("http_status") == 403 for l in m["limitations"])
    # no credential material may be persisted in the captured bytes
    for name in ("audit_job_154929357097_run50229837146.log",
                 "audit_job_154916407440_run50226896931.log"):
        raw = (REPO / CAPTURE_DIR / name).read_bytes()
        assert b"ghs_" not in raw and b"github_pat_" not in raw, name
    # byte-identical re-fetch provenance
    assert _sha(f"{CAPTURE_DIR}/audit_job_154929357097_run50229837146.log") == \
        "2e06930b650747203c338e5b8831fb7663c3af4e73ea67e9ea30419278b9bad4"
    assert _sha(f"{CAPTURE_DIR}/audit_job_154916407440_run50226896931.log") == \
        "5ea4b496bc2b5d43b9ebcb86f0e44006050fe54b497b51276300f5a39c7c62d1"


def test_v68_item1_correction_preserved_not_rederived():
    s = _load("state/evaluation.json")
    assert CORRECTION_NOTE in s["evidence_refs"]
    assert (REPO / CORRECTION_NOTE).is_file()
    assert _sha(CORRECTION_NOTE) == CORRECTION_SHA


def test_v68_item2_reported_not_executed():
    v = _load(f"{RUN_DIR}/verification_{RUN}.json")
    h2 = v["H2"]["v68_item2"]
    assert h2["conditional_re_measure_executed"] is False
    assert h2["falsifier_reexecuted"] is False
    assert h2["d2_path_scope_probe_reexecuted"] is False
    assert h2["decision"] == "NOT_YET_DISCRIMINATING"
    g = _load(f"results/evaluation/v68_item2_precondition_gate/{RUN}.json")
    assert g["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert g["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert g["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert g["verdict"] == "INTEGRITY_FAILURE"
    assert g["failed_controls"] == ["C1_frozen_family_pins_match"]
    # the failing control is diagnosed, not repaired post-hoc
    d = _load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_C1_pin_diagnosis.json")
    assert d["mismatching_pin_n"] == 1
    assert d["no_frozen_edit"] is True
    assert d["no_bar_moved"] is True
    # a deficit is measured, not papered over
    assert g["set_relation_REQUIREMENT_16"]["deficit_roles"] == {"server/served": 1}
    assert g["packet_of_record"]["verdict"] == "VACUOUS_NO_COUNTER_CANDIDATES"


def test_predecessor_pack_preserved_byte_identical():
    pred_dir = "results/evaluation/operational_resume_50226896931"
    assert _sha(f"{pred_dir}/summary_50229837146.json") == \
        "1a2d2dc6f83f15a643ddd9c050fe1f88d68294c00388f64eb991297645d5cbe7"
    assert _sha(f"{pred_dir}/verification_post_update_50229837146.json") == \
        "11304d72cfe94f05b44a1dfa0f64a2d5467f4aef63fba78186f4541c29eb9a4a"
    pred = _load(f"{pred_dir}/summary_50229837146.json")
    assert pred["summary_verdict"] == "SNAPSHOT_50226896931_VERIFIED_AUDIT_READY"


def test_freeze_hypothesis_pins_hold():
    h = (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json").read_bytes()
    f = _load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert f["hypothesis"]["sha256"] == hashlib.sha256(h).hexdigest()
    assert f["frozen_before_claim_bearing_execution"] is True
    assert f["descriptive_inputs_pinned"]["persisted_producer_snapshot"]["head"] == SNAPSHOT_HEAD
    assert f["descriptive_inputs_pinned"]["lane_deliverable_pins"][
        "v68_item_1_correction_note"]["sha256"] == CORRECTION_SHA


def test_verification_records_present_and_pass():
    pre = _load(f"{RUN_DIR}/verification_{RUN}.json")
    assert pre["verdict"] == f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
    assert pre["exit_code"] == 0
    assert pre["failed_checks"] == []
    assert pre["no_benchmark_falsifier_d2_or_174k_run"] is True
    assert pre["frozen_edit"] is False
    assert pre["serve_verdict_issued"] is False
    # the post-update record is produced after the sanctioned state update
    s = _load("state/evaluation.json")
    if s.get("github_run_advance_50233797072") == RUN:
        post = _load(f"{RUN_DIR}/verification_{RUN}_post_update.json")
        assert post["verdict"] == f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
        assert post["exit_code"] == 0
        assert post["failed_checks"] == []


def test_integrity_gates_and_write_scope_pass():
    for name in (f"state_integrity_gate_{RUN}.json",
                 f"state_integrity_gate_{RUN}_post_update.json"):
        g = _load(f"{RUN_DIR}/{name}")
        assert g["verdict"] == "ALL_CHECKS_PASS", name
        assert g["failed"] == [], name
    refs = _load("state/evaluation.json")["evidence_refs"]
    assert len(refs) == len(set(refs)), "evidence_refs must not contain duplicates"
    for name in (f"{RUN}_nested_evidence_refs.json",
                 f"{RUN}_nested_evidence_refs_post_update.json"):
        n = _load(f"{RUN_DIR}/{name}")
        assert n["n_top_level_unresolved"] == 0, name
        assert n["top_level_unresolved"] == [], name
        assert n["n_unresolved"] <= 6, name
        assert n["resolution_counts"].get("UNRESOLVED", 0) <= 6, name
    w = _load(f"{RUN_DIR}/write_scope_{RUN}.json")
    assert w["verdict"] == "SCOPE_CHECK_PASS"
    assert w["out_of_scope"] == []
    assert w["snapshot_head_is_resume_base"] is True


def test_reused_test_tuples_match_predecessor():
    d = _load(f"results/evaluation/orchestration/{RUN}_reused_tests_multiling_prov.json")
    assert d["prior_50229837146_per_file_all_match"] is True
    cmp = d["prior_50229837146_per_file_comparison"]
    assert isinstance(cmp, dict) and len(cmp) == 5, sorted(cmp)
    assert all(v.get("match") is True for v in cmp.values()), cmp
    assert all(v.get("now") == v.get("prior") for v in cmp.values()), cmp
    assert d["disclosure_clobber_restore"]["restored_to_committed_bytes"] is True
    # the standing pre-existing provenance-gate failure stays labelled
    failed = [r["test_file"] for r in d["multilingual_provenance"]["per_file"]
              if int(r.get("n_failed") or 0) > 0]
    assert "tests/evaluation/test_mount_provenance_gate.py" in failed
    assert [r["test_file"] for r in d["resume_contract"]["per_file"]
            if int(r.get("n_failed") or 0) > 0], "pre-existing resume-contract failures disclosed"



def test_no_claim_bearing_artifact_mutated_in_tracked_tree():
    # Only files that ALREADY EXISTED at the resumed snapshot head may be
    # checked for mutation: this run's own additive output (new paths) is
    # expected and is validated elsewhere (write-scope gate). Comparing every
    # diff would wrongly charge this run for its own sanctioned new files
    # (the run-bound predecessors' copies of this test fail for exactly that
    # reason once their own snapshot is committed - pre-existing, disclosed).
    existed = set(subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", SNAPSHOT_HEAD],
        cwd=REPO, capture_output=True, text=True).stdout.splitlines())
    out = subprocess.run(["git", "diff", "--name-only", SNAPSHOT_HEAD],
                         cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    illegal = [p for p in out if p.strip() and p in existed and p not in STATE_FILES]
    assert illegal == [], illegal


def test_no_gate_no_serve_no_posture_change():
    s = _load("state/evaluation.json")
    for k in ("human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
              "owner_decision_required", "packet_admitted"):
        assert s.get(k) is False, k
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()
    assert s.get("audit_status") in (None, "PENDING_INDEPENDENT_AUDIT")
