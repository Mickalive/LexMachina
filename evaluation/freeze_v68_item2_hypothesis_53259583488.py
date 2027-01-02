#!/usr/bin/env python3
"""Freeze the v68 item-(2) precondition-gate hypothesis/freeze pair for run
53259583488 (evaluation lane, operational resume of persisted producer
snapshot run 53258790904).

WHY THIS EXISTS
---------------
The v3 hypothesis (run 50370939399) froze its pins against mount head
fe3e1030; the accepted mount has since advanced to a01720e96, so both later
attempts to execute that hypothesis on the current bytes - runs 53235743682
and 53243919324 - ended INTEGRITY_FAILURE on control
C1b_hypothesis_currency_at_freeze.  No valid verdict exists for the current
mount bytes.  This script re-registers a NEW hypothesis/freeze pair against the
CURRENT mount, re-deriving every mount-dependent pin from the live read-only
mount, and writes:

  evaluation/V68_ITEM2_PRECONDITION_GATE_53259583488_HYPOTHESIS_V1.json
  evaluation/V68_ITEM2_PRECONDITION_GATE_53259583488_FREEZE_V1.json

It writes NOTHING else, imports no product code, runs no measurement, and is
executed BEFORE the gate so that the hypothesis and its freeze record can be
committed before any claim-bearing execution (freeze-before-execution).

Template: the committed v3 hypothesis for run 50370939399, whose decision rule
(P1/P2/P3, controls C1a-C9) is byte-identical to the v4 instrument's.  Only
identity fields and mount-derived pins are recomputed; no decision rule, bar,
rubric, threshold or population definition is changed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOUNT = Path("/tmp/lex_accepted/product")
RUN = "53259583488"
TEMPLATE = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_50370939399_HYPOTHESIS_V1.json"
HYP_OUT = REPO / f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN}_HYPOTHESIS_V1.json"
FREEZE_OUT = REPO / f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN}_FREEZE_V1.json"
PRIOR_INTEGRITY = REPO / "results/evaluation/v68_item2_precondition_gate/53243919324.json"
INSTRUMENT = REPO / "evaluation/v68_item2_precondition_gate_v4.py"
CONTRACT_TEST = REPO / "tests/evaluation/test_v68_item2_precondition_gate_53259583488.py"


def sha256_file(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git_head(path: Path) -> str | None:
    r = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"],
                       capture_output=True, text=True, timeout=60)
    return r.stdout.strip() or None


def main() -> int:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    hyp = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    prior = json.loads(PRIOR_INTEGRITY.read_text(encoding="utf-8"))

    # --- identity ----------------------------------------------------------
    hyp["run_id"] = RUN
    hyp["frozen_at_utc"] = now
    hyp["frozen_before_execution"] = True

    # --- prior-gate pointer: the INTEGRITY_FAILURE of the last attempt -----
    hyp["prior_gate_result"] = {
        "path": f"results/evaluation/v68_item2_precondition_gate/"
                f"{PRIOR_INTEGRITY.stem}.json",
        "sha256": sha256_file(PRIOR_INTEGRITY),
        "run_id": PRIOR_INTEGRITY.stem,
        "instrument_run_id_constant_in_that_record": prior.get("run_id"),
        "mount_head_at_that_run": prior.get("product_mount_head"),
        "verdict": prior.get("verdict"),
        "role": ("Read ONLY to report the inventory delta by path and to record "
                 "WHY this v4 pair exists (its C1b failure is the reason); no "
                 "result value is re-used as a measurement and no prior "
                 "artifact is edited."),
    }

    # --- question: same decision rule, current bytes -----------------------
    hyp["question"] = (
        "On the CURRENT mounted product bytes (mount head "
        f"{git_head(MOUNT)}, state/product.json re-pinned below), can the v68 "
        "item-(2) protocol be executed NOW, without a synthetic stand-in and "
        "without re-running the standing falsification - i.e. does the "
        "frozen P1/P2/P3 decision rule return EXECUTE_ITEM2 or "
        "NOT_YET_DISCRIMINATING on these bytes?")

    # --- re-derive every mount-dependent pin from the LIVE mount -----------
    pop = hyp["population_FROZEN"]
    st = pop["mount_state_product_json"]
    st["sha256"] = sha256_file(MOUNT / st["path"])
    st["note"] = (
        f"re-pinned at freeze time {now} to the CURRENT mounted bytes "
        f"(mount head {git_head(MOUNT)}); the v3 pin 31100e10... was bound to "
        "mount head fe3e1030 and is exactly what made runs 53235743682 and "
        "53243919324 fail control C1b. This pin is re-verified by the "
        "instrument at execution time (verify_pins), never assumed.")

    missing_family = [rel for rel in
                      hyp["frozen_family_FROZEN"]["members_sha256_FROZEN"]
                      if not (MOUNT / rel).is_file()]
    if missing_family:
        print("MISSING_FAMILY_MEMBERS", missing_family)
        return 2
    hyp["frozen_family_FROZEN"]["members_sha256_FROZEN"] = {
        rel: sha256_file(MOUNT / rel) for rel in
        hyp["frozen_family_FROZEN"]["members_sha256_FROZEN"]}

    missing_packet = [rel for rel in pop["packet_bundles_sha256"]
                      if not (MOUNT / rel).is_file()]
    if missing_packet:
        print("MISSING_PACKET_BUNDLES", missing_packet)
        return 2
    pop["packet_bundles_sha256"] = {
        rel: sha256_file(MOUNT / rel) for rel in pop["packet_bundles_sha256"]}
    pop["mount_head_at_freeze"] = git_head(MOUNT)

    leg = hyp["leg_markers_FROZEN"]
    leg["sha256_at_mount"] = sha256_file(MOUNT / leg["path"])

    # --- pre-freeze disclosure (scoping read only, disclosed not hidden) ---
    hyp["pre_freeze_disclosure"] = (
        f"Before this freeze, read-only scoping inspection of the CURRENT "
        f"mount (HEAD {git_head(MOUNT)}, state/product.json sha256 "
        f"{st['sha256']}) established: the 15 frozen-family bundle digests "
        "are UNCHANGED since the v3 freeze (0 diffs), the leg-marker source "
        f"digest is UNCHANGED ({leg['sha256_at_mount'][:16]}...), the accepted "
        "pointer halves still read CYCLE_40284658455 / 7be4480e..., and 52 "
        "bundles in the mounted offline/server slices carry "
        "provenance.counter_evidence_span.content_filter. The ONLY pin that "
        "moved since v3 is state/product.json, because the mount advanced "
        "fe3e1030 -> a01720e96 - precisely the pin that failed C1b for runs "
        "53235743682 and 53243919324. These reconnaissance values are NOT a "
        "claim-bearing substitute: the verdict here is produced only by "
        "executing the frozen instrument AFTER this hypothesis and its freeze "
        "record are committed, and every pin is re-derived at execution time.")

    hyp["what_this_is_not"] = sorted(set(hyp["what_this_is_not"]) | {
        f"NOT a re-run of the two INTEGRITY_FAILURE attempts (53235743682, "
        f"53243919324): their result files are preserved unmodified and only "
        f"read for the inventory path delta and the reason-for-v4 record.",
    })

    HYP_OUT.write_text(json.dumps(hyp, indent=2, sort_keys=True,
                                  ensure_ascii=False) + "\n",
                       encoding="utf-8")

    # --- freeze record (pins the final bytes of hyp/instrument/test) ------
    freeze = {
        "schema": "lex-evaluation-freeze-record/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "frozen_at_utc": now,
        "ordered_work_item": ("v68 lanes.evaluation ordered work item (2) "
                              "precondition gate recheck on current accepted "
                              "mount bytes (operational-resume successor "
                              "after two C1b INTEGRITY_FAILUREs)"),
        "hypothesis": {"path": str(HYP_OUT.relative_to(REPO)),
                       "sha256": sha256_file(HYP_OUT)},
        "instrument": {"path": str(INSTRUMENT.relative_to(REPO)),
                       "sha256": sha256_file(INSTRUMENT)},
        "contract_test": {"path": str(CONTRACT_TEST.relative_to(REPO)),
                          "sha256": sha256_file(CONTRACT_TEST)},
        "accepted_family_source": {
            "path": "evaluation/counter_evidence_quality_benchmark.py",
            "sha256": sha256_file(REPO / "evaluation/counter_evidence_quality_benchmark.py"),
        },
        "frozen_rules": {
            "path": "evaluation/frozen_bars/RULES_LABEL.json",
            "sha256": sha256_file(REPO / "evaluation/frozen_bars/RULES_LABEL.json"),
        },
        "prior_gate_result": {
            "path": str(PRIOR_INTEGRITY.relative_to(REPO)),
            "sha256": sha256_file(PRIOR_INTEGRITY),
            "note": ("the C1B INTEGRITY_FAILURE of run 53243919324 (and its "
                     "predecessor 53235743682): read only for the reported-only "
                     "inventory path delta and as the recorded reason this v4 "
                     "pair exists; never edited, never re-run, no result value "
                     "reused as a measurement"),
        },
        "template": {"path": str(TEMPLATE.relative_to(REPO)),
                     "sha256": sha256_file(TEMPLATE),
                     "note": ("the v3 hypothesis for run 50370939399 is the "
                              "byte template for the decision rule; only "
                              "identity fields and mount-derived pins were "
                              "recomputed, and the v3 files are untouched")},
        "declaration": (
            "Hypothesis, instrument and contract test are fixed in this "
            "commit before any claim-bearing execution of the gate. The gate "
            "re-derives every pin at execution time and fails closed on a "
            "mismatch (exit 2). No prior gate result, freeze, bar, rubric, "
            "threshold or population definition is edited."),
        "pre_freeze_disclosure": hyp["pre_freeze_disclosure"],
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "ready_for_owner_session": False,
                    "packet_admitted": False,
                    "owner_decision_required": False},
    }
    FREEZE_OUT.write_text(json.dumps(freeze, indent=2, sort_keys=True,
                                     ensure_ascii=False) + "\n",
                          encoding="utf-8")

    print("wrote", HYP_OUT.relative_to(REPO), freeze["hypothesis"]["sha256"])
    print("wrote", FREEZE_OUT.relative_to(REPO))
    print("mount_head", pop["mount_head_at_freeze"], "state_sha", st["sha256"])
    print("prior", freeze["prior_gate_result"]["path"],
          freeze["prior_gate_result"]["sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
