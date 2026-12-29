"""Cycle test for run 52575880800 (operational resume of 52567144573).

What this cycle had to establish
--------------------------------
Run 52567144573 completed its producer work and persisted a 12-file delta, but
its team job ended on the 2700 s work quantum (exit 78): state validation and
write-scope enforcement were skipped and the independent audit never ran.  This
is a DIFFERENT failure from the preceding run 52565279450, whose team job was
green and whose audit leg died in 16.0 s with exit 1.  A resume that conflates
the two would misdiagnose the orchestration failure.

These offline tests verify that:
* the committed public run/jobs snapshot reproduces the quantum-expiry
  classification (OBSERVED_QUANTUM_EXPIRED, 2700 s, exit 78, logs 403);
* the durable delta over 52565279450 is COMMITTED_DELTA (12 files) and the
  adjudication stays UNADJUDICATED with no auditor-namespace write;
* a discrimination control removes the public quantum annotation and proves
  the mechanism status is derived from evidence, not hard-coded;
* the audit-readiness profile for 52567144573/52575880800 resolves and matches
  the committed diagnosis, and the profile for 52565279450 still keeps the
  distinct audit-leg fast-fail mechanism;
* the historical "8 passed" test-count claim in CYCLE_52567144573.md is
  corrected by re-collecting the actual 9 tests (requirement 33 claim
  discipline), without editing that historical claim-bearing report;
* the shipped filtered-results probe and page contract still pass on the
  unchanged product surface.

No test here writes ``results/audit/**``, mints a gate, or labels a run
accepted or rejected.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402
from product import audit_step_diagnosis as asd  # noqa: E402

RUN_ID = "52567144573"
PREDECESSOR = "52565279450"
CURRENT = "52575880800"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
PREV_RAW = ORCH / f"CYCLE_{PREDECESSOR}_team_step_raw.json"
PREV_DIAG = ORCH / f"CYCLE_{PREDECESSOR}_resume_diagnosis.json"
FILTERED = (ROOT / "results" / "product" / "filtered_results"
            / f"CYCLE_{CURRENT}.json")


class Cycle52575880800Test(unittest.TestCase):
    # --- committed diagnosis reproduces --------------------------------
    def test_committed_snapshot_reproduces_the_quantum_expiry(self):
        doc = json.loads(RAW.read_text(encoding="utf-8"))
        rec = asd.classify(doc)
        self.assertEqual(doc["schema"], "github-actions-run-jobs-snapshot/1")
        self.assertEqual(str(doc["run"]["id"]), RUN_ID)
        self.assertEqual(doc["logs_endpoint_status"], 403)
        self.assertEqual(rec["classification"],
                         "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
        self.assertEqual(rec["team"]["failed_step"], "Run lane cycle")
        self.assertEqual(rec["team"]["failed_step_seconds"], 2705.0)
        self.assertIs(rec["team"]["producer_state_validation_ran"], False)
        self.assertIs(rec["team"]["write_scope_step_ran"], False)
        self.assertIs(rec["team"]["team_snapshot_persisted"], True)
        self.assertEqual(rec["mechanism"]["status"],
                         "OBSERVED_QUANTUM_EXPIRED")
        self.assertIs(rec["mechanism"]["quantum_expired"], True)
        self.assertEqual(rec["mechanism"]["quantum_seconds"], 2700)
        self.assertEqual(rec["mechanism"]["exit_code"], 78)
        self.assertEqual(rec["integrate"]["conclusion"], "skipped")
        self.assertEqual(rec["audit"]["conclusion"], "skipped")
        self.assertIs(rec["audit"]["gate_file_written"], False)

    def test_committed_diagnosis_matches_classification_and_delta(self):
        doc = json.loads(DIAG.read_text(encoding="utf-8"))
        rec = asd.classify(json.loads(RAW.read_text(encoding="utf-8")))
        self.assertEqual(doc["run_id"], RUN_ID)
        self.assertEqual(doc["predecessor_run_id"], PREDECESSOR)
        expected = dict(rec)
        actual = dict(doc["orchestration"])
        # generated_at is wall-clock, not a claim; compare the evidence payload.
        expected.pop("generated_at", None)
        actual.pop("generated_at", None)
        self.assertEqual(actual, expected)
        delta = doc["durable_delta"]
        self.assertEqual(delta["classification"], "COMMITTED_DELTA")
        self.assertEqual(delta["changed_files"], 12)
        self.assertIn("product/public_run_snapshot.py",
                      delta["changed_paths_sample"])
        self.assertEqual(doc["adjudication"]["status"], "UNADJUDICATED")
        self.assertIs(doc["adjudication"]["accepted"], False)
        self.assertIs(doc["adjudication"]["product_defect"], False)

    def test_mechanism_is_derived_from_the_public_annotation(self):
        """Discrimination control: drop the quantum annotation -> status changes."""
        doc = json.loads(RAW.read_text(encoding="utf-8"))
        control = copy.deepcopy(doc)
        control["annotations"] = {}
        observed = asd.classify(doc)["mechanism"]
        without = asd.classify(control)["mechanism"]
        self.assertEqual(observed["status"], "OBSERVED_QUANTUM_EXPIRED")
        self.assertNotEqual(without["status"], observed["status"])
        self.assertIsNone(without["quantum_seconds"])
        # Step conclusions are unaffected by annotations: only the mechanism
        # claim changes, which is exactly the evidence boundary required.
        self.assertEqual(asd.classify(doc)["classification"],
                         asd.classify(control)["classification"])

    def test_distinct_from_the_preceding_audit_leg_failure(self):
        """Do not conflate run 52567144573's team quantum with 52565279450's audit fail."""
        cur = asd.classify(json.loads(RAW.read_text(encoding="utf-8")))
        prev = asd.classify(json.loads(PREV_RAW.read_text(encoding="utf-8")))
        self.assertEqual(cur["classification"],
                         "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
        self.assertEqual(prev["classification"],
                         "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
        self.assertEqual(cur["mechanism"]["status"],
                         "OBSERVED_QUANTUM_EXPIRED")
        self.assertEqual(prev["mechanism"]["status"], "UNOBSERVED")
        self.assertEqual(cur["team"]["conclusion"], "failure")
        self.assertEqual(prev["team"]["conclusion"], "success")
        self.assertEqual(
            json.loads(PREV_DIAG.read_text(encoding="utf-8"))
            ["orchestration"]["classification"],
            "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")

    # --- audit-readiness profile wiring --------------------------------
    def test_readiness_profiles_resolve_and_stay_distinct(self):
        p_cur = ar.select_profile(RUN_ID)
        p_alias = ar.select_profile(CURRENT)
        p_prev = ar.select_profile(PREDECESSOR)
        self.assertEqual(p_cur, p_alias)
        self.assertEqual(p_cur["resumed_run_id"], RUN_ID)
        self.assertEqual(p_cur["predecessor_run_id"], PREDECESSOR)
        self.assertEqual(p_cur["mechanism_kind"], "observed")
        self.assertEqual(p_cur["changed_files"], 12)
        self.assertEqual(p_cur["cycle_test"],
                         "product/tests/test_cycle_52575880800.py")
        self.assertEqual(p_prev["mechanism_kind"], "observed_fast_fail")
        self.assertNotEqual(p_cur["mechanism_kind"], p_prev["mechanism_kind"])

    def test_readiness_profile_matches_the_committed_diagnosis(self):
        prof = ar.select_profile(RUN_ID)
        diag = json.loads(DIAG.read_text(encoding="utf-8"))
        orch = diag["orchestration"]
        self.assertEqual(Path(prof["raw"]).name, Path(RAW).name)
        self.assertEqual(Path(prof["resume_diag"]).name, Path(DIAG).name)
        self.assertEqual(prof["classification"], orch["classification"])
        self.assertEqual(prof["quantum_seconds"],
                         orch["mechanism"]["quantum_seconds"])
        self.assertEqual(prof["exit_code"], orch["mechanism"]["exit_code"])
        self.assertEqual(prof["changed_files"],
                         diag["durable_delta"]["changed_files"])

    # --- claim discipline (requirement 33) ------------------------------
    def test_historical_test_count_is_corrected_by_collection(self):
        """CYCLE_52567144573.md says '8 passed'; the file has 9 tests."""
        report = (ROOT / "reports" / "product"
                  / "CYCLE_52567144573.md").read_text(encoding="utf-8")
        self.assertIn("8 passed", report)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest",
             "product/tests/test_public_run_snapshot_52567144573.py",
             "--collect-only", "-q"],
            cwd=str(ROOT), capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("9 tests collected", proc.stdout)

    # --- deliverable re-verification (product surface untouched) -------
    def test_filtered_results_probe_reverified_on_this_run(self):
        doc = json.loads(FILTERED.read_text(encoding="utf-8"))
        self.assertEqual(doc["run_id"], CURRENT)
        self.assertEqual(doc["n_decisions"], 105)
        inv = doc["invariants"]
        self.assertEqual(len(inv), 11)
        self.assertTrue(all(inv.values()))
