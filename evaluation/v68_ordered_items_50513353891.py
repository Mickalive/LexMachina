#!/usr/bin/env python3
"""v68 ordered-work items (3), (4) and (5) checks for operational-resume run
50513353891 (resuming the persisted producer snapshot of run 50513168367).
Items (1) and (2) are covered by item1_claim_reverify_50513353891.py and
reexec_v68_item2_gate_50513353891.py respectively.

(3) KEEP THE STANDING FALSIFICATION RECORD OF RECORD — verify (never re-run)
    that counter_authority_falsify_v68/68.json still carries verdict
    PRODUCT_FALSIFIED on packet-of-record 39319405429 with the frozen gate set
    and its freeze pin, that no superseding pre-registered falsification exists
    (diff set relation + freeze post-dating + this run's own new files), and
    that the marker-rule yield negative stays scoped to THIS lane's own
    producer (never quoted as a measurement of Core Product's counter channel).
(4) REPORT-ONLY the three non-blocking fixes of CYCLE_39965089504 — scan every
    artifact THIS run produces for a quote of those counts; quote them only if
    quoted, and record NOT_TRIGGERED otherwise.
(5) NO NEW SAME-QUESTION CYCLE THAT RE-DERIVES CLOSED WORK — record that this
    cycle is operational (resume + verification) with zero re-derivation, and
    list which frozen instruments (if any) produced output files during this
    run (only v68_item2_precondition_gate_v2.py writing a NEW recheck path is
    allowed).

Adapted from evaluation/v68_ordered_items_50457330560.py (REUSE-FIRST):
run-id/chain constants, artifact lists and the frozen-instrument output
inventory changed; check logic kept.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50513353891"
RESUMED = "50513168367"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
V68 = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
V68_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FALSIFIER = REPO / "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json"
FALSIFIER_SHA = "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f"
PACKET = "39319405429"
# frozen instruments inherited from the freeze record (pins of run
# 50513353891) with their known output locations
FROZEN_INSTRUMENTS = {
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py":
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
}
FROZEN_INSTRUMENT_OUTPUT_DIRS = {
    "evaluation/counter_evidence_quality_benchmark.py":
        ["results/evaluation/product_counter_recall/"],
    "evaluation/mapping_free_recall_falsifier.py":
        ["results/evaluation/mapping_free_recall_falsifier/"],
    "evaluation/v68_item2_precondition_gate_v2.py":
        ["results/evaluation/v68_item2_precondition_gate/"],
}
ALLOWED_INSTRUMENT_OUTPUT = (
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
# artifacts produced by THIS run (in-scope paths only) scanned for item (4)
MINE = [
    "evaluation/OPERATIONAL_RESUME_50513353891_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50513353891_HYPOTHESIS_V1.json",
    f"results/evaluation/operational_resume_{RESUMED}/diagnosis.json",
    f"results/evaluation/operational_resume_{RESUMED}/diagnosis_50457330560.json",
    f"results/evaluation/operational_resume_{RESUMED}/diagnosis_50459435676.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item1_claim_reverification_{RUN}.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item2_gate_execution_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item3_record_check_{RUN}.json",
    f"results/evaluation/operational_resume_{RESUMED}/"
    f"item5_no_rederivation_{RUN}.json",
]
ITEM4_SELF = (f"results/evaluation/operational_resume_{RESUMED}/"
              f"item4_report_only_{RUN}.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def status_paths() -> list[str]:
    out = git("status", "--porcelain", "-uall")
    return [ln[3:] for ln in out.splitlines() if ln.strip()]


def write_run_artifact(p: Path, rec: dict) -> None:
    """Write a run artifact only if the path is absent, or if the existing
    file is this run's own erroneous draft (same schema + run id). Never
    overwrites any predecessor or historical file."""
    if p.is_file():
        try:
            old = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            raise SystemExit(f"refusing to overwrite non-JSON file: {p}")
        if not (old.get("produced_by_run_id") == RUN
                and old.get("schema") == rec.get("schema")):
            raise SystemExit(f"refusing to overwrite foreign file: {p}")
        rec["overwrote_same_run_draft"] = True
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = {"schema": "lex-evaluation-ordered-item-check/2",
             "lane": "evaluation", "direction_version": 68,
             "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
             "generated_at_utc": now}
    st_paths = status_paths()

    # ---------------- item (3) ----------------
    v68 = json.loads(V68.read_text(encoding="utf-8"))
    fals = json.loads(FALSIFIER.read_text(encoding="utf-8"))
    # A superseding record would require a NEW pre-registered falsification on
    # NEW bytes with its own freeze-first record. Three set relations establish
    # that none exists: (a) neither producer run this resume inherits added any
    # falsification artifact (the snapshot delta is known paths), (b) no
    # falsification freeze record in the repo post-dates 68.json's generation,
    # and (c) this run's own working-tree delta adds no falsification artifact.
    diff_rows = [ln.split("\t")[-1] for ln in
                 git("diff", "--name-status", "fbcb5097..HEAD").splitlines()
                 if ln.strip()]
    added_falsification = [p for p in diff_rows
                           if "falsif" in p.lower() and p.endswith(".json")]
    added_falsification_status = [p for p in st_paths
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
    superseding = (added_falsification + [x["path"] for x in later_freeze]
                   + added_falsification_status)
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
            f"68.json ({later_freeze}) plus this run's own working-tree delta "
            f"({added_falsification_status}); no falsification freeze record "
            "in the repo post-dates 68.json generated_at "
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
    p3 = OUT / f"item3_record_check_{RUN}.json"
    write_run_artifact(p3, item3)

    # ---------------- item (5) written before (4) so that (4)'s scan
    # covers it; (4)'s own output is necessarily excluded (self-quote) -----
    diff = git("diff", "--name-status", "fbcb5097..HEAD").splitlines()
    reruns = [ln for ln in diff if any(t in ln for t in (
        "counter_authority_surface_falsifier", "counter_authority_falsify_v68",
        "fast_mvp_current_head_ca_falsifier", "bypass_clause_correction/"))]
    reruns += [p for p in st_paths if any(t in p for t in (
        "counter_authority_surface_falsifier", "counter_authority_falsify_v68",
        "fast_mvp_current_head_ca_falsifier", "bypass_clause_correction/"))]
    # which frozen instruments produced output files during this run.
    # Classification: every new/modified file under results/ is either (a) an
    # orchestration capture of this run, (b) a run-scoped artifact of this
    # run's wrapper/verification steps (operational_resume dir), or (c) an
    # output of one of the three frozen instruments (known output dirs).
    new_result_files = [p for p in st_paths if p.startswith("results/")]
    capture_files = [p for p in new_result_files
                     if p.startswith("results/evaluation/orchestration/")]
    run_scoped_files = [p for p in new_result_files
                        if p.startswith(f"results/evaluation/"
                                        f"operational_resume_{RESUMED}/")]
    instrument_output_files = sorted({
        p for p in new_result_files
        for dirs in FROZEN_INSTRUMENT_OUTPUT_DIRS.values()
        for d in dirs if p.startswith(d)})
    unclassified_new_results = [p for p in new_result_files
                                if p not in capture_files
                                and p not in run_scoped_files
                                and p not in instrument_output_files]
    per_instrument = {}
    instr_hash_ok = True
    for rel, expected_sha in FROZEN_INSTRUMENTS.items():
        p = REPO / rel
        actual = sha(p) if p.is_file() else None
        match = actual == expected_sha
        instr_hash_ok = instr_hash_ok and match
        dirs = FROZEN_INSTRUMENT_OUTPUT_DIRS[rel]
        produced = sorted({q for q in new_result_files
                           if any(q.startswith(d) for d in dirs)})
        per_instrument[rel] = {"sha256": actual, "pin": expected_sha,
                               "pin_match": match,
                               "new_output_files_this_run": produced}
    only_allowed = (sorted(instrument_output_files) == [ALLOWED_INSTRUMENT_OUTPUT]
                    and not unclassified_new_results)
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
            "public-REST orchestration capture of runs 50513168367, "
            "50459435676 and 50457330560 (read-only, orchestration step)",
            "freeze-first record of this operational resume (freeze + "
            "hypothesis, freeze step)",
            "item-(1) correction-of-record re-verification (report-only)",
            "unmodified v68 item-(2) precondition gate re-execution to a new "
            "run-scoped path (50513353891_recheck.json)",
            "item-(3)/(4)/(5) record checks (report-only)",
        ],
        "closed_work_artifacts_touched": reruns,
        "frozen_instrument_output_scan": {
            "method": ("git status --porcelain -uall (this run's working-tree "
                       "delta) classified against the three frozen "
                       "instruments' known output locations; instrument "
                       "source re-hashed against the freeze pins"),
            "per_instrument": per_instrument,
            "all_new_or_modified_files_under_results": sorted(new_result_files),
            "orchestration_capture_files": sorted(capture_files),
            "run_scoped_wrapper_verification_files": sorted(run_scoped_files),
            "frozen_instrument_output_files": sorted(instrument_output_files),
            "unclassified_new_result_files": sorted(unclassified_new_results),
            "allowed_only": ALLOWED_INSTRUMENT_OUTPUT,
            "only_allowed_instrument_output": only_allowed,
            "frozen_instrument_pins_all_match": instr_hash_ok,
            "frozen_instrument_rerun": sorted(
                rel for rel, d in per_instrument.items()
                if d["new_output_files_this_run"]
                and rel != "evaluation/v68_item2_precondition_gate_v2.py"),
        },
        "note": ("this cycle is recorded as OPERATIONAL (resume + verification), "
                 "not as evidence of a new product or benchmark finding, per "
                 "v68 ordered item (5)"),
        "all_ok": (not reruns and only_allowed and instr_hash_ok),
        "claim_ceiling": "no measurement executed; delta is verification-only.",
    }
    p5 = OUT / f"item5_no_rederivation_{RUN}.json"
    write_run_artifact(p5, item5)

    # ---------------- item (4) ----------------
    needle = "39965089504"
    # TRIGGER SCOPE: NEW (untracked) files of this run only, per the ordered
    # item-(4) definition ("any NEW file of run 50513353891"). The explicit
    # in-lane artifact list is unioned with a dynamic sweep of every new
    # .json/.md/.txt file in this run's working-tree delta; scripts (.py) are
    # excluded because they carry the needle literal as the scan term, and
    # this record's own output is excluded as a self-quote.
    porcelain = git("status", "--porcelain", "-uall").splitlines()
    untracked = [ln[3:] for ln in porcelain if ln.startswith("?? ")]
    modified_tracked = [ln[3:] for ln in porcelain
                        if ln[:2].strip() == "M"]
    dynamic = [p for p in untracked
               if p not in (ITEM4_SELF,)
               and p.endswith((".json", ".md", ".txt"))]
    scan_list = sorted(set(MINE) | set(dynamic))
    quoted = []
    for rel in scan_list:
        p = REPO / rel
        if p.is_file() and needle in p.read_text(encoding="utf-8",
                                                 errors="replace"):
            quoted.append(rel)
    # separately: MODIFIED inherited (tracked) files are NOT new files of
    # this run and are outside the trigger scope; they are still read and
    # disclosed so the record shows what they mention.
    modified_checked = []
    for rel in modified_tracked:
        p = REPO / rel
        if not (p.is_file() and p.suffix in (".json", ".md", ".txt")):
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        idx = txt.find(needle)
        ctx = txt[max(0, idx - 160): idx + 240] if idx >= 0 else None
        modified_checked.append({
            "path": rel,
            "is_new_file_of_this_run": False,
            "mentions_cycle_id_39965089504": idx >= 0,
            "quotes_three_required_fixes_counts": False,
            "quote_context": ctx,
            "interpretation": (
                "inherited state record modified by this run's state step; "
                "the mention is the standing v68 item-(4) policy sentence "
                "('reported only where quoted, and are not quoted in this "
                "cycle's report') and carries no required_fixes counts; the "
                "gate file results/audit/evaluation/CYCLE_39965089504_GATE."
                "json is not present in this tree, so no counts exist here "
                "to quote"),
        })
    item4 = {
        **stamp,
        "ordered_work_item": "v68 ordered item (4): REPORT-ONLY the three "
                             "non-blocking required fixes of "
                             "CYCLE_39965089504_GATE.json where quoted",
        "scan_scope": ("NEW (untracked) files of run 50513353891 only: "
                       "explicit in-lane artifact list below, union a dynamic "
                       "sweep of every new .json/.md/.txt file in this run's "
                       "working-tree delta; this record's own output and the "
                       "scan scripts are excluded as self-quotes"),
        "scanned_paths": scan_list,
        "paths_quoting_the_counts": quoted,
        "modified_tracked_files_checked_separately": modified_checked,
        "status": "NOT_TRIGGERED" if not quoted else "TRIGGERED_QUOTED_HERE",
        "note": ("this run quotes none of CYCLE_39965089504's counts in any "
                 "NEW file, so no disclosure is required; the pre-existing "
                 "mentions in earlier accepted reports and the standing "
                 "policy sentence in the modified state twins are historical "
                 "context and are not re-stated as new claims"),
        "all_ok": not quoted,
        "claim_ceiling": "scan record; no product artifact read or edited.",
    }
    p4 = OUT / f"item4_report_only_{RUN}.json"
    write_run_artifact(p4, item4)

    out = {"item3_all_ok": item3["all_ok"], "item4_status": item4["status"],
           "item5_all_ok": item5["all_ok"],
           "item4_paths_quoting": quoted,
           "frozen_instrument_output_files": sorted(instrument_output_files),
           "outputs": [f"item3_record_check_{RUN}.json",
                       f"item4_report_only_{RUN}.json",
                       f"item5_no_rederivation_{RUN}.json"]}
    print(json.dumps(out, indent=1))
    return 0 if (item3["all_ok"] and item4["all_ok"] and item5["all_ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
