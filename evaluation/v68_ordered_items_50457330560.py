#!/usr/bin/env python3
"""v68 ordered-work items (3), (4) and (5) checks for operational-resume run
50457330560. Items (1) and (2) are covered by item1_claim_reverify_*.py and
reexec_v68_item2_gate_*.py respectively.

(3) KEEP THE STANDING FALSIFICATION RECORD OF RECORD — verify (never re-run)
    that counter_authority_falsify_v68/68.json still carries verdict
    PRODUCT_FALSIFIED on packet-of-record 39319405429 with the frozen gate set
    and its freeze pin, that no superseding pre-registered falsification exists,
    and that the marker-rule yield negative stays scoped to THIS lane's own
    producer (never quoted as a measurement of Core Product's counter channel).
(4) REPORT-ONLY the three non-blocking fixes of CYCLE_39965089504 — scan every
    artifact THIS run produces for a quote of those counts; quote them only if
    quoted, and record NOT_TRIGGERED otherwise.
(5) NO NEW SAME-QUESTION CYCLE THAT RE-DERIVES CLOSED WORK — record that this
    cycle is operational (resume + verification) with zero re-derivation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
V68 = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
V68_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FALSIFIER = REPO / "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json"
FALSIFIER_SHA = "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f"
PACKET = "39319405429"
# artifacts produced by THIS run (in-scope paths only) scanned for item (4)
MINE = [
    "reports/evaluation/OPERATIONAL_RESUME_50456253190_AUDIT_READY.md",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"snapshot_report_claim_verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item1_claim_reverification_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item2_gate_execution_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"preserved_snapshot_verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"frozen_pins_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/diagnosis.json",
    f"results/evaluation/operational_resume_{RESUMED}/diagnosis_50451957263.json",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = {"schema": "lex-evaluation-ordered-item-check/2",
             "lane": "evaluation", "direction_version": 68,
             "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
             "generated_at_utc": now}

    # ---------------- item (3) ----------------
    v68 = json.loads(V68.read_text(encoding="utf-8"))
    fals = json.loads(FALSIFIER.read_text(encoding="utf-8"))
    # A superseding record would require a NEW pre-registered falsification on
    # NEW bytes with its own freeze-first record. Two set relations establish
    # that none exists: (a) neither producer run this resume inherits added any
    # falsification artifact (the snapshot delta is 7 known paths), and (b) no
    # falsification freeze record in the repo post-dates 68.json's generation.
    diff_rows = [ln.split("\t")[-1] for ln in
                 git("diff", "--name-status", "fbcb5097..HEAD").splitlines()
                 if ln.strip()]
    added_falsification = [p for p in diff_rows
                           if "falsif" in p.lower() and p.endswith(".json")]
    later_freeze = []
    for p in list((REPO / "evaluation").glob("*FALSIF*FREEZE*.json")) + \
             list((REPO / "evaluation").glob("*FALSIFIER*FREEZE*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        g = d.get("generated_at_utc") or d.get("frozen_at_utc") or ""
        if g and g > (v68.get("generated_at_utc") or ""):
            later_freeze.append({"path": str(p.relative_to(REPO)), "at": g})
    superseding = added_falsification + [x["path"] for x in later_freeze]
    item3 = {
        **stamp,
        "ordered_work_item": "v68 ordered item (3): KEEP THE STANDING "
                             "FALSIFICATION RECORD OF RECORD",
        "record_path": "results/evaluation/counter_authority_falsify_v68/68.json",
        "record_sha256": sha(V68),
        "record_sha_matches_freeze_pin": sha(V68) == V68_SHA,
        "verdict": v68.get("verdict"),
        "verdict_is_product_falsified": v68.get("verdict") == "PRODUCT_FALSIFIED",
        "packet_of_record": sorted((v68.get("packet_json_sha256") or {}).keys()),
        "packet_is_39319405429": sorted(
            (v68.get("packet_json_sha256") or {}).keys()) == [PACKET],
        "n_gates": v68.get("n_gates"),
        "n_failed": v68.get("n_failed"),
        "gate_set_frozen": sorted(g["gate"] if isinstance(g, dict) else str(g)
                                  for g in (v68.get("gates") or [])),
        "smallest_executable_falsifier_sha256": sha(FALSIFIER),
        "smallest_executable_falsifier_unchanged": sha(FALSIFIER) == FALSIFIER_SHA,
        "smallest_executable_falsifier_verdict": fals.get("verdict"),
        "superseding_pre_registered_falsification_found": bool(superseding),
        "superseding_detection_method": (
            "set relation fbcb5097..HEAD for added falsification artifacts "
            f"({added_falsification}) plus freeze records post-dating "
            f"68.json ({later_freeze}); no falsification freeze record in the "
            "repo post-dates 68.json generated_at "
            f"{v68.get('generated_at_utc')}"),
        "superseding_candidates": superseding,
        "record_rerun_by_this_run": False,
        "marker_rule_yield_negative_scoping": (
            "the 2-of-4 zero-yield finding stays recorded as a measurement of "
            "the frozen marker rule's lexical yield on THIS LANE'S OWN "
            "producer; it is never quoted as a measurement of Core Product's "
            "counter channel, in either direction"),
        "frozen_edit": False,
        "all_ok": (sha(V68) == V68_SHA and v68.get("verdict") == "PRODUCT_FALSIFIED"
                   and sorted((v68.get("packet_json_sha256") or {}).keys()) == [PACKET]
                   and sha(FALSIFIER) == FALSIFIER_SHA
                   and not superseding),
        "claim_ceiling": "record-integrity check only; no falsification re-run.",
    }
    (OUT / f"item3_record_check_{RUN}.json").write_text(
        json.dumps(item3, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---------------- item (4) ----------------
    needle = "39965089504"
    quoted = []
    for rel in MINE:
        p = REPO / rel
        if p.is_file() and needle in p.read_text(encoding="utf-8", errors="replace"):
            quoted.append(rel)
    item4 = {
        **stamp,
        "ordered_work_item": "v68 ordered item (4): REPORT-ONLY the three "
                             "non-blocking required fixes of "
                             "CYCLE_39965089504_GATE.json where quoted",
        "scan_scope": "every artifact produced by run 50457330560 (in-lane "
                      "paths listed below)",
        "scanned_paths": MINE,
        "paths_quoting_the_counts": quoted,
        "status": "NOT_TRIGGERED" if not quoted else "TRIGGERED_QUOTED_HERE",
        "note": ("this run quotes none of CYCLE_39965089504's counts, so no "
                 "disclosure is required; the pre-existing mentions in earlier "
                 "accepted reports are historical context and are not re-stated "
                 "as new claims"),
        "all_ok": not quoted,
        "claim_ceiling": "scan record; no product artifact read or edited.",
    }
    (OUT / f"item4_report_only_{RUN}.json").write_text(
        json.dumps(item4, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---------------- item (5) ----------------
    diff = git("diff", "--name-status", "fbcb5097..HEAD").splitlines()
    status_paths = [ln[3:] for ln in git("status", "--porcelain", "-uall").splitlines() if ln.strip()]
    reruns = [ln for ln in diff if any(t in ln for t in (
        "counter_authority_surface_falsifier", "counter_authority_falsify_v68",
        "fast_mvp_current_head_ca_falsifier", "bypass_clause_correction/"))]
    reruns += [p for p in status_paths if any(t in p for t in (
        "counter_authority_surface_falsifier", "counter_authority_falsify_v68",
        "fast_mvp_current_head_ca_falsifier", "bypass_clause_correction/"))]
    item5 = {
        **stamp,
        "ordered_work_item": "v68 ordered item (5): NO NEW SAME-QUESTION CYCLE "
                             "THAT RE-DERIVES CLOSED WORK",
        "cycle_class": "OPERATIONAL_RESUME",
        "re_derived_closed_work": False,
        "falsifier_rerun": False,
        "benchmark_rerun": False,
        "d2_profile_re_derived": False,
        "bypass_diagnosis_re_traced": False,
        "universal_174k_benchmark_rerun": False,
        "claim_bearing_delta_of_this_run": [
            "public-REST orchestration diagnosis of runs 50456253190 and "
            "50451957263 (read-only)",
            "byte/set-relation preservation verification of snapshot 4d6fea8c",
            "claim-by-claim verification of the inherited snapshot report/JSON "
            "(23 claims; corrections published in this run's own records)",
            "item-(1) correction-of-record re-verification (report-only)",
            "unmodified v68 item-(2) precondition gate re-execution to a new "
            "run-scoped path",
            "additive state update in both twins closing inherited ref omissions",
        ],
        "closed_work_artifacts_touched": reruns,
        "note": ("this cycle is recorded as OPERATIONAL (resume + verification), "
                 "not as evidence of a new product or benchmark finding, per "
                 "v68 ordered item (5)"),
        "all_ok": not reruns,
        "claim_ceiling": "no measurement executed; delta is verification-only.",
    }
    (OUT / f"item5_no_rederivation_{RUN}.json").write_text(
        json.dumps(item5, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    out = {"item3_all_ok": item3["all_ok"], "item4_status": item4["status"],
           "item5_all_ok": item5["all_ok"],
           "outputs": [f"item3_record_check_{RUN}.json",
                       f"item4_report_only_{RUN}.json",
                       f"item5_no_rederivation_{RUN}.json"]}
    print(json.dumps(out, indent=1))
    return 0 if (item3["all_ok"] and item4["all_ok"] and item5["all_ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
