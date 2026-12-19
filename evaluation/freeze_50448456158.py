#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50448456158.

Resumes the persisted snapshot of run 50446207151 (branch head
c723d99488496342dd8fc709d256074936e82db1, its parent
8b3c31421e67c048b8d2cd03653c7acba5af9f31 is the freeze-first commit authored
by run 50446207151, its base 07cefada359bcc2115a2731b3b5714502cf416c4 is the
persisted snapshot of run 50445431646).

Writes evaluation/OPERATIONAL_RESUME_50448456158_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50448456158_FREEZE_V1.json BEFORE any
claim-bearing execution of this run. No frozen artifact is edited by this
script; nothing is measured except hashes, git metadata and committed/prior
record inspection.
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
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/operational_resume_50441026324/verification_50442435628.json":
        "871de63e2d0af12288875bf3693a43ce4e2e83347b5b11b3b17d48765eb9e15a",
    "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json":
        "0496e1eb7ad2ed32787830865e8db7bbaa27f9096f271c4055853323fe24a83f",
    "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md":
        "2ef132052dacf1155d7967bcc6a6a0db84a7316e2a01d6b97d1ee2b1094e6a79",
    "evaluation/OPERATIONAL_RESUME_50442435628_HYPOTHESIS_V1.json":
        "f22ae3b97b5c4ef57450d47b8b6d6bf145e49d168243010e15ba83580b9169d7",
    "evaluation/OPERATIONAL_RESUME_50442435628_FREEZE_V1.json":
        "dfae1c23c71539ec4b4ce8770ec458b72afcc779c0adc3196143912ea70ce229",
    "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json":
        "64b2ff502b5bacf2cd4f7047e9b51c457bf5e326875b81bdce35256a683093a8",
    # immediately resumed snapshot deliverable (run 50446207151)
    "results/evaluation/operational_resume_50445431646/verification_50446207151.json":
        "4ad883ce06e8fb7718264e15cdc86149112813f4c84f0617d5983df9488317ae",
    "results/evaluation/operational_resume_50445431646/final_checks_50446207151.json":
        "685730e817bc4f94f4ae80659099ba87f0b437ae31a35eb89cb40f55e69c1699",
    "reports/evaluation/OPERATIONAL_RESUME_50445431646_AUDIT_READY.md":
        "15c04e82715446be542c477c46a523c17f29734f899458d9927bb91b72dada20",
    "evaluation/OPERATIONAL_RESUME_50446207151_HYPOTHESIS_V1.json":
        "3c417afef8bc6f22e942f20622501442035af1beffb2057afae18b2d44a6195f",
    "evaluation/OPERATIONAL_RESUME_50446207151_FREEZE_V1.json":
        "b921cff70bc85313e7cd77ab8ff30dcb77a86fc9cc7557b31b065ddb22d9f805",
    "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json":
        "fc16e069ee6392e6ccbba94be8835f2381c9ac59ccff05fea4f75008397e9b2e",
    "results/evaluation/operational_resume_50445431646/append_only_remediation_50446207151.json":
        "4a954b670690a375271394e679e78c90711146b97fcd3596b1d3ee18cb9df6d9",
    "reports/evaluation/APPEND_ONLY_FREEZE_VIOLATION_CORRECTION_50445431646_v68.md":
        "4fbc406de1a478173a71c3715988c9a201d4960fa529b88e6da0abad26a36c9f",
}

# The four restored canonical artifacts and four re-homed 07cefada post-edit
# streams, as remediated by the resumed snapshot's run 50446207151.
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

    restored = {}
    for rel, exp in RESTORED_TARGETS.items():
        p = REPO / rel
        obs = sha_file(p) if p.is_file() else None
        restored[rel] = {"present": p.is_file(), "observed_sha256": obs,
                         "expected_restored_sha256": exp, "match": obs == exp}
    rehomed = {}
    for rel, exp in REHOMED_TARGETS.items():
        p = REPO / rel
        obs = sha_file(p) if p.is_file() else None
        rehomed[rel] = {"present": p.is_file(), "observed_sha256": obs,
                        "expected_post_edit_sha256": exp, "match": obs == exp}

    delta_net_rows = rows_between(SNAP_BASE, SNAPSHOT)
    delta_parent_rows = rows_between(SNAP_PARENT, SNAPSHOT)
    delta_base_parent_rows = rows_between(SNAP_BASE, SNAP_PARENT)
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

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": now,
        "hypothesis": (
            "The persisted snapshot of run 50446207151 (branch head c723d994, "
            "parent 8b3c3142 its freeze-first commit, base 07cefada the "
            "persisted snapshot of run 50445431646) is VALID and audit-ready "
            "as delivered, with NO new producer defect. Run 50446207151 failed "
            "at audit job step 5 'Independent audit' (team job success all "
            "steps, audit step 5 failure annotation 'Process completed with "
            "exit code 1.' elapsed 16s, audit steps 6/7 skipped, integrate "
            "skipped, resilience success, no audit gate authored, no audit "
            "branch on origin); predecessor run 50445431646 has the same "
            "audit-step-5 pattern. The snapshot c723d994 is the work of a "
            "completed operational resume of run 50445431646: net delta "
            "07cefada..c723d994 is 78 wholly lane-scoped paths (72 added, 6 "
            "modified), 0 out-of-lane, 0 frozen-bar touches, 0 audit-scope "
            "writes; the 6 modified paths are the two frozen freeze-first "
            "records and the 40113448025 result/report restored to their "
            "pre-edit bytes (07cefada defect remediated F-3B restore+rehome) "
            "plus the two additive state twins. The 07cefada post-edit bytes "
            "remain preserved byte-exact under results/evaluation/"
            "operational_resume_50445431646/rehomed/ with provenance, nothing "
            "deleted. The prior operational-resume battery (run 50446207151) "
            "is 41/41 green and preserved byte-identical; state twins are "
            "byte-identical at ad3618fa (362 keys, 2242 evidence_refs, "
            "additive vs 07cefada with zero keys/refs removed) and include "
            "the operational_resume_50445431646 block. No F-3B remediation is "
            "required by this resume. This run will re-diagnose runs "
            "50446207151 and 50445431646 from fresh public-REST captures, "
            "verify the preserved snapshot deliverable without re-running any "
            "measurement, re-execute the unmodified v68 item-(2) precondition "
            "gate v2 to a NEW run-scoped path, independently re-verify the "
            "v68 item-(1) correction-of-record claims against the accepted "
            "product mount fe3e1030 and a fresh public commit-API capture for "
            "51d306c, check v68 items 3-5, and update both state twins "
            "additively."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of runs "
            "50446207151 (commit c723d994), 50442435628 (commit cd2c63d2), "
            "50441026324 (commit 206e3013) and 50439579123 (commit 52673305): "
            "public-REST orchestration diagnosis, byte-exact preservation of "
            "all valid prior work, frozen-pin verification, unmodified "
            "item-(2) gate re-execution to a new path, additive twin state "
            "update, no falsifier/benchmark re-run, no gate authored, posture "
            "flags false."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) runs 50446207151 and 50445431646 "
            "orchestration facts are recomputed from committed fresh "
            "public-REST captures (team all-steps success, audit step 5 "
            "failure exit 1, audit steps 6/7 skipped, integrate skipped, "
            "resilience success, no audit branch/gate); (b) snapshot delta "
            "07cefada..c723d994 is documented as 78 lane-scoped paths (72 A + "
            "6 M), 0 out-of-lane, 0 frozen-bar touches, 0 audit-scope writes, "
            "with layers 07cefada..8b3c3142 = 3 A freeze-first and "
            "8b3c3142..c723d994 = 69 A + 6 M; (c) prior operational-resume "
            "battery verification/final_checks for run 50446207151 is 41/41 "
            "green and byte-identical, prior report and all preserved prior "
            "deliverables byte-identical, and preserved-snapshot verification "
            "green; (d) the four restored canonical paths equal their expected "
            "pre-edit bytes and the four re-homed 07cefada post-edit byte "
            "streams are preserved byte-exact, nothing deleted; (e) frozen "
            "pins all match expected sha256 with zero mismatches; (f) v68 item "
            "(1) claims independently re-verified against accepted product "
            "mount fe3e1030 and fresh public commit API capture for 51d306c; "
            "(g) v68 item (2) unmodified v2 gate re-executed to "
            "results/evaluation/v68_item2_precondition_gate/50448456158_"
            "recheck.json returning NOT_YET_DISCRIMINATING (P1 true/P2 false/"
            "P3 false) with failed_controls empty; (h) workflow state "
            "predicate, lane write-scope predicate, state-integrity gate, "
            "state twins byte-identical and FULL nested evidence_refs all "
            "PASS; (i) state updated additively in both twins, posture flags "
            "false, accepted_run_id unchanged 40258497460, no serve verdict, "
            "no human gate; (j) report + final_checks pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no freeze-first record edited in place",
            "no claim-bearing artifact overwritten or deleted",
            "no F-3B remediation needed or authored for snapshot c723d994",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-run of the standing counter-authority falsification or any "
            "retrieval/counter-authority benchmark",
            "no re-derivation of closed v68 ordered items",
            "no conditional re-measure (v68 item 2 stays NOT_YET_DISCRIMINATING)",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
            "results/audit/** not written (no audit gate authored)",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST (unauthenticated) run metadata: run 50446207151 "
            "status completed, conclusion failure, head_sha "
            "6a944a602aa3a35d8ca535f4ec22ad1bac2e81c8, run_number 36886, "
            "created 2026-12-19T04:58:42Z; run 50445431646 status completed, "
            "conclusion failure, head_sha "
            "6a944a602aa3a35d8ca535f4ec22ad1bac2e81c8, run_number 36885, "
            "created 2026-12-19T04:50:06Z; the prior resume battery records "
            "team=success all steps, audit=failure at step 5 'Independent "
            "audit' annotation 'Process completed with exit code 1.', audit "
            "steps 6/7 skipped, integrate skipped, resilience success",
            "git metadata: HEAD c723d994 == origin/cycle/core/evaluation/"
            "50446207151/team; parent 8b3c3142 == freeze-first commit of run "
            "50446207151; base 07cefada is the persisted snapshot of run "
            "50445431646; net delta 07cefada..c723d994 = 78 lane-scoped paths "
            "(72 A, 6 M), 0 out-of-lane, 0 frozen-bar touches, 0 audit-scope "
            "writes; layer 07cefada..8b3c3142 = 3 A freeze-first; layer "
            "8b3c3142..c723d994 = 69 A + 6 M",
            "state twins at c723d994: sha256 "
            "ad3618fa1babd4a5432056ef561dc3c994b98c492271e85833f700910fa544a2, "
            "362 keys, 2242 evidence_refs, byte-identical; additive vs base "
            "07cefada (357 keys, 2171 refs, sha 02832b68) with 5 keys added, "
            "71 refs added, 0 keys/refs removed; operational_resume_50445431646 "
            "block present",
            "prior snapshot deliverable from run 50446207151 preserved: "
            "verification_50446207151.json / final_checks_50446207151.json "
            "41/41 green, report OPERATIONAL_RESUME_50445431646_AUDIT_READY.md "
            "sha 15c04e82; state twin sha ad3618fa",
            "prior F-3B remediation verified in worktree: four canonical paths "
            "restored to pre-edit bytes (992d717b, 446cf7ce, ed221c9c, "
            "3db627ed) and four 07cefada post-edit streams preserved byte-exact "
            "in results/evaluation/operational_resume_50445431646/rehomed/ "
            "(15198f33, 211d2e67, 442aba5d, 25680853), nothing deleted",
            "accepted product mount read-only: /tmp/lex_accepted/product HEAD "
            "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3 == origin/lab/product",
            "model health at freeze: 4 healthy free models, resolved "
            "opencode/mimo-v2.6-flash-free, using_fallback=true, "
            "last_checked_at 2026-12-19T05:04:02Z, run 50446670879",
            "current operational-resume run 50448456158 at freeze: status "
            "in_progress (public REST), head_sha "
            "af930c251bb09598988dbd3f6fcec7cf2a11829d, run_number 36889, "
            "created 2026-12-19T05:22:16Z",
        ],
    }
    frz = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "frozen_at_utc": now,
        "frozen_before_claim_bearing_execution": True,
        "snapshot_commit": SNAPSHOT,
        "snapshot_commit_short_parent": SNAP_PARENT,
        "snapshot_parent_actual": snap_parent_actual,
        "snapshot_resumed_base_commit": SNAP_BASE,
        "snapshot_origin_ref_head_equals_local": origin_team == SNAPSHOT,
        "snapshot_delta_base": SNAP_BASE,
        "snapshot_delta_path_count": len(delta_net_rows),
        "snapshot_delta_paths": [f'{r["status"]}\t{r["path"]}'
                                 for r in delta_net_rows],
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "snapshot_delta_frozen_bar_touch_paths": frozen_touch,
        "snapshot_delta_audit_scope_write_paths": audit_write,
        "snapshot_commit_layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} ({RESUMED} freeze-first)":
                [f'{r["status"]}\t{r["path"]}' for r in delta_base_parent_rows],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} ({RESUMED} resume)":
                [f'{r["status"]}\t{r["path"]}' for r in delta_parent_rows],
        },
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
            "prior_resume_block_present": (
                f"operational_resume_{CHAIN_PREV}" in state),
        },
        "pins": pins,
        "pins_all_match": all(v["match"] for v in pins.values()),
        "prior_remediation_state": {
            "restored_canonical": restored,
            "rehomed_post_edit": rehomed,
            "all_restored_match_expected": all(
                v["match"] for v in restored.values()),
            "all_rehomed_match_expected": all(
                v["match"] for v in rehomed.values()),
            "provenance_present": (
                REPO / "results/evaluation/operational_resume_50445431646/"
                       "rehomed/REHOMED_PROVENANCE_07cefada.json").is_file(),
            "remediation_required_by_this_run": False,
        },
        "remediation_targets": {},
        "remediation_plan": (
            "No remediation required: snapshot c723d994 has no freeze-"
            "integrity or append-only violation; prior restored/rehomed work "
            "is verified and preserved byte-exact."),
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
        "origin_team_equals_snapshot": frz["snapshot_origin_ref_head_equals_local"],
        "parent_matches": snap_parent_actual == SNAP_PARENT,
        "prior_restored_ok": frz["prior_remediation_state"][
            "all_restored_match_expected"],
        "prior_rehomed_ok": frz["prior_remediation_state"][
            "all_rehomed_match_expected"],
        "pre_state": frz["pre_resume_snapshot_state"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
