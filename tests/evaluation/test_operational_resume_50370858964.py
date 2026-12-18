#!/usr/bin/env python3
"""Contract test for evaluation run 50370858964 (OPERATIONAL_RESUME).

Executed AFTER this run's state update (the predecessor contract test was executed
before it).  Validates the freeze-first pair, the snapshot verdict, the failure
diagnosis, the v68 item verdicts, the additive-only state update, the posture
flags and the auditor-namespace invariants.  Runs under the documented no-pytest
runner: plain functions with asserts, no pytest-only constructs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50370858964"
RESUMED = "50370502886"
SNAP_HEAD = "e8ee0bf524d4d7640565e69c18f49e712606179f"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / f"results/evaluation/orchestration/{RUN}_github_api"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_freeze_pair_exists_and_is_pre_execution() -> None:
    hyp = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    frz = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    assert hyp["run_id"] == RUN and hyp["direction_version"] == 68
    assert hyp["mode"] == "OPERATIONAL_RESUME"
    assert hyp["resumed_run_id"] == RESUMED
    assert frz["no_claiming_execution_yet"] is True
    assert frz["hypothesis_file"].endswith(f"OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    assert frz["resumed_run_own_pack_files"] == 0


def test_freeze_pins_still_match() -> None:
    hyp = _load(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    # state/evaluation.json is pinned BEFORE this run's additive state update by
    # design; its before/after shas are recorded in state_update_{RUN}.json, and
    # the additive-only invariants are asserted by test_state_update_is_additive_only
    intentionally_changed = {"state/evaluation.json"}
    for rel, want in hyp["pins_frozen_before_execution"].items():
        if rel in intentionally_changed:
            u = _load(OUT / f"state_update_{RUN}.json")
            assert u["state_sha256_before"] == want, "pre-update state sha mismatch"
            continue
        if rel.startswith("mount:"):
            p = Path(rel.split(":", 1)[1])
        else:
            p = REPO / rel
        assert p.is_file(), f"missing pinned input {rel}"
        assert _sha(p) == want, f"pin drift for {rel}"


def test_snapshot_verification_verdict() -> None:
    v = _load(OUT / f"snapshot_verification_{RUN}.json")
    assert v["verdict"] == "SNAPSHOT_VERIFIED_BYTE_EXACT"
    assert v["checks"]["pins_all_match"] is True
    assert v["checks"]["pack_all_git_exact"] is True
    assert v["checks"]["state_twin_byte_identical"] is True
    assert v["checks"]["resumed_run_zero_delta_proven"] is True
    assert v["checks"]["origin_resumed_team_ref_value"] == SNAP_HEAD
    assert v["checks"]["this_run_delta_out_of_scope"] == []


def test_rest_captures_manifest_is_complete() -> None:
    man = _load(ORCH / "MANIFEST.json")
    assert man["token_shaped_matches"] == 0
    assert any(c["http_status"] == 403 for c in man["captures"]), "403 job-log bodies kept"
    assert any(c["http_status"] == 200 for c in man["captures"])
    for c in man["captures"]:
        p = ORCH / c["file"]
        assert p.is_file(), f"missing capture {c['file']}"
        if c["sha256"] is None:
            # locally generated evidence file (not a byte stream fetched over the
            # network): recorded with sha256=null in the manifest, disclosed here
            continue
        assert _sha(p) == c["sha256"], f"capture drift {c['file']}"


def test_diagnosis_failure_class_and_hypotheses() -> None:
    d = _load(OUT / f"diagnosis_{RUN}.json")
    assert d["H1"]["holds"] is True and d["H2"]["holds"] is True and d["H3"]["holds"] is True
    assert d["failure_classes"][0]["class"] == "FAST_NON_TRANSIENT_AGENT_RC1_AT_PRODUCER_STEP6"
    assert d["H1"]["observed"]["step6_run_lane_cycle"]["duration_s"] == 16
    assert d["H1"]["observed"]["wrapper_lex_annotations_returned"] == []
    assert d["H1"]["observed"]["step7_validate_state"] == "skipped"
    assert d["H1"]["observed"]["step9_write_scope"] == "skipped"
    assert d["H1"]["observed"]["audit_job"]["conclusion"] == "skipped"
    assert d["H1"]["observed"]["integrate_job"]["conclusion"] == "skipped"
    assert d["verdict_of_resumed_run"] == "NONE_ISSUED_NO_GATE_NO_PROMOTION"
    assert d["log_evidence_available"] is False
    assert "INFERRED" in d["failure_classes"][0]["mechanism"]


def test_no_wrapper_annotation_was_available_to_explain_rc1() -> None:
    anns = _load(ORCH / f"annotations_{RESUMED and 155395876150}.json")
    msgs = [a.get("message", "") for a in anns]
    assert len(msgs) == 1, msgs
    assert "exit code 1" in msgs[0]
    assert not any("LEX_" in m for m in msgs)


def test_workflow_and_wrapper_were_byte_identical_across_dispatches() -> None:
    doc = _load(ORCH / "workflow_wrapper_blob_shas.json")
    assert doc["byte_identical_between_dispatch_shas"] is True


def test_item1_unchanged_byte_exact() -> None:
    i = _load(OUT / f"item1_claim_recheck_{RUN}.json")
    assert i["verdict"] == "ITEM1_UNCHANGED_BYTE_EXACT"
    assert i["falsifier_reexecuted_by_this_run"] is False
    assert i["re_measure_executed"] is False


def test_item2_precondition_gate_not_yet_discriminating_and_no_remeasure() -> None:
    i = _load(OUT / f"item2_gate_execution_{RUN}.json")
    assert i["exit_code"] == 0
    assert i["verdict"] == "NOT_YET_DISCRIMINATING"
    assert i["conditional_remeasure_executed"] is False
    assert i["falsifier_d2_probe_174k_executed"] is False


def test_item3_record_untouched() -> None:
    i = _load(OUT / f"item3_record_check_{RUN}.json")
    assert i["verdict"] == "ITEM3_RECORD_UNTOUCHED"
    assert i["edited_by_this_run"] is False
    assert i["matches"] is True


def test_reused_tests_match_prior_negative_counts() -> None:
    t = _load(OUT / f"reused_test_comparison_{RUN}.json")
    assert t["counts"]["n_passed"] == 16
    assert t["counts"]["n_failed"] == 3
    assert t["counts"]["n_unsupported"] == 5
    assert t["counts_match_prior"] is True
    assert t["negative_results_preserved"] is True
    assert t["pre_existing_failures_fixed_or_suppressed"] is False
    assert t["prior_contract_counts"]["verdict"] == "SHIM_PASS"


def test_state_update_is_additive_only() -> None:
    u = _load(OUT / f"state_update_{RUN}.json")
    assert u["additive_only"] is True
    assert u["keys_removed"] == []
    assert u["keys_existing_modified"] == []
    assert u["new_evidence_paths_missing_on_disk"] == []
    assert u["twin_byte_identical"] is True
    assert u["accepted_run_id_unchanged"] is True
    assert u["direction_version_unchanged"] is True
    assert u["cycle_status_unchanged"] is True
    assert u["next_recommendation_unchanged"] is True


def test_state_machine_readable_fields() -> None:
    s = _load(REPO / "state/evaluation.json")
    assert s["lane"] == "evaluation"
    assert s["direction_version"] == 68
    assert s["cycle_status"] != "INITIALIZED"
    assert s["evidence_tier"] == "ACCEPTED"
    entry = s[f"operational_resume_{RUN}"]
    assert entry["mode"] == "OPERATIONAL_RESUME"
    assert entry["resumed_snapshot_head"] == SNAP_HEAD
    assert entry["verdict"] == "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert entry["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert entry["deliverables"]["conditional_remeasure_executed"] is False
    assert entry["posture"] == {"human_gate_ready": False, "machine_gate_ready": False,
                                "owner_decision_required": False, "packet_admitted": False,
                                "ready_for_owner_session": False}


def test_every_state_evidence_ref_resolves() -> None:
    s = _load(REPO / "state/evaluation.json")
    # this execution record is being written right now by the runner, so it cannot
    # resolve while this very test runs; it is asserted present afterwards
    self_record = f"results/evaluation/orchestration/{RUN}_pytest_contract.json"
    missing = [p for p in s["evidence_refs"]
               if p != self_record and not (REPO / p).exists()]
    assert missing == [], missing[:10]
    assert self_record in s["evidence_refs"]


def test_state_twin_is_byte_identical() -> None:
    a = REPO / "state/evaluation.json"
    b = REPO / "evaluation/state/evaluation.json"
    assert _sha(a) == _sha(b)


def test_auditor_namespace_untouched() -> None:
    d = _load(OUT / f"auditor_namespace_disclosure_{RUN}.json")
    assert d["verdict"] == "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED"
    assert all(f["edited_by_this_run"] is False and f["deleted_by_this_run"] is False
               for f in d["files"])
    assert all(f["adopted_as_gate_verdict"] is False for f in d["files"])
    # this run authored nothing under reports/audit/** or results/audit/**
    import subprocess
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO,
                         capture_output=True, text=True).stdout
    bad = [ln for ln in out.splitlines()
           if ln[3:].startswith(("reports/audit/", "results/audit/"))]
    assert bad == [], bad


def test_no_gate_or_promotion_authored_by_this_lane() -> None:
    import subprocess
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO,
                         capture_output=True, text=True).stdout
    bad = [ln for ln in out.splitlines()
           if ln[3:].startswith("results/audit/evaluation/CYCLE_" + RUN)]
    assert bad == [], bad
    assert not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists()
    assert not (REPO / f"reports/audit/evaluation/CYCLE_{RUN}.md").exists()


def test_report_exists_and_states_claim_ceiling() -> None:
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    assert p.is_file(), "audit-ready report must exist"
    txt = p.read_text(encoding="utf-8")
    assert "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT" in txt
    assert "PENDING_INDEPENDENT_AUDIT" in txt
    assert "FAST_NON_TRANSIENT_AGENT_RC1_AT_PRODUCER_STEP6" in txt
    assert "NOT_YET_DISCRIMINATING" in txt
    assert "human_gate_ready=FALSE" in txt
    assert "no gate is issued by this lane" in txt
