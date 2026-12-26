"""Run 51885552270 — zero-delta resume diagnosis + query-map search/count delta.

This pins the run's claim chain to committed machine artifacts so the next
independent auditor does not have to rediscover the orchestration failure, the
preserved 51880421486 snapshot, or the new QUERY_MAP_MVP §9 UI delta.

No frozen bar, rubric, threshold or serve verdict is scored or edited here.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "51885552270"
RESUMED = "51884479809"
PREDECESSOR = "51880421486"
SNAPSHOT_HEAD = "1a819ab305ed820d85ad2bcf86a68b040e023a52"
diag_path = ROOT / "results/product/orchestration" / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
raw_path = ROOT / "results/product/orchestration" / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
cf_path = ROOT / "results/product/counter_content_family" / f"CYCLE_{RUN_ID}.json"
dossier_path = ROOT / "results/product/audit_readiness" / f"CYCLE_{RUN_ID}_audit_readiness.json"
map_filter_path = ROOT / "results/product/map_filter" / f"CYCLE_{RUN_ID}.json"
report_path = ROOT / "reports/product" / f"CYCLE_{RUN_ID}.md"
state_path = ROOT / "state/product.json"
PAGE = ROOT / "product" / "static" / "query.html"
PROBE = ROOT / "product" / "map_filter_probe.js"
BUNDLE = ROOT / "results/product/CYCLE_fixture_bundle.json"
NODE = shutil.which("node")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_public_api_raw_snapshot_proves_the_zero_delta_guard():
    doc = _load(raw_path)
    assert doc["run_id"] == RESUMED
    team = next(j for j in doc["jobs"] if j["name"] == "team")
    assert team["conclusion"] == "failure"
    lane = next(s for s in team["steps"] if s["name"] == "Run lane cycle")
    assert lane["conclusion"] == "failure"
    assert any(s["name"] == "Persist team snapshot"
               and s["conclusion"] == "success" for s in team["steps"])
    messages = [a["message"] for a in team["annotations"]]
    assert "Process completed with exit code 67." in messages
    assert "LEX_ZERO_DELTA_REPAIR" in messages
    resilience = next(j for j in doc["jobs"] if j["name"] == "resilience")
    assert resilience["conclusion"] == "success"
    assert next(j for j in doc["jobs"] if j["name"] == "audit")["conclusion"] == "skipped"
    assert next(j for j in doc["jobs"] if j["name"] == "integrate")["conclusion"] == "skipped"
    refs = doc["snapshot_refs"]
    assert refs[f"refs/heads/cycle/core/product/{RESUMED}/team"] == SNAPSHOT_HEAD
    assert refs[f"refs/heads/cycle/core/product/{PREDECESSOR}/team"] == SNAPSHOT_HEAD


def test_resume_diagnosis_matches_the_raw_snapshot_and_zero_delta():
    diag = _load(diag_path)
    raw = _load(raw_path)
    orch = diag["orchestration"]
    assert diag["run_id"] == RESUMED
    assert diag["executing_run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert orch["classification"] == (
        "LANE_CYCLE_ZERO_DELTA_GUARD_TRIGGERED_NO_OP_RESUME"
    )
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_REPAIR_GUARD"
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 67
    assert mech["lane_cycle_step_conclusion"] == "failure"
    assert mech["annotation"] == "LEX_ZERO_DELTA_REPAIR"
    assert orch["failed_step"] == "Run lane cycle"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["skipped"] is True
    assert orch["integrate"]["skipped"] is True
    assert orch["team"]["annotations"] == [
        a["message"] for a in next(j for j in raw["jobs"] if j["name"] == "team")["annotations"]
    ]
    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["changed_paths_sample"] == []
    assert delta["snapshot_head"] == delta["predecessor_head"] == SNAPSHOT_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False


def test_audit_readiness_profile_is_run_specific_and_cross_checks_raw_annotations():
    from product import audit_readiness

    prof = audit_readiness.select_profile(RUN_ID)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "observed_zero_delta"
    assert prof["delta_kind"] == "zero"
    assert prof["failed_job"] == "team"
    assert prof["exit_code"] == 67
    assert prof["changed_files"] == 0
    assert prof["content_family_expected"]["n_bundles"] == 53
    with pytest.raises(SystemExit):
        audit_readiness.select_profile("99999999999")

    # Discrimination control: corrupt the run's exit-code claim and prove the
    # dossier's raw cross-check catches it instead of rubber-stamping prose.
    saved = dict(audit_readiness.PROFILE)
    try:
        audit_readiness.PROFILE.clear()
        audit_readiness.PROFILE.update(prof)
        audit_readiness.PROFILE["exit_code"] = 78
        check = audit_readiness.check_resumed_diagnosis()
        assert check["status"] == "FAIL"
        assert "exit_code" in check["detail"]["problems"]
        assert "raw_exit_code_annotation_missing" in check["detail"]["problems"]

        audit_readiness.PROFILE.clear()
        audit_readiness.PROFILE.update(prof)
        audit_readiness.PROFILE["classification"] = "SOMETHING_ELSE"
        check = audit_readiness.check_resumed_diagnosis()
        assert check["status"] == "FAIL"
        assert "classification" in check["detail"]["problems"]
    finally:
        audit_readiness.PROFILE.clear()
        audit_readiness.PROFILE.update(saved)


def test_full_audit_readiness_dossier_is_green_and_run_pinned():
    doc = _load(dossier_path)
    assert doc["run_id"] == RUN_ID
    assert doc["resumed_run_id"] == RESUMED
    assert doc["predecessor_run_id"] == PREDECESSOR
    assert doc["direction_version"] == 68
    # Avoid a self-referential green requirement: this test itself is one of
    # the checks inside the dossier, so it asserts every OTHER check is PASS
    # and that its own check targets this exact file.
    checks = {c["id"]: c for c in doc["checks"]}
    expected = {"runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "cycle_test",
                "progressive_smoke", "mvp_core_tests", "audit_namespace"}
    assert expected <= set(checks)
    for cid in expected - {"cycle_test"}:
        assert checks[cid]["status"] == "PASS", (cid, checks[cid]["detail"])
    assert checks["cycle_test"]["detail"]["path"] == f"product/tests/test_cycle_{RUN_ID}.py"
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


def test_map_filter_probe_artifact_and_live_probe_are_green():
    doc = _load(map_filter_path)
    assert doc["run_id"] == RUN_ID
    assert doc["all_invariants"] is True
    inv = doc["invariants"]
    for name in ("real_fixture_all_drawn",
                 "real_local_field_search_finds_decision",
                 "full_text_is_searchable", "regeste_is_searchable",
                 "counter_evidence_is_searchable", "title_is_searchable",
                 "cluster_label_is_searchable",
                 "discovery_channel_is_searchable",
                 "empty_filter_reports_zero_and_message",
                 "clearing_filter_restores_all_points",
                 "counter_filter_keeps_count_honest",
                 "new_bundle_resets_count", "geometry_identical"):
        assert inv[name] is True, name
    assert doc["geometry_identical"] is True
    assert doc["states"]["empty"]["ids"] == []
    assert doc["states"]["empty"]["count"].startswith("0 / 5")
    assert "aucun résultat" in doc["states"]["empty"]["count"]

    if NODE is None:
        pytest.skip("node runtime unavailable")
    proc = subprocess.run(
        [NODE, str(PROBE), str(BUNDLE), "--run-id", RUN_ID],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    live = json.loads(proc.stdout)
    assert live["all_invariants"] is True
    assert live["geometry_identical"] is True


def test_map_filter_probe_discrimination_control_catches_legacy_search():
    if NODE is None:
        pytest.skip("node runtime unavailable")
    html = PAGE.read_text(encoding="utf-8")
    assert "searchText(d)" in html
    legacy = html.replace("if(q&&!searchText(d).includes(q))return false;",
                          "if(q&&!bodyText(d).includes(q))return false;")
    assert legacy != html
    tmp = Path("/tmp/opencode/query_legacy_search.html")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(legacy, encoding="utf-8")
    proc = subprocess.run(
        [NODE, str(PROBE), str(BUNDLE), str(tmp)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode != 0
    bad = json.loads(proc.stdout)
    assert bad["all_invariants"] is False
    for name in ("full_text_is_searchable", "regeste_is_searchable",
                 "counter_evidence_is_searchable", "title_is_searchable"):
        assert bad["invariants"][name] is False, name


def test_state_is_run_attributed_and_fail_closed():
    st = _load(state_path)
    assert isinstance(st["current_cycle_run_id"], int)
    # current_cycle_run_id names the executing cycle and advances on every
    # later cycle; this run must be at or before it and pinned in run_history.
    assert st["current_cycle_run_id"] >= int(RUN_ID)
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert st[flag] is False
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    block = st[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_run_id"] == int(RESUMED)
    assert block["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert block["predecessor_snapshot_head"] == SNAPSHOT_HEAD
    assert block["observed_exit_code"] == 67
    assert block["observed_annotation"] == "LEX_ZERO_DELTA_REPAIR"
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
