#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50457330560.

Resumes the persisted producer snapshot of run 50456253190 (branch head
4d6fea8c500f4418f99b9cb3ca6d1a849df28df1, its parent
0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a is the persisted snapshot of run
50451957263, whose parent fbcb50973e0ed053097f969012f835a7f1a3b725 is the
persisted snapshot of run 50451397349 and the base of the current cumulative
delta; the last completed operational-resume battery of this chain is run
50448456158 at ad18aed3e26ce05ca8055cabec79c96517976fc2).

Writes evaluation/OPERATIONAL_RESUME_50457330560_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50457330560_FREEZE_V1.json BEFORE any
claim-bearing verification of this run. The public-REST orchestration capture
and diagnosis for runs 50456253190 / 50451957263 ran BEFORE this freeze and
are disclosed as pre-freeze read-only diagnostic observations; they are
orchestration facts, not product or benchmark measurements. No frozen
artifact is edited by this script.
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

PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py":
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json":
        "2df1311679196709c44fa9421af6480bce032e7692c8b446f53e816ae65362fb",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json":
        "775e7623bdbd54ea64dea79d16e96378d85830ba5fe915f5ade84dbd322431b6",
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json":
        "c82387766e4ab08c007fb4139f05639591b9b4bc036e2ecc47c7d599884eb668",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json":
        "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f",
    # last completed operational-resume battery of this chain (run 50448456158)
    "results/evaluation/operational_resume_50446207151/verification_50448456158.json":
        "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10",
    "results/evaluation/operational_resume_50446207151/final_checks_50448456158.json":
        "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c",
    "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md":
        "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b",
    "evaluation/OPERATIONAL_RESUME_50448456158_HYPOTHESIS_V1.json":
        "10351c3c2097feebc43517ad8d24397afbe22d65250c872da69f62fb56e00b5e",
    "evaluation/OPERATIONAL_RESUME_50448456158_FREEZE_V1.json":
        "d443ff018f42e83d0c631de107e61e26933ed3ae23f7f19bfd8f7f930f0c9c28",
    "results/evaluation/v68_item2_precondition_gate/50448456158_recheck.json":
        "d9bb1d1fe05c63460ed4a95d4820f3fa449ccaec63460ea1b498e7064301d640",
    # predecessor operational-resume freeze pair + gate recheck (run 50451957263)
    "evaluation/OPERATIONAL_RESUME_50451957263_HYPOTHESIS_V1.json":
        "f53e7877efb95d6d8ae08738353f96d3befbf13835cebc11e4243d064f7087b1",
    "evaluation/OPERATIONAL_RESUME_50451957263_FREEZE_V1.json":
        "516ecc3a79728df50a6bb26cb1ae2f6fb2d6d9e19f25c3aa11bf4221e4bb95a0",
    "results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json":
        "db409c6cf24f57507cb01fbbb60fec3587abd3b9bacf9ca7c7f0b7d124d9aa86",
    # predecessor battery artifacts preserved in the resumed snapshot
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
    # snapshot artifacts added by the resumed producer run 50456253190
    "results/evaluation/operational_resume_50451957263/verification_50456253190.json":
        "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911",
    "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md":
        "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc",
    # inherited producer-authored audit-namespace artifact (preserved byte-exact)
    "results/audit/evaluation/CYCLE_50450623167_GATE.json":
        "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6",
}

# F-3B remediation of the 07cefada append-only violation, performed by the
# resumed chain's run 50446207151 and preserved byte-exact ever since.
RESTORED_TARGETS = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}
REHOMED_TARGETS = {
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1_post_edit_07cefada.json":
        "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1_post_edit_07cefada.json":
        "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    "results/evaluation/operational_resume_50445431646/rehomed/40113448025_post_edit_07cefada.json":
        "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    "results/evaluation/operational_resume_50445431646/rehomed/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025_post_edit_07cefada.md":
        "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
}

SNAPSHOT_OBSERVED = [
    "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
    "results/evaluation/operational_resume_50451957263/verification_50456253190.json",
]

ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True).stdout


def rows_between(a: str, b: str) -> list[dict]:
    out = []
    for ln in git("diff", "--name-status", f"{a}..{b}").splitlines():
        if ln.strip():
            parts = ln.split("\t")
            out.append({"status": parts[0], "path": parts[1]})
    return out


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    pins = {}
    for rel, exp in PINS.items():
        p = REPO / rel
        obs = sha_file(p) if p.is_file() else None
        pins[rel] = {"sha256": obs, "present": p.is_file(),
                     "expected": exp, "match": obs == exp}

    restored, rehomed = {}, {}
    for rel, exp in RESTORED_TARGETS.items():
        p = REPO / rel
        obs = sha_file(p) if p.is_file() else None
        restored[rel] = {"present": p.is_file(), "observed_sha256": obs,
                         "expected_restored_sha256": exp, "match": obs == exp}
    for rel, exp in REHOMED_TARGETS.items():
        p = REPO / rel
        obs = sha_file(p) if p.is_file() else None
        rehomed[rel] = {"present": p.is_file(), "observed_sha256": obs,
                        "expected_post_edit_sha256": exp, "match": obs == exp}

    observed = {}
    for rel in SNAPSHOT_OBSERVED:
        p = REPO / rel
        observed[rel] = {"present": p.is_file(),
                         "sha256": sha_file(p) if p.is_file() else None}

    delta_net_rows = rows_between(SNAP_BASE, SNAPSHOT)
    delta_parent_rows = rows_between(SNAP_PARENT, SNAPSHOT)
    delta_base_parent_rows = rows_between(SNAP_BASE, SNAP_PARENT)
    delta_chain_rows = rows_between(CHAIN_BASE, SNAPSHOT)
    out_of_lane = [r["path"] for r in delta_net_rows
                   if not any(r["path"].startswith(a) for a in ALLOW)]
    frozen_touch = [r["path"] for r in delta_net_rows
                    if r["path"].startswith("evaluation/frozen_bars/")]
    audit_write = [r["path"] for r in delta_net_rows
                   if r["path"].startswith(("results/audit/", "reports/audit/"))]

    state_raw = git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
    twin_raw = git_bytes("show", f"{SNAPSHOT}:evaluation/state/evaluation.json")
    base_state_raw = git_bytes("show", f"{SNAP_BASE}:state/evaluation.json")
    state = json.loads(state_raw)
    base_state = json.loads(base_state_raw)
    snap_refs = list(state.get("evidence_refs") or [])
    base_refs = list(base_state.get("evidence_refs") or [])
    removed_keys = [k for k in base_state if k not in state]
    added_keys = [k for k in state if k not in base_state]
    removed_refs = sorted(set(base_refs) - set(snap_refs))
    added_refs = [r for r in snap_refs if r not in set(base_refs)]
    origin_team = git("rev-parse",
                      f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
    snap_parent_actual = git("rev-parse", f"{SNAPSHOT}^").strip()
    tree_at_snap = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    snap_added_unreferenced = [r for r in SNAPSHOT_OBSERVED
                               if r in tree_at_snap
                               and r not in set(snap_refs)]
    prior_post_missing_refs = [
        "results/evaluation/operational_resume_50451397349/"
        "nested_evidence_refs_50451397349_post.json",
        "results/evaluation/operational_resume_50451397349/"
        "state_integrity_gate_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/"
        "state_update_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/"
        "state_validation_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/"
        "write_scope_50451957263_post.json",
    ]
    prior_missing_in_refs = [r for r in prior_post_missing_refs
                             if r in tree_at_snap and r not in set(snap_refs)]
    missing_refs_in_tree = [r for r in snap_refs if r not in tree_at_snap]

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": now,
        "hypothesis": (
            "The persisted producer snapshot of run 50456253190 (branch head "
            "4d6fea8c, parent 0e28d8f2 the persisted snapshot of run 50451957263, "
            "base fbcb5097 the persisted snapshot of run 50451397349 and the "
            "start of this cumulative delta) is a VALID, PRESERVABLE producer "
            "deliverable that this resume must NOT restart. Run 50456253190 "
            "failed at audit job step 5 'Independent audit' (team job success on "
            "every step including 'Persist team snapshot', audit step 5 failure "
            "annotation 'Process completed with exit code 1.' elapsed 16s, audit "
            "steps 6/7 skipped, integrate skipped, resilience success, no audit "
            "gate authored, no audit branch on origin). Its predecessor run "
            "50451957263 failed DIFFERENTLY and EARLIER: team step 6 'Run lane "
            "cycle' failed after the snapshot was already persisted, with "
            "annotations including 'Process completed with exit code 78.' and "
            "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2337' as well as "
            "'Process completed with exit code 1.'; steps 7/9 skipped, audit and "
            "integrate skipped, resilience success. Run 50451957263's snapshot "
            "0e28d8f2 is therefore an interrupted mid-battery snapshot: it "
            "lacks its own finalize/verification/final_checks/snapshot_analysis "
            "outputs and its committed contract test references outputs that "
            "were never produced. Run 50456253190 added exactly two in-lane "
            "files (a verification report + JSON record) to 0e28d8f2, but did "
            "NOT update state; its report also misstates snapshot numbers (48 "
            "files vs actual 70; 2281 refs vs actual 2369) and gives a wrong "
            "full sha256 for commit 0e28d8f2, and its qualifier 'state was "
            "already correct/audit-ready' omits that the two new files it "
            "delivered are absent from state.evidence_refs. This run will "
            "re-diagnose both runs from fresh public-REST captures, verify the "
            "snapshot's bytes/preservation WITHOUT re-running any measurement, "
            "verify every claim of the snapshot report and JSON record against "
            "committed bytes and publish corrections (never editing the "
            "snapshot report), re-execute the unmodified v68 item-(2) "
            "precondition gate v2 to a NEW run-scoped path, re-hash every frozen "
            "pin, check v68 items 3-5, and update both state twins additively "
            "so the inherited two files and this run's artifacts are referenced "
            "without mutating any prior bytes."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of runs "
            "50448456158 (ad18aed3, 41/41 green), 50446207151, 50442435628 and "
            "50441026324, plus the preserved interrupted battery artifacts of "
            "run 50451957263 and the verification record of run 50456253190: "
            "public-REST orchestration diagnosis, byte-exact preservation of all "
            "valid prior work, frozen-pin verification, unmodified item-(2) gate "
            "re-execution to a new path, additive twin state update, no "
            "falsifier/benchmark re-run, no gate authored, posture flags false."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) runs 50456253190 and 50451957263 "
            "orchestration facts are recomputed from fresh committed public-REST "
            "captures (50456253190: team all-step success, audit step 5 failure "
            "exit 1, steps 6/7 skipped, integrate skipped, resilience success, "
            "no audit branch/gate; 50451957263: team 'Run lane cycle' failure "
            "with exit 78/quantum-expiry plus exit 1 annotations, audit and "
            "integrate skipped, resilience success); (b) snapshot delta "
            "fbcb5097..4d6fea8c is documented as 72 paths (70 A + 2 M = the "
            "state twins), 0 deletions, 0 out-of-lane, 0 frozen-bar touches, "
            "with layers fbcb5097..0e28d8f2 = 70 (68 A + 2 M) and "
            "0e28d8f2..4d6fea8c = 2 A; (c) the snapshot is preserved byte-exact "
            "in the worktree, prior completed battery 50448456158 remains 41/41 "
            "green, F-3B restored/rehomed bytes remain exact, and the inherited "
            "producer-authored audit gate remains byte-exact and untagged-as-"
            "independent; (d) frozen pins all match expected sha256; (e) every "
            "claim of reports/evaluation/OPERATIONAL_RESUME_50451957263_"
            "VERIFICATION_50456253190.md and its JSON record is verified against "
            "committed bytes, with errors (48->70 files, 2281->2369 refs, "
            "wrong snapshot commit tail, exit-1-only nuance, state refs gap) "
            "published as corrections and the report left unedited; (f) the "
            "interrupted predecessor battery's missing outputs and red "
            "committed contract test are disclosed honestly as inherited "
            "negative results; (g) v68 item (2) unmodified v2 gate re-executed "
            "to results/evaluation/v68_item2_precondition_gate/"
            "50457330560_recheck.json returning NOT_YET_DISCRIMINATING (P1 "
            "true / P2 false / P3 false) with failed_controls empty; (h) v68 "
            "item (1) record preserved (not re-derived), item (3) record "
            "byte-stable, item (4) NOT_TRIGGERED unless quoted, item (5) no "
            "re-derivation; (i) workflow state predicate, lane write-scope "
            "predicate, state-integrity gate, byte-identical state twins and "
            "FULL nested evidence_refs resolution all PASS; (j) state updated "
            "additively in both twins to include the two inherited files and "
            "this run's artifacts, posture flags false, accepted_run_id "
            "unchanged 40258497460, no serve verdict, no human gate; "
            "(k) report + final_checks pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no freeze-first record edited in place",
            "no claim-bearing artifact overwritten or deleted",
            "the snapshot verification report and JSON of run 50456253190 are "
            "preserved byte-exact and corrected only in this run's own records",
            "no producer-authored audit gate written by this run "
            "(results/audit/** and reports/audit/** are never written here)",
            "the inherited producer-authored CYCLE_50450623167_GATE.json is "
            "preserved byte-exact and tagged NOT-INDEPENDENT, never edited or "
            "removed",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-run of the standing counter-authority falsification or any "
            "retrieval/counter-authority benchmark",
            "no re-derivation of closed v68 ordered items",
            "no conditional re-measure (v68 item 2 stays NOT_YET_DISCRIMINATING)",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "ordering: evaluation/orchestration_capture_50457330560.py ran "
            "BEFORE this freeze; it is a read-only public-REST + git capture "
            "and diagnosis of orchestration facts, not a product/benchmark "
            "measurement",
            "public GitHub REST (unauthenticated) run metadata: run 50456253190 "
            "'Core evaluation dirV68 repair0' status completed, conclusion "
            "failure, run_number 36897, head_sha 1f8977d5df05cf506466e527cdb8fcf173fbcbce, "
            "created 2026-12-19T06:47:37Z, updated 2026-12-19T06:59:55Z "
            "(observed 07:00:13Z in run metadata); 4 jobs: team success, audit "
            "failure, resilience success, integrate skipped",
            "run 50456253190 audit job 155688417718 step 5 'Independent audit' "
            "failure 2026-12-19T06:59:37Z..06:59:53Z (16s), steps 6/7 skipped, "
            "annotation 'Process completed with exit code 1.'; job logs HTTP 403",
            "run 50451957263 team job 155671895450 step 6 'Run lane cycle' "
            "failure 06:02:15Z..06:47:20Z; annotations include exit 78, "
            "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2337', quantum warning, "
            "and 'Process completed with exit code 1.'; steps 7 and 9 skipped; "
            "audit and integrate skipped; resilience success",
            "git: HEAD 4d6fea8c == origin/cycle/core/evaluation/50456253190/team; "
            "parent 0e28d8f2 == snapshot of 50451957263; base fbcb5097 == "
            "snapshot of 50451397349; net delta fbcb5097..4d6fea8c = 72 paths "
            "(70 A + 2 M state twins), 0 out-of-lane, 0 frozen-bar touches; "
            "layer fbcb5097..0e28d8f2 = 70 (68 A + 2 M), layer "
            "0e28d8f2..4d6fea8c = 2 A",
            "job-log BODIES for all four jobs of both runs return HTTP 403 "
            "'Must have admin rights to Repository.' and were NOT read; no "
            "in-step log line is claimed anywhere in this cycle",
            "state twins at 4d6fea8c are byte-identical at efc2b795..., 372 "
            "keys, 2369 evidence_refs; accepted_run_id 40258497460; snapshot's "
            "two added files are NOT in evidence_refs; 5 predecessor post "
            "artifacts are also NOT in evidence_refs; all 2369 listed refs "
            "resolve inside the snapshot tree",
            "accepted product mount read-only: /tmp/lex_accepted/product "
            "present; model health at freeze: healthy=true, 4 healthy free "
            "models, resolved opencode/mimo-v2.6-flash-free, using_fallback=true, "
            "last_checked_at 2026-12-19T06:44:38Z, last_checked_run_id "
            "50455934019",
        ],
    }
    frz = {
        "schema": "lex-evaluation-operational-resume-freeze/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "frozen_at_utc": now,
        "frozen_before_claim_bearing_verification": True,
        "snapshot_commit": SNAPSHOT,
        "snapshot_commit_short_parent": SNAP_PARENT,
        "snapshot_parent_actual": snap_parent_actual,
        "snapshot_resumed_base_commit": SNAP_BASE,
        "chain_base_last_completed_battery_commit": CHAIN_BASE,
        "snapshot_origin_ref_head_equals_local": origin_team == SNAPSHOT,
        "snapshot_delta_base": SNAP_BASE,
        "snapshot_delta_path_count": len(delta_net_rows),
        "snapshot_delta_paths": [f'{r["status"]}\t{r["path"]}'
                                 for r in delta_net_rows],
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "snapshot_delta_frozen_bar_touch_paths": frozen_touch,
        "snapshot_delta_audit_scope_write_paths": audit_write,
        "snapshot_commit_layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} ({CHAIN_PREV} producer)":
                [f'{r["status"]}\t{r["path"]}'
                 for r in delta_base_parent_rows],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} ({RESUMED} producer)":
                [f'{r["status"]}\t{r["path"]}' for r in delta_parent_rows],
        },
        "chain_base_delta_summary": {
            "base": CHAIN_BASE,
            "scope": "last completed operational-resume battery (50448456158) to snapshot",
            "path_count": len(delta_chain_rows),
            "by_status": {s: sum(1 for r in delta_chain_rows if r["status"] == s)
                          for s in sorted({r["status"]
                                           for r in delta_chain_rows})},
            "deleted": [r["path"] for r in delta_chain_rows
                        if r["status"].startswith("D")],
        },
        "inherited_committed_audit_scope_paths": [
            "results/audit/evaluation/CYCLE_50450623167_GATE.json"
        ],
        "inherited_audit_scope_paths_disposition": (
            "PRESERVED byte-exact, never edited or deleted; authored by the "
            "producer of run 50450623167 whose independent audit was SKIPPED, "
            "therefore it is NOT an independent audit gate and must never be "
            "consumed as one; this run writes no path under results/audit/ or "
            "reports/audit/"),
        "pre_resume_snapshot_state": {
            "keys": len(state),
            "evidence_refs_len": len(snap_refs),
            "evidence_refs_n": state.get("evidence_refs_n"),
            "state_sha256": hashlib.sha256(state_raw).hexdigest(),
            "twin_sha256": hashlib.sha256(twin_raw).hexdigest(),
            "twins_byte_identical": state_raw == twin_raw,
            "base_state_sha256": hashlib.sha256(base_state_raw).hexdigest(),
            "base_keys": len(base_state),
            "base_evidence_refs_len": len(base_refs),
            "keys_added_vs_base": added_keys,
            "refs_added_vs_base": len(added_refs),
            "keys_removed_vs_base": removed_keys,
            "refs_removed_vs_base": removed_refs,
            "additive_vs_base": (not removed_keys and not removed_refs
                                 and len(snap_refs) >= len(base_refs)),
            "state_unchanged_between_parent_and_snapshot": (
                git_bytes("show", f"{SNAP_PARENT}:state/evaluation.json")
                == state_raw),
            "listed_refs_missing_from_snapshot_tree": missing_refs_in_tree,
            "snapshot_added_files_absent_from_evidence_refs":
                snap_added_unreferenced,
            "inherited_prior_post_artifacts_absent_from_evidence_refs":
                prior_missing_in_refs,
            "prior_resume_block_present":
                f"operational_resume_50451397349" in state,
            "last_completed_battery_block_present":
                "operational_resume_50446207151" in state,
        },
        "pins": pins,
        "pins_all_match": all(v["match"] for v in pins.values()),
        "snapshot_observed_artifacts": observed,
        "prior_remediation_state": {
            "restored_canonical": restored,
            "rehomed_post_edit": rehomed,
            "all_restored_match_expected": all(
                v["match"] for v in restored.values()),
            "all_rehomed_match_expected": all(
                v["match"] for v in rehomed.values()),
            "provenance_present": (
                REPO / "results/evaluation/operational_resume_45431646"
                       ).exists() and False or (
                REPO / "results/evaluation/operational_resume_50445431646/"
                       "rehomed/REHOMED_PROVENANCE_07cefada.json").is_file(),
            "remediation_required_by_this_run": False,
        },
        "remediation_targets": {},
        "remediation_plan": (
            "No F-3B remediation required: no freeze-integrity or append-only "
            "violation exists in snapshots 0e28d8f2 or 4d6fea8c. The defects "
            "found are (1) incorrect quantitative/hash claims in the resumed "
            "snapshot's verification report and JSON record, (2) state "
            "evidence_refs omission of the snapshot's own two added files and "
            "five inherited predecessor post artifacts, and (3) an interrupted "
            "predecessor operational-resume battery whose committed contract "
            "test references never-produced outputs. All are disclosed and "
            "corrected in this run's own records; no snapshot byte is edited."),
        "inherited_predecessor_battery_completeness": {
            "run_id": CHAIN_PREV,
            "snapshot_commit": SNAP_PARENT,
            "finalize_present": (
                REPO / "evaluation/finalize_verification_50451957263.py").is_file(),
            "verification_50451957263_present": (
                REPO / "results/evaluation/operational_resume_50451397349/"
                       "verification_50451957263.json").is_file(),
            "final_checks_50451957263_present": (
                REPO / "results/evaluation/operational_resume_50451397349/"
                       "final_checks_50451957263.json").is_file(),
            "snapshot_analysis_50451957263_present": (
                REPO / "results/evaluation/operational_resume_50451397349/"
                       "snapshot_analysis_50451957263.json").is_file(),
            "disposition": "INTERRUPTED_MID_BATTERY_DISCLOSED_NOT_REPAIRED_BY_OVERWRITE",
        },
        "frozen_artifact_edit": False,
        "frozen_bar_edit": False,
    }
    hpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    fpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    hpath.write_text(json.dumps(hyp, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    frz["hypothesis_sha256"] = sha_file(hpath)
    fpath.write_text(json.dumps(frz, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(json.dumps({
        "hypothesis": str(hpath.relative_to(REPO)),
        "hypothesis_sha256": sha_file(hpath),
        "freeze": str(fpath.relative_to(REPO)),
        "freeze_sha256": sha_file(fpath),
        "pins_all_match": frz["pins_all_match"],
        "pins_mismatches": [r for r, v in pins.items() if not v["match"]],
        "snapshot_delta_path_count": len(delta_net_rows),
        "delta_by_status": {s: sum(1 for r in delta_net_rows
                                   if r["status"] == s)
                            for s in sorted({r["status"]
                                             for r in delta_net_rows})},
        "out_of_lane": out_of_lane,
        "frozen_touch": frozen_touch,
        "audit_write": audit_write,
        "layers": {k: len(v) for k, v in frz["snapshot_commit_layer_deltas"].items()},
        "origin_team_equals_snapshot": frz["snapshot_origin_ref_head_equals_local"],
        "parent_matches": snap_parent_actual == SNAP_PARENT,
        "prior_restored_ok": frz["prior_remediation_state"][
            "all_restored_match_expected"],
        "prior_rehomed_ok": frz["prior_remediation_state"][
            "all_rehomed_match_expected"],
        "pre_state": {k: v for k, v in frz["pre_resume_snapshot_state"].items()
                      if k not in ("keys_added_vs_base",)},
        "keys_added_vs_base": len(frz["pre_resume_snapshot_state"][
            "keys_added_vs_base"]),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
