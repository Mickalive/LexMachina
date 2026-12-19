#!/usr/bin/env python3
"""Snapshot delta / additive-state analysis for operational-resume run 50442435628.

Analyses the persisted producer snapshot of run 50441026324 (head 206e3013) vs
the base it resumed (52673305, snapshot of run 50439579123). Read-only.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50442435628"
RESUMED = "50441026324"
SNAPSHOT = "206e3013ff65c356041e2cd166be1163ec22fdf7"
SNAP_BASE = "52673305e4725dfd748a32954ff7a6e61947912c"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}/snapshot_analysis_{RUN}.json"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    delta = git("diff", "--name-status", f"{SNAP_BASE}..{SNAPSHOT}").splitlines()
    rows = []
    for ln in delta:
        if not ln.strip():
            continue
        parts = ln.split("\t")
        rows.append({"status": parts[0], "path": parts[1]})
    out_lane = [r["path"] for r in rows
                if not any(r["path"].startswith(a) for a in ALLOW)]
    frozen_paths = ("evaluation/frozen_bars/",)
    frozen_touch = [r["path"] for r in rows
                    if r["path"].startswith(frozen_paths)]
    audit_write = [r["path"] for r in rows
                   if r["path"].startswith(("results/audit/", "reports/audit/"))]

    # every file present at base that still exists at snapshot: changed set
    base_files = set(git("ls-tree", "-r", "--name-only", SNAP_BASE).splitlines())
    snap_files = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    common = sorted(base_files & snap_files)
    changed = []
    for p in common:
        if git_bytes("rev-parse", f"{SNAP_BASE}:{p}").strip() != \
           git_bytes("rev-parse", f"{SNAPSHOT}:{p}").strip():
            changed.append(p)
    deleted = sorted(base_files - snap_files)

    old = json.loads(git("show", f"{SNAP_BASE}:state/evaluation.json"))
    new = json.loads(git("show", f"{SNAPSHOT}:state/evaluation.json"))
    twin = json.loads(git("show", f"{SNAPSHOT}:evaluation/state/evaluation.json"))
    old_refs = list(old.get("evidence_refs") or [])
    new_refs = list(new.get("evidence_refs") or [])
    removed_keys = [k for k in old if k not in new]
    added_keys = [k for k in new if k not in old]
    removed_refs = sorted(set(old_refs) - set(new_refs))
    added_refs = [r for r in new_refs if r not in set(old_refs)]
    twins_equal = (git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
                   == git_bytes("show", f"{SNAPSHOT}:evaluation/state/evaluation.json"))

    key_preserved = {}
    for rel in (
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50438642752/final_checks_50439579123.json",
        "results/evaluation/operational_resume_50438642752/verification_50439579123.json",
        "reports/evaluation/OPERATIONAL_RESUME_50438642752_AUDIT_READY.md",
        "evaluation/frozen_bars/RULES_LABEL.json",
        "evaluation/frozen_bars/RULES_GEOMETRY.json",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json",
        "evaluation/counter_evidence_quality_benchmark.py",
        "evaluation/v68_item2_precondition_gate_v2.py",
        "evaluation/OPERATIONAL_RESUME_50439579123_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50439579123_FREEZE_V1.json",
        "evaluation/OPERATIONAL_RESUME_50441026324_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50441026324_FREEZE_V1.json",
        "results/evaluation/operational_resume_50439579123/verification_50441026324.json",
        "results/evaluation/operational_resume_50439579123/final_checks_50441026324.json",
        "results/evaluation/operational_resume_50439579123/diagnosis.json",
        "reports/evaluation/OPERATIONAL_RESUME_50439579123_AUDIT_READY.md",
        "results/evaluation/orchestration/50441026324_github_api/MANIFEST.json",
        "results/evaluation/orchestration/50441026324_github_api/run_at_capture.json",
    ):
        a = git_bytes("show", f"{SNAP_BASE}:{rel}")
        b = git_bytes("show", f"{SNAPSHOT}:{rel}")
        c = (REPO / rel).read_bytes()
        key_preserved[rel] = {
            "present_at_base": bool(a), "present_at_snapshot": bool(b),
            "unchanged_vs_base": a == b, "worktree_equals_snapshot": b == c,
            "sha256_at_snapshot": hashlib.sha256(b).hexdigest() if b else None,
        }

    rec = {
        "schema": "lex-evaluation-snapshot-analysis/3",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent_commit": git("rev-parse", f"{SNAPSHOT}^").strip(),
        "snapshot_base_commit": SNAP_BASE,
        "origin_team_branch_head": git(
            "rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip(),
        "origin_team_branch_equals_local_head": (
            git("rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
            == git("rev-parse", "HEAD").strip() == SNAPSHOT),
        "delta_path_count": len(rows),
        "delta_by_status": {s: sum(1 for r in rows if r["status"] == s)
                            for s in sorted({r["status"] for r in rows})},
        "delta_paths": [f'{r["status"]}\t{r["path"]}' for r in rows],
        "out_of_lane_paths": out_lane,
        "frozen_bar_touch_paths": frozen_touch,
        "audit_scope_writes": audit_write,
        "base_files_present_at_snapshot_but_changed": changed,
        "base_files_deleted_at_snapshot": deleted,
        "changed_are_only_state_twins": (
            sorted(changed) == ["evaluation/state/evaluation.json",
                                "state/evaluation.json"] and not deleted),
        "state": {
            "keys_before": len(old), "keys_after": len(new),
            "keys_removed": removed_keys, "keys_added": added_keys,
            "evidence_refs_before": len(old_refs),
            "evidence_refs_after": len(new_refs),
            "evidence_refs_n_field": new.get("evidence_refs_n"),
            "refs_removed": removed_refs, "n_refs_added": len(added_refs),
            "additive": (not removed_keys and not removed_refs),
            "twins_byte_identical": twins_equal,
            "state_sha256_at_snapshot": hashlib.sha256(
                git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")).hexdigest(),
        },
        "preserved_claim_bearing_artifacts": key_preserved,
        "new_artifacts_absent_at_base": [k for k, v in key_preserved.items()
                                         if not v["present_at_base"]],
        "all_present_at_base_unchanged": all(
            v["unchanged_vs_base"] for v in key_preserved.values()
            if v["present_at_base"]),
        "all_worktree_equals_snapshot": all(
            v["worktree_equals_snapshot"] for v in key_preserved.values()),
        "generated_at_utc": now,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "delta": rec["delta_path_count"], "by_status": rec["delta_by_status"],
        "out_of_lane": out_lane, "frozen_touch": frozen_touch,
        "changed_base_files": changed, "deleted": deleted,
        "state": rec["state"],
        "all_present_at_base_unchanged": rec["all_present_at_base_unchanged"],
        "all_worktree_equals_snapshot": rec["all_worktree_equals_snapshot"],
        "origin_equals_local": rec["origin_team_branch_equals_local_head"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
