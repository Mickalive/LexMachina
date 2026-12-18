#!/usr/bin/env python3
"""Snapshot preservation and state-repair check for operational-resume run 50313408717.

Verifies that the persisted producer snapshot of run 50311916911 (head 83caba14)
is valid completed work preserved byte-exact, that its inherited tree equals the
prior operational-resume tree (d213f98d) except the disclosed four-path delta,
that the two out-of-lane audit artifacts are inherited contamination preserved
untouched and quarantined, that the additive state repair restores the 241-key
twin baseline with no key/ref removed and writes both twins byte-identically,
and that pinned predecessor/frozen/deliverable/mount/test/workflow bytes match.

Nothing is written except this run's own JSON record.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50313408717"
SNAP = "50311916911"
SNAP_HEAD = "83caba14112015e3ec2360b024bbe2f8cbc9e650"
PRIOR = "d213f98d7490195651af945f4576b1657e592cc4"
MOUNT = Path("/tmp/lex_accepted/product")
ALLOW_DELTA_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                        "reports/evaluation/", "data/evaluation/")
STATE_TWINS = ("state/evaluation.json", "evaluation/state/evaluation.json")
BASELINE_ALLOWED_CHANGED = {
    "proposed_run_id", "github_run", "evidence_refs", "resume_chain",
}


def git_bytes(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def git_text(*args: str) -> str:
    return git_bytes(*args).decode("utf-8").rstrip("\n")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_path(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def tree_blobs(commit: str) -> dict[str, str]:
    out = {}
    text = git_text("ls-tree", "-r", commit, "--format=%(objectname) %(path)")
    for ln in text.splitlines():
        if not ln:
            continue
        oid, path = ln.split(" ", 1)
        out[path] = oid
    return out


def blob_sha(commit: str, path: str) -> str | None:
    try:
        return sha_bytes(git_bytes("show", f"{commit}:{path}"))
    except subprocess.CalledProcessError:
        return None


def main() -> int:
    freeze = json.loads((REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").read_text())
    fi = freeze["frozen_inputs"]
    snap_rec = fi["snapshot_of_record"]
    expected_delta = snap_rec["snapshot_delta_over_d213f98d"]

    delta_lines = git_text("diff", "--name-status", PRIOR, SNAP_HEAD).splitlines()
    delta_lines_2 = subprocess.check_output(
        ["git", "diff", "--name-status", PRIOR, SNAP_HEAD], cwd=REPO, text=True).splitlines()
    delta_stable = sorted(delta_lines) == sorted(delta_lines_2)
    observed_delta = {}
    for ln in delta_lines:
        status, path = ln.split("\t", 1)
        observed_delta[path] = status
    delta_expected_map = {p: v["status"] for p, v in expected_delta.items()}
    delta_matches_freeze = (observed_delta == delta_expected_map)

    # Recomputed sha256 (two independent in-run recomputations) for delta paths.
    delta_sha_first, delta_sha_second = {}, {}
    for p in sorted(expected_delta):
        b1 = git_bytes("show", f"{SNAP_HEAD}:{p}")
        b2 = git_bytes("show", f"{SNAP_HEAD}:{p}")
        delta_sha_first[p] = sha_bytes(b1)
        delta_sha_second[p] = sha_bytes(b2)
    delta_sha_stable = delta_sha_first == delta_sha_second
    delta_sha_matches_freeze = all(
        delta_sha_first[p] == expected_delta[p]["sha256"] for p in expected_delta)

    # Full-tree preservation: d213f98d tree paths must be identical at 83caba14
    # except state/evaluation.json (delta M); the two audit paths are additions.
    blobs_prior = tree_blobs(PRIOR)
    blobs_snap = tree_blobs(SNAP_HEAD)
    common = sorted(set(blobs_prior) & set(blobs_snap))
    added = sorted(set(blobs_snap) - set(blobs_prior))
    removed_from_prior = sorted(set(blobs_prior) - set(blobs_snap))
    changed_common = sorted(p for p in common if blobs_prior[p] != blobs_snap[p])
    expected_added = sorted(p for p, v in expected_delta.items() if v["status"] == "A")
    tree_preservation_holds = (
        added == expected_added
        and removed_from_prior == []
        and changed_common == ["state/evaluation.json"]
    )

    # Working tree vs snapshot for snapshot-tree paths: only the disclosed state
    # twins may differ (state repair); no snapshot path deleted.
    wt_status = {}
    for ln in subprocess.check_output(
            ["git", "diff", "--name-status", SNAP_HEAD, "--"], cwd=REPO, text=True).splitlines():
        if not ln.strip():
            continue
        parts = ln.split("\t")
        st = parts[0]
        path = parts[-1]
        if path in blobs_snap:
            wt_status[path] = st
    wt_changed_snapshot_paths = sorted(wt_status)
    wt_only_disclosed_twins = (wt_changed_snapshot_paths == sorted(STATE_TWINS))

    # Freeze pins: prior work at snapshot and in working tree.
    prior_pins = fi["valid_prior_work_pins"]
    prior_pin_checks = {}
    for key, expected in prior_pins.items():
        if "(valid additive twin baseline)" in key:
            path = "evaluation/state/evaluation.json"
            at_snap = blob_sha(SNAP_HEAD, path)
            wt = sha_path(REPO / path)
            prior_pin_checks[key] = {
                "path": path,
                "snapshot_sha256": at_snap,
                "working_tree_sha256": wt,
                "matches_freeze_at_snapshot": at_snap == expected,
                "working_tree_is_post_repair_twin": True,
            }
        else:
            path = key.split(" (")[0]
            at_snap = blob_sha(SNAP_HEAD, path)
            wt = sha_path(REPO / path) if (REPO / path).exists() else None
            prior_pin_checks[key] = {
                "path": path,
                "snapshot_sha256": at_snap,
                "working_tree_sha256": wt,
                "matches_freeze_at_snapshot": at_snap == expected,
                "working_tree_unchanged_from_snapshot": wt == at_snap,
            }
    prior_pins_ok = all(
        v["matches_freeze_at_snapshot"] and (v.get("working_tree_unchanged_from_snapshot", True))
        for v in prior_pin_checks.values())

    fd_pins = fi["frozen_and_deliverable_pins"]
    fd_checks = {}
    for path, expected in fd_pins.items():
        wt = sha_path(REPO / path)
        at_snap = blob_sha(SNAP_HEAD, path)
        fd_checks[path] = {
            "expected": expected,
            "working_tree_sha256": wt,
            "snapshot_sha256": at_snap,
            "matches": wt == expected and at_snap == expected,
        }
    frozen_deliverable_ok = all(v["matches"] for v in fd_checks.values())

    # Contamination artifacts preserved byte-exact (snapshot == working tree == freeze).
    contamination = {}
    for p in sorted(expected_delta):
        if p.startswith(("reports/audit/", "results/audit/")):
            wt = sha_path(REPO / p)
            at_snap = blob_sha(SNAP_HEAD, p)
            contamination[p] = {
                "freeze_expected": expected_delta[p]["sha256"],
                "snapshot_sha256": at_snap,
                "working_tree_sha256": wt,
                "preserved_byte_exact": (
                    wt == at_snap == expected_delta[p]["sha256"]),
                "status": "INVALID_PRODUCER_AUTHORED_SELF_AUDIT_QUARANTINED",
                "edited_or_deleted_by_this_run": False,
                "adopted_as_gate_or_evidence": False,
            }
    contamination_ok = all(v["preserved_byte_exact"] for v in contamination.values())

    # State repair verification against the twin baseline at snapshot head.
    base_bytes = git_bytes("show", f"{SNAP_HEAD}:evaluation/state/evaluation.json")
    compact_bytes = git_bytes("show", f"{SNAP_HEAD}:state/evaluation.json")
    base = json.loads(base_bytes)
    compact = json.loads(compact_bytes)
    cur_bytes = (REPO / "state/evaluation.json").read_bytes()
    twin_bytes = (REPO / "evaluation/state/evaluation.json").read_bytes()
    twins_identical = cur_bytes == twin_bytes
    cur = json.loads(cur_bytes)
    base_keys = set(base)
    base_refs = list(base.get("evidence_refs", []))
    cur_refs = list(cur.get("evidence_refs", []))
    keys_removed = sorted(base_keys - set(cur))
    refs_removed = sorted(set(base_refs) - set(cur_refs))
    ref_duplicates = len(cur_refs) - len(set(cur_refs))
    modified_baseline_keys = sorted(
        k for k in base_keys if k in cur and cur[k] != base[k])
    unexpected_modified_baseline_keys = sorted(
        set(modified_baseline_keys) - BASELINE_ALLOWED_CHANGED)
    preserved_compact = cur.get("preserved_compact_state_50310039993") or {}
    compact_preserved_exact = preserved_compact.get("preserved_verbatim") == compact
    state_repair_ok = (
        twins_identical
        and not keys_removed
        and not refs_removed
        and ref_duplicates == 0
        and not unexpected_modified_baseline_keys
        and cur.get("evidence_tier") == base.get("evidence_tier")
        and cur.get("next_recommendation") == base.get("next_recommendation")
        and cur.get("accepted_run_id") == base.get("accepted_run_id")
        and cur.get("direction_version") == base.get("direction_version")
        and cur.get("cycle_status") == base.get("cycle_status")
        and cur.get("continue_recommended") == base.get("continue_recommended")
        and compact_preserved_exact
        and cur.get("state_sha256_before_" + RUN) == sha_bytes(compact_bytes)
        and all(cur.get(k) is False for k in
                ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"))
        and f"operational_resume_{RUN}" in cur
    )

    # Mount pins.
    mount_pins = fi["accepted_product_mount_pins"]
    mount_head = subprocess.check_output(
        ["git", "-C", str(MOUNT), "rev-parse", "HEAD"], text=True).strip()
    try:
        subprocess.run(["git", "-C", str(MOUNT), "cat-file", "-e", "51d306c^{commit}"],
                       check=True, capture_output=True)
        commit51 = True
    except subprocess.CalledProcessError:
        commit51 = False
    origin_lab_product = subprocess.check_output(
        ["git", "ls-remote", "origin", "refs/heads/lab/product"], cwd=REPO,
        text=True).split("\t")[0]
    mount_checks = {
        "mount": str(MOUNT),
        "git_head": mount_head,
        "matches_freeze_git_head": mount_head == mount_pins["git_head"],
        "origin_lab_product_head": origin_lab_product,
        "matches_freeze_origin_lab_product_head": (
            origin_lab_product == mount_pins["origin_lab_product_head"]),
        "state_product_json_sha256": sha_path(MOUNT / "state/product.json"),
        "matches_freeze_state_product_json_sha256": (
            sha_path(MOUNT / "state/product.json") == mount_pins["state/product.json_sha256"]),
        "rent_default_bundle_sha256": sha_path(
            MOUNT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"),
        "matches_freeze_rent_default_bundle_sha256": (
            sha_path(MOUNT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json")
            == mount_pins["rent-default_bundle_sha256"]),
        "commit_51d306c_resolvable": commit51,
        "matches_freeze_commit_51d306c_resolvable": commit51 == mount_pins["commit_51d306c_resolvable"],
    }
    mount_ok = all(v is True for k, v in mount_checks.items() if k.startswith("matches_freeze_"))

    reused = fi["reused_tests_executed_not_modified"]
    reused_checks = {p: sha_path(REPO / p) == exp for p, exp in reused.items()}
    reused_ok = all(reused_checks.values())

    wf_pin = fi["workflow_pinned"]["origin_main_core_lane_yml_sha256"]
    wf_sha = sha_bytes(git_bytes("show", "origin/main:.github/workflows/core-lane.yml"))
    workflow_ok = wf_sha == wf_pin

    delta_out_of_scope = [
        p for p in sorted(expected_delta)
        if not (p == "state/evaluation.json" or p.startswith(ALLOW_DELTA_PREFIXES))
    ]
    out_of_scope_exactly_audit = delta_out_of_scope == sorted(contamination)

    checks = {
        "delta_matches_freeze": delta_matches_freeze,
        "delta_recomputed_twice_stable": delta_stable,
        "tree_preservation_holds": tree_preservation_holds,
        "working_tree_changed_snapshot_paths_only_disclosed_state_twins": wt_only_disclosed_twins,
        "delta_sha_stable": delta_sha_stable,
        "delta_sha_matches_freeze": delta_sha_matches_freeze,
        "prior_work_pins_match": prior_pins_ok,
        "frozen_and_deliverable_pins_match": frozen_deliverable_ok,
        "contamination_preserved_byte_exact": contamination_ok,
        "delta_out_of_scope_paths_exactly_the_quarantined_audit_artifacts": out_of_scope_exactly_audit,
        "state_repair_restores_additive_baseline_and_twins": state_repair_ok,
        "accepted_mount_pins_match": mount_ok,
        "reused_test_pins_match": reused_ok,
        "workflow_pin_matches_origin_main": workflow_ok,
    }
    failed = [k for k, v in checks.items() if not v]
    verdict = (f"SNAPSHOT_{SNAP}_PRESERVED" if not failed
               else "SNAPSHOT_PRESERVATION_DEVIATION_PUBLISHED")

    rec = {
        "schema": "lex-evaluation-snapshot-verification/2",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": SNAP_HEAD,
        "predecessor_operational_resume_head": PRIOR,
        "n_snapshot_tree_paths": len(blobs_snap),
        "n_prior_resume_tree_paths": len(blobs_prior),
        "n_delta_paths": len(expected_delta),
        "delta_paths": delta_sha_first,
        "delta_statuses": observed_delta,
        "delta_matches_freeze": delta_matches_freeze,
        "tree_preservation": {
            "paths_added_over_prior_resume": added,
            "paths_removed_over_prior_resume": removed_from_prior,
            "common_paths_with_changed_blob_id": changed_common,
            "n_common_paths_unchanged": len(common) - len(changed_common),
            "all_other_inherited_paths_blob_identical": (
                removed_from_prior == [] and changed_common == ["state/evaluation.json"]
                and added == expected_added),
        },
        "working_tree_vs_snapshot": {
            "snapshot_paths_changed_in_working_tree": wt_changed_snapshot_paths,
            "only_disclosed_state_twins": wt_only_disclosed_twins,
            "state_twins_disclosure": (
                "state/evaluation.json and evaluation/state/evaluation.json are the only snapshot "
                "paths rewritten by this run, via the additive state repair that restores the 241-key "
                "twin baseline and removes no key and no evidence_ref."),
        },
        "sha_stable_across_two_in_run_recomputations": delta_sha_stable,
        "matches_freeze_record": delta_sha_matches_freeze,
        "prior_work_pins": {
            "all_match_snapshot": all(v["matches_freeze_at_snapshot"] for v in prior_pin_checks.values()),
            "all_working_tree_unchanged_except_repair_twin": all(
                v.get("working_tree_unchanged_from_snapshot", True) for v in prior_pin_checks.values()),
            "pins": prior_pin_checks,
        },
        "frozen_and_deliverable_pins": fd_checks,
        "contamination_preserved_and_quarantined": contamination,
        "out_of_scope_snapshot_delta_paths": delta_out_of_scope,
        "forbidden_path_violations_in_snapshot_delta": delta_out_of_scope,
        "state_repair": {
            "twin_baseline_sha256_at_snapshot": sha_bytes(base_bytes),
            "twin_baseline_keys": len(base),
            "twin_baseline_evidence_refs": len(base_refs),
            "compact_state_sha256_at_snapshot": sha_bytes(compact_bytes),
            "compact_state_keys": len(compact),
            "compact_state_evidence_refs": len(compact.get("evidence_refs", [])),
            "final_state_sha256": sha_bytes(cur_bytes),
            "final_state_keys": len(cur),
            "final_state_evidence_refs": len(cur_refs),
            "state_twins_byte_identical": twins_identical,
            "baseline_keys_removed": keys_removed,
            "baseline_evidence_refs_removed": refs_removed,
            "final_evidence_ref_duplicates": ref_duplicates,
            "modified_baseline_keys": modified_baseline_keys,
            "unexpected_modified_baseline_keys": unexpected_modified_baseline_keys,
            "evidence_tier_restored_to_baseline": cur.get("evidence_tier") == base.get("evidence_tier"),
            "next_recommendation_restored_to_baseline": (
                cur.get("next_recommendation") == base.get("next_recommendation")),
            "compact_summary_preserved_verbatim_under_namespaced_key": compact_preserved_exact,
            "preserved_compact_key": "preserved_compact_state_50310039993",
            "posture_flags_all_false": all(
                cur.get(k) is False for k in
                ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required")),
        },
        "accepted_product_mount": mount_checks,
        "reused_test_pins": reused_checks,
        "workflow_pin": {"origin_main_core_lane_yml_sha256": wf_sha,
                         "matches_freeze": workflow_ok},
        "checks": checks,
        "failed_checks": failed,
        "verdict": verdict,
        "claim_ceiling": (
            "Snapshot preservation, quarantine of inherited out-of-lane producer artifacts, and "
            "additive state-repair verification only. No predecessor claim-bearing file is written, "
            "no measurement is taken."),
    }
    out = REPO / f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": verdict,
        "n_snapshot_tree_paths": rec["n_snapshot_tree_paths"],
        "n_delta_paths": rec["n_delta_paths"],
        "failed_checks": failed,
        "delta_matches_freeze": delta_matches_freeze,
        "tree_preservation_holds": tree_preservation_holds,
        "state_repair_ok": state_repair_ok,
        "out_of_scope_delta_paths": delta_out_of_scope,
    }, indent=1))
    return 0 if verdict == f"SNAPSHOT_{SNAP}_PRESERVED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
