#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50463982111.

Resumes the persisted producer snapshot of run 50463571905
(branch head 9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f, which is byte-identical
to the persisted snapshots of runs 50459435676 AND 50457330560 - i.e. the two
later chain runs added ZERO durable delta, and the deliverable content of this
snapshot is the operational-resume battery delivered by run 50457330560 at
commit 9d5b5f91 on top of its parent 4d6fea8c500f4418f99b9cb3ca6d1a849df28df1
the persisted snapshot of run 50456253190).

Writes evaluation/OPERATIONAL_RESUME_50463982111_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50463982111_FREEZE_V1.json BEFORE any
claim-bearing verification of this run. Orchestration diagnosis from public
read-only GitHub REST, if run before this freeze, is disclosed as pre-freeze
diagnostic observation (orchestration facts, not product measurements).

Nothing frozen is edited by this script; the frozen pin list is inherited
byte-for-byte from the predecessor freeze record (module import of PINS from
evaluation/frozen_pins_50457330560.py) plus the three artifacts that commit
9d5b5f91 itself added (its report and its verification/final-checks outputs).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "evaluation"))
from frozen_pins_50457330560 import PINS as PREDECESSOR_PINS  # noqa: E402

RUN = "50463982111"
RESUMED = "50463571905"
CHAIN_PREV = "50459435676"
LAST_PRODUCER = "50457330560"
SNAPSHOT = "9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f"
SNAP_PARENT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"

NEW_PINS = {
    "reports/evaluation/OPERATIONAL_RESUME_50456253190_AUDIT_READY.md":
        "5f9c869bce708ea3de3dfaa5b12055abc1aeb004c49f2f92a3fd74ac155f379a",
    "results/evaluation/operational_resume_50456253190/verification_50457330560.json":
        "f1af439464e40778e79fa36eae30cc6de470adee513bb086d0965c6b302eec02",
    "results/evaluation/operational_resume_50456253190/final_checks_50457330560.json":
        "9f6d140ec31a8d5790966a7e924cee40cf48f295c71a2f4042d3637b21300a91",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout.strip()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pins = dict(PREDECESSOR_PINS)
    pins.update(NEW_PINS)

    hypothesis = {
        "schema": "lex-evaluation-operational-resume-hypothesis/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "chain_predecessor_run_id": CHAIN_PREV,
        "last_producer_run_id": LAST_PRODUCER,
        "frozen_before_claim_execution": True,
        "written_at_utc": now,
        "cycle_class": "OPERATIONAL_RESUME",
        "lane_question_scope": (
            "v68 ordered work items (1)-(5) only: report-only correction of "
            "record preserved and re-verified; conditional re-measure gated "
            "(NOT_YET_DISCRIMINATING until Core Product lands the "
            "rejection/incumbent leg and regenerates the full flagship "
            "family); standing falsification record untouched; item-(4) "
            "report-only not triggered; no new same-question cycle."
        ),
        "hypotheses": [
            {"id": "H1", "statement": (
                "The persisted producer snapshot of run 50463571905 "
                "(origin/cycle/core/evaluation/50463571905/team = "
                f"{SNAPSHOT}) carries ZERO durable delta of its own: it is "
                "byte-identical to its base (the persisted snapshot of run "
                f"{CHAIN_PREV} = {SNAPSHOT}) and to the persisted snapshot of "
                f"run {LAST_PRODUCER}; its deliverable content is inherited "
                "from run 50457330560."),
            "expectation": "`git rev-parse` equality of the three refs and an "
                           "empty `git diff --name-status` between them."},
            {"id": "H2", "statement": (
                "The inherited deliverable at " + SNAPSHOT +
                " (operational-resume battery of run " + LAST_PRODUCER +
                ") is byte-intact and audit-ready: its recorded final-checks "
                "state/twin/report/freeze/hypothesis sha256 pins recompute "
                "exactly against the current tree, the two state twins are "
                "byte-identical, and every evidence_ref resolves."),
            "expectation": "all verification checks pass, 0 mismatches."},
            {"id": "H3", "statement": (
                "v68 ordered items hold unchanged: item-(1) correction note "
                "byte-stable (b10eeb3a...) with its companion freeze pair; "
                "item-(2) re-execution of the UNMODIFIED precondition-gate "
                "instrument to a NEW output path reproduces "
                "NOT_YET_DISCRIMINATING (P1 true, P2 false, P3 false, "
                "failed_controls=[]); item-(3) standing PRODUCT_FALSIFIED "
                "record byte-stable; item-(4) not triggered; item-(5) held "
                "(cycle class OPERATIONAL_RESUME, no re-derivation)."),
            "expectation": "all five items re-verified, no bar moved."},
            {"id": "H4", "statement": (
                "Frozen pins inherited from the predecessor freeze record "
                "plus the three new run-50457330560 artifact pins all "
                "re-hash identically; no frozen bar, rubric, threshold, "
                "instrument or verdict contract is edited by this run."),
            "expectation": "all_present=true, all_match=true, frozen_edit=false."},
            {"id": "H5", "statement": (
                "The orchestration/validation failure chain is fully "
                "explainable from public read-only GitHub REST evidence: "
                f"run {RESUMED} failed at team step 6 with "
                "LEX_ZERO_DELTA_REPAIR (agent rc 0, HEAD and porcelain "
                "unchanged) while steps 7/9 were skipped and always-run "
                "step 10 persisted an unchanged snapshot; its predecessor "
                f"{CHAIN_PREV} failed at team step 6 with "
                "LEX_WORK_QUANTUM_EXPIRED seconds=2700 (rc 78) with the same "
                "skipped-step pattern; and the deliverable author "
                f"{LAST_PRODUCER} had team success but its audit job died at "
                "step 5 'Independent audit' so no gate/audit branch exists."),
            "expectation": "job/step tables and annotations reproduce these "
            "verdicts; job-log bodies are expected to be HTTP 403 and are not "
            "claimed."},
        ],
        "baseline": (
            "Preserved committed deliverable of run 50457330560 at "
            f"{SNAPSHOT}: its verification_50457330560.json (16/16), "
            "final_checks_50457330560.json (43/43), frozen_pins "
            "(43/43) and the inherited state sha "
            "89958586298eaac996c2cb1ca8cb94626de5f99bdea3d92376f565ed56b49429."
        ),
        "product_decision_unlocked": (
            "Whether an independent auditor can consume this snapshot without "
            "any re-derivation: if every check passes the cycle stays "
            "PENDING_INDEPENDENT_AUDIT (audit-ready) and no new same-question "
            "producer cycle is justified until Core Product lands; any failed "
            "check is published as a negative result with its artifact."
        ),
        "explicit_non_actions": [
            "no frozen bar/rubric/threshold/instrument/verdict-contract edit",
            "no falsifier, D2 probe or universal-174k benchmark re-run",
            "no synthetic stand-in for the post-repair family",
            "no serve verdict, no posture flag change, no owner question",
            "no audit gate authored (never writes results/audit or reports/audit)",
            ".github/** recorded only, never edited",
        ],
    }

    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "frozen_at_utc": now,
        "frozen_before_claim_execution": True,
        "frozen_sample": {
            "snapshot_commit": SNAPSHOT,
            "snapshot_parent": SNAP_PARENT,
            "snapshot_refs": [
                "origin/cycle/core/evaluation/50463571905/team",
                "origin/cycle/core/evaluation/50459435676/team",
                "origin/cycle/core/evaluation/50457330560/team",
            ],
            "diagnosed_runs": [RESUMED, CHAIN_PREV, LAST_PRODUCER],
            "rest_endpoints": [
                f"/repos/Mickalive/LexMachina/actions/runs/{RESUMED}",
                f"/repos/Mickalive/LexMachina/actions/runs/{RESUMED}/jobs",
                f"/repos/Mickalive/LexMachina/check-runs/<team_job_id>/annotations",
                f"/repos/Mickalive/LexMachina/actions/runs/{CHAIN_PREV}",
                f"/repos/Mickalive/LexMachina/actions/runs/{LAST_PRODUCER}",
            ],
        },
        "frozen_checks": [
            "preserved-snapshot verification (all checks must pass)",
            "frozen pin re-hash (all pins must match)",
            "v68 item-(1) claim re-verification (byte-stability + bundle sha)",
            "v68 item-(2) unmodified precondition-gate re-execution to a NEW "
            "path only (NOT_YET_DISCRIMINATING expected)",
            "v68 item-(3)/(4)/(5) record checks",
            "state integrity gate + nested evidence_refs resolution",
            "lane write-scope check (evaluation/, tests/evaluation/, "
            "results/evaluation/, reports/evaluation/, state/evaluation.json)",
            "state twins byte-identity",
            "reused multilingual/provenance contract suites under the "
            "documented no-pytest shim",
        ],
        "success_rules": {
            "verification_all_pass": True,
            "pins_all_match": True,
            "item2_expected": "NOT_YET_DISCRIMINATING",
            "item2_executed": False,
            "state_integrity": "ALL_CHECKS_PASS",
            "write_scope": "PASS",
            "twins_byte_identical": True,
            "cycle_state": "PENDING_INDEPENDENT_AUDIT",
            "posture_flags": "all false",
            "gate_authored": False,
            "serve_verdict_issued": False,
            "frozen_edit": False,
        },
        "pins": pins,
        "n_pins": len(pins),
        "note": (
            "Pins are inherited from evaluation/frozen_pins_50457330560.py "
            "(frozen bars, frozen instruments, item-(1) correction report, "
            "standing falsification records, prior batteries and freeze "
            "pairs) plus the three artifacts commit " + SNAPSHOT +
            " itself added. Never regenerated or re-tuned; only re-hashed."
        ),
    }

    hpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    fpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    hpath.write_text(json.dumps(hypothesis, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    freeze["hypothesis_sha256"] = sha(hpath)
    fpath.write_text(json.dumps(freeze, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(json.dumps({
        "hypothesis": str(hpath.relative_to(REPO)), "hypothesis_sha256": sha(hpath),
        "freeze": str(fpath.relative_to(REPO)), "freeze_sha256": sha(fpath),
        "n_pins": len(pins),
        "head": git("rev-parse", "HEAD"),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
