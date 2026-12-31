"""Operational resume 52883760866: audit-readiness repair of snapshot 52882371835.

Run 52882371835 completed its producer (team) job and persisted a team snapshot
whose only delta over its predecessor 52877274058 was:

* a fresh live_slice map-only artifact (``20261231T020142Z``) and
* a fixture server_slice artifact (``20261231T020135Z``) plus
* a malformed partial edit to ``state/product.json`` (duplicate
  ``continue_recommended`` key, stale ``CYCLE_40284658455`` ``cycle_notes``
  string, ``current_cycle_run_id`` stored as a string).

The independent audit job then failed at its ``Independent audit`` step in 16 s
with exit code 1, leaving no gate and no audit ref.  This resume does not
re-diagnose that failure beyond what the public run/jobs snapshot shows:

* the failure is classified observationally as
  ``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE`` with mechanism
  ``UNOBSERVED`` (logs are 403; the sole annotation is "Process completed with
  exit code 1."), never a claimed provider/auth/timeout cause;
* the snapshot's durable delta (6 files) is proven from the team refs, its
  live and served slice artifacts are preserved byte-for-byte and re-verified;
* ``state/product.json`` hygiene is repaired: no duplicate keys, no stale
  ``cycle_notes``, ``current_cycle_run_id`` is the executing run's integer id
  (which also restores four historical state tests broken since 52875883417);
* the stage-disclosure amendment now covers the new STAGED live record;
* the accepted pointer stays ``CYCLE_40284658455 / 7be4480e`` and every gate
  posture flag stays false; the run remains UNADJUDICATED.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52883760866"
RESUMED_RUN_ID = "52882371835"
PREDECESSOR_RUN_ID = "52877274058"

STATE = ROOT / "state" / "product.json"
RAW = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json")
AUDIT_DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_audit_step_diagnosis.json")
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
LIVE = ROOT / "results" / "product" / "live_slice" / "20261231T020142Z.json"
LIVE_BUNDLE = ROOT / "results" / "product" / "live_slice" / (
    "20261231T020142Z_bundle.json")
SERVER_DIR = ROOT / "results" / "product" / "server_slice" / "20261231T020135Z"
AMENDMENT = ROOT / "results" / "product" / "live_slice_stages" / (
    "STAGE_DISCLOSURE_AMENDMENT.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"

#: sha256 of the five artifacts the resumed snapshot committed.  They are
#: claim-bearing evidence and are preserved unchanged by this resume.
PRESERVED_SHA256 = {
    "results/product/live_slice/20261231T020142Z.json":
        "87caa9749beea0e5b5074bafcff150b40713a6d824df12b04822fdd1ac11b98a",
    "results/product/live_slice/20261231T020142Z_bundle.json":
        "c8e36f758c1d24c8c8c8d9031baa97c441dcaf3fdba4c86d890774b2b3a6fd08",
    "results/product/server_slice/20261231T020135Z/summary.json":
        "70d3eda8dd2c5b57b7c7efc5f885f9e4f57b92f1df636c4dddd8cc1d295a09e5",
    "results/product/server_slice/20261231T020135Z/first_page.bundle.json":
        "eb80599610d14749ffddf8631d4ec7a76c815e9ebbaf9e5b51f87066c45de199",
    "results/product/server_slice/20261231T020135Z/served.bundle.json":
        "b1007a47403d76d1d38475a87589f270ff4da32b1ec43880cf4c6fac7d31c41e",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True,
                          text=True, check=False)


def _load_state_without_duplicate_keys() -> dict:
    def no_dupes(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise AssertionError(f"duplicate JSON key in state: {key}")
            out[key] = value
        return out

    return json.loads(STATE.read_text(encoding="utf-8"),
                      object_pairs_hook=no_dupes)


def test_state_hygiene_is_repaired_without_duplicate_keys():
    st = _load_state_without_duplicate_keys()
    # The malformed 52882371835 edit inserted a duplicate
    # continue_recommended key and stale CYCLE_40284658455 cycle_notes text.
    assert "cycle_notes" not in st
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] == int(EXECUTING_RUN_ID)
    assert st["last_updated"].endswith("Z")
    assert st["direction_version"] == 68
    # run_history carries both the resumed snapshot and this resume.
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert RESUMED_RUN_ID in hist
    assert EXECUTING_RUN_ID in hist
    assert hist[RESUMED_RUN_ID]["audit_gate"] == "NONE_YET"
    assert hist[EXECUTING_RUN_ID]["audit_gate"] == "NONE_YET"
    assert "UNADJUDICATED" in hist[EXECUTING_RUN_ID]["summary"]
    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["resumed_run_id"] == int(RESUMED_RUN_ID)
    assert blk["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["status"] == "UNADJUDICATED"
    assert blk["accepted_pointer"]["advanced"] is False
    assert blk["orchestration"]["mechanism_status"] == "UNOBSERVED"
    for rel in blk["artifacts"]:
        assert (ROOT / rel).is_file(), rel


def test_audit_failure_diagnosis_is_observational_and_agrees_with_snapshot():
    raw = _load(RAW)
    audit_diag = _load(AUDIT_DIAG)
    diag = _load(DIAG)

    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] == str(RAW.relative_to(ROOT))
    orch = diag["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["run_name"] == "Core product dirV68 repair0"
    assert orch["team"]["conclusion"] == "success"
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["team"]["producer_state_validation_step_conclusion"] == "success"
    assert orch["team"]["write_scope_step_conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["exit_code"] == 1
    assert mech["quantum_expired"] is False
    assert orch["observed_failure"]["messages"] == [
        "Process completed with exit code 1."]
    # The standalone classifier and the resume diagnosis must agree.
    assert audit_diag["classification"] == orch["classification"]
    assert audit_diag["audit"]["gate_file_written"] is False
    assert audit_diag["mechanism"]["status"] == "UNOBSERVED"

    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    audit_steps = {s["name"]: s["conclusion"]
                   for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"] == "skipped"
    assert audit_steps["Persist audit snapshot"] == "skipped"
    assert raw["annotations"]
    messages = [a.get("message") for anns in raw["annotations"].values()
                for a in anns]
    assert "Process completed with exit code 1." in messages


def test_durable_delta_and_absent_adjudication_for_both_runs():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["changed_files"] == 6
    assert delta["snapshot_head"].startswith("24d66bbd")
    assert delta["predecessor_head"].startswith("43efc173")
    assert "state/product.json" in delta["changed_paths_sample"]
    assert "results/product/live_slice/20261231T020142Z.json" in (
        delta["changed_paths_sample"])
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["verdict_written"] is False

    for run in (EXECUTING_RUN_ID, RESUMED_RUN_ID):
        audit_refs = _git("ls-remote", "--heads", "origin",
                          f"refs/heads/cycle/core/product/{run}/audit")
        assert audit_refs.returncode == 0, audit_refs.stderr
        assert audit_refs.stdout.strip() == "", f"unexpected /audit ref for {run}"
        assert not (ROOT / "results" / "audit" / "product" /
                    f"CYCLE_{run}_GATE.json").exists()

    st = _load_state_without_duplicate_keys()
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
    gate = _load(ROOT / "results" / "audit" / "product" /
                 "CYCLE_40284658455_GATE.json")
    assert gate["gate"] == "PASS"
    assert gate["safe_to_integrate"] is True
    assert gate.get("required_fixes", []) == []
    ancestor = _git("merge-base", "--is-ancestor", st["accepted_commit"], "HEAD")
    assert ancestor.returncode == 0, ancestor.stderr


def test_posture_stays_fail_closed_and_accepted_pointer_not_advanced():
    st = _load_state_without_duplicate_keys()
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
        ("direction_version", 68),
    ):
        assert st[key] is expected or st[key] == expected, (key, st[key])


def test_preserved_live_and_server_slice_artifacts_are_valid_and_unchanged():
    from product.query.bundle import validate_bundle

    for rel, expected_sha in PRESERVED_SHA256.items():
        assert _sha256(ROOT / rel) == expected_sha, f"{rel} was modified"

    live = _load(LIVE)
    live_bundle = _load(LIVE_BUNDLE)
    assert live["schema"] == "product-live-slice/1"
    assert live["verdict"] == "PASS_MAP_ONLY"
    assert live["stages_executed"]["map"] is True
    assert live["stages_executed"]["answer"] is False
    assert live["stages_executed"]["canonical_chain"] is False
    assert live["map"]["n_decisions"] == 150
    assert live["map"]["n_clusters"] == 8
    assert live["map"]["languages"] == {"de": 71, "fr": 40, "it": 29, "und": 10}
    assert live["checks"]["page_contract_ok"] is True
    assert live["checks"]["bundle_validates"] is True
    assert live["checks"]["canonical_chain_ran"] is False
    assert validate_bundle(live_bundle) == []
    rows = live_bundle["decisions"]
    assert len(rows) == 150
    assert len(live_bundle["clusters"]) == 8
    assert all(isinstance(r.get("x"), (int, float))
               and isinstance(r.get("y"), (int, float)) for r in rows)
    assert all(r.get("cluster_id") is not None for r in rows)
    assert all(r.get("canonical_url") for r in rows)

    server = _load(SERVER_DIR / "summary.json")
    assert server["verdict"] == "PASS"
    assert server["mode"] == "fixture"
    assert len(server["checks"]) == 10
    assert all(c["status"] == "PASS" for c in server["checks"])
    first_page = _load(SERVER_DIR / "first_page.bundle.json")
    served = _load(SERVER_DIR / "served.bundle.json")
    assert validate_bundle(first_page) == []
    assert validate_bundle(served) == []
    assert served["answer"]["status"] == "ready"
    assert served["answer"]["cited_decision_ids"]


def test_stage_amendment_covers_the_new_live_record_and_passes():
    amendment = _load(AMENDMENT)
    assert amendment["verdict"] == "PASS"
    assert amendment["failures"] == []
    by_artifact = {r["artifact"]: r for r in amendment["records"]}
    name = "results/product/live_slice/20261231T020142Z.json"
    assert name in by_artifact
    rec = by_artifact[name]
    assert rec["classification"] == "STAGED"
    assert rec["verdict_published"] == "PASS_MAP_ONLY"
    assert rec["effective_verdict"] == "PASS_MAP_ONLY"
    assert rec["agrees_with_its_own_bytes"] is True
    assert rec["stages_recomputed_from_record"]["map"] is True
    assert rec["stages_recomputed_from_record"]["answer"] is False
    # The historical pre-fix record is still covered and still not edited.
    assert "results/product/live_slice/20261019T022100Z.json" in by_artifact


def test_resume_report_exists_and_states_claim_ceiling():
    assert REPORT.is_file(), REPORT
    text = REPORT.read_text(encoding="utf-8")
    for needle in (
        RESUMED_RUN_ID,
        EXECUTING_RUN_ID,
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
        "UNOBSERVED",
        "UNADJUDICATED",
        "CYCLE_40284658455",
        "continue_recommended",
        "human_gate_ready",
        "STAGE_DISCLOSURE_AMENDMENT",
    ):
        assert needle in text, needle
