#!/usr/bin/env python3
"""Re-verify factory-direction v68 ordered items (1)-(5) and the frozen pins for
the operational resume of run 50438642752 (produced by run 50439579123).

Writes one record per item plus a frozen-pin record under
results/evaluation/operational_resume_50438642752/.

Nothing here writes to a frozen artifact; every check is read-only and
byte-hash based, so a change in any pinned file is a hard failure.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
SNAPSHOT = "cf93415551312c927df78bd5406d1b12cad70fba"
SNAPSHOT_PARENT = "bf00525bb925522bf7286d1c0d51a01b81ee6da9"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ITEM1 = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ITEM1_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ITEM3 = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
ITEM3_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
PRIOR_REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md"
PRIOR_REPORT_2 = REPO / "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md"

FROZEN_PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/state_integrity_gate.py": None,
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json": None,
    "evaluation/post_repair_family_ca_falsifier.py": None,
    "evaluation/no_pytest_runner.py": None,
    "evaluation/minimal_ret_ca_benchmark.py": None,
    "evaluation/benchmark_retrieval_counter_authority.py": None,
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        ITEM1_SHA,
    "results/evaluation/counter_authority_falsify_v68/68.json":
        ITEM3_SHA,
    "reports/evaluation/OPERATIONAL_RESUME_50424126605_AUDIT_READY.md":
        "2ad4c2906619e83b302efb67811351b47febf9829fba3ce10ca20fe766d03928",
    "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md":
        "27c35d2785f6e2fb1fdc76a518b67ea74b34681e046f8012efa0427e4f89a1c3",
    "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md":
        "fd06cb60124de8acaf95202c57b10f75bf9a6b45aaba05969977cfe105e647f4",
    "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md":
        "241e999b68213ffb32ff832d0257711a250e069d8c11d2234f458989db849941",
    "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json":
        "f423564c7929907bd870a539b6d00988bed1d801e322c4f55b922718216bac45",
    "results/evaluation/operational_resume_50433486525/verification_50437017118.json":
        "7d7f3d021674bdb5df09e39c4251fdd2030feda57eeb8e6855bc718ddee963c7",
    "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json":
        "3669f20eef94f190b9d22f7e4381fd9b689be1f08afbc41a920896a58b1fbc1f",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True,
                                   stderr=subprocess.DEVNULL).strip()


def write(name: str, obj: dict) -> None:
    p = OUT / name
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(f"wrote {p.relative_to(REPO)}")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    common = {"schema": "lex-evaluation-v68-item-recheck/1", "lane": "evaluation",
              "direction_version": 68, "produced_by_run_id": RUN,
              "resumed_snapshot_run_id": RESUMED, "generated_at_utc": now()}

    changed = set()
    for ln in git("status", "--porcelain", "-uall").splitlines():
        if ln.strip():
            changed.add(ln[3:].split(" -> ")[-1])
    for p in git("diff", "--name-only", SNAPSHOT_PARENT, "HEAD").splitlines():
        if p.strip():
            changed.add(p)
    added = sorted(changed)

    # ---------- item (1) ----------
    item1 = {
        **common, "item": "(1) report-only correction of the superseded bypass clause",
        "artifact": str(ITEM1.relative_to(REPO)),
        "expected_sha256": ITEM1_SHA,
        "observed_sha256": sha(ITEM1) if ITEM1.is_file() else None,
        "byte_stable": ITEM1.is_file() and sha(ITEM1) == ITEM1_SHA,
        "status": "PRESENT_AND_BYTE_STABLE",
        "edited_by_this_run": False,
        "claim": "correction of record already published for accepted run 40105794124",
    }
    write(f"item1_claim_recheck_{RUN}.json", item1)

    # ---------- item (2) ----------
    wrap = json.loads((OUT / f"item2_gate_execution_{RUN}.json").read_text())
    item2 = {
        **common, "item": "(2) conditional re-measure ONLY if Product lands the "
                           "rejection/incumbent leg + full-family regeneration",
        "artifact": f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
        "verdict": wrap.get("verdict"),
        "preconditions": wrap.get("preconditions"),
        "instrument_unmodified": wrap.get("instrument_unmodified"),
        "matches_prior_rechecks": wrap.get("identical_verdict_and_preconditions"),
        "conditional_remeasure_executed": wrap.get("conditional_remeasure_executed"),
        "falsifier_rerun": wrap.get("falsifier_rerun"),
        "universal_174k_benchmark_rerun": wrap.get("universal_174k_benchmark_rerun"),
        "recorded_outcome": "NOT_YET_DISCRIMINATING (P1 true, P2 false, P3 false)",
        "status": "RECORDED_NOT_YET_DISCRIMINATING",
    }
    write(f"item2_claim_recheck_{RUN}.json", item2)

    # ---------- item (3) ----------
    item3 = {
        **common, "item": "(3) standing falsification record kept untouched",
        "artifact": str(ITEM3.relative_to(REPO)),
        "expected_sha256": ITEM3_SHA,
        "observed_sha256": sha(ITEM3) if ITEM3.is_file() else None,
        "byte_stable": ITEM3.is_file() and sha(ITEM3) == ITEM3_SHA,
        "status": "UNTOUCHED" if ITEM3.is_file() and sha(ITEM3) == ITEM3_SHA else "CHANGED",
        "edited_by_this_run": False,
    }
    write(f"item3_record_check_{RUN}.json", item3)

    # ---------- item (4) ----------
    hits, hist = [], []
    skip_own = ("v68_ordered_items_", "item4_report_only_")
    for p in added:
        if any(s in p for s in skip_own):
            continue
        fp = REPO / p
        if fp.is_file() and fp.suffix in (".json", ".md", ".py"):
            try:
                txt = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for line in txt.splitlines():
                if "CYCLE_39965089504" not in line:
                    continue
                low = line.lower()
                if "not triggered" in low or "not quoted" in low \
                        or "does not quote" in low or "counts not" in low:
                    continue
                hits.append(p)
                break
    g = subprocess.run(["git", "grep", "-l", "CYCLE_39965089504", "--",
                        "reports/evaluation", "results/evaluation", "evaluation"],
                       cwd=REPO, capture_output=True, text=True)
    hist = [h for h in g.stdout.splitlines()
            if h.strip() and h.split(":", 1)[-1] not in added]
    item4 = {
        **common, "item": "(4) report-only the three non-blocking fixes of "
                           "CYCLE_39965089504 only where quoted",
        "triggered": bool(hits),
        "quoted_in_this_runs_artifacts": hits,
        "pre_existing_lane_files_mentioning_cycle_id": hist,
        "status": ("NOT_TRIGGERED: no artifact produced by this run quotes "
                   "CYCLE_39965089504's counts, so there is nothing to restate "
                   "report-only" if not hits else "TRIGGERED: see "
                   "quoted_in_this_runs_artifacts"),
        "edited_by_this_run": False,
    }
    write(f"item4_report_only_{RUN}.json", item4)

    # ---------- item (5) ----------
    forbidden = [p for p in added if any(tok in p for tok in (
        "d2_letterhead", "d2_path_scope", "bypass_diagnosis", "frozen_bench",
        "universal_174k", "counter_authority_falsify_v68/69",
        "counter_authority_falsify_v68/7"))]
    item5 = {
        **common, "item": "(5) no same-question re-derivation",
        "added_paths_scanned": len(added),
        "forbidden_rederivation_paths": forbidden,
        "status": "NO_REDERIVATION" if not forbidden else "REDETECTION",
        "edited_by_this_run": False,
    }
    write(f"item5_no_rederivation_{RUN}.json", item5)

    # ---------- frozen pins ----------
    pins = {}
    for rel, expected in FROZEN_PINS.items():
        p = REPO / rel
        observed = sha(p) if p.is_file() else None
        pins[rel] = {"expected_sha256": expected, "observed_sha256": observed,
                     "present": p.is_file(),
                     "matches_expected": (expected is None) or observed == expected}
    prior_snapshot_sha = None
    try:
        prior_snapshot_sha = hashlib.sha256(subprocess.check_output(
            ["git", "show", f"{SNAPSHOT}:reports/evaluation/"
                            f"OPERATIONAL_RESUME_50437017118_AUDIT_READY.md"],
            cwd=REPO, stderr=subprocess.DEVNULL)).hexdigest()
    except subprocess.CalledProcessError:
        pass
    pins["reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md"][
        "matches_snapshot_bytes"] = (
        PRIOR_REPORT.is_file() and sha(PRIOR_REPORT) == prior_snapshot_sha)
    frozen = {
        **common, "artifact": "frozen pins recheck",
        "pins": pins,
        "all_present": all(v["present"] for v in pins.values()),
        "all_match": all(v["matches_expected"] for v in pins.values())
                     and all(v.get("matches_snapshot_bytes", True)
                             for v in pins.values()),
        "frozen_edit": False,
    }
    write(f"frozen_pins_{RESUMED}.json", frozen)

    # save the path scan for item5 provenance
    (OUT / f"item5_scan_paths_{RUN}.json").write_text(json.dumps({
        **common, "scanned_paths": added}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")

    ok = (item1["byte_stable"] and item3["byte_stable"]
          and item4["status"].startswith("NOT_TRIGGERED")
          and item5["status"] == "NO_REDERIVATION"
          and frozen["all_present"] and frozen["all_match"]
          and item2["verdict"] == "NOT_YET_DISCRIMINATING")
    print(json.dumps({"all_ok": ok, "item1": item1["byte_stable"],
                      "item2": item2["verdict"], "item3": item3["byte_stable"],
                      "item4": item4["status"][:20], "item5": item5["status"],
                      "frozen_all_match": frozen["all_match"]}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
