"""Cycle 52713170387: operational resume of run 52711469720 (snapshot 20b5e3f1).

Pins, offline:
* public raw run/jobs/annotations/logs-probe snapshot of 52711469720;
* operational-resume diagnosis (17.0 s audit failure inside 2700 s quantum,
  cause_unobserved=True, exit_code=None, COMMITTED_DELTA of 1 state file,
  UNADJUDICATED);
* byte-preservation of every tracked file of snapshot 20b5e3f1 except the two
  explicitly edited files (state/product.json and product/audit_readiness.py),
  zero query_cache byte changes or untracked cache additions, and product-only
  write scope with zero auditor-namespace writes;
* local wrapper free-usage-limit regex forensics with positive/negative
  discrimination controls (INFERENCE for CI logs, never a CI log read);
* fresh live shipped-server progressive slice bundle + DOM verify artifacts
  with exact, un-inflated answer/counter-authority numbers;
* corrected state/product.json pointers (no phantom paths presented as real),
  fail-closed posture, unchanged accepted pointer and audit-readiness profiles.

No network call and no LLM call is made by this test file.
"""
from __future__ import annotations

import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402
from product import free_usage_limit_forensics as flf  # noqa: E402

RUN_ID = "52713170387"
RESUMED = "52711469720"
PREDECESSOR = "52704618253"
SNAPSHOT_HEAD = "20b5e3f1c11d80a48d7d37ecd60d45c6502b90ab"
PREDECESSOR_HEAD = "92928b97480d74c94177d244e0ec142e72e65b33"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run{RESUMED}_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
FORENSICS = ORCH / f"CYCLE_{RUN_ID}_audit_failure_forensics.json"
QUOTA_PROBE = ORCH / f"CYCLE_{RUN_ID}_free_usage_limit_probe.json"
SLICE_DIR = ROOT / "results" / "product" / "progressive_slice"
SMOKE = SLICE_DIR / f"CYCLE_{RUN_ID}.json"
BUNDLE = SLICE_DIR / f"bundle_CYCLE_{RUN_ID}.json"
DOM = SLICE_DIR / f"CYCLE_{RUN_ID}_dom_verify.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"

ALLOWED_PREFIXES = (
    "product/",
    "tests/product/",
    "results/product/",
    "reports/product/",
    "data/product/",
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True,
    )
    return proc.stdout


def _step_seconds(step: dict) -> float:
    def parse(value: str) -> datetime.datetime:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (parse(step["completed_at"]) - parse(step["started_at"])).total_seconds()


def test_report_claims_this_test_path():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert f"product/tests/test_cycle_{RUN_ID}.py" in text
    assert RESUMED in text and RUN_ID in text


def test_raw_snapshot_pins_17s_audit_failure_and_422s_team_success():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["run"]["head_sha"] == (
        "952802a4b528f6dee056fc20b4905e7feced2bf4")
    assert raw["run"]["name"] == "Core product dirV68 repair0"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    assert jobs["resilience"]["conclusion"] == "success"

    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert _step_seconds(audit_steps["Independent audit"]) == 17.0
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == (
        "skipped")
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"

    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Run lane cycle"]["conclusion"] == "success"
    assert _step_seconds(team_steps["Run lane cycle"]) == 422.0
    for step in ("Validate active MVP producer state",
                 "Enforce lane write scope", "Persist team snapshot"):
        assert team_steps[step]["conclusion"] == "success", step

    probe = raw["logs_probe"]
    assert probe["http_status"] == 403
    assert probe["readable"] is False
    assert "Must have admin rights to Repository." in probe["body"]
    anns = raw["annotations"]["records"]
    assert len(anns) == 1
    assert anns[0]["message"] == "Process completed with exit code 1."
    assert anns[0]["annotation_level"] == "failure"
    assert "LEX_" not in json.dumps(anns)


def test_resume_diagnosis_labels_unadjudicated_and_cause_unobserved():
    diag = _load(DIAG)
    assert diag["schema"] == "product-operational-resume-diagnosis/1"
    assert diag["run_id"] == RESUMED
    assert diag["predecessor_run_id"] == PREDECESSOR
    assert diag["resumed_by_run_id"] == RUN_ID
    assert diag["direction_version"] == 68

    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["raw_snapshot"] == str(RAW.relative_to(ROOT))
    mech = orch["mechanism"]
    assert mech["status"] == (
        "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE")
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["quantum_seconds"] == 2700
    assert mech["independent_audit_step_seconds"] == 17.0
    assert mech["lane_cycle_step_seconds"] == 422.0
    assert mech["exit_code"] is None
    assert mech["cause_unobserved"] is True

    audit = orch["audit"]
    assert audit["failed_step"] == "Independent audit"
    assert audit["gate_file_written"] is False
    assert audit["skipped"] is True
    assert audit["audit_branch_exists"] is False

    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 1
    assert delta["changed_paths_sample"] == ["state/product.json"]
    actual = _git("diff", "--name-only", PREDECESSOR_HEAD, SNAPSHOT_HEAD).split()
    assert actual == ["state/product.json"]

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert not (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED}_GATE.json").exists()


def test_snapshot_20b5e3f1_preserved_and_scope_clean():
    # HEAD descends from snapshot 20b5e3f1 (passes before and after workflow commit).
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT_HEAD, "HEAD"],
        cwd=str(ROOT), check=False).returncode == 0

    deleted = _git("diff", "--name-only", "--diff-filter=D", SNAPSHOT_HEAD).split()
    assert deleted == [], f"snapshot files deleted: {deleted}"

    modified = _git("diff", "--name-only", "--diff-filter=M", SNAPSHOT_HEAD).split()
    assert set(modified) == {"state/product.json", "product/audit_readiness.py"}, (
        f"unexpected tracked files modified relative to snapshot 20b5e3f1: {modified}")

    # audit_readiness.py delta is strictly additive (no prior profile removed).
    diff = _git("diff", "--unified=0", SNAPSHOT_HEAD, "--", "product/audit_readiness.py")
    removed = [ln for ln in diff.splitlines()
               if ln.startswith("-") and not ln.startswith("---")]
    assert removed == [], f"removed lines in audit_readiness.py: {removed[:5]}"

    # All snapshot query_cache, live_slice and answer_leg bytes unchanged, and no
    # untracked query_cache entries left behind by our live smoke run.
    cache_diff = _git("diff", "--name-only", SNAPSHOT_HEAD, "--",
                      "results/product/query_cache", "results/product/live_slice",
                      "results/product/answer_leg")
    assert cache_diff.strip() == ""
    untracked_cache = _git("ls-files", "--others", "--exclude-standard", "--",
                           "results/product/query_cache")
    assert untracked_cache.strip() == ""

    # In-scope only: every changed or newly-added file is product-owned, and
    # no .github or auditor-namespace path is touched.
    tracked_changed = _git("diff", "--name-only", SNAPSHOT_HEAD).split()
    untracked = _git("ls-files", "--others", "--exclude-standard").split()
    candidates = [p for p in (tracked_changed + untracked)
                  if "__pycache__" not in p and not p.endswith(".pyc")]
    assert candidates
    for path in candidates:
        assert path.startswith(ALLOWED_PREFIXES) or path == "state/product.json", path
        assert not path.startswith((".github/", "results/audit/", "reports/audit/"))


def test_free_usage_limit_forensics_proves_wrapper_regex_gap_with_controls():
    doc = _load(QUOTA_PROBE)
    assert doc["schema"] == flf.SCHEMA
    assert doc["ci_log_cause_observed"] is False
    assert doc["ci_logs_endpoint_status"] == 403
    assert doc["ci_cause_claim_status"].startswith("INFERENCE")

    target = doc["target_evaluation"]
    assert target["auth_re_grep_match"] is False
    assert target["network_re_grep_match"] is False
    assert target["auth_re_python_match"] is False
    assert target["network_re_python_match"] is False
    assert target["grep_and_python_agree"] is True
    assert target["wrapper_branch_rc1"] == "no_signature_exit_rc"

    controls = doc["controls"]
    assert controls["positive_auth_control"]["wrapper_branch_rc1"] == (
        "auth_rotate_or_pool_exhausted")
    assert controls["positive_network_control"]["wrapper_branch_rc1"] == (
        "network_retry_or_exit_75")
    assert controls["positive_rate_limit_phrase_control"]["wrapper_branch_rc1"] == (
        "network_retry_or_exit_75")
    # Clean output has no false-positive auth/network match even at rc=1.
    assert controls["clean_ok_control"]["auth_re_grep_match"] is False
    assert controls["clean_ok_control"]["network_re_grep_match"] is False

    # Re-derive live from the wrapper source (pure/offline grep subprocesses).
    wtext, _src = flf.load_wrapper_text(ROOT)
    assert flf.classify_wrapper_branch(flf.QUOTA_ERROR_LINE, 1, wtext) == (
        "no_signature_exit_rc")
    assert flf.classify_wrapper_branch(flf.QUOTA_ERROR_LINE, 0, wtext) == (
        "attempt_succeeded")
    assert flf.classify_wrapper_branch("401 unauthorized", 1, wtext) == (
        "auth_rotate_or_pool_exhausted")
    assert flf.classify_wrapper_branch("429 rate limit exceeded", 1, wtext) == (
        "network_retry_or_exit_75")

    ln = flf.wrapper_line_numbers(wtext)
    assert ln == doc["wrapper_line_numbers"]
    assert ln["auth_check"] < ln["network_check"] < ln["no_signature_echo"]
    assert ln["no_signature_echo"] < ln["no_signature_exit"]

    sel = doc["pool_selection"]
    assert sel["pool_index"] == 0
    assert sel["sha256_first8_hex"] == "521684c0"
    assert sel["selected_model"] == "opencode/mimo-v2.6-flash-free"
    assert len(doc["later_pool_reprobe"]["results"]) == 4
    assert all(r["rc"] == 0 for r in doc["later_pool_reprobe"]["results"])
    fix = doc["proposed_wrapper_fix_control_plane_only"]
    assert fix["suggested_regex_matches_observed_error"] is True


def test_audit_failure_forensics_artifact_consistent():
    ff = _load(FORENSICS)
    assert ff["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert ff["mechanism_status"] == (
        "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE")
    assert ff["problems"] == []
    obs = ff["observed"]
    assert obs["failed_step_seconds"] == 17.0
    assert obs["logs_endpoint_status"] == 403
    assert obs["logs_readable"] is False
    assert obs["quantum_reached"] is False
    assert obs["gate_file_present"] is False
    assert obs["accept_commit_present"] is False
    assert ff["adjudication"]["status"] == "UNADJUDICATED"
    assert ff["adjudication"]["accepted"] is False
    assert ff["inferred"]["wrapper_exit_path"] == "no_signature_exit_rc"


def test_live_progressive_slice_and_dom_verify_are_real_and_honest():
    smoke = _load(SMOKE)
    bundle = _load(BUNDLE)
    dom = _load(DOM)

    assert smoke["ok"] is True
    assert smoke["mode"] == "live"
    assert smoke["run_id"] == f"CYCLE_{RUN_ID}"
    assert smoke["query"] == bundle["query"]

    fp = smoke["stages"]["first_page"]
    assert fp["decisions"] == 46
    assert fp["clusters"] == 8
    assert fp["wall_seconds"] < 10.0
    assert fp["local_map_s"] < 1.5
    assert fp["phase"] == "map_ready"

    ex = smoke["stages"]["expand"]
    assert ex["status"] == "done"
    assert ex["points_moved"] == 0
    assert smoke["map_stability"]["moved"] == 0
    assert smoke["server_responsiveness"]["failures"] == 0
    for bkey in ("first_map_visible_under_10s", "first_map_visible_under_30s",
                 "local_map_overhead_under_1_5s",
                 "cached_or_warm_total_local_under_2s"):
        assert smoke["budget"][bkey] is True, bkey
    assert smoke["budget"]["server_unresponsive_probes"] == 0
    assert smoke["budget"]["points_moved_after_first_map"] == 0

    decisions = bundle["decisions"]
    assert len(decisions) == 243
    assert len(bundle["clusters"]) == 8
    assert sum(1 for d in decisions if d.get("canonical_url")) == 243
    assert all(str(d["canonical_url"]).startswith("https://") for d in decisions)
    assert bundle["provenance"]["timing"]["fixture_mode"] is False

    ans = bundle["answer"]
    assert ans["status"] == "ready"
    assert ans["method"] == "generative_audit_llm_v2"
    ids = {d["decision_id"] for d in decisions}
    assert ans["cited_decision_ids"]
    assert set(ans["cited_decision_ids"]).issubset(ids)

    # Disclosed imperfections are pinned as measured, never smoothed over:
    # only 1 counter_evidence_verified row and 4 '[citation removed' markers.
    assert sum(1 for d in decisions if d.get("counter_evidence_verified") is True) == 1
    assert ans["prose"].count("[citation removed") == 4

    assert dom["passed"] is True
    assert dom["returncode"] == 0
    assert "PASS 106 assertions" in dom["output_tail"]


def test_inherited_52704618253_live_slice_preserved_and_degraded():
    b = _load(ROOT / "results" / "product" / "live_slice"
              / "CYCLE_52704618253_bundle.json")
    assert len(b["decisions"]) == 158
    assert b["answer"]["status"] == "degraded"
    assert b["answer"]["method"] == "extractive_tfidf_v1"
    probe = _load(ROOT / "results" / "product" / "answer_leg"
                  / "CYCLE_52704618253_answer_leg_probe.json")
    assert probe["cjk"]["count"] == 0
    assert probe["answer_text_chars"] == 2610
    assert probe["component_verdict"]["would_have_been_accepted_after_repair"] is True


def test_state_posture_profiles_and_real_artifact_paths():
    state = _load(STATE)
    assert state["direction_version"] == 68
    assert state["lane"] == "product"
    assert state["cycle_status"] == "COMPLETE"
    assert state["continue_recommended"] is True
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert state[key] is False
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
    assert state["current_cycle_run_id"] == RUN_ID

    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["run_id"] == int(RUN_ID)
    assert block["resumed_run_id"] == RESUMED
    assert block["predecessor_run_id"] == PREDECESSOR
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session", "owner_decision_required",
                "frozen_bars_met"):
        assert block["posture"][key] is False
    assert block["posture"]["continue_recommended"] is True
    assert block["posture"]["external_spend"] == "zero"

    for listing in (state["live_clickable_slice_this_cycle"]["artifacts"],
                    state["inherited_live_slice_52704618253"]["artifacts"],
                    block["artifacts"]):
        assert listing
        for item in listing:
            assert " - " not in item, f"non-plain path string: {item}"
            rel = Path(item)
            assert not rel.is_absolute()
            assert (ROOT / rel).is_file(), f"missing referenced artifact: {item}"

    # Phantom snapshot pointers are recorded as non-existent and NOT fabricated.
    corr = state["live_clickable_slice_this_cycle"]["correction_of_snapshot_20b5e3f1"]
    assert corr["all_superseded_strings_exist_on_disk"] is False
    assert corr["phantom_artifact_strings_superseded"]
    for s in corr["phantom_artifact_strings_superseded"]:
        rel = s.split(" - ")[0]
        assert not (ROOT / rel).exists(), f"phantom path fabricated: {rel}"
    assert corr["phantom_report_string_superseded"]
    assert not (ROOT / corr["phantom_report_string_superseded"]).exists()

    # Profile selection and alias resolution; prior profile unchanged.
    prof = ar.select_profile(RUN_ID)
    assert prof == ar.select_profile(RESUMED)
    assert prof["resumed_run_id"] == RESUMED
    assert prof["predecessor_run_id"] == PREDECESSOR
    assert prof["mechanism_kind"] == "observed_jobs_api"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
    assert ar.select_profile("52700786391")["resumed_run_id"] == "52698206210"

    # Zero auditor-namespace gates/reports minted by this producer.
    for rid in (RUN_ID, RESUMED):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{rid}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{rid}.md").exists()
