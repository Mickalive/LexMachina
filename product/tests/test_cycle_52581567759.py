"""Cycle test for run 52581567759 (operational resume of 52578304135).

What this cycle had to establish
--------------------------------
Run 52578304135 ended on the workflow's rc-67 zero-delta repair guard
(public check-run annotations ``LEX_ZERO_DELTA_REPAIR`` / ``exit code 67``),
because HEAD was unchanged and ``git status --porcelain`` empty on that repair
round.  The ``if: always()`` persist step published the unchanged team ref
(ZERO_DURABLE_DELTA over 52575880800), so state validation and write-scope
enforcement were skipped and the independent audit never ran.  The prior
diagnosis instrument saw ``exit_code=67`` in the annotations but still reported
``mechanism.status=UNOBSERVED`` with a "logs not downloadable" claim -- a real
diagnosis defect for this failure class.

These offline tests verify that:
* the committed public run/jobs snapshot now classifies as
  ``OBSERVED_ZERO_DELTA_REPAIR`` (exit 67, no quantum, logs 403), and the
  committed diagnosis reproduces that classification plus ZERO_DURABLE_DELTA;
* discrimination controls: removing the ``LEX_ZERO_DELTA_REPAIR`` annotation
  reverts the status to UNOBSERVED, and substituting a quantum annotation
  reverts to OBSERVED_QUANTUM_EXPIRED -- so the new branch is evidence-driven;
* the audit-readiness profiles for 52578304135 / 52581567759 resolve and the
  earlier profiles (52567144573, 52565279450) keep their distinct mechanisms;
* the persisted deliverable of 52575880800 is preserved and re-verifiable
  (public snapshot, diagnosis, 9/9 dossier, cycle tests, 91-assertion page
  contract), and no auditor-namespace gate was minted.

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

RUN_ID = "52578304135"
PREDECESSOR = "52575880800"
CURRENT = "52581567759"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / "CYCLE_52581567759_team_step_raw.json"
DIAG = ORCH / "CYCLE_52578304135_resume_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / "CYCLE_52578304135_audit_readiness.json")
FILTERED = (ROOT / "results" / "product" / "filtered_results"
            / "CYCLE_52575880800.json")


class Cycle52581567759Test(unittest.TestCase):
    @staticmethod
    def _raw() -> dict:
        return json.loads(RAW.read_text(encoding="utf-8"))

    # --- committed diagnosis reproduces --------------------------------
    def test_committed_snapshot_reproduces_zero_delta_repair(self):
        doc = self._raw()
        rec = asd.classify(doc)
        self.assertEqual(doc["schema"], "github-actions-run-jobs-snapshot/1")
        self.assertEqual(str(doc["run"]["id"]), RUN_ID)
        self.assertEqual(doc["logs_endpoint_status"], 403)
        self.assertEqual(rec["classification"],
                         "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
        self.assertEqual(rec["team"]["failed_step"], "Run lane cycle")
        self.assertEqual(rec["team"]["failed_step_seconds"], 962.0)
        self.assertIs(rec["team"]["producer_state_validation_ran"], False)
        self.assertIs(rec["team"]["write_scope_step_ran"], False)
        self.assertIs(rec["team"]["team_snapshot_persisted"], True)
        self.assertEqual(rec["mechanism"]["status"],
                         "OBSERVED_ZERO_DELTA_REPAIR")
        self.assertIs(rec["mechanism"]["zero_delta_repair"], True)
        self.assertIs(rec["mechanism"]["quantum_expired"], False)
        self.assertEqual(rec["mechanism"]["exit_code"], 67)
        self.assertIn("orchestration outcome", rec["mechanism"]["claim"])
        self.assertIn("change the QUESTION",
                      rec["adjudication"]["control_plane_attention"])
        self.assertEqual(rec["integrate"]["conclusion"], "skipped")
        self.assertEqual(rec["audit"]["conclusion"], "skipped")
        self.assertIs(rec["audit"]["gate_file_written"], False)
        self.assertIs(rec["adjudication"]["product_defect"], False)

    def test_committed_diagnosis_matches_classification_and_zero_delta(self):
        doc = json.loads(DIAG.read_text(encoding="utf-8"))
        rec = asd.classify(self._raw())
        self.assertEqual(doc["run_id"], RUN_ID)
        self.assertEqual(doc["predecessor_run_id"], PREDECESSOR)
        expected = dict(rec)
        actual = dict(doc["orchestration"])
        # generated_at is wall-clock, not a claim; compare the evidence payload.
        expected.pop("generated_at", None)
        actual.pop("generated_at", None)
        self.assertEqual(actual, expected)
        delta = doc["durable_delta"]
        self.assertEqual(delta["classification"], "ZERO_DURABLE_DELTA")
        self.assertEqual(delta["changed_files"], 0)
        self.assertEqual(delta["snapshot_head"], delta["predecessor_head"])
        self.assertEqual(doc["adjudication"]["status"], "UNADJUDICATED")
        self.assertIs(doc["adjudication"]["accepted"], False)
        self.assertEqual(doc["orchestration"]["mechanism"]["status"],
                         "OBSERVED_ZERO_DELTA_REPAIR")

    # --- discrimination controls ---------------------------------------
    def test_removing_zero_delta_annotation_reverts_to_unobserved(self):
        doc = copy.deepcopy(self._raw())
        anns = doc["annotations"]
        for key in list(anns):
            anns[key] = [a for a in anns[key]
                         if "LEX_ZERO_DELTA_REPAIR" not in str(a.get("message"))]
        rec = asd.classify(doc)
        self.assertEqual(rec["mechanism"]["status"], "UNOBSERVED")
        self.assertIsNone(rec["mechanism"].get("zero_delta_repair"))
        self.assertEqual(rec["mechanism"]["exit_code"], 67)
        self.assertEqual(rec["classification"],
                         "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")

    def test_quantum_annotation_is_not_misclassified_as_zero_delta(self):
        doc = copy.deepcopy(self._raw())
        for key, anns in doc["annotations"].items():
            for a in anns:
                if "exit code 67" in str(a.get("message")):
                    a["message"] = "Process completed with exit code 78."
            anns.append({
                "message": "LEX_WORK_QUANTUM_EXPIRED seconds=2700",
                "annotation_level": "failure",
            })
        rec = asd.classify(doc)
        self.assertEqual(rec["mechanism"]["status"],
                         "OBSERVED_QUANTUM_EXPIRED")
        self.assertIsNone(rec["mechanism"].get("zero_delta_repair"))
        self.assertEqual(rec["mechanism"]["quantum_seconds"], 2700)

    # --- audit-readiness profiles and preserved deliverable -------------
    def test_audit_readiness_profiles_resolve_and_stay_distinct(self):
        self.assertEqual(
            ar.select_profile(RUN_ID)["resumed_run_id"], RUN_ID)
        self.assertEqual(
            ar.select_profile(CURRENT)["resumed_run_id"], RUN_ID)
        self.assertEqual(
            ar.select_profile(RUN_ID)["mechanism_kind"], "observed_zero_delta")
        self.assertEqual(
            ar.select_profile("52567144573")["mechanism_kind"], "observed")
        self.assertEqual(
            ar.select_profile("52565279450")["mechanism_kind"],
            "observed_fast_fail")
        dossier = json.loads(DOSSIER.read_text(encoding="utf-8"))
        self.assertEqual(dossier["resumed_run_id"], RUN_ID)
        self.assertEqual(dossier["profile"], RUN_ID)
        self.assertEqual(dossier["skipped_checks"], [])
        by_id = {c["id"]: c["status"] for c in dossier["checks"]}
        self.assertEqual(len(by_id), 9)
        # Do not assert dossier['overall_status'] == 'PASS' here: the dossier's
        # own cycle_test check runs this file, so that assertion would be
        # circular (a first dossier build reads the previous build's bytes).
        # Assert the substantive checks instead; the dossier enforces its own
        # overall status.
        for check_id in ("runtime_preflight", "state_contract", "posture",
                         "resumed_diagnosis", "claim_artifacts",
                         "progressive_smoke", "mvp_core_tests",
                         "audit_namespace"):
            self.assertEqual(by_id[check_id], "PASS", check_id)
        c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
        self.assertIn("rc-67 zero-delta repair guard", c1["claim"])
        self.assertIn("NOT a product defect", c1["claim"])

    def test_preserved_deliverables_and_no_gate_minted(self):
        for rel in (
            "product/public_run_snapshot.py",
            "product/tests/test_public_run_snapshot_52567144573.py",
            "product/tests/test_cycle_52575880800.py",
            "results/product/orchestration/CYCLE_52567144573_team_step_raw.json",
            "results/product/orchestration/CYCLE_52567144573_resume_diagnosis.json",
            "results/product/audit_readiness/CYCLE_52567144573_audit_readiness.json",
            str(FILTERED.relative_to(ROOT)),
            "reports/product/CYCLE_52575880800.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)
        filtered = json.loads(FILTERED.read_text(encoding="utf-8"))
        self.assertTrue(all(filtered["invariants"].values()))
        self.assertFalse(
            (ROOT / "results" / "audit" / "product"
             / f"CYCLE_{CURRENT}_GATE.json").exists())
        self.assertFalse(
            (ROOT / "results" / "audit" / "product"
             / f"CYCLE_{RUN_ID}_GATE.json").exists())
        state = json.loads((ROOT / "state" / "product.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(state["accepted_run_id"], "CYCLE_40284658455")
        for flag in ("human_gate_ready", "machine_gate_ready",
                     "packet_admitted", "ready_for_owner_session"):
            self.assertIs(state[flag], False, flag)
        self.assertIs(state["continue_recommended"], True)
        proc = subprocess.run(
            [sys.executable, "product/state_contract.py", "--check",
             "--direction-version", "68", "--json"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-500:])
        self.assertIs(json.loads(proc.stdout)["ok"], True)


if __name__ == "__main__":
    unittest.main()
