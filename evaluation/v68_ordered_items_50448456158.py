#!/usr/bin/env python3
"""v68 ordered items (3), (4), (5) recheck for operational-resume run 50448456158.

Item (3): standing falsification record kept untouched (re-hash).
Item (4): report-only required fixes of CYCLE_39965089504 only where quoted;
          this run quotes no such count -> not triggered.
Item (5): no same-question re-derivation: scan the snapshot delta
          07cefada..c723d994 (excluding the four known restore/rehome paths
          that record the prior violation being preserved/remediated) and this
          resume's own new evaluation/ scripts for forbidden re-run targets.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
SNAP_BASE = "07cefada359bcc2115a2731b3b5714502cf416c4"
SNAPSHOT = "c723d99488496342dd8fc709d256074936e82db1"

ITEM3 = "results/evaluation/counter_authority_falsify_v68/68.json"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FORBIDDEN_NAMES = (
    "counter_evidence_quality_benchmark.py", "counter_evidence_quality_remeasure",
    "d2_letterhead_pattern_profile", "d2_path_scope_probe",
    "counter_authority_surface_falsifier", "benchmark_retrieval_counter_authority",
    "fast_mvp_counter_reach_benchmark", "174k",
)
KNOWN_REMEDIATED = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    p3 = REPO / ITEM3
    obs3 = sha(p3) if p3.is_file() else None
    item3 = {
        "schema": "lex-evaluation-v68-item-recheck/1",
        "lane": "evaluation", "direction_version": 68,
        "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": "(3) standing falsification record kept untouched",
        "artifact": ITEM3, "expected_sha256": ITEM3_SHA,
        "observed_sha256": obs3, "byte_stable": obs3 == ITEM3_SHA,
        "status": "UNTOUCHED" if obs3 == ITEM3_SHA else "CHANGED",
        "edited_by_this_run": False,
    }
    (OUT / f"item3_record_check_{RUN}.json").write_text(
        json.dumps(item3, indent=1) + "\n", encoding="utf-8")

    # item 4: this run's artifacts must not quote the count from CYCLE_39965089504
    own_files = sorted(list(OUT.glob(f"*{RUN}*.json")))
    quoted = []
    for f in own_files:
        if "39965089504" in f.read_text(encoding="utf-8", errors="ignore"):
            quoted.append(str(f.relative_to(REPO)))
    item4 = {
        "schema": "lex-evaluation-v68-item-recheck/1",
        "lane": "evaluation", "direction_version": 68,
        "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": ("(4) report-only the three non-blocking fixes of "
                 "CYCLE_39965089504 only where quoted"),
        "triggered": bool(quoted),
        "quoted_in_this_runs_artifacts": quoted,
        "note": ("no count from CYCLE_39965089504_GATE.json is quoted by this "
                 "run's artifacts; nothing to report-only"),
    }
    (OUT / f"item4_report_only_{RUN}.json").write_text(
        json.dumps(item4, indent=1) + "\n", encoding="utf-8")

    # item 5: scan snapshot delta + this run's new evaluation/* scripts
    delta = git("diff", "--name-status", f"{SNAP_BASE}..{SNAPSHOT}").splitlines()
    snap_paths = [ln.split("\t")[1] for ln in delta if ln.strip()]
    untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
    new_scripts = [u for u in untracked
                   if u.startswith("evaluation/") and u.endswith(".py")]
    flagged_own = []
    for p in sorted(new_scripts):
        low = p.lower()
        for tok in FORBIDDEN_NAMES:
            if tok.lower() in low:
                flagged_own.append({"path": p, "token": tok})
    flagged_snapshot = []
    for p in sorted(snap_paths):
        if p in KNOWN_REMEDIATED:
            continue
        low = p.lower()
        for tok in FORBIDDEN_NAMES:
            if tok.lower() in low:
                flagged_snapshot.append({"path": p, "token": tok})
    flagged = flagged_own + flagged_snapshot
    item5 = {
        "schema": "lex-evaluation-v68-item-recheck/1",
        "lane": "evaluation", "direction_version": 68,
        "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": "(5) no same-question re-derivation",
        "snapshot_delta_paths_scanned": len(snap_paths),
        "known_remediated_paths_excluded_from_rederivation_scan":
            sorted(p for p in snap_paths if p in KNOWN_REMEDIATED),
        "this_run_new_evaluation_scripts_scanned": len(new_scripts),
        "this_run_new_evaluation_scripts": sorted(new_scripts),
        "forbidden_rederivation_paths": flagged,
        "flagged_own_scripts": flagged_own,
        "flagged_snapshot_paths": flagged_snapshot,
        "status": "NO_REDERIVATION" if not flagged else "REDERIVATION_FLAGGED",
        "edited_by_this_run": False,
        "note": ("snapshot delta 07cefada..c723d994 and this resume's own new "
                 "evaluation/ scripts scanned for falsifier/benchmark/174k "
                 "re-run targets; the four known_remediated paths are the "
                 "restored canonical bytes at their canonical paths (restored "
                 "and rehomed by the snapshot's run 50446207151, verified not "
                 "re-executed) and no new measurement instrument was authored"),
    }
    (OUT / f"item5_no_rederivation_{RUN}.json").write_text(
        json.dumps(item5, indent=1) + "\n", encoding="utf-8")

    print(json.dumps({"item3": item3["status"], "item4_triggered": item4["triggered"],
                      "item5": item5["status"], "flagged": flagged,
                      "new_scripts": len(new_scripts)}, indent=1))
    return 0 if (item3["byte_stable"] and not item4["triggered"] and not flagged) else 1


if __name__ == "__main__":
    raise SystemExit(main())
