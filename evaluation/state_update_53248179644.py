#!/usr/bin/env python3
"""Additive, surgical state update for run 53248179644 (direction v68).

Textual line surgery only: the rest of state/evaluation.json keeps its exact
committed bytes, so the diff is limited to the lines this run appends or
rewrites.  Nothing is deleted; identity fields are untouched.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = 53248179644
PRIOR_RUN = 53247474609

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_53248179644_HYPOTHESIS_V1.json",
    "evaluation/operational_resume_53248179644.py",
    "evaluation/run_reused_multiling_prov_tests_53248179644.py",
    "results/evaluation/operational_resume_53248179644/logs/audit_job_164898676530_run_53247474609.log",
    "results/evaluation/operational_resume_53248179644/logs/team_job_164896802357_run_53247474609.log",
    "results/evaluation/operational_resume_53248179644/logs/run_53247474609_jobs.json",
    "results/evaluation/operational_resume_53248179644/logs/run_53247474609.json",
    "results/evaluation/operational_resume_53248179644/orchestration_failure_diagnosis_53247474609.json",
    "results/evaluation/operational_resume_53248179644/append_only_repair_53247474609.json",
    "results/evaluation/operational_resume_53248179644/deliverable_verification_53248179644.json",
    "results/evaluation/operational_resume_53248179644/summary_53248179644.json",
    "results/evaluation/operational_resume_53248179644/write_scope_check.json",
    "results/evaluation/operational_resume_53248179644/53248179644_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53248179644/state_update_53248179644.json",
    "results/evaluation/orchestration/53248179644_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53248179644_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53248179644_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53248179644_state_integrity.json",
    "results/evaluation/orchestration/53248179644_final_lane_suite.json",
    "results/evaluation/orchestration/53248179644_final_lane_suite_baseline.json",
    "results/evaluation/disclosure_provenance_crosscheck/53248179644_local_reexec.json",
    "reports/evaluation/OPERATIONAL_RESUME_53247474609_AUDIT_READY_53248179644.md",
]

NEW_NEXT = (
    "CURRENT RUN 53248179644 (operational resume of 53247474609, direction v68): "
    "the persisted producer snapshot 5be6d6c9 is preserved - all 7 committed "
    "deliverables re-hash byte-identical to their HEAD blobs this run and all 8 "
    "frozen pins re-hash to their accepted digests (RULES_LABEL 4457e971..., "
    "RULES_GEOMETRY a7452748..., VERDICT_CONTRACT b9cdb894..., "
    "counter_evidence_quality_benchmark aac86527..., mapping_free_recall_falsifier "
    "58a2e77a..., correction hypothesis 54056440..., correction freeze 6b8f6c88..., "
    "rent-default bundle 6eee1149...). ORCHESTRATION FAILURE DIAGNOSED: run "
    "53247474609's TEAM job 164896802357 succeeded on all 10 steps (including state "
    "validation, write scope and the always() snapshot 5be6d6c9); its AUDIT job "
    "164898676530 failed at step 5 'Independent audit' after 16s because the pool "
    "selected opencode/big-pickle and OpenCode returned 'Free usage limit reached' "
    "-> 'failed without transient/auth signature (rc=1)', so run-ox-with-retry did "
    "not rotate; gate, audit ref, integrate and promotion never happened. This is "
    "the factory-wide requirement 20 provider/quota class, NOT a producer, evidence "
    "or write-scope defect, and no verdict was issued for 53247474609 (or for any "
    "run in this chain). APPEND-ONLY REPAIR: snapshot commit 5be6d6c9 had re-written "
    "three claim-bearing records NAMED FOR run 53243919324 in place; all three are "
    "restored byte-exactly from commit 28a18c50 (sha256 proven, internal "
    "record_sha256 pins consistent again, nothing deleted), and this run's own "
    "re-execution is re-homed under 53248179644. REUSE: the committed "
    "multilingual/provenance/boilerplate + FAST-MVP contract suites re-executed "
    "unchanged give 107 passed / 4 failed / 0 skipped / 6 unsupported - the SAME "
    "four failing files as run 53243919324, regressions=[]; the final lane suite "
    "gives 40/2 with the SAME two standing failures already present at accepted "
    "base ea98384e (stale accepted_run_id pin, missing top-level state summary), "
    "disclosed not silenced; pytest is ABSENT so counts are an UPPER BOUND. ITEM "
    "(1) stays DISCHARGED (report-only correction of record, re-verified for byte "
    "identity only, not re-executed). ITEM (2) stays NOT_YET_DISCRIMINATING: the "
    "frozen gate was NOT run; product mount head a01720e9 is unchanged since the "
    "53243919324 recheck, so P1=true / P2=false (server/served 3<4) / P3=false "
    "(packet 39319405429 scored candidates 0) still hold. PRODUCT ACCEPTANCE "
    "CURRENCY UNVERIFIED, disclosed: requirement 4's BOTH halves fail for product "
    "run 53236763303 (no CYCLE_53236763303_GATE.json on lab/product, no /audit ref "
    "on the remote, no 'accept product cycle 53236763303' commit - last accept "
    "7be4480e/40284658455, 12 producer commits ago), so NO acceptance claim is "
    "made; the same shape holds for lab/evaluation (last accept ea98384e/40265377500, "
    "35 commits ago), so a lab/* tip is NOT by itself evidence of acceptance. "
    "continue_recommended=false: no zero-delta same-question successor until Core "
    "Product lands the rejection/incumbent leg AND regenerates the full flagship "
    "family (v68 ordered item 5). Standing negatives preserved unchanged: 4/5 "
    "defective bundles (D2 2, D3 2, D4 1), 1 sound row bstger_SK.2023.49, "
    "LABEL_SOUND 5/65, both DO-NOT-SERVE orders, fail-closed posture, posture flags "
    "all false, no owner decision raised, no 174k rerun, no frozen edit, no serve "
    "verdict. Snapshot status: SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT. The "
    "full prior text is preserved verbatim under "
    "prior_next_recommendation_before_53248179644."
)

BLOCK = {
    "schema": "lex-evaluation-operational-resume/1",
    "run": RUN_ID,
    "run_under_resume": PRIOR_RUN,
    "direction_version": 68,
    "base_snapshot_commit": "5be6d6c9",
    "base_snapshot_subject": "evaluation cycle 53247474609 repair 0",
    "resume_chain": [53238252598, 53239032157, 53243919324, 53247474609, RUN_ID],
    "failure_class": "AUDIT_JOB_PROVIDER_QUOTA_FAILURE_RC_1_NO_VERDICT",
    "failure_summary": (
        "Run 53247474609 team job 164896802357 = success on all 10 steps; audit job "
        "164898676530 = failure at step 5 'Independent audit' (16s) after "
        "LEX_MODEL_POOL selected opencode/big-pickle and OpenCode returned 'Free "
        "usage limit reached' / 'failed without transient/auth signature (rc=1)', so "
        "the wrapper did not rotate; steps 'Enforce audit scope and read gate' and "
        "'Persist audit snapshot' were skipped, integrate was skipped, no gate file "
        "and no /audit ref exist. Provider/quota class (factory-wide requirement 20), "
        "not a product, evidence or write-scope defect."),
    "diagnosis_record": "results/evaluation/operational_resume_53248179644/orchestration_failure_diagnosis_53247474609.json",
    "append_only_repair": {
        "record": "results/evaluation/operational_resume_53248179644/append_only_repair_53247474609.json",
        "what": ("snapshot commit 5be6d6c9 overwrote three run-53243919324-named "
                 "records in place; all three restored byte-exactly from 28a18c50 "
                 "(sha256 proven, internal pins consistent, nothing deleted) and "
                 "this run's re-execution re-homed under 53248179644"),
        "all_restored": True,
        "all_pins_consistent": True,
    },
    "verification_record": "results/evaluation/operational_resume_53248179644/deliverable_verification_53248179644.json",
    "producer_work_preserved": (
        "7/7 committed deliverables byte-identical to HEAD blobs; 8/8 frozen pins "
        "re-hashed to accepted digests; nothing rewritten"),
    "item1": "DISCHARGED as the report-only correction of record; re-verified for "
             "byte identity and pin stability only, NOT re-executed; measurement_unchanged=true",
    "item2_precondition": {
        "frozen_gate_executed": False,
        "product_mount_head": "a01720e9667f93c6fa98ead98a271d1db8e5c744",
        "mount_unchanged_since_prior_recheck": True,
        "P1": True,
        "P2": False,
        "P3": False,
        "decision": "NOT_YET_DISCRIMINATING: no item-(2) re-measure, no synthetic "
                    "stand-in, standing falsification 53238252598 not re-run",
    },
    "reuse_tests": {
        "record": "results/evaluation/orchestration/53248179644_reused_tests_multiling_prov.json",
        "totals": "107 passed / 4 failed / 0 skipped / 6 unsupported; the same four "
                  "failing files as run 53243919324; regressions=[]; pytest ABSENT "
                  "so counts are an UPPER BOUND and UNSUPPORTED = NOT-RUN",
        "final_lane_suite": "results/evaluation/orchestration/53248179644_final_lane_suite.json "
                            "-> SHIM_FAIL 40/2, the same two standing failures "
                            "already present at accepted base ea98384e, disclosed not silenced",
    },
    "product_acceptance_currency": (
        "UNVERIFIED for product run 53236763303: both halves of requirement 4 fail "
        "(no gate on lab/product, no audit ref, no accept commit); same shape for "
        "lab/evaluation (last accept ea98384e/40265377500, 35 commits back); no "
        "acceptance claim made; decision-independent because P2/P3 are false"),
    "audit_readiness": (
        "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT: snapshot scope clean, "
        "deliverable verified, append-only repair proven, reuse suites re-run, state "
        "refs re-counted; no independent audit verdict exists yet for any run in this chain"),
    "claim_ceiling": (
        "Operational resume only: diagnoses one provider-quota audit failure from its "
        "own job record and logs, proves one append-only restoration by re-hash, "
        "re-verifies committed deliverables, re-hashes frozen pins, re-runs committed "
        "test suites unchanged and re-checks one precondition on an unchanged mount. "
        "No new benchmark verdict, no bar movement, no serve verdict, no product "
        "claim, no owner decision."),
    "continue_recommended": False,
    "state_identity_fields_untouched": (
        "accepted_run_id, github_run, proposed_run_id and audit_status are left "
        "exactly as committed (they may only advance on an independently accepted "
        "run); disclosed rather than silently changed"),
    "nested_refs_guard": {
        "record": "results/evaluation/operational_resume_53248179644/53248179644_nested_evidence_refs.json",
        "top_level": "0 unresolved at top level",
        "nested_false_positive_disclosed": (
            "verdict UNRESOLVED_REFS_PRESENT with n_unresolved=1 is the SAME pre-existing "
            "nested token 'state/report' from $.validation_50370939399.claim_ceiling, "
            "annotated, present since run 50370939399 and NOT caused by this run; the "
            "old block is historical and is not edited to silence it"),
        "state_integrity": "results/evaluation/orchestration/53248179644_state_integrity.json",
    },
    "hypothesis_freeze": "evaluation/OPERATIONAL_RESUME_53248179644_HYPOTHESIS_V1.json",
}


def main() -> int:
    raw = STATE.read_text(encoding="utf-8")
    if f'"operational_resume_{RUN_ID}"' in raw:
        print("state update for run 53248179644 already applied; nothing to do")
        return 0
    lines = raw.splitlines(keepends=True)

    # ---- 1. evidence_refs: append -------------------------------------
    anchor = '    "results/evaluation/operational_resume_53243919324/state_update_53243919324.json"\n'
    idx = [i for i, l in enumerate(lines) if l == anchor]
    assert len(idx) == 1, f"anchor ref line found {len(idx)} times"
    i = idx[0]
    assert lines[i + 1] == "  ],\n", repr(lines[i + 1])
    old = json.loads("[" + anchor.strip().rstrip(",") + "]")
    add = [r for r in NEW_REFS if r not in old]
    ref_lines = [f'    "{r}"' + ("," if k < len(add) - 1 else "") + "\n"
                 for k, r in enumerate(add)]
    # the anchor line keeps its comma because it is no longer last
    lines[i] = anchor.rstrip("\n") + ",\n"
    lines[i + 1:i + 1] = ref_lines

    # ---- 2. evidence_refs_n -------------------------------------------
    n_idx = [i for i, l in enumerate(lines) if l == '  "evidence_refs_n": 488,\n']
    assert len(n_idx) == 1, f"evidence_refs_n line found {len(n_idx)} times"
    new_n = 488 + len(add)
    lines[n_idx[0]] = f'  "evidence_refs_n": {new_n},\n'

    # ---- 3. next_recommendation (prior text preserved) -----------------
    nr_idx = [i for i, l in enumerate(lines)
              if l.startswith('  "next_recommendation": ')]
    assert len(nr_idx) == 1, f"next_recommendation found {len(nr_idx)} times"
    j = nr_idx[0]
    prior_text = lines[j][len('  "next_recommendation": '):].rstrip("\n")
    assert prior_text.endswith('",'), prior_text[-20:]
    prior_value = prior_text[:-1]  # drop the trailing comma, keep closing quote
    lines[j] = (f'  "prior_next_recommendation_before_{RUN_ID}": {prior_value},\n'
                f'  "next_recommendation": {json.dumps(NEW_NEXT)},\n')

    # ---- 4. last_cycle_* ----------------------------------------------
    for key, val in {
        "last_cycle_run_id": str(RUN_ID),
        "last_cycle_role": '"operational_resume_of_53247474609_provider_quota_audit_failure_diagnosis_append_only_repair_and_audit_readiness"',
        "last_cycle_verdict": '"AUDIT_JOB_PROVIDER_QUOTA_FAILURE_DIAGNOSED_APPEND_ONLY_REPAIR_PROVEN_DELIVERABLE_VERIFIED_ITEM2_STILL_NOT_YET_DISCRIMINATING_SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"',
        "new_block": '"operational_resume_53248179644"',
    }.items():
        pat = f'  "{key}": '
        k_idx = [i for i, l in enumerate(lines) if l.startswith(pat)]
        assert len(k_idx) <= 1, f"{key} found {len(k_idx)} times"
        new_line = f'  "{key}": {val},\n'
        if k_idx:
            lines[k_idx[0]] = new_line
        else:  # insert after last_cycle_verdict
            lines.insert(last_idx + 1, new_line)
            last_idx += 1
        if key == "last_cycle_verdict":
            last_idx = k_idx[0] if k_idx else last_idx

    # ---- 5. the new block, appended at the end ------------------------
    assert lines[-1] == "}\n", repr(lines[-1])
    assert lines[-2] == "  }\n", repr(lines[-2])
    lines[-2] = "  },\n"  # terminate the previous top-level key with a comma
    block_json = json.dumps(BLOCK, indent=2, ensure_ascii=False)
    block_lines = ["  " + ln + "\n" for ln in block_json.splitlines()]
    block_lines[0] = f'  "operational_resume_{RUN_ID}": {{\n'
    lines[-1:-1] = block_lines

    text = "".join(lines)
    parsed = json.loads(text)  # validity proof
    assert parsed["evidence_refs_n"] == len(parsed["evidence_refs"]) == new_n, (
        parsed["evidence_refs_n"], len(parsed["evidence_refs"]), new_n)
    missing = [r for r in NEW_REFS if r not in parsed["evidence_refs"]]
    assert not missing, missing
    assert parsed["accepted_run_id"] == 40258497460
    assert parsed["direction_version"] == 68
    assert parsed["cycle_status"] == "COMPLETE"
    assert parsed["continue_recommended"] is False
    STATE.write_text(text, encoding="utf-8")
    print(json.dumps({
        "state_file": "state/evaluation.json",
        "evidence_refs_n": new_n,
        "refs_added": len(add),
        "keys_added": ["prior_next_recommendation_before_53248179644",
                       "operational_resume_53248179644"],
        "keys_updated": ["evidence_refs", "evidence_refs_n", "next_recommendation",
                         "last_cycle_run_id", "last_cycle_role",
                         "last_cycle_verdict", "new_block"],
        "identity_fields_untouched": ["accepted_run_id", "github_run",
                                      "proposed_run_id", "audit_status"],
        "json_valid": True,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
