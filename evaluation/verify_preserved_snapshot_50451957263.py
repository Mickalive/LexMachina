#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable chain for operational-resume run
50451957263 WITHOUT re-running any measurement.

Checks:
  * snapshot fbcb5097 == origin/cycle/core/evaluation/50451397349/team and its
    parent 01043c6f == the persisted snapshot of run 50450623167 (whose parent
    ad18aed3 is the last completed operational-resume battery of this chain);
  * the net snapshot delta ad18aed3..fbcb5097 is ADD-ONLY (0 modified, 0
    deleted, 7 added), so every prior deliverable is byte-identical by set
    relation rather than by a hand-maintained list;
  * the last completed operational-resume battery (run 50448456158) is green
    (41/41) and byte-identical to its frozen pin;
  * the key preserved claim-bearing artifacts re-hash to their frozen pins
    (item-(1) correction report, standing falsification record 68.json,
    smallest-executable falsifier, earlier item-(2) gate rechecks);
  * the F-3B restored canonical paths and the re-homed post-edit byte streams
    still hold their expected digests (nothing deleted);
  * the inherited producer-authored audit-namespace path is present, named and
    NOT touched by this run.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50451957263"
RESUMED = "50451397349"
CHAIN_PREV = "50450623167"
SNAPSHOT = "fbcb50973e0ed053097f969012f835a7f1a3b725"
SNAP_PARENT = "01043c6fe6f9e5e2de5e24f1612bd09af5e4b751"
BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

# frozen pins (identical to evaluation/freeze_50451957263.py)
PINS = {
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json":
        "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f",
    "results/evaluation/operational_resume_50446207151/verification_50448456158.json":
        "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10",
    "results/evaluation/operational_resume_50446207151/final_checks_50448456158.json":
        "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c",
    "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md":
        "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b",
    "results/evaluation/v68_item2_precondition_gate/50448456158_recheck.json":
        "d9bb1d1fe05c63460ed4a95d4820f3fa449ccaec63460ea1b498e7064301d640",
    "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json":
        "fc16e069ee6392e6ccbba94be8835f2381c9ac59ccff05fea4f75008397e9b2e",
    # paths ADDED by the two producer runs this resume inherits; pinned at
    # freeze time so post-freeze alteration would be detected (first observation
    # has no earlier expected value, hence "frozen-at-freeze" pinning).
    "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md":
        "b8c0e2a3448bc15c039af1c52ff4e85ea5439a64d87d49d72b37ae5b3d4a50d7",
    "results/audit/evaluation/CYCLE_50450623167_GATE.json":
        "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6",
    "results/evaluation/retrieval_counter_authority_benchmark/test_resume_50450128029.json":
        "f7c405b23951aa05913f7b239f3e03a30d05b945e22f0a7f27cb6ef1014219bd",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_resume_50450128029.md":
        "04fe10b44a91bbf97eb11255c72fb386fcf411025b06eef668d5adcb64311a14",
}
FIRST_OBSERVED = {
    "results/audit/evaluation/CYCLE_50450623167_GATE.json":
        "frozen-at-freeze pin: producer-authored audit-namespace file inherited "
        "from run 50450623167; preserved byte-exact, never edited",
    "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md":
        "frozen-at-freeze pin: the snapshot report whose claims this run verifies",
}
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
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1_post_edit_07cefada.json":
        "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1_post_edit_07cefada.json":
        "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    "results/evaluation/operational_resume_50445431646/rehomed/40113448025_post_edit_07cefada.json":
        "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025_post_edit_07cefada.md":
        "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
}
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sha_at(commit: str, rel: str) -> str | None:
    b = node_at(commit, rel)
    return sha_bytes(b) if b is not None else None


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    origin_head = git("rev-parse",
                      f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
    chk("snapshot_is_origin_team_branch_head",
        origin_head == SNAPSHOT,
        {"origin_head": origin_head, "snapshot": SNAPSHOT})
    chk("snapshot_parent_is_predecessor_snapshot_commit",
        git("rev-parse", f"{SNAPSHOT}^").strip() == SNAP_PARENT
        and git("show", "-s", "--format=%s", SNAP_PARENT).strip() == (
            f"evaluation cycle {CHAIN_PREV} repair 0"),
        {"parent": git("rev-parse", f"{SNAPSHOT}^").strip(),
         "parent_subject": git("show", "-s", "--format=%s", SNAP_PARENT).strip()})
    anc = subprocess.run(["git", "merge-base", "--is-ancestor", BASE,
                          SNAP_PARENT], cwd=REPO).returncode == 0
    chk("snapshot_base_is_last_completed_resume_battery",
        anc and sha_at(BASE, "results/evaluation/operational_resume_50446207151/"
                             "verification_50448456158.json") is not None,
        {"base": BASE, "is_ancestor_of_parent": anc,
         "base_carries_50448456158_battery": sha_at(
             BASE, "results/evaluation/operational_resume_50446207151/"
                   "verification_50448456158.json") is not None})

    # ADD-ONLY set relation: nothing prior modified or deleted.
    rows = [ln.split("\t") for ln in
            git("diff", "--name-status", f"{BASE}..{SNAPSHOT}").splitlines()
            if ln.strip()]
    modified = [r[1] for r in rows if r[0].startswith("M")]
    deleted = [r[1] for r in rows if r[0].startswith("D")]
    added = [r[1] for r in rows if r[0].startswith("A")]
    out_of_lane = [p for p in added if not any(p.startswith(a) for a in ALLOW)]
    chk("snapshot_delta_is_add_only_no_prior_bytes_changed",
        not modified and not deleted and len(added) == 7,
        {"n_added": len(added), "modified": modified, "deleted": deleted,
         "added": added})
    chk("snapshot_delta_out_of_lane_paths_are_exactly_the_inherited_audit_gate",
        out_of_lane == ["results/audit/evaluation/CYCLE_50450623167_GATE.json"],
        {"out_of_lane": out_of_lane,
         "disposition": ("PRESERVED byte-exact; producer-authored for a run "
                         "whose independent audit was SKIPPED; never consumed "
                         "as an independent gate; not edited by this run")})
    chk("snapshot_delta_zero_frozen_bar_touches",
        not [p for p in added if p.startswith("evaluation/frozen_bars/")],
        {"frozen_bar_added": [p for p in added
                              if p.startswith("evaluation/frozen_bars/")]})

    # last completed battery green + byte-identical
    ver_rel = ("results/evaluation/operational_resume_50446207151/"
               "verification_50448456158.json")
    fin_rel = ("results/evaluation/operational_resume_50446207151/"
               "final_checks_50448456158.json")
    ver = json.loads(node_at(SNAPSHOT, ver_rel) or b"{}")
    fin = json.loads(node_at(SNAPSHOT, fin_rel) or b"{}")
    chk("last_completed_resume_battery_41_green",
        ver.get("all_pass") is True and ver.get("n_checks") == 41
        and ver.get("n_failed") == 0 and not ver.get("failed_checks")
        and all(c.get("ok") is True for c in ver.get("checks", [])),
        {"rel": ver_rel, "all_pass": ver.get("all_pass"),
         "n_checks": ver.get("n_checks"), "failed": ver.get("failed_checks")})
    chk("last_completed_resume_final_checks_41_green",
        fin.get("all_pass") is True and fin.get("n_checks") == 41
        and fin.get("n_failed") == 0 and not fin.get("failed_checks")
        and fin.get("serve_verdict_issued") is False
        and fin.get("owner_decision_required") is False
        and fin.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT",
        {"rel": fin_rel, "all_pass": fin.get("all_pass"),
         "n_checks": fin.get("n_checks"),
         "cycle_state": fin.get("cycle_state")})

    # frozen-pin re-hash of preserved claim-bearing artifacts
    pin_detail, pin_bad = {}, []
    for rel, exp in PINS.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        at_snap = sha_at(SNAPSHOT, rel)
        if exp is None:
            ok = cur is not None and cur == at_snap
            note = FIRST_OBSERVED.get(rel, "first observation")
        else:
            ok = cur == exp and at_snap == exp
            note = "expected frozen pin"
        pin_detail[rel] = {"worktree_sha256": cur, "snapshot_sha256": at_snap,
                           "expected": exp, "note": note, "ok": ok}
        if not ok:
            pin_bad.append(rel)
    chk("preserved_claim_artifacts_byte_identical_to_pins",
        not pin_bad, {"n_checked": len(PINS), "mismatch": pin_bad,
                      "detail": pin_detail})

    # F-3B restored + re-homed byte streams
    rem_detail, rem_bad = {}, []
    for rel, exp in RESTORED.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        ok = cur == exp
        rem_detail[rel] = {"sha256": cur, "expected": exp, "ok": ok}
        if not ok:
            rem_bad.append(rel)
    for rel, exp in POST_EDIT.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        ok = cur == exp
        rem_detail[rel] = {"sha256": cur, "expected": exp, "ok": ok}
        if not ok:
            rem_bad.append(rel)
    chk("f3b_restored_and_rehomed_bytes_intact_no_deletion",
        not rem_bad and (REPO / "results/evaluation/operational_resume_"
                                "50445431646/rehomed/REHOMED_PROVENANCE_"
                                "07cefada.json").is_file(),
        {"n_checked": len(rem_detail), "mismatch": rem_bad,
         "provenance_present": (REPO / "results/evaluation/operational_resume_"
                                       "50445431646/rehomed/REHOMED_PROVENANCE_"
                                       "07cefada.json").is_file()})

    # state twins inside the snapshot
    st = node_at(SNAPSHOT, "state/evaluation.json") or b""
    tw = node_at(SNAPSHOT, "evaluation/state/evaluation.json") or b""
    state = json.loads(st or b"{}")
    base_state = json.loads(node_at(BASE, "state/evaluation.json") or b"{}")
    st_keys, base_keys = set(state), set(base_state)
    removed = sorted(base_keys - st_keys)
    st_refs = list(state.get("evidence_refs") or [])
    base_refs = list(base_state.get("evidence_refs") or [])
    removed_refs = sorted(set(base_refs) - set(st_refs))
    chk("snapshot_state_twins_byte_identical_and_additive",
        st == tw and bool(st) and not removed and not removed_refs
        and len(st_refs) >= len(base_refs),
        {"twin_sha256": sha_bytes(tw), "state_sha256": sha_bytes(st),
         "twins_byte_identical": st == tw, "keys": len(state),
         "evidence_refs": len(st_refs), "keys_removed_vs_base": removed,
         "refs_removed_vs_base_n": len(removed_refs),
         "required_fields_present": all(
             k in state for k in ("lane", "direction_version", "evidence_tier",
                                  "cycle_status", "continue_recommended",
                                  "accepted_run_id", "evidence_refs",
                                  "next_recommendation")),
         "accepted_run_id": state.get("accepted_run_id"),
         "direction_version": state.get("direction_version")})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-preserved-snapshot-verification/3",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAP_PARENT,
        "snapshot_base": BASE,
        "generated_at_utc": now,
        "verification_only": True,
        "measurement_rerun": False,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "all_pass": not failed,
        "claim_ceiling": ("Byte/set-relation preservation verification of the "
                          "resumed producer snapshot. No measurement re-run, no "
                          "frozen edit, no gate authored, no serve verdict."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"preserved_snapshot_verification_{RUN}.json"
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"all_pass": rec["all_pass"], "n_checks": rec["n_checks"],
                      "failed": failed, "path": str(p.relative_to(REPO))},
                     indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
