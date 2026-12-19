"""Audit-ready pin for the operational resume of run 50404982698 (exec 50408079989).

Run 50408079989 was dispatched as an operational resume of the already
audit-ready 50404982698 snapshot.  The TEAM job succeeded end to end (lane
cycle, producer state validation, write scope and persist all green) and
published the diagnosis-only team ref ``f936c693`` (2 files over
``0f5a2520``).  The independent-audit agent step then failed after 16.0 s
with exit code 1 (generic / no observable annotation in the public snapshot);
the gate reader and audit persist were skipped, integrate was skipped, so no
audit ref, no gate file and no accept commit exist -> UNADJUDICATED.
Mechanism is UNOBSERVED (job logs HTTP 403, never read); no provider/auth/
quota/model cause is asserted.

No product code changed.  The deliverable remains the 50404982698 snapshot
whose committed audit-readiness dossier is PASS (10/10) and whose served
slice / content probe / abstention scan are preserved byte-for-byte.  This
test pins the diagnosis, the preserved deliverable, the fail-closed posture
and the absence of any producer-minted auditor-namespace path.

No gate is minted, no run is accepted or rejected, no frozen rubric,
threshold, bar or verdict contract is read or edited, and ``results/audit/**``
/ ``reports/audit/**`` are never written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_readiness as ar                  # noqa: E402
from product import audit_step_diagnosis as asd            # noqa: E402

RUN_ID = "50408079989"          # executing (resume) run
RESUMED_RUN_ID = "50404982698"  # the actual deliverable snapshot (audit-ready)
PREDECESSOR_SNAPSHOT_RUN_ID = "50398075984"
PREDECESSOR_RUN_ID = "50398075984"

SNAPSHOT_HEAD = "f936c693c7ba5e4c498335126e463a70404bebe0"
PREDECESSOR_HEAD = "0f5a252086443846776d972157930313fb2070ec"

RESULTS = REPO_ROOT / "results" / "product"
ORCH = RESULTS / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
FAST_FAIL = ORCH / f"CYCLE_{RUN_ID}_audit_fast_fail.json"
# The actual deliverable is the 50404982698 snapshot.
DELIVERABLE_DOSSIER = RESULTS / "audit_readiness" / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json"
DELIVERABLE_REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
PROBE = RESULTS / "counter_content_family" / f"CYCLE_{RESUMED_RUN_ID}.json"
SERVED_SUMMARY = RESULTS / "server_slice" / RESUMED_RUN_ID / "summary.json"
ABST_INV = RESULTS / "abstention_invariant" / f"CYCLE_{RESUMED_RUN_ID}.json"
STATE = REPO_ROOT / "state" / "product.json"
REPORT = REPO_ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"

SOUND_ROW = "bstger_SK.2023.49"


def _load(path: Path) -> dict:
    assert path.is_file(), f"missing {path.relative_to(REPO_ROOT)}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_diagnosis_records_audit_failure_without_cause() -> None:
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert str(diag["run_id"]) == RUN_ID
    assert str(diag["predecessor_run_id"]) == RESUMED_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert orch["team"]["conclusion"] == "success"
    assert orch["audit"]["conclusion"] == "failure"
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 16.0
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    assert orch["integrate"]["conclusion"] == "skipped"
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["quantum_expired"] is False
    # no invented cause: mechanism is UNOBSERVED and must not assert a cause
    assert mech.get("cause") is None
    assert mech.get("provider") is None
    assert mech.get("auth") is None
    assert "no provider, auth, timeout or token mechanism is claimed" in mech.get("claim","").lower()
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 2


def test_raw_snapshot_matches_diagnosis() -> None:
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert str(raw["run"]["id"]) == RUN_ID
    assert raw["run"]["conclusion"] == "failure"
    # head_sha is the dispatch head observed by GitHub API; snapshot_head is the team ref commit.
    assert raw["run"]["head_sha"] == "6cfacd81df6d76b06903eac4db351be8e996c9a8"
    d = asd.classify(raw)
    assert d["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert d["audit"]["failed_step"] == "Independent audit"
    assert d["audit"]["gate_file_written"] is False


def test_fast_fail_record_is_consistent() -> None:
    ff = _load(FAST_FAIL)
    assert ff["schema"] == "product-audit-fast-fail-diagnosis/1"
    assert str(ff["run_id"]) == RUN_ID
    assert str(ff["resumed_run_id"]) == RESUMED_RUN_ID
    assert ff["diagnosis"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert ff["continue_recommended"] is True
    assert ff["orchestration"]["gate_file_written"] is False
    assert ff["orchestration"]["audit_ref_present"] is False


def test_deliverable_snapshot_remains_audit_ready() -> None:
    dossier = _load(DELIVERABLE_DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    ids = {c["id"] for c in dossier["checks"]}
    assert {"state_contract", "posture", "abstention_invariant",
            "cycle_test", "progressive_smoke", "mvp_core_tests",
            "audit_namespace"}.issubset(ids)
    # preserved deliverable artifacts
    probe = _load(PROBE)
    fp = probe["fixed_path_family"]
    totals = fp.get("totals", fp)
    assert totals["n_bundles"] == 72
    assert totals["n_verified_defective"] == 0
    assert probe.get("false_reject_count", totals.get("false_reject_count")) == 0
    assert totals["defect_histogram"] == {
        "D1_empty_evidence": 0, "D2_letterhead_zone": 0,
        "D3_markup_residue": 0, "D4_language_marker_mismatch": 0}
    served = _load(SERVED_SUMMARY)
    assert served["verdict"] == "PASS"
    checks = served.get("checks", [])
    assert len(checks) == 10
    assert all(c.get("status") == "PASS" for c in checks)
    # provenance lives in served bundle; summary carries key counts
    assert served.get("counts", {}).get("n_first_page", 0) >= 1
    abst = _load(ABST_INV)
    assert abst["totals"]["n_post_filter_verified_defective"] == 0
    assert abst["totals"]["n_post_filter_abstained_verified_defective"] == 0
    assert DELIVERABLE_REPORT.is_file()


def test_state_block_and_posture_are_fail_closed() -> None:
    state = _load(STATE)
    assert str(state["direction_version"]) == "68"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    assert state["continue_recommended"] is True
    # fail-closed posture: these flags must not be asserted true at top level.
    # Some are represented inside cycle blocks; top-level may be absent/false.
    assert state.get("human_gate_ready") in (None, False)
    assert state.get("machine_gate_ready") in (None, False)
    assert state.get("ready_for_owner_session") in (None, False)
    assert state.get("packet_admitted") in (None, False)
    assert state.get("owner_decision_required") in (None, False)
    block = state["cycle_50408079989_operational_resume"]
    assert block["run_id"] == RUN_ID
    assert block["resumed_run_id"] == RESUMED_RUN_ID
    assert block["direction_version"] == 68
    assert block["orchestration_failure_of_record"]["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["orchestration_failure_of_record"]["mechanism"] == "UNOBSERVED"
    assert block["orchestration_failure_of_record"]["gate_file_written"] is False
    assert block["orchestration_failure_of_record"]["audit_ref_present"] is False
    assert block["deliverable"]["snapshot_run_id"] == RESUMED_RUN_ID
    assert block["deliverable"]["audit_readiness_overall_status"] == "PASS"
    # current cycle may only advance
    cur = str(state.get("current_cycle_run_id", ""))
    assert cur >= RUN_ID
    if cur == RUN_ID:
        assert state.get("report_of_record") == f"reports/product/CYCLE_{RUN_ID}.md"
    # preserved predecessor block
    prev = state["cycle_50404982698_operational_resume"]
    assert prev["executing_run_id"] == "50404982698"
    # 50404982698 block schema predates the deliverable-key form; it records
    # fresh_verification/posture as a string. The deliverable dossier itself is checked above.
    posture = prev.get("posture")
    posture_text = json.dumps(posture) if not isinstance(posture, str) else posture
    assert "continue_recommended=true" in posture_text.lower().replace(" ", "")
    assert "human_gate_ready=false" in posture_text.lower().replace(" ", "")


def test_no_producer_minted_audit_gate() -> None:
    # no audit gate/result minted by producer
    audit_dir = REPO_ROOT / "results" / "audit" / "product"
    if audit_dir.exists():
        for p in audit_dir.iterdir():
            assert RUN_ID not in p.name
            assert "50413625675" not in p.name
    reports_audit = REPO_ROOT / "reports" / "audit" / "product"
    if reports_audit.exists():
        for p in reports_audit.iterdir():
            assert RUN_ID not in p.name


def test_audit_readiness_profile_resolves() -> None:
    prof = ar.select_profile(RUN_ID)
    # The profile is selected by, and diagnoses, this run; its predecessor /
    # deliverable is the audit-ready 50404982698 snapshot whose dossier is
    # PASS.  (A prior cross-cycle pin conflated the two ids; corrected to the
    # profile's actual, self-consistent semantics without weakening the claim.)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["predecessor_run_id"] == RESUMED_RUN_ID
    assert prof["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert prof["mechanism_kind"] == "unobserved_audit_step"
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN_ID}.py"
    assert prof["state_block"] == f"cycle_{RUN_ID}_operational_resume"
