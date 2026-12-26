"""Run 51880421486 — quantum-boundary operational resume and audit readiness.

This pins the run's claim chain to committed machine artifacts so the next
independent auditor does not have to rediscover the orchestration failure,
the preserved 51875292670 snapshot or the v68 lane deliverable verification.

No frozen bar, rubric, threshold or serve verdict is scored or edited here.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "51880421486"
RESUMED = "51875292670"
diag_path = ROOT / "results/product/orchestration" / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
raw_path = ROOT / "results/product/orchestration" / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
cf_path = ROOT / "results/product/counter_content_family" / f"CYCLE_{RUN_ID}.json"
dossier_path = ROOT / "results/product/audit_readiness" / f"CYCLE_{RUN_ID}_audit_readiness.json"
report_path = ROOT / "reports/product" / f"CYCLE_{RUN_ID}.md"
state_path = ROOT / "state/product.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_public_api_raw_snapshot_proves_the_observed_quantum_boundary():
    doc = _load(raw_path)
    assert doc["run_id"] == RESUMED
    team = next(j for j in doc["jobs"] if j["name"] == "team")
    lane = next(s for s in team["steps"] if s["name"] == "Run lane cycle")
    assert lane["conclusion"] == "failure"
    assert any(s["name"] == "Persist team snapshot"
               and s["conclusion"] == "success" for s in team["steps"])
    messages = [a["message"] for a in team["annotations"]]
    assert any("Process completed with exit code 78." == m for m in messages)
    assert any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in messages)
    assert next(j for j in doc["jobs"] if j["name"] == "audit")["conclusion"] == "skipped"
    assert next(j for j in doc["jobs"] if j["name"] == "integrate")["conclusion"] == "skipped"


def test_resume_diagnosis_matches_the_raw_snapshot_and_committed_delta():
    diag = _load(diag_path)
    raw = _load(raw_path)
    orch = diag["orchestration"]
    assert diag["run_id"] == RESUMED
    assert diag["executing_run_id"] == RUN_ID
    assert orch["classification"] == (
        "LANE_CYCLE_WORK_QUANTUM_EXPIRED_VALID_PRODUCER_SNAPSHOT"
    )
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert mech["quantum_expired"] is True
    assert mech["quantum_seconds"] == 2700
    assert mech["exit_code"] == 78
    assert orch["audit"]["gate_file_written"] is False
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert orch["team"]["annotations"] == [
        a["message"] for a in next(j for j in raw["jobs"] if j["name"] == "team")["annotations"]
    ]
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == len(delta["changed_paths_sample"]) == 7
    assert delta["snapshot_head"] == "612809a3832d5aff87f7557f135d24835da4fee8"


def test_audit_readiness_profile_is_run_specific_and_cross_checks_raw_annotations():
    from product import audit_readiness

    prof = audit_readiness.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["mechanism_kind"] == "observed"
    assert prof["failed_job"] == "team"
    assert prof["quantum_seconds"] == 2700
    assert prof["exit_code"] == 78
    assert prof["changed_files"] == 7
    assert prof["content_family_expected"]["n_bundles"] == 53
    with pytest.raises(SystemExit):
        audit_readiness.select_profile("99999999999")

    # Discrimination control: corrupt the raw annotation claim and prove the
    # dossier's raw cross-check catches it instead of rubber-stamping prose.
    saved = dict(audit_readiness.PROFILE)
    try:
        audit_readiness.PROFILE.clear()
        audit_readiness.PROFILE.update(prof)
        audit_readiness.PROFILE["quantum_seconds"] = 1800
        check = audit_readiness.check_resumed_diagnosis()
        assert check["status"] == "FAIL"
        assert "raw_quantum_annotation_missing" in check["detail"]["problems"]
    finally:
        audit_readiness.PROFILE.clear()
        audit_readiness.PROFILE.update(saved)


def test_full_audit_readiness_dossier_is_green_and_run_pinned():
    doc = _load(dossier_path)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RESUMED
    assert doc["direction_version"] == 68
    # Avoid a self-referential green requirement: this test itself is one of
    # the checks inside the dossier, so it asserts every OTHER check is PASS
    # and that its own check targets this exact file. The dossier's cycle_test
    # check becomes green once this test passes as a whole.
    checks = {c["id"]: c for c in doc["checks"]}
    expected = {"runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "cycle_test",
                "progressive_smoke", "mvp_core_tests", "audit_namespace"}
    assert expected <= set(checks)
    for cid in expected - {"cycle_test"}:
        assert checks[cid]["status"] == "PASS", (cid, checks[cid]["detail"])
    assert checks["cycle_test"]["detail"]["path"] == "product/tests/test_cycle_51880421486.py"
    assert checks["cycle_test"]["detail"]["present"] is True
    assert doc["skipped_checks"] == []
    assert checks["audit_namespace"]["status"] == "PASS"


def test_content_family_probe_cleans_the_fixed_path_family_on_this_run():
    doc = _load(cf_path)
    assert doc["run_id"] == RUN_ID
    assert doc["direction_version"] == 68
    fp = doc["fixed_path_family"]["totals"]
    assert fp["n_bundles"] == 53
    assert fp["n_decisions"] == 5300
    assert fp["n_verified"] == 67
    assert fp["n_verified_defective"] == 0
    assert fp["defect_histogram"] == {
        "D1_empty_evidence": 0,
        "D2_letterhead_zone": 0,
        "D3_markup_residue": 0,
        "D4_language_marker_mismatch": 0,
    }
    assert doc["false_reject_count"] == 0
    assert doc["confirmed_set"]["decision_id"] == "bstger_SK.2023.49"
    assert doc["confirmed_set"]["still_verified"] is True
    assert doc["ordered_work_2_success_rule"]["met"] is True
    assert doc["ordered_work_2_full_success_rule"]["met"] is True
    # Historical population is preserved, never rewritten.
    hist = doc["historical_population"]["totals"]
    assert hist["defect_histogram"]["D2_letterhead_zone"] == 44
    assert hist["defect_histogram"]["D3_markup_residue"] == 31
    assert hist["defect_histogram"]["D4_language_marker_mismatch"] == 7


def test_state_is_run_attributed_and_fail_closed():
    st = _load(state_path)
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] == int(RUN_ID)
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert st[flag] is False
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    block = st["cycle_51880421486_operational_resume"]
    assert block["resumed_snapshot_head"] == "612809a3832d5aff87f7557f135d24835da4fee8"
    assert block["observed_exit_code"] == 78
    assert any(h.get("run_id") == int(RUN_ID) for h in st["run_history"])


def test_no_auditor_namespace_gate_was_minted_by_this_producer():
    assert not (ROOT / "results/audit/product" / f"CYCLE_{RUN_ID}_GATE.json").exists()
    assert not (ROOT / "reports/audit/product" / f"CYCLE_{RUN_ID}.md").exists()


def test_report_and_evidence_refs_resolve_and_state_contract_passes():
    assert report_path.is_file()
    st = _load(state_path)
    for ref in st["evidence_refs"]:
        if RUN_ID in ref or RESUMED in ref:
            target = ref.split(" -> ")[0].split(" (")[0].strip()
            if target.startswith(("results/", "reports/", "product/", "state/")):
                assert (ROOT / target).exists(), target
    proc = subprocess.run(
        ["python3", "product/state_contract.py", "--check",
         "--direction-version", "68"],
        cwd=ROOT, capture_output=True, text=True, timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
