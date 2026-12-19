#!/usr/bin/env python3
"""Freeze-first hypothesis + freeze record for operational-resume run 50439579123
(resuming the persisted producer snapshot of run 50438642752).

Writes the hypothesis and freeze pair BEFORE any claim-bearing lane measurement
of this run is executed.  Pre-freeze diagnostic observations are DISCLOSED in
the record rather than hidden, per the lane's freeze-first convention.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
SNAPSHOT = "cf93415551312c927df78bd5406d1b12cad70fba"
SNAPSHOT_PARENT = "bf00525bb925522bf7286d1c0d51a01b81ee6da9"
SNAPSHOT_PARENT_2 = "8ec7ff447308be612fc172c8506c1cc68e7feaf6"

PIN_FILES = [
    "evaluation/frozen_bars/RULES_LABEL.json",
    "evaluation/frozen_bars/RULES_GEOMETRY.json",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json",
    "evaluation/counter_evidence_quality_benchmark.py",
    "evaluation/v68_item2_precondition_gate_v2.py",
    "evaluation/state_integrity_gate.py",
    "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json",
    "evaluation/post_repair_family_ca_falsifier.py",
    "evaluation/no_pytest_runner.py",
    "evaluation/minimal_ret_ca_benchmark.py",
    "evaluation/benchmark_retrieval_counter_authority.py",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
    "results/evaluation/counter_authority_falsify_v68/68.json",
    "results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json",
    "results/evaluation/v68_item2_precondition_gate/50424126605_recheck.json",
    "results/evaluation/v68_item2_precondition_gate/50429163967_recheck.json",
    "results/evaluation/v68_item2_precondition_gate/50433486525_recheck.json",
    "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50424126605_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md",
    "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json",
    "results/evaluation/operational_resume_50433486525/verification_50437017118.json",
    "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json",
    "results/evaluation/operational_resume_50433486525/resume_50437017118_summary.json",
    "results/evaluation/operational_resume_50433486525/50433486525_diagnosis.json",
    "results/evaluation/operational_resume_50437017118/diagnosis.json",
    "results/evaluation/operational_resume_50437017118/summary.json",
    "results/evaluation/orchestration/50437017118_run_record.json",
    "results/evaluation/orchestration/50437017118_diagnosis.json",
    "results/evaluation/retrieval_counter_authority_benchmark/40175266143.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_40175266143.md",
    "state/evaluation.json",
    "evaluation/state/evaluation.json",
]

EXPECTED = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/v68_item2_precondition_gate/50417858952_recheck.json":
        "d5dc9766145821cdd9ba08d677027743c05d5d8e98dae20eb579b039a73e2e7d",
    "results/evaluation/v68_item2_precondition_gate/50424126605_recheck.json":
        "9466d1817379de4fdc9d0b53a9fba2cf3bf1cf84c4d71bca3703d0a74cff4fef",
    "results/evaluation/v68_item2_precondition_gate/50429163967_recheck.json":
        "ccb7725abe60cfe71c8d33f189ad751a7e16e4dafb4a164cec7ed956bbf2da43",
    "results/evaluation/v68_item2_precondition_gate/50433486525_recheck.json":
        "2a9138fc91b60a4ccd1ad07d255d4fbf34116412bc16cb7207c3c749f0628f1e",
    "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md":
        "d1ff0c233ed1c35905427c3b67eb40987fd52a54117db06693ffb19703d7376a",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md":
        "442cbd9fc92b6b7a6d2c0375ac0656e3ebde1c1eb83d31b87c59aa5f2e443bf8",
    "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md":
        "27c35d2785f6e2fb1fdc76a518b67ea74b34681e046f8012efa0427e4f89a1c3",
    "reports/evaluation/OPERATIONAL_RESUME_50424126605_AUDIT_READY.md":
        "2ad4c2906619e83b302efb67811351b47febf9829fba3ce10ca20fe766d03928",
    "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md":
        "fd06cb60124de8acaf95202c57b10f75bf9a6b45aaba05969977cfe105e647f4",
    "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md":
        "241e999b68213ffb32ff832d0257711a250e069d8c11d2234f458989db849941",
    "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json":
        "f423564c7929907bd870a539b6d00988bed1d801e322c4f55b922718216bac45",
    "results/evaluation/operational_resume_50433486525/verification_50437017118.json":
        "7d7f3d021674bdb5df09e39c4251fdd2030feda57eeb8e6855bc718ddee963c7",
    "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json":
        "3669f20eef94f190b9d22f7e4381fd9b689be1f08afbc41a920896a58b1fbc1f",
    "results/evaluation/operational_resume_50433486525/resume_50437017118_summary.json":
        "fd07d4476edcb19fe128a1ceae0412c6031b793e26b0986cb3ca69c2f8f16723",
    "results/evaluation/operational_resume_50433486525/50433486525_diagnosis.json":
        "703166cf0dccf96cf5e8c63a77294b09b2bbd93700bf697a4d0e8c3189696082",
    "results/evaluation/operational_resume_50437017118/diagnosis.json":
        "7a0f0e0920a64425a7a1f7be13778d1c6fb2c5616e9804c82cdabd63548cb2af",
    "results/evaluation/operational_resume_50437017118/summary.json":
        "3932fd8acab0b8b9d4bdacaaa2ce5f1c601418aa3e1e596553e8163c8c0986ea",
    "results/evaluation/orchestration/50437017118_run_record.json":
        "d2a889287e7203c7e4d2519d18c7fe3e434874bf977f142f493cc7d9028d5267",
    "results/evaluation/orchestration/50437017118_diagnosis.json":
        "7a0f0e0920a64425a7a1f7be13778d1c6fb2c5616e9804c82cdabd63548cb2af",
    "results/evaluation/retrieval_counter_authority_benchmark/40175266143.json":
        "c725fe200ab939d65f1faaf5f889b75248222db708a5c8f476abc4b8b035b982",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_40175266143.md":
        "c734853afca7e194bac4e246e7073581ca1e0efbd8e2ed2b2b3c284fd7cd3b95",
    "state/evaluation.json":
        "ffb6aaac11b1c468a698d6b8486b84c751fc4b73e63cf9a64e0b92568a359f19",
    "evaluation/state/evaluation.json":
        "ffb6aaac11b1c468a698d6b8486b84c751fc4b73e63cf9a64e0b92568a359f19",
}

ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                    "reports/evaluation/", "data/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json",)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pins = {}
    for rel in PIN_FILES:
        p = REPO / rel
        pins[rel] = {
            "sha256": sha(p) if p.is_file() else None,
            "present": p.is_file(),
        }
    mismatches = {k: {"expected": v, "observed": pins.get(k, {}).get("sha256")}
                  for k, v in EXPECTED.items()
                  if pins.get(k, {}).get("sha256") != v}

    delta = git("diff", "--name-status", SNAPSHOT_PARENT, SNAPSHOT).splitlines()
    out_of_lane = []
    for line in delta:
        status, _, path = line.partition("\t")
        in_scope = path.startswith(ALLOWED_PREFIXES) or path in ALLOWED_EXACT
        if not in_scope:
            out_of_lane.append(path)

    wf = subprocess.run(["git", "show", "origin/main:.github/workflows/core-lane.yml"],
                        cwd=REPO, capture_output=True)
    wf_sha = hashlib.sha256(wf.stdout).hexdigest() if wf.returncode == 0 else None
    origin_main = git("rev-parse", "origin/main")

    hypothesis = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": now,
        "hypothesis": (
            "The persisted producer snapshot of run 50438642752 (commit cf934155, "
            "parent bf00525b, prior battery parent 8ec7ff44) is a valid, wholly "
            "lane-scoped snapshot: its delta vs bf00525b is 7 paths (additive: 2 "
            "state files + 5 artifacts) with zero out-of-lane paths, zero frozen-bar "
            "edits, and no rewrite of prior claim-bearing artifacts; the state "
            "change is additive (340 -> 343 keys, 1992 -> 1997 evidence_refs, no "
            "key or ref removed) with both twins byte-identical at sha256 "
            "ffb6aaac11b1c468a698d6b8486b84c751fc4b73e63cf9a64e0b92568a359f19. "
            "Run 50438642752 failed at audit job step 5 'Independent audit' "
            "(annotation exit code 1) after the team job completed every step "
            "successfully (Run lane cycle, Validate active MVP producer state, "
            "Clean generated junk, Enforce lane write scope, Persist team snapshot); "
            "audit steps 6/7 were skipped, integrate was skipped and resilience "
            "succeeded, with no audit branch and no audit gate authored. That is "
            "the recurring audit-step-5 control-plane fast-fail pattern, not a "
            "producer, write-scope or measurement defect. The snapshot's own "
            "light-resume deliverable for run 50437017118 (report, diagnosis, "
            "summary, run record, state block) is internally consistent and its "
            "claims match fresh public-REST metadata: 50437017118 team success, "
            "audit step-5 failure exit 1, integrate skipped, resilience success; "
            "the historical no_serve_verdict_issued=false contradiction in "
            "resume_50437017118_summary.json is preserved byte-exact and already "
            "disclosed as superseded (authoritative: no serve verdict issued). "
            "This operational resume will verify all of that from committed public "
            "REST captures without rerunning any benchmark or falsifier, produce a "
            "full freeze-pinned verification battery, re-execute the unmodified "
            "v68 item-(2) precondition gate (expected NOT_YET_DISCRIMINATING: "
            "P1 true, P2 false, P3 false), and make the snapshot audit-ready with "
            "an additive twin state update and posture flags false."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of run "
            "50433486525 (commit 8ec7ff44) and the light-resume diagnoses of "
            "50437017118 (bf00525b) and 50438642752 (cf934155): diagnose the "
            "orchestration failure from public REST, preserve all valid completed "
            "work byte-exact, verify frozen pins and preserved verification "
            "records, keep v68 items 1/3/4/5 unchanged, re-execute item 2's "
            "gate with its unmodified instrument, never re-run the falsifier or "
            "174k benchmark, never author an audit gate, and never set posture "
            "flags true."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) the orchestration failure of run "
            "50438642752 is recomputed from committed public-REST captures and "
            "names team all-steps success, audit step 5 'Independent audit' "
            "failure exit 1, audit steps 6/7 skipped, integrate skipped, "
            "resilience success, no audit branch on origin and no gate authored; "
            "(b) snapshot delta bf00525b..cf934155 is documented honestly (7 "
            "lane-scoped files, 0 out-of-lane, no frozen-bar touch, additive state "
            "update 340->343 keys and 1992->1997 refs, twins identical at "
            "ffb6aaac..., prior claim-bearing files byte-stable); (c) the "
            "snapshot's deliverable for run 50437017118 is verified against fresh "
            "public-REST capture and its preserved_pack_index (16 entries) matches "
            "bytes, with the preserved 21/21 verification/final_checks records "
            "confirmed green and the historical inconsistency retained byte-exact; "
            "(d) frozen pins all match expected sha256 with zero mismatches and no "
            "frozen edit; (e) v68 ordered items 1-5 re-verified: item 1 byte-stable, "
            "item 2 gate NOT_YET_DISCRIMINATING (P1 true/P2 false/P3 false) with "
            "the unmodified v2 instrument and no conditional re-measure/falsifier "
            "rerun/synthetic stand-in/174k rerun, item 3 untouched, item 4 not "
            "triggered (no count quoting), item 5 no re-derivation; (f) workflow "
            "step-7 state predicate passes pre/post/final with twins identical, "
            "step-9 write scope passes pre/post/final and reproduces the "
            "50438642752 snapshot delta as PASS (no out-of-scope path); "
            "(g) state-integrity gate reads ALL_CHECKS_PASS pre/post/final, "
            "nested evidence_refs resolve 0 missing full-list pre/post/final, "
            "reused test shim 13/0/15 equals predecessor 50437017118 and the new "
            "contract test passes under the documented shim; (h) state is updated "
            "additively in both byte-identical twins with posture flags false, "
            "accepted_run_id unchanged 40258497460, continue_recommended false, "
            "no serve verdict, no human gate; (i) report and final_checks all_pass "
            "pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-run of the standing counter-authority falsification or any "
            "retrieval/counter-authority benchmark",
            "no re-derivation of closed v68 ordered items",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
            "results/audit/** not written (no audit gate authored)",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST run/jobs/annotations inspection for run "
            "50438642752 (job logs are HTTP 403 unauthenticated and were NOT read): "
            "team job 155629301564 steps 1-10 and post/complete all success "
            "(incl. Validate active MVP producer state, Enforce lane write scope, "
            "Persist team snapshot); audit job 155631941123 step 5 'Independent "
            "audit' failure with annotation 'Process completed with exit code 1.', "
            "steps 6 'Enforce audit scope and read gate' and 7 'Persist audit "
            "snapshot' skipped; integrate skipped; resilience success",
            "local inspection of snapshot cf934155 delta vs bf00525b: 7 paths, "
            "out-of-lane path(s) = " + repr(out_of_lane) + ", additive state "
            "change 340->343 keys and 1992->1997 evidence_refs, twins identical "
            "at ffb6aaac11b1c468a698d6b8486b84c751fc4b73e63cf9a64e0b92568a359f19",
            "current operational-resume run 50439579123 metadata at freeze: "
            "head_sha b62e4c322d98948780b6a57571f9af4b6733ad70, created "
            "2026-12-19T03:47:22Z, status in_progress (public REST)",
            "prior frozen audit-leg census core_lane_audit_leg_census_50433486525 "
            "is inherited byte-for-byte and NOT re-sampled; fresh REST captures "
            "for 50438642752 and 50437017118 are committed after this freeze",
        ],
    }
    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "frozen_at_utc": now,
        "frozen_before_claim_bearing_execution": True,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "snapshot_parent_2": SNAPSHOT_PARENT_2,
        "snapshot_subject": git("log", "-1", "--format=%s", SNAPSHOT),
        "snapshot_delta_paths": delta,
        "snapshot_delta_path_count": len(delta),
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "pins": pins,
        "expected_pin_mismatches": mismatches,
        "workflow_ref": "origin/main:.github/workflows/core-lane.yml",
        "workflow_sha256": wf_sha,
        "origin_main_head_at_freeze": origin_main,
        "self_run_id": RUN,
        "self_run_head_sha": "b62e4c322d98948780b6a57571f9af4b6733ad70",
        "sample_boundary_frozen": {
            "artifact": ("results/evaluation/orchestration/"
                         f"core_lane_audit_leg_census_{RUN}/census24.json"),
            "definition": ("byte-for-byte copy of the census frozen by the prior "
                           "operational resume (core_lane_audit_leg_census_"
                           "50433486525/census24.json), inherited and never "
                           "re-sampled by this run"),
        },
        "frozen_claim_bearing_execution_order": [
            "orchestration REST capture (50438642752 and 50437017118) + inherited census byte-copy",
            "snapshot analysis, honest diagnosis of 50438642752, and verification of the snapshot's 50437017118 deliverable",
            "state_integrity_gate (pre/post/final)",
            "nested evidence_refs resolution (pre/post/final)",
            "workflow state predicate (pre/post/final)",
            "lane write scope (pre/post/final) + snapshot-delta pass reproduction",
            "v68 item-(2) precondition gate re-execution (instrument re-hashed, unmodified)",
            "reused test shim + comparison against the predecessor resume + contract test",
            "additive state update + finalize verification + final_checks",
        ],
        "no_claim_bearing_execution_before_this_record": True,
    }
    for name, obj in (("HYPOTHESIS", hypothesis), ("FREEZE", freeze)):
        p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_{name}_V1.json"
        p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {p.relative_to(REPO)} sha256={sha(p)}")
    print(json.dumps({"expected_pin_mismatches": mismatches,
                      "snapshot_delta_path_count": len(delta),
                      "out_of_lane": out_of_lane,
                      "workflow_sha256": wf_sha}, indent=1))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
