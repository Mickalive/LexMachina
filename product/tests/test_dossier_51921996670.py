"""Dossier assertions for the audit-readiness record of snapshot 51921996670.

Why this is a SEPARATE module from ``test_cycle_51926016621_resume.py``
-----------------------------------------------------------------------
The audit-readiness dossier runs its own ``cycle_test`` check by invoking
pytest on the cycle test named in the profile.  If that cycle test asserted the
dossier file it is currently generating, the two artifacts could never both be
green: the checker reads the previous (or partially superseded) dossier, fails
it, and the next generation inherits the failure -- a self-reference deadlock
observed and measured in executing run 51919680384.  The convention recorded
there -- "never assert the dossier that this very test run is generating" --
is therefore enforced structurally: this module is NOT referenced by any
``PROFILES[*]["cycle_test"]`` and is NOT part of ``MVP_CORE_TESTS``, so no
dossier generation ever executes it.  It is run directly, after generation, by
the producing cycle and by any auditor::

    python3 -m pytest product/tests/test_dossier_51921996670.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RESUMED_RUN_ID = "51921996670"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RESUMED_RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RESUMED_RUN_ID}.md"
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / "CYCLE_40257275384.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_dossier_exists_and_is_fully_pass():
    assert DOSSIER.is_file(), DOSSIER
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RESUMED_RUN_ID
    assert dossier["resumed_run_id"] == RESUMED_RUN_ID
    assert dossier["direction_version"] == 68
    assert dossier["overall_status"] == "PASS", dossier.get("failed_checks")
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    by_id = {c["id"]: c for c in dossier["checks"]}
    for check_id in ("runtime_preflight", "state_contract", "posture",
                     "resumed_diagnosis", "claim_artifacts", "cycle_test",
                     "progressive_smoke", "mvp_core_tests",
                     "audit_namespace"):
        assert check_id in by_id, check_id
        assert by_id[check_id]["status"] == "PASS", (
            check_id, by_id[check_id].get("detail"))
    # The cycle check must have run THIS cycle's test file and been green.
    cycle = by_id["cycle_test"]
    assert cycle["detail"]["path"] == (
        "product/tests/test_cycle_51926016621_resume.py")
    assert cycle["detail"]["present"] is True
    assert cycle["detail"]["failed"] == 0
    assert cycle["detail"]["errors"] == 0
    assert cycle["detail"]["passed"] > 0
    assert (ROOT / cycle["detail"]["path"]).is_file()
    # ...and it must NOT have run this module (the deadlock guard).
    assert cycle["detail"]["path"] != "product/tests/test_dossier_51921996670.py"


def test_dossier_reproduces_the_audit_quota_diagnosis():
    dossier = _load(DOSSIER)
    by_id = {c["id"]: c for c in dossier["checks"]}
    resumed = by_id["resumed_diagnosis"]
    assert resumed["detail"]["problems"] == []
    assert resumed["detail"]["mechanism_kind"] == "observed_audit_log"
    assert resumed["detail"]["failed_job"] == "audit"
    assert resumed["detail"]["delta_kind"] == "committed"
    assert resumed["detail"]["changed_files"] == 14
    assert resumed["detail"]["audit_step_seconds"] == 16.0
    evidence = " ".join(resumed["evidence"])
    assert f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json" in evidence
    assert f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json" in evidence
    assert f"CYCLE_{RESUMED_RUN_ID}_job_logs.json" in evidence


def test_dossier_reproduces_the_v68_content_pins_and_d2_flip():
    dossier = _load(DOSSIER)
    by_id = {c["id"]: c for c in dossier["checks"]}
    cf_detail = by_id["claim_artifacts"]["detail"]
    assert cf_detail["missing"] == []
    assert cf_detail["problems"] == []
    family = cf_detail["content_family"]
    assert family["path"] == (
        "results/product/counter_content_family/CYCLE_40257275384.json")
    assert family["n_bundles"] == 49
    assert family["n_decisions"] == 4900
    assert family["n_verified"] == 55
    assert family["n_verified_defective"] == 0
    assert all(v == 0 for v in family["defect_histogram"].values())
    assert family["false_reject_count"] == 0
    d2 = cf_detail["d2_before_after"]
    assert d2["decision_id"] == "gr_gerichte_ERZ 2010 25"
    assert d2["before_verified"] is True
    assert d2["after_verified"] is False
    assert d2["after_reason"] == "pivot_absent"
    # Cross-check against the committed artifacts themselves (REPORTED-ONLY).
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 49
    assert totals["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert cf["confirmed_set"]["still_verified"]
    assert cf["ordered_work_2_success_rule"]["met"] is True
    assert cf["ordered_work_2_full_success_rule"]["met"] is True


def test_dossier_state_posture_and_audit_namespace():
    dossier = _load(DOSSIER)
    by_id = {c["id"]: c for c in dossier["checks"]}
    assert by_id["state_contract"]["detail"]["workflow_validation"]["ok"] is True
    assert by_id["state_contract"]["detail"]["write_scope"]["ok"] is True
    assert by_id["state_contract"]["detail"]["shadow_state"]["ok"] is True
    posture = by_id["posture"]["detail"]
    assert posture["mismatches"] == {}
    pointer = posture["accepted_pointer"]
    assert pointer["accepted_run_id"] == "CYCLE_40284658455"
    assert pointer["gate_ok"] is True
    assert pointer["accept_commit_present"] is True
    ns = by_id["audit_namespace"]["detail"]
    assert ns["gate_exists"] is False
    assert ns["report_exists"] is False
    assert ns["pending_audit_paths"] == []
    for run in (RESUMED_RUN_ID, "51926016621"):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()


def test_dossier_claims_all_name_artifacts_and_the_report_exists():
    dossier = _load(DOSSIER)
    assert len(dossier["claims"]) >= 8
    for claim in dossier["claims"]:
        assert claim["id"], claim
        assert claim["claim"], claim
        assert claim.get("check"), claim
        # An absence claim (no gate, no auditor-namespace path) has no
        # artifact to point at by construction; every other claim must name
        # the committed artifact that reproduces it.
        if claim["check"] != "audit_namespace":
            assert claim["artifacts"], claim
    assert REPORT.is_file()
    md = REPORT.read_text(encoding="utf-8")
    assert "51926016621" in md
    assert RESUMED_RUN_ID in md
    assert "FREE_USAGE_LIMIT_REACHED" in md
    assert "mimo-v2.6-flash-free" in md
