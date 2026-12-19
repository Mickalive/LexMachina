#!/usr/bin/env python3
"""Snapshot delta / additive-state / claim-integrity analysis for operational-
resume run 50448456158 (resuming the persisted snapshot of run 50446207151).

Analyses:
  * the persisted snapshot c723d994 vs base 07cefada and parent 8b3c3142,
  * the additive state (2171 -> 2242 evidence_refs, twins byte-identical),
  * the preserved F-3B restore+rehome remediation of the prior 07cefada
    freeze-integrity/append-only violation (snapshot c723d994 restored the
    original bytes and re-homed the post-edit streams),
  * preservation of prior claim-bearing artifacts and of all snapshot-added
    paths.

Read-only with respect to code, state and frozen artifacts; reads the worktree
at the time this script is executed (before this resume's state update).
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
CHAIN_PREV = "50445431646"
SNAPSHOT = "c723d99488496342dd8fc709d256074936e82db1"
SNAP_PARENT = "8b3c31421e67c048b8d2cd03653c7acba5af9f31"
SNAP_BASE = "07cefada359bcc2115a2731b3b5714502cf416c4"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
REMEDIATION = (REPO / "results/evaluation/operational_resume_50445431646"
               / "append_only_remediation_50446207151.json")
PROVENANCE = (REPO / "results/evaluation/operational_resume_50445431646"
              / "rehomed/REHOMED_PROVENANCE_07cefada.json")

RESTORED = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}
POST_EDIT = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
}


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

    # all snapshot-added paths must still equal snapshot bytes in worktree
    added_mismatch = []
    for p in added:
        pth = REPO / p
        if not pth.is_file() or sha(pth.read_bytes()) != sha(git_bytes(
                "show", f"{SNAPSHOT}:{p}")):
            added_mismatch.append(p)

    rem = json.loads(REMEDIATION.read_text(encoding="utf-8"))
    remediation_records = rem.get("records") or {}
    remediation_state = {}
    for path, target in remediation_records.items():
        wt = REPO / path
        reh = REPO / target["rehomed_path"]
        remediation_state[path] = {
            "worktree_present": wt.is_file(),
            "worktree_sha256": sha(wt.read_bytes()) if wt.is_file() else None,
            "expected_restored_sha256": target["restored_sha256"],
            "worktree_equals_restored": (
                wt.is_file() and sha(wt.read_bytes()) == target["restored_sha256"]
                and sha(wt.read_bytes()) == RESTORED.get(path)),
            "worktree_differs_from_snapshot_post_edit": (
                wt.is_file() and sha(wt.read_bytes()) != target["post_edit_sha256"]),
            "rehomed_present": reh.is_file(),
            "rehomed_sha256": sha(reh.read_bytes()) if reh.is_file() else None,
            "rehomed_equals_post_edit": (
                reh.is_file() and sha(reh.read_bytes()) == target["post_edit_sha256"]
                and sha(reh.read_bytes()) == POST_EDIT.get(path)),
            "restore_source_commit": target.get("restore_source_commit"),
            "deleted": target.get("deleted"),
        }
    remediation_all_ok = (
        all(v["worktree_equals_restored"]
            and v["worktree_differs_from_snapshot_post_edit"]
            and v["rehomed_equals_post_edit"]
            and v["deleted"] is False
            for v in remediation_state.values())
        and len(remediation_state) == 4
        and rem.get("any_deletion") is False
        and rem.get("disposition") == "F3B_RESTORE_AND_REHOME"
        and PROVENANCE.is_file())
    provenance = json.loads(PROVENANCE.read_text(encoding="utf-8"))

    preserved_rels = [
        "evaluation/frozen_bars/RULES_LABEL.json",
        "evaluation/frozen_bars/RULES_GEOMETRY.json",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json",
        "evaluation/counter_evidence_quality_benchmark.py",
        "evaluation/mapping_free_recall_falsifier.py",
        "evaluation/v68_item2_precondition_gate_v2.py",
        "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json",
        "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50441026324/verification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json",
        "results/evaluation/operational_resume_50441026324/diagnosis.json",
        "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md",
        "evaluation/OPERATIONAL_RESUME_50442435628_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50442435628_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json",
        "results/evaluation/operational_resume_50445431646/verification_50446207151.json",
        "results/evaluation/operational_resume_50445431646/final_checks_50446207151.json",
        "reports/evaluation/OPERATIONAL_RESUME_50445431646_AUDIT_READY.md",
        "reports/evaluation/APPEND_ONLY_FREEZE_VIOLATION_CORRECTION_50445431646_v68.md",
        "evaluation/OPERATIONAL_RESUME_50446207151_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50446207151_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json",
        "results/evaluation/operational_resume_50445431646/append_only_remediation_50446207151.json",
        "results/evaluation/operational_resume_50445431646/rehomed/REHOMED_PROVENANCE_07cefada.json",
    ]
    preserved = {}
    for rel in preserved_rels:
        a = git_bytes("show", f"{SNAP_BASE}:{rel}")
        b = git_bytes("show", f"{SNAPSHOT}:{rel}")
        c = (REPO / rel).read_bytes() if (REPO / rel).is_file() else b""
        preserved[rel] = {
            "present_at_base": bool(a), "present_at_snapshot": bool(b),
            "unchanged_vs_base": a == b if a else None,
            "worktree_equals_snapshot": b == c,
            "sha256_at_snapshot": sha(b) if b else None,
        }

    local_head = git("rev-parse", "HEAD").strip()
    descends = subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT, "HEAD"],
        cwd=REPO, capture_output=True).returncode == 0

    rec = {
        "schema": "lex-evaluation-snapshot-analysis/3",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent_commit": git("rev-parse", f"{SNAPSHOT}^").strip(),
        "snapshot_base_commit": SNAP_BASE,
        "origin_team_branch_head": git(
            "rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip(),
        "origin_team_branch_equals_snapshot": (
            git("rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
            == SNAPSHOT),
        "local_head": local_head,
        "local_head_descends_from_snapshot": descends,
        "delta_path_count": len(rows),
        "delta_by_status": {s: sum(1 for r in rows if r["status"] == s)
                            for s in sorted({r["status"] for r in rows})},
        "delta_paths": [f'{r["status"]}\t{r["path"]}' for r in rows],
        "layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} (run {RESUMED} freeze-first)":
                [f'{r["status"]}\t{r["path"]}' for r in layer_a],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} (run {RESUMED} resume)":
                [f'{r["status"]}\t{r["path"]}' for r in layer_b],
        },
        "layer_delta_counts": {
            "freeze_first": {s: sum(1 for r in layer_a if r["status"] == s)
                             for s in sorted({r["status"] for r in layer_a})},
            "resume": {s: sum(1 for r in layer_b if r["status"] == s)
                       for s in sorted({r["status"] for r in layer_b})},
        },
        "out_of_lane_paths": out_lane,
        "frozen_bar_touch_paths": frozen_touch,
        "audit_scope_writes": audit_write,
        "base_files_present_at_snapshot_but_changed": changed,
        "base_files_deleted_at_snapshot": deleted,
        "added_paths_vs_base": added,
        "added_path_count": len(added),
        "changed_paths_are_restored_and_state_twins": (
            sorted(changed) == sorted(list(RESTORED) + [
                "state/evaluation.json",
                "evaluation/state/evaluation.json"]) and not deleted),
        "snapshot_added_paths_worktree_mismatch": added_mismatch,
        "all_snapshot_added_paths_worktree_equals_snapshot": not added_mismatch,
        "claim_bearing_integrity": {
            "remediated_violation_commit": "07cefada359bcc2115a2731b3b5714502cf416c4",
            "remediation_commit": SNAPSHOT,
            "remediation_disposition_record": str(REMEDIATION.relative_to(REPO)),
            "remediation_disposition_kind": rem.get("disposition"),
            "remediation_authoring_commit": rem.get("authoring_commit"),
            "nothing_deleted": rem.get("any_deletion") is False,
            "provenance_path": str(PROVENANCE.relative_to(REPO)),
            "provenance_authoring_commit": provenance.get("authoring_commit"),
            "remediation_state": remediation_state,
            "remediation_all_ok": remediation_all_ok,
            "this_resume_remediation_required": False,
            "producer_defect_in_resumed_snapshot": False,
        },
        "state": {
            "keys_before": len(old), "keys_after": len(new),
            "keys_removed": removed_keys, "keys_added": added_keys,
            "evidence_refs_before": len(old_refs),
            "evidence_refs_after": len(new_refs),
            "evidence_refs_n_field": new.get("evidence_refs_n"),
            "refs_removed": removed_refs,
            "n_refs_added": len([r for r in new_refs if r not in set(old_refs)]),
            "additive": (not removed_keys and not removed_refs
                         and len(new_refs) >= len(old_refs)),
            "twins_byte_identical": twins_equal,
            "state_sha256_at_snapshot": sha(
                git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")),
            "state_sha256_at_base": sha(
                git_bytes("show", f"{SNAP_BASE}:state/evaluation.json")),
            "state_changed_vs_base": (
                git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
                != git_bytes("show", f"{SNAP_BASE}:state/evaluation.json")),
            "prior_resume_block_present": (
                f"operational_resume_{CHAIN_PREV}" in new),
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
        "layers": rec["layer_delta_counts"],
        "out_of_lane": out_lane, "frozen_touch": frozen_touch,
        "changed_base_files": changed, "deleted": deleted,
        "added_count": len(added),
        "added_mismatch": added_mismatch,
        "changed_are_restored_and_state_twins":
            rec["changed_paths_are_restored_and_state_twins"],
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
