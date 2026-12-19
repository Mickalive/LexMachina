#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable chain for operational-resume run
50457330560 WITHOUT re-running any measurement.

Snapshot chain: 4d6fea8c (snapshot of run 50456253190) -> parent 0e28d8f2
(snapshot of run 50451957263) -> fbcb5097 (snapshot of run 50451397349, net
delta base) -> 01043c6f -> ad18aed3 (last completed full battery, run
50448456158).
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
CHAIN_PREV = "50451957263"
SNAPSHOT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAP_PARENT = "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a"
SNAP_BASE = "fbcb50973e0ed053097f969012f835a7f1a3b725"
CHAIN_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
PREV_OUT_REL = "results/evaluation/operational_resume_50451397349"
SNAP_ARTIFACT_DIR_REL = "results/evaluation/operational_resume_50451957263"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")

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
    "results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json":
        "db409c6cf24f57507cb01fbbb60fec3587abd3b9bacf9ca7c7f0b7d124d9aa86",
    "results/evaluation/operational_resume_50451397349/frozen_pins_50451957263.json":
        "86fb4bd797c6c5adad82d25a3b956d94bdd964f9ddf52111e235be9b2bce9320",
    "results/evaluation/operational_resume_50451397349/preserved_snapshot_verification_50451957263.json":
        "be76325cf6a9b658e7cc00f47863a18dba778cc31ab7424fd25cd9dc0487ade2",
    "results/evaluation/operational_resume_50451397349/snapshot_report_claim_verification_50451957263.json":
        "8aed3b7aa73c4391ffb99c1fc9feeb8cc51ed56f5ee2262ddc6a11ef78b7a388",
    "results/evaluation/operational_resume_50451397349/item1_claim_reverification_50451957263.json":
        "ce6445a4fed0cd84b6d6d511cee5148a5c3a280c0096774fd18cedcc23be583e",
    "results/evaluation/operational_resume_50451397349/item2_gate_execution_50451957263.json":
        "0c0f79e98b5ed46846bd1b3b30da25e2e53f1f874df307da0f701e004f13b86c",
    "results/evaluation/operational_resume_50451397349/item3_record_check_50451957263.json":
        "339d5fe9260362d4a6b68111a7de42330c9a486af69f8bb9703bc18bc6cda532",
    "results/evaluation/operational_resume_50451397349/item4_report_only_50451957263.json":
        "dbeb0b7f652d8e04c0231a82d4fd8c7bb34ca66f50eaa08540d7e20b9bfe4faa",
    "results/evaluation/operational_resume_50451397349/item5_no_rederivation_50451957263.json":
        "8e23446585d468ab0603d1c00deb0bc166185b09c28def9dafbc5a063efb7bcf",
    "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json":
        "37811b104ded918096a185a1ff3a1113b3bd7d3838d3d528df3f326f3ecba505",
    "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json":
        "15df6daa8668fc7fb4db5e74afdc671f1cd9e9f9b2c7921db9479799511631ef",
    "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json":
        "018dc743d9c3735e13be9bf79dd71a496a577ee65b669dbc029b81ad45dbe895",
    "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json":
        "cdbd241db210866a97ac4a30bacd27145990a7536bdab48b8e59aa567e4a16e6",
    "results/evaluation/operational_resume_50451397349/test_shim_50451957263_post.json":
        "c364ac6354eb2f1286d96200c80524363270cd395a99662094311ab524079229",
    "results/evaluation/operational_resume_50451957263/verification_50456253190.json":
        "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911",
    "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md":
        "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc",
    "results/audit/evaluation/CYCLE_50450623167_GATE.json":
        "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6",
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


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_at(commit: str, rel: str) -> str | None:
    b = node_at(commit, rel)
    return sha_bytes(b) if b is not None else None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def rows(a: str, b: str) -> list[dict]:
    out = []
    for ln in git("diff", "--name-status", f"{a}..{b}").splitlines():
        if ln.strip():
            s, p = ln.split("\t", 1)
            out.append({"status": s[0], "path": p})
    return out


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    origin_head = git("rev-parse",
                      f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
    chk("snapshot_is_origin_team_branch_head", origin_head == SNAPSHOT,
        {"origin_head": origin_head, "snapshot": SNAPSHOT})
    parent = git("rev-parse", f"{SNAPSHOT}^").strip()
    chk("snapshot_parent_is_predecessor_snapshot_commit",
        parent == SNAP_PARENT
        and git("show", "-s", "--format=%s", SNAP_PARENT).strip()
        == f"evaluation cycle {CHAIN_PREV} repair 0",
        {"parent": parent,
         "parent_subject": git("show", "-s", "--format=%s", SNAP_PARENT).strip()})
    anc_base = subprocess.run(["git", "merge-base", "--is-ancestor", SNAP_BASE,
                               SNAP_PARENT], cwd=REPO).returncode == 0
    anc_chain = subprocess.run(["git", "merge-base", "--is-ancestor", CHAIN_BASE,
                                SNAP_BASE], cwd=REPO).returncode == 0
    chk("snapshot_chain_ancestry_and_base_snapshot",
        anc_base and anc_chain
        and sha_at(CHAIN_BASE,
                   "results/evaluation/operational_resume_50446207151/"
                   "verification_50448456158.json") is not None,
        {"snap_base": SNAP_BASE, "snap_base_is_ancestor_of_parent": anc_base,
         "chain_base": CHAIN_BASE, "chain_base_is_ancestor_of_base": anc_chain,
         "base_subject": git("show", "-s", "--format=%s", SNAP_BASE).strip(),
         "parent_of_base_subject": git("show", "-s", "--format=%s",
                                       f"{SNAP_BASE}^").strip()})

    net = rows(SNAP_BASE, SNAPSHOT)
    net_added = [r["path"] for r in net if r["status"] == "A"]
    net_mod = [r["path"] for r in net if r["status"] == "M"]
    net_del = [r["path"] for r in net if r["status"] == "D"]
    chk("snapshot_net_delta_70_add_2_state_twins_no_deletions",
        len(net) == 72 and len(net_added) == 70 and len(net_del) == 0
        and sorted(net_mod) == ["evaluation/state/evaluation.json",
                                "state/evaluation.json"],
        {"n_total": len(net), "n_added": len(net_added),
         "modified": sorted(net_mod), "deleted": net_del})
    layer_parent_base = rows(SNAP_BASE, SNAP_PARENT)
    layer_resume = rows(SNAP_PARENT, SNAPSHOT)
    chk("snapshot_layer_deltas",
        len(layer_parent_base) == 70
        and {s: sum(1 for r in layer_parent_base if r["status"] == s)
             for s in set(r["status"] for r in layer_parent_base)}
        == {"A": 68, "M": 2}
        and len(layer_resume) == 2
        and all(r["status"] == "A" for r in layer_resume)
        and sorted(r["path"] for r in layer_resume) == sorted([
            "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
            "results/evaluation/operational_resume_50451957263/verification_50456253190.json"]),
        {"layer_50451957263": {"n": len(layer_parent_base),
            "by_status": {s: sum(1 for r in layer_parent_base if r["status"] == s)
                          for s in sorted({r["status"] for r in layer_parent_base})}},
         "layer_50456253190": [f'{r["status"]}\t{r["path"]}' for r in layer_resume]})

    chain_delta = rows(CHAIN_BASE, SNAPSHOT)
    chain_del = [r["path"] for r in chain_delta if r["status"] == "D"]
    out_lane = [r["path"] for r in chain_delta
                if not any(r["path"].startswith(a) for a in ALLOW)]
    frozen_touch = [r["path"] for r in chain_delta
                    if r["path"].startswith("evaluation/frozen_bars/")]
    audit_writes = [r["path"] for r in chain_delta
                    if r["path"].startswith(("results/audit/", "reports/audit/"))]
    chk("chain_delta_only_inherited_audit_gate_out_of_lane_zero_deletions_zero_frozen_touch",
        not chain_del and out_lane == ["results/audit/evaluation/CYCLE_50450623167_GATE.json"]
        and not frozen_touch,
        {"chain_delta_n": len(chain_delta), "deleted": chain_del,
         "out_of_lane": out_lane, "frozen_touch": frozen_touch,
         "audit_scope_paths_added_by_chain": audit_writes,
         "audit_scope_disposition": "inherited producer-authored "
             "CYCLE_50450623167_GATE.json only; preserved byte-exact, never "
             "consumed as an independent gate, not touched by this run"})

    ver_rel = ("results/evaluation/operational_resume_50446207151/"
               "verification_50448456158.json")
    fin_rel = ("results/evaluation/operational_resume_50446207151/"
               "final_checks_50448456158.json")
    ver = json.loads(node_at(SNAPSHOT, ver_rel) or b"{}")
    fin = json.loads(node_at(SNAPSHOT, fin_rel) or b"{}")
    chk("last_completed_resume_battery_41_green_preserved",
        ver.get("all_pass") is True and ver.get("n_checks") == 41
        and ver.get("n_failed") == 0 and not ver.get("failed_checks")
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and fin.get("all_pass") is True and fin.get("n_checks") == 41
        and fin.get("n_failed") == 0 and not fin.get("failed_checks")
        and fin.get("serve_verdict_issued") is False
        and fin.get("owner_decision_required") is False
        and fin.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT",
        {"verification_all_pass": ver.get("all_pass"),
         "verification_n_checks": ver.get("n_checks"),
         "final_checks_all_pass": fin.get("all_pass"),
         "final_checks_n_checks": fin.get("n_checks")})

    # predecessor 50451957263 battery outputs preserved in snapshot
    prev_dir = PREV_OUT_REL
    tree = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    prev_files = sorted(p for p in tree if p.startswith(prev_dir + "/"))
    prev_bad = []
    for p in prev_files:
        if (sha_at(SNAPSHOT, p) != sha_at(SNAP_PARENT, p)
                or sha(REPO / p) != sha_at(SNAPSHOT, p)):
            prev_bad.append(p)
    chk("predecessor_50451957263_battery_preserved_byte_exact_in_snapshot",
        len(prev_files) >= 23 and not prev_bad
        and all(p in set(r["path"] for r in layer_parent_base) for p in prev_files),
        {"n_files": len(prev_files), "changed_vs_parent_or_worktree": prev_bad,
         "all_introduced_by_50451957263_layer": all(
             p in set(r["path"] for r in layer_parent_base) for p in prev_files),
         "key_status": {
             "frozen_pins": json.loads(node_at(SNAPSHOT, prev_dir + "/frozen_pins_50451957263.json") or b"{}").get("all_match"),
             "preserved_verification_all_pass": json.loads(node_at(SNAPSHOT, prev_dir + "/preserved_snapshot_verification_50451957263.json") or b"{}").get("all_pass"),
             "snapshot_claim_verification_status": json.loads(node_at(SNAPSHOT, prev_dir + "/snapshot_report_claim_verification_50451957263.json") or b"{}").get("status_counts"),
             "state_integrity_post": json.loads(node_at(SNAPSHOT, prev_dir + "/state_integrity_gate_50451957263_post.json") or b"{}").get("verdict"),
             "write_scope_post": json.loads(node_at(SNAPSHOT, prev_dir + "/write_scope_50451957263_post.json") or b"{}").get("verdict"),
         }})
    incomplete_prev = {
        "verification_50451957263_present": (prev_dir + "/verification_50451957263.json") in tree,
        "final_checks_50451957263_present": (prev_dir + "/final_checks_50451957263.json") in tree,
        "snapshot_analysis_50451957263_present": (prev_dir + "/snapshot_analysis_50451957263.json") in tree,
    }
    chk("predecessor_interrupted_battery_incompleteness_honestly_disclosed",
        not any(incomplete_prev.values()),
        {**incomplete_prev,
         "disposition": "INTERRUPTED_MID_BATTERY_DISCLOSED_NOT_REPAIRED_BY_OVERWRITE; "
             "the snapshot verification report/JSON added by run 50456253190 "
             "supplies the verification record without inventing missing files"})

    # snapshot's own added files present and byte-exact to pins
    snap_added = ["reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
                  "results/evaluation/operational_resume_50451957263/verification_50456253190.json"]
    chk("snapshot_verification_artifacts_present_byte_exact",
        all((REPO / p).is_file() and sha(REPO / p) == PINS[p]
            and sha_at(SNAPSHOT, p) == PINS[p] for p in snap_added),
        {p: {"present": (REPO / p).is_file(),
             "worktree_sha256": sha(REPO / p) if (REPO / p).is_file() else None,
             "snapshot_sha256": sha_at(SNAPSHOT, p),
             "expected": PINS[p]} for p in snap_added})

    pin_bad, pin_detail = [], {}
    for rel, exp in PINS.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        at_snap = sha_at(SNAPSHOT, rel)
        ok = cur == exp and at_snap == exp
        pin_detail[rel] = {"worktree_sha256": cur, "snapshot_sha256": at_snap,
                           "expected": exp, "ok": ok}
        if not ok:
            pin_bad.append(rel)
    chk("preserved_claim_artifacts_byte_identical_to_pins",
        not pin_bad, {"n_checked": len(PINS), "mismatch": pin_bad})

    rem_detail, rem_bad = {}, []
    for rel, exp in {**RESTORED, **POST_EDIT}.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        ok = cur == exp
        rem_detail[rel] = {"sha256": cur, "expected": exp, "ok": ok}
        if not ok:
            rem_bad.append(rel)
    prov_p = REPO / "results/evaluation/operational_resume_50445431646/rehomed/REHOMED_PROVENANCE_07cefada.json"
    chk("f3b_restored_and_rehomed_bytes_intact_no_deletion",
        not rem_bad and prov_p.is_file(),
        {"n_checked": len(rem_detail), "mismatch": rem_bad,
         "provenance_present": prov_p.is_file()})

    st = node_at(SNAPSHOT, "state/evaluation.json") or b""
    tw = node_at(SNAPSHOT, "evaluation/state/evaluation.json") or b""
    parent_st = node_at(SNAP_PARENT, "state/evaluation.json")
    base_st = node_at(SNAP_BASE, "state/evaluation.json") or b"{}"
    state = json.loads(st or b"{}")
    base_state = json.loads(base_st or b"{}")
    st_refs = list(state.get("evidence_refs") or [])
    base_refs = list(base_state.get("evidence_refs") or [])
    removed_keys = sorted(set(base_state) - set(state))
    removed_refs = sorted(set(base_refs) - set(st_refs))
    missing_in_tree = [r for r in st_refs if r not in tree]
    snap_refs_set = set(st_refs)
    inherited_absent = [p for p in snap_added if p not in snap_refs_set]
    chk("snapshot_state_twins_byte_identical_and_additive",
        st == tw and bool(st) and st == parent_st
        and not removed_keys and not removed_refs
        and len(st_refs) >= len(base_refs)
        and sha_bytes(st) == "efc2b795b140d396060f8364be62d0e8559d3798ffa3f8351e60863ad1d24f52"
        and len(state) == 372 and len(st_refs) == 2369
        and not missing_in_tree,
        {"state_sha256": sha_bytes(st), "twin_sha256": sha_bytes(tw),
         "twins_byte_identical": st == tw,
         "unchanged_between_parent_and_snapshot": st == parent_st,
         "keys": len(state), "evidence_refs": len(st_refs),
         "keys_removed_vs_base": removed_keys,
         "refs_removed_vs_base_n": len(removed_refs),
         "listed_refs_missing_from_snapshot_tree": missing_in_tree,
         "accepted_run_id": state.get("accepted_run_id"),
         "direction_version": state.get("direction_version"),
         "cycle_status": state.get("cycle_status")})

    chk("snapshot_added_files_absent_from_evidence_refs_disclosed_gap",
        inherited_absent == snap_added,
        {"snapshot_added": snap_added,
         "absent_from_evidence_refs": inherited_absent,
         "disposition": "additively referenced by this run in both state twins "
             "without editing any snapshot byte"})

    prior_post_missing = [
        "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
        "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json",
    ]
    prior_absent = [p for p in prior_post_missing if p in tree and p not in snap_refs_set]
    chk("prior_post_artifacts_absent_from_state_refs_disclosed",
        len(prior_absent) == 5,
        {"absent": prior_absent,
         "disposition": "inherited omission from predecessor snapshot; additive "
             "reference added by this run, prior bytes untouched"})

    gate_rel = "results/audit/evaluation/CYCLE_50450623167_GATE.json"
    chk("inherited_producer_authored_audit_gate_preserved_not_consumed",
        (REPO / gate_rel).is_file()
        and sha(REPO / gate_rel) == PINS[gate_rel]
        and sha_at(SNAPSHOT, gate_rel) == PINS[gate_rel],
        {"path": gate_rel, "sha256": sha(REPO / gate_rel) if (REPO / gate_rel).is_file() else None,
         "authored_by": "producer of run 50450623167 (audit skipped)",
         "is_independent_audit_gate": False,
         "edited_by_this_run": False, "consumed_as_gate": False})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-preserved-snapshot-verification/4",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAP_PARENT,
        "snapshot_base": SNAP_BASE,
        "chain_base_last_completed_battery": CHAIN_BASE,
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
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"all_pass": rec["all_pass"], "n_checks": rec["n_checks"],
                      "failed": failed, "path": str(p.relative_to(REPO))}, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
