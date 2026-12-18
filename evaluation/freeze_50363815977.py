#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze writer for evaluation run 50363815977.

Writes (before any claim-bearing artifact):
  evaluation/OPERATIONAL_RESUME_50363815977_HYPOTHESIS_V1.json
  evaluation/OPERATIONAL_RESUME_50363815977_FREEZE_V1.json
  results/evaluation/orchestration/50363815977_snapshot_manifest.json

Every pin is computed from bytes on disk / git objects in this run, never copied
from a prior run's prose.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50363815977"
RESUMED = "50362727922"
PREDECESSOR = "50354073306"
SNAP_HEAD = "204d2cdf85654c08eac3f57560465b23511927ee"
SNAP_PARENT = "b41a3ddd2eb3c89c59a36109c43b819f22431cd2"
OUTDIR = REPO / "results/evaluation/orchestration"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def git_blob(rev_path: str) -> bytes:
    return subprocess.run(["git", "show", rev_path], cwd=REPO,
                          capture_output=True, check=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Files added by the resumed snapshot's own pack (b41a3ddd vs its parent)
    # plus the two audit-namespace files 204d2cdf added.
    pack = []
    parent_of_parent = git("rev-parse", f"{SNAP_PARENT}^").strip()
    for rev, parent in ((SNAP_PARENT, parent_of_parent), (SNAP_HEAD, SNAP_PARENT)):
        out = git("diff", "--name-only", parent, rev)
        for path in sorted(x for x in out.splitlines() if x):
            blob = git_blob(f"{rev}:{path}")
            pack.append({"path": path, "commit": rev,
                         "sha256": hashlib.sha256(blob).hexdigest(),
                         "bytes": len(blob)})
    # NOTE: parent of b41a3ddd is b09ad115 (freeze commit of run 50354073306).
    manifest = {
        "schema": "lex-evaluation-snapshot-manifest/1",
        "lane": "evaluation",
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD,
        "snapshot_parent": SNAP_PARENT,
        "generated_at_utc": now,
        "n_files": len(pack),
        "files": pack,
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    mpath = OUTDIR / f"{RUN}_snapshot_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=1) + "\n")

    # Reusable pins, each recomputed from bytes this run.
    pins: dict[str, str] = {
        "state/evaluation.json": sha(REPO / "state/evaluation.json"),
        "results/evaluation/orchestration/50363815977_github_api/MANIFEST.json":
            sha(OUTDIR / "50363815977_github_api" / "MANIFEST.json"),
        str(mpath.relative_to(REPO)): sha(mpath),
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
            sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
        "results/evaluation/bypass_clause_correction/40113448025.json":
            sha(REPO / "results/evaluation/bypass_clause_correction/40113448025.json"),
        "results/evaluation/counter_authority_falsify_v68/68.json":
            sha(REPO / "results/evaluation/counter_authority_falsify_v68/68.json"),
        "evaluation/v68_item2_precondition_gate_v2.py":
            sha(REPO / "evaluation/v68_item2_precondition_gate_v2.py"),
        "evaluation/counter_evidence_quality_benchmark.py":
            sha(REPO / "evaluation/counter_evidence_quality_benchmark.py"),
        "evaluation/frozen_bars/RULES_LABEL.json":
            sha(REPO / "evaluation/frozen_bars/RULES_LABEL.json"),
        "evaluation/frozen_bars/RULES_GEOMETRY.json":
            sha(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"),
        "results/audit/evaluation/CYCLE_50354073306_GATE.json":
            sha(REPO / "results/audit/evaluation/CYCLE_50354073306_GATE.json"),
        "reports/audit/evaluation/CYCLE_50354073306.md":
            sha(REPO / "reports/audit/evaluation/CYCLE_50354073306.md"),
    }
    pins["origin/main:.github/workflows/core-lane.yml"] = hashlib.sha256(
        git_blob("origin/main:.github/workflows/core-lane.yml")).hexdigest()
    pins["origin/main:.github/scripts/run-ox-with-retry.sh"] = hashlib.sha256(
        git_blob("origin/main:.github/scripts/run-ox-with-retry.sh")).hexdigest()
    pins["mount:/tmp/lex_accepted/product/state/product.json"] = sha(
        Path("/tmp/lex_accepted/product/state/product.json"))

    hypothesis = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "written_at_utc": now,
        "written_before_claim_bearing_execution": True,
        "resumed_snapshot": {
            "run_id": RESUMED,
            "team_ref": f"cycle/core/evaluation/{RESUMED}/team",
            "head": SNAP_HEAD,
            "parent": SNAP_PARENT,
        },
        "lane_question_item": (
            "v68 lanes.evaluation ordered work: (1) report-only correction of the "
            "superseded bypass clause; (2) conditional re-measure ONLY if Product "
            "lands the rejection/incumbent leg AND regenerates the full flagship "
            "family, otherwise record NOT_YET_DISCRIMINATING and stop; (3) keep the "
            "standing falsification record; (4) report-only the three non-blocking "
            "required fixes; (5) no new same-question cycle that re-derives closed "
            "work. Operational-resume overlay: preserve valid completed work, "
            "diagnose the orchestration/validation failure, finish or verify the "
            "lane deliverable, make the snapshot audit-ready."),
        "H1_predecessor_failure_class": (
            "HYPOTHESIS (to be tested against committed artifacts and public "
            "run/job records, not asserted in advance): run 50362727922's team job "
            "155368772442 completed step 6 'Run lane cycle' but failed at step 9 "
            "'Enforce lane write scope' because the producer wrote files into the "
            "independent auditor's namespace (reports/audit/evaluation/ and "
            "results/audit/evaluation/), after which the always-run step 10 "
            "persisted the snapshot anyway and audit+integrate were skipped; hence "
            "the run issued NO verdict and was not promoted. Falsifier: any other "
            "failing step, or a scope-clean status."),
        "H2_snapshot_content_defect": (
            "HYPOTHESIS: the two persisted audit-namespace files are "
            "PRODUCER-AUTHORED (not an independent audit: independent audits are "
            "authored by lex-independent-auditor on cycle/<lane>/<run>/audit, and no "
            "evaluation /audit ref exists) and their stated failure class for run "
            "50354073306 (fast rc=1 within 15 s, both legs, audit leg 16 s) is "
            "contradicted by run 50354073306's own job record (team job 155338691927 "
            "ran 17:52:12Z-18:38:25Z; step 6 ended in the 2700 s work quantum; audit "
            "job skipped). Falsifier: a job record showing a 16 s step-6 failure and "
            "a failed audit job for 50354073306."),
        "H3_lane_deliverable_state": (
            "HYPOTHESIS: the v68 ordered deliverable is already complete in the "
            "snapshot - item (1) correction-of-record present and byte-exact, item "
            "(2) gated NOT_YET_DISCRIMINATING because the full 15-member flagship "
            "family is not regenerated (server/served deficit) and the "
            "packet-of-record carries zero scored counter candidates, item (3) "
            "standing falsification record intact - so this cycle verifies and "
            "reproduces rather than re-deriving, and executes no falsifier, no D2 "
            "probe and no 174k benchmark."),
        "success_rule": (
            "Snapshot preserved byte-exact (0 pins broken, 0 files modified), "
            "failure class established from committed/public records with the "
            "log-evidence extract committed, item-(1) recheck reproduces "
            "ITEM1_UNCHANGED_BYTE_EXACT, item-(2) gate re-executes to "
            "NOT_YET_DISCRIMINATING with failed_controls=[], workflow state and "
            "write-scope validations PASS pre and post, reused multilingual/"
            "provenance tests executed with counts preserved, own contract test "
            "SHIM_PASS, state updated additively with posture flags false, and the "
            "final working tree inside the lane write scope."),
        "forbidden": [
            "no falsifier / D2 path-scope probe / conditional item-(2) re-measure "
            "execution unless the preconditions P1 AND P2 AND P3 all hold",
            "no universal-174k benchmark rerun",
            "no edit of any frozen bar, rubric, threshold, predicate or verdict "
            "contract",
            "no deletion or in-place overwrite of any committed claim-bearing "
            "artifact, including the two out-of-scope audit-namespace files",
            "no authoring of results/audit/** or reports/audit/** (auditor "
            "namespace) - that is exactly the defect this run diagnoses",
            "no serve verdict, no posture flag change, no human decision",
            ".github/** read-only (control-plane scope)",
        ],
        "pins_frozen_before_execution": pins,
    }
    hpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    hpath.write_text(json.dumps(hypothesis, indent=1) + "\n")

    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "frozen_at_utc": now,
        "freeze_commit_intent": (
            "This file and the hypothesis are committed BEFORE any claim-bearing "
            "artifact of this run exists."),
        "hypothesis_path": str(hpath.relative_to(REPO)),
        "hypothesis_sha256": sha(hpath),
        "pre_freeze_evidence": {
            "manifest_path":
                "results/evaluation/orchestration/50363815977_github_api/MANIFEST.json",
            "manifest_sha256": pins[
                "results/evaluation/orchestration/50363815977_github_api/MANIFEST.json"],
            "snapshot_manifest_path":
                f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
            "snapshot_manifest_sha256": pins[
                f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json"],
            "note": ("raw REST captures + line extracts were written before this "
                     "freeze and are committed with it; they contain no verdict"),
        },
        "snapshot_head": SNAP_HEAD,
        "snapshot_parent": SNAP_PARENT,
        "state_sha256_at_freeze": pins["state/evaluation.json"],
        "posture_at_freeze": {
            "human_gate_ready": False, "machine_gate_ready": False,
            "owner_decision_required": False, "packet_admitted": False,
            "ready_for_owner_session": False,
        },
        "claim_ceiling": (
            "Operational-resume bookkeeping and verification only: one failure-class "
            "diagnosis, one snapshot-integrity verdict, one item-(1) byte-exact "
            "recheck and one item-(2) precondition verdict. No quality measurement, "
            "no bar movement, no serve verdict, no jurist-utility or human-gate "
            "claim."),
    }
    fpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    fpath.write_text(json.dumps(freeze, indent=1) + "\n")
    print(json.dumps({"hypothesis_sha256": sha(hpath),
                      "freeze_sha256": sha(fpath),
                      "manifest_sha256": pins[str(mpath.relative_to(REPO))],
                      "n_pack_files": len(pack)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
