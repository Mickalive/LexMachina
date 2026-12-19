#!/usr/bin/env python3
"""Freeze-first hypothesis + freeze record for operational-resume run 50433486525
(resuming the persisted producer snapshot of run 50432451181).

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
RUN = "50433486525"
RESUMED = "50432451181"
SNAPSHOT = "e643cf9b52c90fbaf253242f374564521ba24e89"
SNAPSHOT_PARENT = "b317f438c6c602b6c1b14a1149565605cf297411"
SNAPSHOT_PARENT_2 = "4dfd094b3c487d98f127dfda436a78b77daaf8df"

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
    "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md",
    "reports/evaluation/OPERATIONAL_RESUME_50424126605_AUDIT_READY.md",
    "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json",
    "state/evaluation.json",
    "evaluation/state/evaluation.json",
    "results/evaluation/retrieval_counter_authority_benchmark/40175266143.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_40175266143.md",
    # persisted snapshot artifacts (pre-relocation bytes)
    "resume_report.py",
    "reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50432451181.md",
    "results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json",
    "results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json",
    "results/evaluation/operational_resume_50429163967/write_scope_50424126605_final.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg1_served_baseline.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg2_hostile_geometry.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg3_blanked_evidence.json",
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
    "state/evaluation.json":
        "c00ac08e0c2b7e511ca80037a77fb594e1c7885e85880feafe96afaf880f0ccc",
    "evaluation/state/evaluation.json":
        "c00ac08e0c2b7e511ca80037a77fb594e1c7885e85880feafe96afaf880f0ccc",
    "results/evaluation/retrieval_counter_authority_benchmark/40175266143.json":
        "c725fe200ab939d65f1faaf5f889b75248222db708a5c8f476abc4b8b035b982",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_40175266143.md":
        "c734853afca7e194bac4e246e7073581ca1e0efbd8e2ed2b2b3c284fd7cd3b95",
    "resume_report.py":
        "0c07b46b7c9314dbdd1300251a0c5f3fafa999c4b140456742e5391ea246bfd7",
    "reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md":
        "6abb6a301c0ebad46e6eed20817e8f3cd49b959496f59912840a0feaf66b4bec",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50432451181.md":
        "3b97a9be6b4320263695bf3963abf18181273b7821e183b0e8aa9c8c6ef9e068",
    "results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json":
        "64c044fe4bdfb444ce71550254a26a6f28f700f95e50a26206a79c7d5b8a692c",
    "results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json":
        "f34d20b3a85a34290b715c69c5a07f974145f56f2347d1b9a5578f34f3a47fb1",
    "results/evaluation/operational_resume_50429163967/write_scope_50424126605_final.json":
        "186f099458afa3dde97444e6a5e67d84b6aaf893c5cb2a1c46f0b2fe0f137cd3",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181.json":
        "e4f87e3757284506b1b93be56c970bb53c2bf4d991e7ca0cc3872ce749fa8c8e",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg1_served_baseline.json":
        "1d28b8dc56d1e2b2c10a009beb83dbf4e5816ae07b8934f5239f4e3b2aed77a5",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg2_hostile_geometry.json":
        "83596c2f2c2ba006fb73fbf4c0f0e925e00594192029712b6a14aa70a2f16f2b",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg3_blanked_evidence.json":
        "7cf468cca98e6146258af8428da7d79d4a2cb27ccb2be2357183a3e6f801d7cb",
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
            "The persisted producer snapshot of run 50432451181 (commit e643cf9b, "
            "parent b317f438, prior resume parent 4dfd094b) is NOT a clean snapshot: "
            "its delta vs b317f438 adds 10 files, one of them the out-of-lane root "
            "file resume_report.py, which explains the run's failure at workflow "
            "step 9 'Enforce lane write scope' (exit 3, annotation 'lane crossed "
            "protected scope:') while step 10 persisted the snapshot anyway. In "
            "addition, one report and three verification JSONs added under the "
            "resumed-id names (OPERATIONAL_RESUME_50429163967_AUDIT_READY.md and "
            "results/evaluation/operational_resume_50429163967/) are stale template "
            "copies carrying prior-cycle run ids and a false rc-78 diagnosis of run "
            "50429163967 (whose actual failure was audit step 5 exit 1). The six "
            "retrieval/counter-authority benchmark artifacts added by 50432451181 "
            "may be valid completed work. This operational resume will diagnose "
            "both 50432451181 and (for the stale-artifact correction) 50429163967 "
            "from committed public-REST captures, verify the benchmark artifacts "
            "without rerunning them, relocate/quarantine the out-of-lane script and "
            "stale artifacts byte-exact inside the lane namespace, and make the "
            "snapshot audit-ready with honest negative findings preserved."),
        "baseline": (
            "The accepted operational-resume pattern of runs 50415100084 / "
            "50417858952 / 50421952679 / 50422558661 / 50424126605 / 50429163967: "
            "re-execute the frozen verification battery against the persisted "
            "snapshot, repair only lane-scoped defects additively, publish an "
            "audit-ready report, and never re-derive closed v68 items or re-run the "
            "falsifier."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) the orchestration/validation failure of "
            "50432451181 is recomputed from committed public-REST artifacts and "
            "names team step 9 'Enforce lane write scope' failure (exit 3; "
            "annotation 'lane crossed protected scope:') caused by out-of-lane root "
            "resume_report.py, with steps 1-8 and 10 success, audit/integrate "
            "skipped and resilience success; (b) the true failure of resumed-predecessor "
            "run 50429163967 (team success; audit step 5 'Independent audit' failure "
            "exit 1; integrate skipped; resilience success; snapshot b317f438) is "
            "recorded from public REST, superseding the stale mislabeled snapshot "
            "artifacts; (c) the snapshot delta b317f438..e643cf9b is documented "
            "honestly (10 added files: 9 lane-scoped bytes incl. benchmark artifacts, "
            "1 out-of-lane root script), with NO frozen-bar write and prior "
            "claim-bearing artifacts byte-stable; the state twins are identical "
            "and unchanged at c00ac08e; (d) resume_report.py and the stale/mislabeled "
            "report+3 JSONs are relocated quarantined byte-exact inside the lane "
            "namespace with a RELOCATION_RECORD (no silent delete, no historical "
            "report overwrite); (e) the 50432451181 retrieval/counter-authority "
            "benchmark artifacts are verified byte-integrity/schema/report "
            "consistent and outcome-consistent with the prior accepted run "
            "40175266143 (verdict BENCHMARK_VALID_NO_FALSIFICATION, exit 0, "
            "falsification_proven true, label 5/65 LABEL_UNSOUND, geometry "
            "6/5/5 GEOMETRY_UNSOUND, hostile de+fr regression, blanked 0 supported) "
            "without rerunning it; (f) the workflow step-7 state predicate passes "
            "pre/post/final, the step-9 failure is reproduced against the snapshot "
            "delta and the post-repair working tree passes scope; (g) the "
            "state-integrity gate reads ALL_CHECKS_PASS pre/post/final and every "
            "evidence_refs entry resolves; (h) the v68 ordered items 1-5 are "
            "re-verified with byte-exact pins and item (2) stays "
            "NOT_YET_DISCRIMINATING (P1 true / P2 false / P3 false) via the "
            "unmodified v2 instrument, with NO falsifier rerun, NO conditional "
            "re-measure, NO 174k benchmark, NO frozen edit, NO serve verdict, NO "
            "human gate; (i) state is updated additively in both twins with all "
            "posture flags FALSE and a contract test + report + final_checks are "
            "produced."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-run of the retrieval/counter-authority benchmark (verify only)",
            "no re-derivation of closed v68 ordered items",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST run/jobs/annotations inspection for run 50432451181 "
            "(job logs are HTTP 403 unauthenticated and were NOT read): team job "
            "155609054623 steps 1-8 success, step 9 'Enforce lane write scope' "
            "failure with annotations 'lane crossed protected scope:' and 'Process "
            "completed with exit code 3.', step 10 'Persist team snapshot' success; "
            "audit and integrate skipped; resilience success",
            "public GitHub REST run/jobs/annotations inspection for run 50429163967 "
            "(job logs HTTP 403, NOT read): team job 155598038390 all steps "
            "success, audit job 155608450237 step 5 'Independent audit' failure "
            "with annotation 'Process completed with exit code 1.'; integrate "
            "skipped; resilience success",
            "local inspection of snapshot e643cf9b delta vs b317f438: 10 added "
            "files, out-of-lane path(s) = " + repr(out_of_lane) + "; benchmark "
            "artifacts and stale/mislabeled artifacts present as described in the "
            "hypothesis",
            "prior frozen audit-leg census (core_lane_audit_leg_census_50429163967) "
            "is inherited byte-for-byte and NOT re-sampled; new REST captures for "
            "50432451181 and 50429163967 are committed after this freeze",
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
        "self_run_head_sha": "823fd698795c2a2e00dd64f2f0d10b4eba390e6b",
        "sample_boundary_frozen": {
            "artifact": ("results/evaluation/orchestration/"
                         f"core_lane_audit_leg_census_{RUN}/census24.json"),
            "definition": ("byte-for-byte copy of the census frozen by the prior "
                           "operational resume (core_lane_audit_leg_census_"
                           "50429163967/census24.json), inherited and never "
                           "re-sampled by this run"),
        },
        "frozen_claim_bearing_execution_order": [
            "orchestration REST capture (50432451181 and 50429163967) + inherited census byte-copy",
            "snapshot analysis and failure diagnosis + stale-artifact supersession diagnosis",
            "retrieval benchmark artifact verification (NO rerun)",
            "relocation/quarantine of resume_report.py and stale artifacts byte-exact",
            "state_integrity_gate (pre/post/final)",
            "nested evidence_refs resolution (pre/post/final)",
            "workflow state predicate (pre/post/final)",
            "lane write scope (pre/post/final) + snapshot-delta failure reproduction",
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
