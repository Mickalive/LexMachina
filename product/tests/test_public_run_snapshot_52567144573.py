"""Cycle test for run 52567144573 (operational resume of 52565279450).

What this cycle had to establish
-------------------------------
Run 52565279450 produced a complete, persisted producer delta (7 files) but no
independent gate, so the resume instruction was "diagnose the
orchestration/validation failure, finish or verify the lane deliverable, and
make the snapshot audit-ready".  The missing seam was the *snapshot itself*:
the existing diagnosis instruments read a committed run/jobs snapshot, and no
snapshot existed for this run because a resuming producer has no token (``gh``
requires GH_TOKEN; the job-log endpoint answers HTTP 403).

``product/public_run_snapshot.py`` closes that seam against the unauthenticated
public API and adds a git-ref sweep that needs no network at all.  These tests
are offline by construction: they assert the committed artifacts reproduce, the
classification contract holds, and - the discrimination controls - that an
unavailable jobs response is never reported as "the audit never ran" and that
the public annotation is what makes the exit code observable.

No test here writes ``results/audit/**``, mints a gate, or labels a run
accepted or rejected.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_step_diagnosis as asd  # noqa: E402
from product import public_run_snapshot as prs  # noqa: E402

RUN_ID = "52565279450"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
LEG_SWEEP = ORCH / "CYCLE_52567144573_core_audit_leg_sweep.json"
REF_SWEEP = ORCH / "CYCLE_52567144573_core_audit_ref_sweep.json"


def _steps(*specs: tuple[str, str, str]) -> list[dict]:
    out = []
    for i, (name, status, conclusion) in enumerate(specs, start=1):
        out.append({"name": name, "number": i, "status": status,
                    "conclusion": conclusion,
                    "started_at": "2026-12-29T16:45:20Z",
                    "completed_at": "2026-12-29T16:45:36Z"})
    return out


def _snapshot(*, with_annotations: bool = True, audit_conclusion: str = "failure"
              ) -> dict:
    """Minimal snapshot shaped like the observed 52565279450 evidence."""
    team = {"id": 1, "name": "team", "conclusion": "success", "steps": _steps(
        ("Run lane cycle", "completed", "success"),
        ("Validate active MVP producer state", "completed", "success"),
        ("Enforce lane write scope", "completed", "success"),
        ("Persist team snapshot", "completed", "success"))}
    audit = {"id": 2, "name": "audit", "conclusion": audit_conclusion,
             "steps": _steps(
                 ("Independent audit", "completed",
                  "failure" if audit_conclusion == "failure" else "success"),
                 ("Enforce audit scope and read gate", "completed",
                  "skipped" if audit_conclusion == "failure" else "success"),
                 ("Persist audit snapshot", "completed",
                  "skipped" if audit_conclusion == "failure" else "success"))}
    snap = prs.build_snapshot(
        RUN_ID,
        {"id": int(RUN_ID), "conclusion": "failure", "event": "workflow_dispatch",
         "status": "completed", "display_title": "Core product dirV68 repair0"},
        {"jobs": [team, audit]},
        {"2": [{"message": "Process completed with exit code 1.",
                "annotation_level": "failure"}]} if with_annotations else {},
        {"2": 403},
        fetched_via="test fixture", live=False)
    return snap


class PublicRunSnapshotTest(unittest.TestCase):
    # --- committed evidence reproduces --------------------------------
    def test_committed_snapshot_carries_the_public_evidence(self):
        doc = json.loads(RAW.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "github-actions-run-jobs-snapshot/1")
        self.assertEqual(str(doc["run"]["id"]), RUN_ID)
        self.assertEqual(doc["logs_endpoint_status"], 403)
        # 403 is the observation that forbids any log-level cause claim.
        self.assertNotEqual(doc["logs_endpoint_status"], 200)
        self.assertTrue(doc["annotations"], "public annotations must be captured")
        self.assertTrue(doc["live_fetch"], "this cycle fetched it live")

    def test_committed_snapshot_classifies_to_the_audit_leg_failure(self):
        doc = json.loads(RAW.read_text(encoding="utf-8"))
        rec = asd.classify(doc)
        self.assertEqual(
            rec["classification"],
            "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
        self.assertEqual(rec["audit"]["failed_step"], "Independent audit")
        self.assertEqual(rec["audit"]["independent_audit_step_seconds"], 16.0)
        self.assertIs(rec["audit"]["gate_file_written"], False)
        self.assertEqual(rec["team"]["team_snapshot_persisted"], True)
        self.assertEqual(rec["integrate"]["conclusion"], "skipped")
        self.assertEqual(rec["mechanism"]["exit_code"], 1)
        self.assertIs(rec["mechanism"]["quantum_expired"], False)
        # logs are admin-only, so the mechanism stays unobserved: the
        # instrument must not upgrade an exit code into a cause.
        self.assertEqual(rec["mechanism"]["status"], "UNOBSERVED")
        self.assertIn("no provider", rec["mechanism"]["claim"].lower())

    def test_annotation_is_what_makes_the_exit_code_observable(self):
        with_ann = asd.classify(_snapshot(with_annotations=True))
        without = asd.classify(_snapshot(with_annotations=False))
        self.assertEqual(with_ann["mechanism"]["exit_code"], 1)
        self.assertIsNone(without["mechanism"]["exit_code"])
        # classification depends on step conclusions, not on annotations
        self.assertEqual(with_ann["classification"], without["classification"])

    # --- discrimination controls on the sweep -------------------------
    def test_unavailable_jobs_are_never_reported_as_audit_never_ran(self):
        unavailable = prs.classify_run({"id": 1}, {}, 403)
        never_ran = prs.classify_run(
            {"id": 1}, {"jobs": [{"name": "audit", "conclusion": "skipped",
                                  "steps": []}]}, 200)
        failed = prs.classify_run(
            {"id": 1}, {"jobs": [
                {"name": "audit", "conclusion": "failure",
                 "steps": _steps(("Independent audit", "completed", "failure"),
                                 ("Enforce audit scope and read gate",
                                  "completed", "skipped"))}]}, 200)
        self.assertEqual(unavailable["audit_leg"], "JOBS_UNAVAILABLE")
        self.assertEqual(never_ran["audit_leg"], "AUDIT_NEVER_RAN")
        self.assertEqual(failed["audit_leg"], "AUDIT_FAILED")
        self.assertEqual(failed["independent_audit_step_seconds"], 16.0)
        self.assertNotEqual(unavailable["audit_leg"], never_ran["audit_leg"])

    def test_leg_sweep_counts_partition_exactly(self):
        doc = json.loads(LEG_SWEEP.read_text(encoding="utf-8"))
        rows = doc["runs"]
        self.assertEqual(doc["n_runs"], len(rows))
        buckets = {"JOBS_UNAVAILABLE": doc["n_jobs_unavailable"],
                   "AUDIT_NEVER_RAN": (len(rows) - doc["n_jobs_unavailable"]
                                       - doc["n_audit_leg_executed"]),
                   "AUDIT_FAILED": doc["n_audit_leg_failed"]}
        counts: dict[str, int] = {}
        for row in rows:
            counts[row["audit_leg"]] = counts.get(row["audit_leg"], 0) + 1
        for leg, expected in buckets.items():
            self.assertEqual(counts.get(leg, 0), expected, leg)
        self.assertEqual(doc["n_gate_written"], 0)
        self.assertEqual(doc["systemic"],
                         doc["n_audit_leg_executed"] > 0
                         and doc["n_audit_leg_failed"]
                         == doc["n_audit_leg_executed"])
        self.assertEqual(doc["n_audit_fast_fail_le_60s"],
                         doc["n_audit_leg_failed"])

    def test_ref_sweep_parser_separates_team_audit_and_control(self):
        parsed = prs.parse_ref_lines([
            "aaaa\trefs/heads/cycle/core/product/111/team",
            "bbbb\trefs/heads/cycle/core/product/111/team-attempt-1",
            "cccc\trefs/heads/cycle/core/product/111/audit",
            "dddd\trefs/heads/cycle/core/evaluation/222/team",
            "eeee\trefs/heads/cycle/frontier/some-team/333/audit",
            "ffff\trefs/heads/lab/product",
        ])
        self.assertEqual(parsed["core_team"], {"111", "222"})
        self.assertEqual(parsed["core_audit"], {"111"})
        self.assertEqual(parsed["frontier_audit"], {"333"})
        self.assertEqual(parsed["by_lane"]["product"]["team_refs"], 2)
        self.assertEqual(parsed["by_lane"]["product"]["audit_refs"], 1)

    def test_committed_ref_sweep_is_the_offline_control(self):
        doc = json.loads(REF_SWEEP.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "product-core-audit-ref-sweep/1")
        self.assertEqual(doc["exit_code"], 0)
        self.assertEqual(doc["core_audit_run_refs"], 0)
        self.assertGreater(doc["core_team_run_refs"], 0)
        # the control: the same remote does carry frontier audit refs, so a
        # zero core count is an observation about the core leg, not about the
        # ref mechanism being unavailable.
        self.assertGreater(doc["frontier_audit_run_refs"], 0)
        self.assertGreater(doc["by_lane"]["product"]["team_refs"], 0)
        self.assertEqual(doc["by_lane"]["product"]["audit_refs"], 0)

    def test_preexisting_failures_are_pinned_as_preexisting_not_repaired(self):
        """The 3 suite failures must reproduce at the predecessor, byte for byte.

        This is the discrimination control that stops a future cycle from
        "fixing" a failing suite by editing a frozen expectation: the triage
        artifact proves the same three FAILED lines occur at commit 73ac9353,
        i.e. they are inherited, not introduced.
        """
        doc = json.loads(
            (ORCH / "CYCLE_52567144573_preexisting_test_triage.json")
            .read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "product-preexisting-test-failure-triage/1")
        self.assertEqual(doc["classification"], "PRE_EXISTING_AT_PREDECESSOR")
        self.assertTrue(doc["identical"])
        cur = [l for l in doc["current_tree"]["summary_lines"]
               if l.startswith("FAILED")]
        pre = [l for l in doc["predecessor_73ac9353"]["summary_lines"]
               if l.startswith("FAILED")]
        self.assertEqual(len(cur), 3)
        self.assertEqual(cur, pre)
        self.assertNotEqual(doc["current_tree"]["exit_code"], 0)
        # it must not adjudicate anything or touch a frozen expectation
        self.assertIn("does not edit any frozen expectation", doc["claim_ceiling"])

    # --- resume diagnosis reproduces ----------------------------------
    def test_resume_diagnosis_reproduces_from_the_committed_snapshot(self):
        rec = json.loads(DIAG.read_text(encoding="utf-8"))
        self.assertEqual(rec["run_id"], RUN_ID)
        self.assertEqual(rec["raw_snapshot"],
                         f"results/product/orchestration/CYCLE_{RUN_ID}_"
                         "team_step_raw.json")
        self.assertEqual(rec["orchestration"]["classification"],
                         "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
        self.assertEqual(rec["orchestration"]["mechanism"]["status"], "UNOBSERVED")
        self.assertEqual(rec["orchestration"]["mechanism"]["exit_code"], 1)
        self.assertEqual(rec["durable_delta"]["classification"], "COMMITTED_DELTA")
        self.assertEqual(rec["durable_delta"]["changed_files"], 7)
        self.assertEqual(rec["adjudication"]["status"], "UNADJUDICATED")
        self.assertFalse(rec["adjudication"]["accepted"])
        self.assertFalse(rec["adjudication"]["verdict_written"])
        self.assertEqual(
            rec["validation_findings"]["missing_claimed_cycle_tests"], [])


if __name__ == "__main__":
    unittest.main()
