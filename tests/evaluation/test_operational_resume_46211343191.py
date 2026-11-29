"""Targeted guards for the operational-resume 46211343191 deliverable.

stdlib unittest only: pytest is not importable in the fast producer image.
The tests pin the freeze discipline, the frozen verdict vocabulary, the
auditor-namespace write rule and the additive state-hygiene contract.
"""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "46211343191"
FREEZE = ROOT / "evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json"
HYP = ROOT / "evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json"
RUN_RECORD = (ROOT / "results/evaluation/operational_resume_46211343191/"
              f"run_{RUN_ID}.json")
DIAG = (ROOT / "results/evaluation/operational_resume_46211343191/"
        "diagnosis_46211184448.json")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class OperationalResumeGuards(unittest.TestCase):
    def test_freeze_pins_hypothesis_digest(self) -> None:
        freeze = _json(FREEZE)
        self.assertEqual(_sha(HYP), freeze["run_hypothesis_sha256_at_freeze"])
        self.assertEqual(str(freeze["run_id"]), RUN_ID)
        self.assertEqual(freeze["direction_version"], 68)

    def test_frozen_predicate_digests_unchanged(self) -> None:
        freeze = _json(FREEZE)
        for rel, expected in freeze["frozen_inputs_at_freeze"].items():
            self.assertEqual(_sha(ROOT / rel), expected, rel)

    def test_run_record_vocabulary_and_integrity(self) -> None:
        rec = _json(RUN_RECORD)
        self.assertIn(rec["verdict"], _json(HYP)["verdict_vocabulary_FROZEN"])
        self.assertEqual(rec["run_id"], RUN_ID)
        self.assertTrue(rec["pins_before_execution"]["all_match"])
        self.assertTrue(rec["pins_after_execution"]["all_match"])
        self.assertTrue(rec["controls"]["all_hold"])
        self.assertEqual(rec["vacuous_reasons"], [])
        self.assertEqual(rec["frozen_claims_population_set_relations"]["drifted_n"], 0)
        self.assertEqual(rec["frozen_claims_population_set_relations"]["missing_n"], 0)
        self.assertTrue(rec["sweeps"]["zero_false_rejects"])
        self.assertTrue(rec["sweeps"]["path_scope_residual_cleared"])
        self.assertTrue(rec["sweeps"]["sound_row_preserved"])

    def test_item2_gate_not_silently_discharged(self) -> None:
        rec = _json(RUN_RECORD)
        self.assertTrue(rec["item_2_precondition"]["H1_precondition_leg_landed"])
        self.assertFalse(rec["item_2_precondition"]["H2_precondition_full_family_regenerated"])
        self.assertIn("NOT_YET_DISCRIMINATING", rec["ordered_work_status"]["item_2"])
        self.assertFalse(rec["posture"]["human_gate_ready"])
        self.assertFalse(rec["posture"]["packet_admitted"])

    def test_diagnosis_is_zero_delta_class_not_a_verdict(self) -> None:
        diag = _json(DIAG)
        self.assertEqual(diag["failure_class"], "ORCHESTRATION_PRODUCER_ZERO_DELTA")
        self.assertEqual(diag["jobs"]["team"]["failed_step"]["number"], 6)
        self.assertIn("LEX_ZERO_DELTA_REPAIR",
                      [a["message"] for a in diag["jobs"]["team"]["annotations"]])
        self.assertEqual(diag["jobs"]["audit"]["conclusion"], "skipped")

    def test_no_auditor_namespace_paths_in_this_run(self) -> None:
        found = [p for p in ROOT.glob("**/*46211343191*")
                 if p.is_file() and str(p.relative_to(ROOT)).startswith(
                     ("results/audit/", "reports/audit/"))]
        self.assertEqual(found, [], found)

    def test_state_hygiene_additive_and_pinned(self) -> None:
        state = _json(ROOT / "state/evaluation.json")
        self.assertEqual(state["lane"], "evaluation")
        self.assertEqual(state["direction_version"], 68)
        self.assertEqual(state["accepted_run_id"], 40265377500)
        self.assertEqual(state["evidence_refs_n"], len(state["evidence_refs"]))
        self.assertGreaterEqual(len(state["operational_resumes"]), 1)
        self.assertIn(str(RUN_ID), state["operational_resumes"])


if __name__ == "__main__":
    unittest.main()
