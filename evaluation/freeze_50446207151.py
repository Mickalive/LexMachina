#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50446207151.

Resumes the persisted snapshot of run 50445431646 (branch head
07cefada359bcc2115a2731b3b5714502cf416c4, parent 64d45e2f420a59507a87d98f0f5e4cf373d091d0
from run 50444199556, sitting on the prior audit-ready operational-resume
snapshot cd2c63d253e98d8e696cbba765b41da8ee2a880b produced by run 50442435628).

Writes evaluation/OPERATIONAL_RESUME_50446207151_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50446207151_FREEZE_V1.json BEFORE any
claim-bearing execution or remediation write of this run. No frozen artifact
is edited by this script; nothing is measured except hashes and git metadata.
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
}

# The four paths changed by run 50445431646 (commit 07cefada) that violate
# freeze-first / append-only discipline. Expected restored bytes come from the
# pre-edit commits named below. Restoring them is F-3B remediation; the
# post-edit bytes are re-homed, never deleted.
REMEDIATION_TARGETS = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json": {
        "snapshot_sha256":
            "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
        "expected_restored_sha256":
            "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
        "restore_source_commit": SNAP_BASE,
        "post_edit_content_sha256":
            "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    },
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json": {
        "snapshot_sha256":
            "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
        "expected_restored_sha256":
            "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
        "restore_source_commit": SNAP_BASE,
        "post_edit_content_sha256":
            "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    },
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json": {
        "snapshot_sha256":
            "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
        "expected_restored_sha256":
            "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
        "restore_source_commit": SNAP_PARENT,
        "post_edit_content_sha256":
            "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    },
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md": {
        "snapshot_sha256":
            "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
        "expected_restored_sha256":
            "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
        "restore_source_commit": SNAP_PARENT,
        "post_edit_content_sha256":
            "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
    },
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


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    pins = {rel: {"sha256": sha_file(REPO / rel),
                  "present": (REPO / rel).is_file(),
                  "expected": exp,
                  "match": sha_file(REPO / rel) == exp
                  if (REPO / rel).is_file() else False}
            for rel, exp in PINS.items()}

    targets = {}
    for rel, spec in REMEDIATION_TARGETS.items():
        p = REPO / rel
        target = dict(spec)
        target["present"] = p.is_file()
        target["observed_snapshot_sha256"] = sha_file(p) if p.is_file() else None
        target["snapshot_equals_post_edit"] = (
            target["observed_snapshot_sha256"] == spec["post_edit_content_sha256"])
        target["restored_bytes_available_from_commit"] = bool(
            git_bytes("cat-file", "-e", f"{spec['restore_source_commit']}:{rel}") is not None
            and subprocess.run(["git", "cat-file", "-e",
                                f"{spec['restore_source_commit']}:{rel}"],
                               cwd=REPO, capture_output=True).returncode == 0)
        targets[rel] = target

    delta_net = git("diff", "--name-status", f"{SNAP_BASE}..{SNAPSHOT}").splitlines()
    delta_net_rows = [{"status": ln.split("\t")[0], "path": ln.split("\t")[1]}
                      for ln in delta_net if ln.strip()]
    delta_parent = git("diff", "--name-status", f"{SNAP_PARENT}..{SNAPSHOT}").splitlines()
    delta_parent_rows = [{"status": ln.split("\t")[0], "path": ln.split("\t")[1]}
                         for ln in delta_parent if ln.strip()]
    delta_base_parent = git("diff", "--name-status",
                            f"{SNAP_BASE}..{SNAP_PARENT}").splitlines()
    delta_base_parent_rows = [{"status": ln.split("\t")[0], "path": ln.split("\t")[1]}
                              for ln in delta_base_parent if ln.strip()]
    out_of_lane = [r["path"] for r in delta_net_rows
                   if not any(r["path"].startswith(a) for a in ALLOW)]

    state_raw = git_bytes("show", f"{SNAPSHOT}:state/evaluation.json")
    twin_raw = git_bytes("show", f"{SNAPSHOT}:evaluation/state/evaluation.json")
    state = json.loads(state_raw)
    origin_team = git("rev-parse",
                      f"origin/cycle/core/evaluation/{RESUMED}/team").strip()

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
            "The persisted snapshot of run 50445431646 (branch head 07cefada, "
            "parent 64d45e2f from run 50444199556, sitting on the prior "
            "audit-ready snapshot cd2c63d2 produced by operational-resume run "
            "50442435628) is NOT valid as delivered. Run 50445431646 failed at "
            "audit job step 5 'Independent audit' (team job success all steps, "
            "audit steps 6/7 skipped, integrate skipped, resilience success, no "
            "audit gate, no audit branch), but its producer delta 64d45e2f.."
            "07cefada modified two frozen freeze-first records in place "
            "(evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1"
            ".json hypothesis_sha256_at_freeze 446cf7ce->211d2e67 and mount head "
            "pin 8b5b08dd->fe3e1030; evaluation/FAST_MVP_CURRENT_HEAD_CA_"
            "FALSIFIER_40105794124_HYPOTHESIS_V1.json expected_product_mount_"
            "head 8b5b08dd->fe3e1030) and overwrote the prior run's claim-"
            "bearing result/report 40113448025 (NOT_MEASURED_VACUOUS exit 2 -> "
            "SOUND_COUNTER_ROW_PRESENT exit 0). This is a freeze-integrity and "
            "append-only violation and cannot be laundered. Run 50444199556 "
            "(commit 64d45e2f) had added that 40113448025 record (internal "
            "run_id 40113448025, generated 2026-12-19T04:45:09Z) by executing "
            "the frozen 40105794124 instrument with stale pins, yielding the "
            "honest negative NOT_MEASURED_VACUOUS (pin drift before/after); it "
            "is preserved byte-exact as a vacuous negative record. F-3B "
            "remediation restores the two frozen records to their cd2c63d2 "
            "bytes, restores the 40113448025 result/report to their 64d45e2f "
            "bytes, and re-homes the 07cefada post-edit bytes under new "
            "rehomed/ filenames with a provenance note naming authoring commit "
            "07cefada, deleting nothing. After remediation this resume will "
            "re-verify preserved prior work, re-execute the unmodified v68 "
            "item-(2) precondition gate v2 to a NEW run-scoped path, independently "
            "re-verify the item-(1) correction-of-record claims against the "
            "accepted product mount fe3e1030 and a fresh public commit-API "
            "capture, check v68 items 3-5, and update both state twins "
            "additively."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of runs "
            "50442435628 (commit cd2c63d2), 50441026324 (commit 206e3013) and "
            "50439579123 (commit 52673305), plus the factory-wide F-3B "
            "restore-and-rehome disposition precedent (f3b_restore_disposition "
            "39287274485, INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68): "
            "public-REST orchestration diagnosis, preserve all post-edit bytes "
            "by restoring pre-edit originals and re-homing post-edit content "
            "with provenance, preserve all valid work byte-exact, frozen-pin "
            "verification, unmodified item-(2) gate re-execution to a new path, "
            "additive twin state update, no falsifier/benchmark re-run, no gate "
            "authored, posture flags false."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) runs 50445431646 and 50444199556 "
            "orchestration facts are recomputed from committed public-REST "
            "captures (team all-steps success, audit step 5 failure exit 1, "
            "audit steps 6/7 skipped, integrate skipped, resilience success, no "
            "audit branch/gate); (b) snapshot delta cd2c63d2..07cefada is "
            "documented as 4 lane-scoped paths (2 M frozen records + 2 A "
            "result/report), 0 out-of-lane, 0 frozen-bar touches; (c) the two "
            "frozen records are byte-identical to cd2c63d2 bytes (sha 992d717b "
            "and 446cf7ce) and the 40113448025 result/report are byte-identical "
            "to 64d45e2f bytes (sha ed221c9c and 3db627ed), matching the frozen "
            "remediation targets; (d) all four 07cefada post-edit byte streams "
            "are preserved byte-exact in the rehomed directory under names with "
            "provenance note naming commit 07cefada, nothing deleted; (e) frozen "
            "pins all match expected sha256 with zero mismatches; (f) v68 item "
            "(1) claims independently re-verified against accepted product "
            "mount fe3e1030 and fresh public commit API capture for 51d306c; "
            "(g) v68 item (2) unmodified v2 gate re-executed to "
            "results/evaluation/v68_item2_precondition_gate/50446207151_recheck"
            ".json returning NOT_YET_DISCRIMINATING (P1 true/P2 false/P3 false) "
            "with failed_controls empty; (h) workflow state predicate, lane "
            "write-scope predicate, state-integrity gate, state twins byte-"
            "identical and FULL nested evidence_refs all PASS; (i) state updated "
            "additively in both twins, posture flags false, accepted_run_id "
            "unchanged 40258497460, no serve verdict, no human gate; (j) report "
            "+ final_checks pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no freeze-first record left edited in place (restored to pre-edit bytes)",
            "no claim-bearing artifact overwritten (restored + rehomed, nothing deleted)",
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
            "public GitHub REST (unauthenticated) run/jobs metadata queried at "
            "freeze time: run 50445431646 status completed, conclusion failure, "
            "head_sha 6a944a602aa3a35d8ca535f4ec22ad1bac2e81c8, run_number 36885, "
            "created 2026-12-19T04:50:06Z; run 50444199556 conclusion failure, "
            "head_sha edcb8c6a75c8e8dd2961113afb2808407825298d, run_number 36883, "
            "created 2026-12-19T04:36:27Z; both audit jobs fail at step 5 "
            "'Independent audit' while team jobs succeed all steps, integrate "
            "skipped, resilience success",
            "git metadata: HEAD 07cefada == origin/cycle/core/evaluation/"
            "50445431646/team; parent 64d45e2f == origin/cycle/core/evaluation/"
            "50444199556/team; base cd2c63d2 is the prior operational-resume "
            "snapshot; net delta cd2c63d2..07cefada = 4 lane-scoped paths (2 M "
            "frozen records, 2 A result/report), 0 out-of-lane, 0 frozen-bar "
            "touches; delta 64d45e2f..07cefada = the 4 modified paths; delta "
            "cd2c63d2..64d45e2f = the 2 added result/report paths",
            "state twins at 07cefada are unchanged vs cd2c63d2: sha256 "
            "02832b68fe81fdbfa6f583a3015fe45bf0e2b5bde8c4c54e81abfb51ee7d43ba, "
            "357 keys, 2171 evidence_refs, byte-identical",
            "read-only inspection of the accepted product mount: /tmp/lex_accepted"
            "/product HEAD fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3, equal to "
            "origin/lab/product; 50445431646's frozen-record edit changed the "
            "mount pin from 8b5b08dd to this value without a new frozen spec",
            "public GitHub API run 40113448025 is not a current run (HTTP 404); "
            "the 40113448025 record added by 64d45e2f carries internal run_id "
            "40113448025 and generated_at_utc 2026-12-19T04:45:09Z under the "
            "40105794124-named frozen records (stale-pin vacuity)",
            "current operational-resume run 50446207151 at freeze: status "
            "in_progress (public REST), run_number 36886, created "
            "2026-12-19T04:58:42Z",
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
        "snapshot_resumed_base_commit": SNAP_BASE,
        "snapshot_origin_ref_head_equals_local": origin_team == SNAPSHOT,
        "snapshot_delta_base": SNAP_BASE,
        "snapshot_delta_path_count": len(delta_net_rows),
        "snapshot_delta_paths": [f'{r["status"]}\t{r["path"]}' for r in delta_net_rows],
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "snapshot_commit_layer_deltas": {
            f"{SNAP_BASE[:8]}..{SNAP_PARENT[:8]} ({CHAIN_PREV})":
                [f'{r["status"]}\t{r["path"]}' for r in delta_base_parent_rows],
            f"{SNAP_PARENT[:8]}..{SNAPSHOT[:8]} ({RESUMED})":
                [f'{r["status"]}\t{r["path"]}' for r in delta_parent_rows],
        },
        "pre_remediation_snapshot_state": {
            "keys": len(state),
            "evidence_refs_len": len(state.get("evidence_refs") or []),
            "evidence_refs_n": state.get("evidence_refs_n"),
            "state_sha256": hashlib.sha256(state_raw).hexdigest(),
            "twin_sha256": hashlib.sha256(twin_raw).hexdigest(),
            "twins_byte_identical": state_raw == twin_raw,
            "state_equals_prior_resume_snapshot": (
                hashlib.sha256(state_raw).hexdigest()
                == "02832b68fe81fdbfa6f583a3015fe45bf0e2b5bde8c4c54e81abfb51ee7d43ba"),
        },
        "pins": pins,
        "pins_all_match": all(v["match"] for v in pins.values()),
        "remediation_targets": targets,
        "remediation_plan": (
            "F-3B restore+rehome: restore the two frozen records to cd2c63d2 "
            "bytes and the 40113448025 result/report to 64d45e2f bytes; re-home "
            "the four 07cefada post-edit byte streams byte-exact into "
            "results/evaluation/operational_resume_50445431646/rehomed/ with a "
            "provenance note naming commit 07cefada; delete nothing."),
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
        "snapshot_delta_path_count": len(delta_net_rows),
        "out_of_lane": out_of_lane,
        "remediation_targets_observed_ok": all(
            t["present"] and t["snapshot_equals_post_edit"]
            and t["restored_bytes_available_from_commit"]
            for t in targets.values()),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
