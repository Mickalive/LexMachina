#!/usr/bin/env python3
"""Snapshot delta / additive-state / claim-integrity analysis for operational-
resume run 50446207151 (resuming the persisted snapshot of run 50445431646).

Analyses:
  * the persisted snapshot 07cefada vs base cd2c63d2 and parent 64d45e2f,
  * the additive state (unchanged, twins byte-identical),
  * the freeze-first / append-only violations committed by 07cefada and their
    F-3B restore-and-rehome remediation by this run,
  * preservation of prior claim-bearing artifacts.

Read-only with respect to code; reads the worktree after remediation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50446207151"
RESUMED = "50445431646"
CHAIN_PREV = "50444199556"
SNAPSHOT = "07cefada359bcc2115a2731b3b5714502cf416c4"
SNAP_PARENT = "64d45e2f420a59507a87d98f0f5e4cf373d091d0"
SNAP_BASE = "cd2c63d253e98d8e696cbba765b41da8ee2a880b"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
REMEDIATION = OUT / f"append_only_remediation_{RUN}.json"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True).stdout


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rows_between(a: str, b: str) -> list[dict]:
    out = []
    for ln in git("diff", "--name-status", f"{a}..{b}").splitlines():
        if ln.strip():
            parts = ln.split("\t")
            out.append({"status": parts[0], "path": parts[1]})
    return out


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = rows_between(SNAP_BASE, SNAPSHOT)
    layer_a = rows_between(SNAP_BASE, SNAP_PARENT)
    layer_b = rows_between(SNAP_PARENT, SNAPSHOT)
    out_lane = [r["path"] for r in rows
                if not any(r["path"].startswith(a) for a in ALLOW)]
    frozen_touch = [r["path"] for r in rows
                    if r["path"].startswith("evaluation/frozen_bars/")]
    audit_write = [r["path"] for r in rows
                   if r["path"].startswith(("results/audit/", "reports/audit/"))]

    base_files = set(git("ls-tree", "-r", "--name-only", SNAP_BASE).splitlines())
    snap_files = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    common = sorted(base_files & snap_files)
    changed = []
    for p in common:
        if git_bytes("rev-parse", f"{SNAP_BASE}:{p}").strip() != \
           git_bytes("rev-parse", f"{SNAPSHOT}:{p}").strip():
            changed.append(p)
    added = sorted(snap_files - base_files)
    deleted = sorted(base_files - snap_files)

    old = json.loads(git("show", f"{SNAP_BASE}:state/evaluation.json"))
    new = json.loads(git("show", f"{SNAPSHOT}:state/evaluation.json"))
    old_refs = list(old.get("evidence_refs") or [])
    new_refs = list(new.get("evidence_refs") or [])
    removed_keys = [k for k in old if k not in new]
    added_keys = [k for k in new if k not in old]
    removed_refs = sorted(set(old_refs) - set(new_refs))
    twins_equal = (git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
                   == git_bytes("show", f"{SNAPSHOT}:evaluation/state/evaluation.json"))

    rem = json.loads(REMEDIATION.read_text(encoding="utf-8"))
    remediation_records = rem["records"]
    remediation_state = {}
    for path, target in remediation_records.items():
        wt = (REPO / path)
        reh = REPO / target["rehomed_path"]
        remediation_state[path] = {
            "worktree_present": wt.is_file(),
            "worktree_sha256": sha(wt.read_bytes()) if wt.is_file() else None,
            "worktree_equals_restored": (
                wt.is_file() and sha(wt.read_bytes()) == target["restored_sha256"]),
            "worktree_differs_from_snapshot_post_edit": (
                wt.is_file() and sha(wt.read_bytes()) != target["post_edit_sha256"]),
            "rehomed_present": reh.is_file(),
            "rehomed_sha256": sha(reh.read_bytes()) if reh.is_file() else None,
            "rehomed_equals_post_edit": (
                reh.is_file() and sha(reh.read_bytes()) == target["post_edit_sha256"]),
        }
    remediation_all_ok = all(
        v["worktree_equals_restored"]
        and v["worktree_differs_from_snapshot_post_edit"]
        and v["rehomed_equals_post_edit"]
        for v in remediation_state.values())

    preserved_rels = [
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50441026324/verification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json",
        "results/evaluation/operational_resume_50441026324/diagnosis.json",
        "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md",
        "evaluation/OPERATIONAL_RESUME_50442435628_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50442435628_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json",
        "evaluation/frozen_bars/RULES_LABEL.json",
        "evaluation/frozen_bars/RULES_GEOMETRY.json",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json",
        "evaluation/counter_evidence_quality_benchmark.py",
        "evaluation/v68_item2_precondition_gate_v2.py",
    ]
    preserved = {}
    for rel in preserved_rels:
        a = git_bytes("show", f"{SNAP_BASE}:{rel}")
        b = git_bytes("show", f"{SNAPSHOT}:{rel}")
        c = (REPO / rel).read_bytes() if (REPO / rel).is_file() else b""
        preserved[rel] = {
            "present_at_base": bool(a), "present_at_snapshot": bool(b),
            "unchanged_vs_base": a == b,
            "worktree_equals_snapshot": b == c,
            "sha256_at_snapshot": sha(b) if b else None,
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
        "origin_team_branch_equals_snapshot": (
            git("rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
            == SNAPSHOT),
        "local_head": git("rev-parse", "HEAD").strip(),
        "local_head_descends_from_snapshot": (
            subprocess.run(["git", "merge-base", "--is-ancestor",
                            SNAPSHOT, "HEAD"], cwd=REPO).returncode == 0),
        "delta_path_count": len(rows),
        "delta_by_status": {s: sum(1 for r in rows if r["status"] == s)
                            for s in sorted({r["status"] for r in rows})},
        "delta_paths": [f'{r["status"]}\t{r["path"]}' for r in rows],
        "layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} (run {CHAIN_PREV})":
                [f'{r["status"]}\t{r["path"]}' for r in layer_a],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} (run {RESUMED})":
                [f'{r["status"]}\t{r["path"]}' for r in layer_b],
        },
        "out_of_lane_paths": out_lane,
        "frozen_bar_touch_paths": frozen_touch,
        "audit_scope_writes": audit_write,
        "base_files_present_at_snapshot_but_changed": changed,
        "base_files_deleted_at_snapshot": deleted,
        "added_paths_vs_base": added,
        "changed_are_only_frozen_records": (
            sorted(changed) == sorted([
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json",
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json",
            ]) and not deleted),
        "claim_bearing_integrity": {
            "freeze_integrity_violation_commit": SNAPSHOT,
            "freeze_first_records_edited_in_place": [
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json",
                "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json",
            ],
            "claim_bearing_artifacts_overwritten": [
                "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json",
                "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md",
            ],
            "remediation_disposition": str(REMEDIATION.relative_to(REPO)),
            "remediation_schema": rem.get("schema"),
            "remediation_disposition_kind": rem.get("disposition"),
            "nothing_deleted": rem.get("any_deletion") is False,
            "remediation_state": remediation_state,
            "remediation_all_ok": remediation_all_ok,
        },
        "state": {
            "keys_before": len(old), "keys_after": len(new),
            "keys_removed": removed_keys, "keys_added": added_keys,
            "evidence_refs_before": len(old_refs),
            "evidence_refs_after": len(new_refs),
            "evidence_refs_n_field": new.get("evidence_refs_n"),
            "refs_removed": removed_refs,
            "n_refs_added": len([r for r in new_refs if r not in set(old_refs)]),
            "additive": (not removed_keys and not removed_refs),
            "twins_byte_identical": twins_equal,
            "state_sha256_at_snapshot": sha(
                git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")),
            "state_sha256_equals_base": (
                git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
                == git_bytes("show", f"{SNAP_BASE}:state/evaluation.json")),
        },
        "preserved_claim_bearing_artifacts": preserved,
        "all_present_at_base_unchanged": all(
            v["unchanged_vs_base"] for v in preserved.values()
            if v["present_at_base"]),
        "all_worktree_equals_snapshot": all(
            v["worktree_equals_snapshot"] for v in preserved.values()),
        "generated_at_utc": now,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"snapshot_analysis_{RUN}.json").write_text(
        json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "delta": rec["delta_path_count"], "by_status": rec["delta_by_status"],
        "out_of_lane": out_lane, "frozen_touch": frozen_touch,
        "changed_base_files": changed, "deleted": deleted,
        "state": rec["state"],
        "remediation_all_ok": remediation_all_ok,
        "all_present_at_base_unchanged": rec["all_present_at_base_unchanged"],
        "all_worktree_equals_snapshot": rec["all_worktree_equals_snapshot"],
        "origin_equals_snapshot": rec["origin_team_branch_equals_snapshot"],
        "local_head_descends": rec["local_head_descends_from_snapshot"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
