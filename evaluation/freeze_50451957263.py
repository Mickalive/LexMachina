#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50451957263.

Resumes the persisted producer snapshot of run 50451397349 (branch head
fbcb50973e0ed053097f969012f835a7f1a3b725, its parent
01043c6fe6f9e5e2de5e24f1612bd09af5e4b751 is the persisted snapshot of run
50450623167, whose parent ad18aed3e26ce05ca8055cabec79c96517976fc2 is the
last completed operational-resume battery of this chain).

Writes evaluation/OPERATIONAL_RESUME_50451957263_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50451957263_FREEZE_V1.json BEFORE any
claim-bearing verification of this run. The public-REST orchestration capture
and diagnosis for runs 50451397349 / 50450623167 ran BEFORE this freeze and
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
RUN = "50451957263"
RESUMED = "50451397349"
CHAIN_PREV = "50450623167"
SNAPSHOT = "fbcb50973e0ed053097f969012f835a7f1a3b725"
SNAP_PARENT = "01043c6fe6f9e5e2de5e24f1612bd09af5e4b751"
SNAP_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"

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

# Snapshot artifacts newly added by the two producer runs this resume inherits.
# Observed-only: no pre-existing expected value exists for a first observation.
SNAPSHOT_OBSERVED = [
    "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md",
    "results/audit/evaluation/CYCLE_50450623167_GATE.json",
    "results/evaluation/retrieval_counter_authority_benchmark/test_resume_50450128029.json",
    "results/evaluation/retrieval_counter_authority_benchmark/test_resume_50450128029_leg1_served_baseline.json",
    "results/evaluation/retrieval_counter_authority_benchmark/test_resume_50450128029_leg2_hostile_geometry.json",
    "results/evaluation/retrieval_counter_authority_benchmark/test_resume_50450128029_leg3_blanked_evidence.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_resume_50450128029.md",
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

    # The inherited out-of-scope path must be named precisely: it is committed in
    # the resumed snapshot, so it does NOT appear in `git status` for this run
    # (the workflow predicate reads git status, not history).
    inherited_audit_paths = [p for p in audit_write]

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
            "The persisted producer snapshot of run 50451397349 (branch head "
            "fbcb5097, parent 01043c6f the persisted snapshot of run "
            "50450623167, base ad18aed3 the last completed operational-resume "
            "battery of this chain) is a VALID, PRESERVABLE producer deliverable "
            "that this resume must NOT restart. Run 50451397349 failed at audit "
            "job step 5 'Independent audit' (team job success on every step, "
            "audit step 5 failure annotation 'Process completed with exit code "
            "1.' elapsed 17s, audit steps 6/7 skipped, integrate skipped, "
            "resilience success, no audit gate authored, no audit branch on "
            "origin); its predecessor run 50450623167 failed EARLIER and "
            "DIFFERENTLY: team step 'Enforce lane write scope' failed with "
            "annotation 'lane crossed protected scope:' + 'Process completed "
            "with exit code 3.', the audit job was skipped entirely, and the "
            "single rejected path is results/audit/evaluation/"
            "CYCLE_50450623167_GATE.json - a file in the AUDITOR-owned "
            "namespace authored by the producer, i.e. a self-authored audit "
            "gate for a run whose independent audit never ran. The resumed "
            "snapshot therefore INHERITS one committed out-of-scope path "
            "(proven as a set relation, not by matching counts) which is "
            "preserved, never deleted, and must be disclosed as "
            "PRODUCER-AUTHORED / NOT-INDEPENDENT in a named correction note. "
            "The snapshot's own delta 01043c6f..fbcb5097 is a single in-scope "
            "path (reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md) whose "
            "claims this run verifies rather than assumes. This run will "
            "re-diagnose both runs from fresh public-REST captures, verify the "
            "snapshot's report claims against committed artifacts, re-execute "
            "the unmodified v68 item-(2) precondition gate v2 to a NEW "
            "run-scoped path, independently re-verify the v68 item-(1) "
            "correction-of-record claims, check v68 items 3-5, re-hash every "
            "frozen pin, and update both state twins additively."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of runs "
            "50448456158 (ad18aed3), 50446207151 (c723d994), 50442435628 "
            "(cd2c63d2) and 50441026324 (206e3013): public-REST orchestration "
            "diagnosis, byte-exact preservation of all valid prior work, "
            "frozen-pin verification, unmodified item-(2) gate re-execution to "
            "a new path, additive twin state update, no falsifier/benchmark "
            "re-run, no gate authored, posture flags false."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) runs 50451397349 and 50450623167 "
            "orchestration facts are recomputed from committed fresh "
            "public-REST captures (50451397349: team all-steps success, audit "
            "step 5 failure exit 1, steps 6/7 skipped, integrate skipped, "
            "resilience success, no audit branch/gate; 50450623167: team step "
            "9 write-scope failure exit 3 with the single rejected path "
            "results/audit/evaluation/CYCLE_50450623167_GATE.json, audit "
            "skipped, integrate skipped); (b) snapshot delta ad18aed3..fbcb5097 "
            "is documented as 7 added paths with exactly 1 out-of-lane path "
            "(the inherited producer-authored audit gate), 0 frozen-bar touches, "
            "and layers ad18aed3..01043c6f = 6 A / 01043c6f..fbcb5097 = 1 A; "
            "(c) the last completed operational-resume battery (50448456158) is "
            "preserved byte-identical and green, and every prior deliverable in "
            "the snapshot is byte-identical to its frozen value; (d) the F-3B "
            "restored canonical paths and re-homed post-edit streams remain "
            "byte-exact, nothing deleted; (e) frozen pins all match expected "
            "sha256 with zero mismatches; (f) the snapshot report's numeric "
            "claims are verified against the committed artifacts they cite "
            "(68.json gate counts, vacuous packet, P1/P2/P3) and every "
            "unreproducible claim is published as UNREPRODUCED or CORRECTED, "
            "never asserted; (g) v68 item (1) claims independently re-verified "
            "against the accepted product mount and a fresh public commit-API "
            "capture for 51d306c; (h) v68 item (2) unmodified v2 gate "
            "re-executed to results/evaluation/v68_item2_precondition_gate/"
            "50451957263_recheck.json returning NOT_YET_DISCRIMINATING (P1 "
            "true / P2 false / P3 false) with failed_controls empty; (i) "
            "workflow state predicate, lane write-scope predicate, "
            "state-integrity gate, byte-identical state twins and FULL nested "
            "evidence_refs resolution all PASS; (j) state updated additively in "
            "both twins, posture flags false, accepted_run_id unchanged "
            "40258497460, no serve verdict, no human gate; (k) report + "
            "final_checks pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no freeze-first record edited in place",
            "no claim-bearing artifact overwritten or deleted",
            "no producer-authored audit gate written by this run "
            "(results/audit/** and reports/audit/** are never written here)",
            "the inherited producer-authored CYCLE_50450623167_GATE.json is "
            "preserved byte-exact and tagged by a named note, never edited or "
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
            "ordering: evaluation/orchestration_capture_50451957263.py ran "
            "BEFORE this freeze; it is a read-only public-REST + git capture "
            "and diagnosis of orchestration facts, not a product/benchmark "
            "measurement",
            "public GitHub REST (unauthenticated) run metadata: run "
            "50451397349 'Core evaluation dirV68 repair0' status completed, "
            "conclusion failure, run_number 36893, head_sha "
            "6df70c975312111b554c73fd65c0abb2ff5116e6, created "
            "2026-12-19T05:55:03Z, updated 2026-12-19T06:01:26Z; 4 jobs: "
            "team success, audit failure, resilience success, integrate skipped",
            "run 50451397349 audit job 155671460299 step 5 'Independent "
            "audit' failure 2026-12-19T06:00:53Z..06:01:10Z (17s), steps 6 "
            "'Enforce audit scope and read gate' and 7 'Persist audit "
            "snapshot' skipped; annotation 'Process completed with exit code "
            "1.'; artifacts total_count 0",
            "run 50450623167 team job 155667704305 step 9 'Enforce lane write "
            "scope' failure, annotations 'lane crossed protected scope:' and "
            "'Process completed with exit code 3.'; audit and integrate jobs "
            "skipped; resilience success",
            "git: HEAD fbcb5097 == origin/cycle/core/evaluation/50451397349/"
            "team; parent 01043c6f == snapshot of 50450623167; base ad18aed3 "
            "last completed resume battery; net delta ad18aed3..fbcb5097 = 7 "
            "added paths, 1 out-of-lane (results/audit/evaluation/"
            "CYCLE_50450623167_GATE.json), 0 frozen-bar touches; layer "
            "ad18aed3..01043c6f = 6 A, layer 01043c6f..fbcb5097 = 1 A",
            "job-log BODIES for all four jobs of both runs return HTTP 403 "
            "'Must have admin rights to Repository.' and were NOT read; no "
            "in-step log line is claimed anywhere in this cycle",
            "state twins at fbcb5097 are byte-identical at 14d6bc34..., 367 "
            "keys, 2306 evidence_refs; accepted_run_id 40258497460",
            "accepted product mount read-only: /tmp/lex_accepted/product "
            "present; model health at freeze: healthy=true, 4 healthy free "
            "models, resolved opencode/mimo-v2.6-flash-free, "
            "using_fallback=true, last_checked_at 2026-12-19T05:42:07Z, run "
            "50450163416",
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
        "snapshot_origin_ref_head_equals_local": origin_team == SNAPSHOT,
        "snapshot_delta_base": SNAP_BASE,
        "snapshot_delta_path_count": len(delta_net_rows),
        "snapshot_delta_paths": [f'{r["status"]}\t{r["path"]}'
                                 for r in delta_net_rows],
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "snapshot_delta_frozen_bar_touch_paths": frozen_touch,
        "snapshot_delta_audit_scope_write_paths": audit_write,
        "inherited_committed_audit_scope_paths": inherited_audit_paths,
        "inherited_audit_scope_paths_disposition": (
            "PRESERVED byte-exact, never edited or deleted; authored by the "
            "producer of run 50450623167 whose independent audit was SKIPPED, "
            "therefore it is NOT an independent audit gate and must never be "
            "consumed as one; this run writes no path under results/audit/ or "
            "reports/audit/"),
        "snapshot_commit_layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} ({CHAIN_PREV} producer)":
                [f'{r["status"]}\t{r["path"]}'
                 for r in delta_base_parent_rows],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} ({RESUMED} producer)":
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
            "prior_resume_block_present":
                f"operational_resume_{CHAIN_PREV}" in state,
            "last_completed_resume_block_present":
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
                REPO / "results/evaluation/operational_resume_50445431646/"
                       "rehomed/REHOMED_PROVENANCE_07cefada.json").is_file(),
            "remediation_required_by_this_run": False,
        },
        "remediation_targets": {},
        "remediation_plan": (
            "No F-3B remediation required: no freeze-integrity or append-only "
            "violation exists in snapshots 01043c6f or fbcb5097. The one "
            "defect found is the inherited producer-authored audit gate, which "
            "is disclosed and tagged by a named correction note rather than "
            "deleted (deleting it would itself violate append-only evidence)."),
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
                      if k != "keys_added_vs_base"},
        "keys_added_vs_base": len(frz["pre_resume_snapshot_state"][
            "keys_added_vs_base"]),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
