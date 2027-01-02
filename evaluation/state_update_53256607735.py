#!/usr/bin/env python3
"""Additive, surgical state update for run 53256607735 (direction v68).

Textual line surgery only: the rest of state/evaluation.json keeps its exact
committed bytes, so the diff is limited to the lines this run appends or
rewrites.  Nothing is deleted; identity fields are untouched.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = "53256607735"
PRIOR_RUN = "53255817062"
OUT_RECORD = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"state_update_{RUN_ID}.json")

NEW_REFS = [
    "evaluation/diagnose_orchestration_53256607735.py",
    "evaluation/state_update_53256607735.py",
    "evaluation/run_reused_multiling_prov_tests_53256607735.py",
    "evaluation/verify_operational_resume_53256607735.py",
    "results/evaluation/operational_resume_53256607735/run_53255817062.json",
    "results/evaluation/operational_resume_53256607735/run_53255817062_jobs.json",
    "results/evaluation/operational_resume_53256607735/audit_annotations_164925141025.json",
    "results/evaluation/operational_resume_53256607735/rest_capture_meta_53255817062.json",
    "results/evaluation/operational_resume_53256607735/orchestration_failure_diagnosis_53255817062.json",
    "results/evaluation/operational_resume_53256607735/deliverable_verification_53256607735.json",
    "results/evaluation/operational_resume_53256607735/53256607735_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53256607735/state_update_53256607735.json",
    "results/evaluation/operational_resume_53256607735/summary_53256607735.json",
    "results/evaluation/orchestration/53256607735_state_integrity.json",
    "results/evaluation/orchestration/53256607735_shim_state_preservation.json",
    "results/evaluation/orchestration/53256607735_shim_state_integrity.json",
    "results/evaluation/orchestration/53256607735_final_lane_suite.json",
    "results/evaluation/orchestration/53256607735_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53256607735_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53256607735_fast_mvp_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/53256607735_local_reexec.json",
    "reports/evaluation/OPERATIONAL_RESUME_53255817062_AUDIT_READY_53256607735.md",
]

NEW_NEXT = (
    "CURRENT RUN 53256607735 (operational resume of 53255817062, direction v68): "
    "the persisted producer snapshot 2f1437ae (evaluation cycle 53255817062 repair 0) "
    "is preserved - all 71 chain artifacts re-hash byte-identical to their committed "
    "HEAD blobs this run and all 8 frozen pins re-hash to their accepted digests "
    "(RULES_LABEL 4457e971..., RULES_GEOMETRY a7452748..., VERDICT_CONTRACT "
    "b9cdb894..., counter_evidence_quality_benchmark aac86527..., "
    "mapping_free_recall_falsifier 58a2e77a..., correction hypothesis 54056440..., "
    "correction freeze 6b8f6c88..., rent-default bundle 6eee1149...). ORCHESTRATION "
    "FAILURE DIAGNOSED from public GitHub REST jobs of 53255817062: team job "
    "164923352712 SUCCEEDED on all 10 workflow steps (state validation step 7, write "
    "scope step 9, snapshot step 10 passed and pushed 2f1437ae); audit job 164925141025 "
    "FAILED at step 5 Independent audit in 16s (05:52:06-05:52:22Z), steps 6/7 skipped, "
    "integrate skipped; resilience job 164925799510 succeeded and dispatched this "
    "resume. No /audit branch ref exists for 53255817062 (only team and "
    "team-attempt-1) and no CYCLE_53255817062_GATE.json exists in tree or fetched git "
    "history. Job logs are HTTP 403 and the only annotation is 'Process completed with "
    "exit code 1.', so the sub-step root cause is INFERRED as provider/quota/transient "
    "class - the FIFTH consecutive audit-step-5 failure in this chain (53247474609, "
    "53252862134, 53253859913, 53254848073, 53255817062) - NOT a producer, evidence or "
    "write-scope defect; no verdict was issued for 53255817062. DELIVERABLE VERIFIED, "
    "NOT REWRITTEN: 71 chain artifacts (the 49 verified by 53255817062 plus its 22 "
    "added artifacts; 53252111724 wrapper/engine/report 75e4ed97/5872e85d/760cb4cd) "
    "sha256-match their committed HEAD blobs; wrapper and engine agree "
    "(PRODUCT_FALSIFIED, exit 1, 18 gates = 11 passed / 4 failed / 3 reported, 3 "
    "questions, input_drift=[], run_valid=true, product mount head a01720e9...); all 8 "
    "frozen pins re-hash to accepted digests; mount head unchanged. FRESH VALIDATION: "
    "state_integrity ALL_CHECKS_PASS 11/11; shim state preservation 5 passed / 1 failed "
    "(the pre-existing identity-pin failure; identity fields untouched); shim state "
    "integrity SHIM_PASS 2/0/10; final lane suite 40 passed / 2 failed / 1 skipped / 12 "
    "unsupported (same 2 standing failures as accepted base ea98384e); reused "
    "multilingual/provenance/boilerplate + FAST-MVP contract suites 107 passed / 4 "
    "failed / 0 skipped / 6 unsupported (the same 4 pre-existing failing files: "
    "test_mount_provenance_gate, test_multilingual_counter_probe_validity, "
    "test_v68_item2_precondition_gate, test_v68_item2_precondition_gate_50370939399), "
    "regressions=[], disclosure clobber restored byte-identically 07dff416 and re-homed "
    "under 53256607735. ITEM (1) stays DISCHARGED (report-only correction of record). "
    "ITEM (2) stays NOT_YET_DISCRIMINATING: product mount unchanged a01720e9, P2/P3 "
    "false; no re-measure, no synthetic stand-in, no standing-falsification re-run. "
    "Both DO-NOT-SERVE orders stand; admission fail-closed; posture flags false; "
    "owner_decision_required=false; continue_recommended=false (no same-question "
    "successor until Product lands the rejection/incumbent leg + full-family "
    "regeneration); no frozen bar/rubric/threshold/verdict edited; no 174k rerun; no "
    "serve verdict. Snapshot status: AUDIT_READY_PENDING_INDEPENDENT_AUDIT. The full "
    "prior text is preserved verbatim under "
    "prior_next_recommendation_before_53255817062."
)

BLOCK = {
    "schema": "lex-evaluation-operational-resume/1",
    "run": int(RUN_ID),
    "run_under_resume": int(PRIOR_RUN),
    "direction_version": 68,
    "base_snapshot_commit": "2f1437ae454591b7e1b3f01bd0d87ccd91356fda",
    "base_snapshot_subject": "evaluation cycle 53255817062 repair 0",
    "failure_class": "AUDIT_JOB_FAILED_BEFORE_GATE_NO_VERDICT_ISSUED",
    "failure_summary": (
        "Run 53255817062 team job 164923352712 succeeded all 10 workflow steps (state "
        "validation and write scope passed; snapshot 2f1437ae pushed); audit job "
        "164925141025 failed at step 5 Independent audit in 16s (05:52:06-05:52:22Z), "
        "steps 6/7 skipped, integrate skipped, resilience 164925799510 succeeded and "
        "dispatched this resume; no audit branch or CYCLE_53255817062_GATE.json exists; "
        "job logs HTTP 403, root cause INFERRED provider/quota/transient class, not a "
        "producer/evidence defect. Fifth consecutive audit-step-5 failure in this chain. "
        "No verdict issued."),
    "diagnosis_record": (
        "results/evaluation/operational_resume_53256607735/"
        "orchestration_failure_diagnosis_53255817062.json"),
    "verification_record": (
        "results/evaluation/operational_resume_53256607735/"
        "deliverable_verification_53256607735.json"),
    "producer_work_preserved": (
        "71/71 chain artifacts sha256-match committed HEAD blobs; 53252111724 "
        "wrapper/engine agree; 8/8 frozen pins match; mount head a01720e9 unchanged; "
        "nothing rewritten"),
    "repairs_applied_this_run": [
        "preserved all valid completed work from snapshot 2f1437ae untouched",
        "added 22 evidence_refs and set evidence_refs_n == len(evidence_refs)",
        "advanced top-level last_cycle_run_id/new_block/last_cycle_role/last_cycle_verdict/next_recommendation",
        "recorded fresh 53256607735 validation/verification artifacts in lane state",
    ],
    "fresh_validations": {
        "state_integrity": (
            "results/evaluation/orchestration/53256607735_state_integrity.json -> "
            "ALL_CHECKS_PASS (11/11)"),
        "shim_state_preservation": "5 passed / 1 failed (pre-existing identity-pin) / 0 unsupported",
        "shim_state_integrity": "SHIM_PASS (2 passed / 0 failed / 10 unsupported)",
        "final_lane_suite": (
            "results/evaluation/orchestration/53256607735_final_lane_suite.json -> "
            "40 passed / 2 failed / 1 skipped / 12 unsupported (same 2 standing failures)"),
        "reused_tests_multiling_prov_fastmvp": (
            "results/evaluation/orchestration/53256607735_reused_tests_multiling_prov.json -> "
            "107 passed / 4 failed / 0 skipped / 6 unsupported (same 4 pre-existing)"),
        "disclosure_clobber_restored_byte_identical": True,
    },
    "item1_status": "DISCHARGED_report_only_correction_of_record_preserved",
    "item2_status": "NOT_YET_DISCRIMINATING_product_precondition_not_met_no_remeasure",
    "frozen_bars_touched": False,
    "serve_verdict_issued": False,
    "owner_decision_raised": False,
    "audit_readiness": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    "pre_existing_test_failures_disclosed": {
        "test": (
            "tests/evaluation/test_state_preservation_guard.py::"
            "test_root_and_lane_state_carry_the_same_run_identity"),
        "reason": (
            "Pinned test expects accepted_run_id==40159747851 and "
            "github_run/proposed_run_id=='40258497460'; committed state carries "
            "accepted_run_id 40258497460 and github_run/proposed_run_id 50370939399; "
            "unchanged by this run; identity fields left untouched per state identity field rule."),
        "introduced_by_this_run": False,
    },
    "nested_refs_guard": {
        "record": (
            "results/evaluation/operational_resume_53256607735/"
            "53256607735_nested_evidence_refs.json"),
        "top_level": "0 unresolved at top level",
        "nested_false_positive_disclosed": (
            "verdict UNRESOLVED_REFS_PRESENT with n_unresolved=1 is the SAME pre-existing "
            "nested token 'state/report' from $.validation_50370939399.claim_ceiling, "
            "annotated, present since run 50370939399 and NOT caused by this run; the old "
            "block is historical and is not edited to silence it"),
        "state_integrity": "results/evaluation/orchestration/53256607735_state_integrity.json",
    },
    "state_identity_fields_untouched": (
        "accepted_run_id, github_run, proposed_run_id and audit_status are left exactly "
        "as committed (they may only advance on an independently accepted run); disclosed "
        "rather than silently changed"),
}


def main() -> int:
    raw = STATE.read_text(encoding="utf-8")
    if f'"operational_resume_{RUN_ID}"' in raw:
        print(f"state update for run {RUN_ID} already applied; nothing to do")
        return 0
    lines = raw.splitlines(keepends=True)

    # ---- 1. evidence_refs: append -------------------------------------
    start = next(i for i, l in enumerate(lines) if l == '  "evidence_refs": [\n')
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "  ],\n")
    existing = json.loads("[" + "".join(
        l.strip() for l in lines[start + 1:end]
    ).strip().strip(",") + "]") if end > start + 1 else []
    add = [r for r in NEW_REFS if r not in existing]
    if end > start + 1 and not lines[end - 1].rstrip("\n").endswith(","):
        lines[end - 1] = lines[end - 1].rstrip("\n") + ",\n"
    ref_lines = [f'    "{r}"' + ("," if k < len(add) - 1 else "") + "\n"
                 for k, r in enumerate(add)]
    lines[end:end] = ref_lines

    # ---- 2. evidence_refs_n -------------------------------------------
    n_idx = [i for i, l in enumerate(lines)
             if l.startswith('  "evidence_refs_n": ')]
    assert len(n_idx) == 1, f"evidence_refs_n line found {len(n_idx)} times"
    old_n = int(lines[n_idx[0]].split(":", 1)[1].strip().rstrip(","))
    new_n = old_n + len(add)
    lines[n_idx[0]] = f'  "evidence_refs_n": {new_n},\n'

    # ---- 3. next_recommendation (prior text preserved) -----------------
    nr_idx = [i for i, l in enumerate(lines)
              if l.startswith('  "next_recommendation": ')]
    assert len(nr_idx) == 1, f"next_recommendation found {len(nr_idx)} times"
    j = nr_idx[0]
    prior_text = lines[j][len('  "next_recommendation": '):].rstrip("\n")
    assert prior_text.endswith('",'), prior_text[-20:]
    prior_value = prior_text[:-1]
    lines[j] = (
        f'  "prior_next_recommendation_before_{PRIOR_RUN}": {prior_value},\n'
        f'  "next_recommendation": {json.dumps(NEW_NEXT)},\n')

    # ---- 4. last_cycle_* ----------------------------------------------
    last_idx = j
    for key, val in {
        "last_cycle_run_id": str(RUN_ID),
        "last_cycle_role": '"operational_resume_of_53255817062_audit_job_failure_diagnosis_and_state_finalization"',
        "last_cycle_verdict": '"AUDIT_JOB_FAILED_BEFORE_GATE_DIAGNOSED_DELIVERABLE_VERIFIED_STATE_FINALIZED_SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"',
        "new_block": f'"operational_resume_{RUN_ID}"',
    }.items():
        pat = f'  "{key}": '
        k_idx = [i for i, l in enumerate(lines) if l.startswith(pat)]
        assert len(k_idx) <= 1, f"{key} found {len(k_idx)} times"
        new_line = f'  "{key}": {val},\n'
        if k_idx:
            lines[k_idx[0]] = new_line
        else:
            lines.insert(last_idx + 1, new_line)
            last_idx += 1
        if key == "last_cycle_verdict":
            last_idx = k_idx[0] if k_idx else last_idx

    # ---- 5. the new block, appended at the end ------------------------
    assert lines[-1] == "}\n", repr(lines[-1])
    assert lines[-2] == "  }\n", repr(lines[-2])
    lines[-2] = "  },\n"
    block_json = json.dumps(BLOCK, indent=2, ensure_ascii=False)
    block_lines = ["  " + ln + "\n" for ln in block_json.splitlines()]
    block_lines[0] = f'  "operational_resume_{RUN_ID}": {{\n'
    lines[-1:-1] = block_lines

    text = "".join(lines)
    parsed = json.loads(text)
    assert parsed["evidence_refs_n"] == len(parsed["evidence_refs"]) == new_n, (
        parsed["evidence_refs_n"], len(parsed["evidence_refs"]), new_n)
    missing = [r for r in NEW_REFS if r not in parsed["evidence_refs"]]
    assert not missing, missing
    assert parsed["accepted_run_id"] == 40258497460
    assert parsed["direction_version"] == 68
    assert parsed["cycle_status"] == "COMPLETE"
    assert parsed["continue_recommended"] is False
    STATE.write_text(text, encoding="utf-8")

    record = {
        "schema": "lex-evaluation-state-update/1",
        "run_id": int(RUN_ID),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "block_added": f"operational_resume_{RUN_ID}",
        "refs_added": add,
        "refs_before": old_n,
        "refs_after": new_n,
        "identity_fields_untouched": [
            "accepted_run_id", "github_run", "proposed_run_id", "audit_status"],
        "top_level_updates": [
            f"last_cycle_run_id={RUN_ID}",
            f"new_block=operational_resume_{RUN_ID}",
            "last_cycle_role",
            "last_cycle_verdict",
            "next_recommendation",
            f"prior_next_recommendation_before_{PRIOR_RUN}",
        ],
    }
    OUT_RECORD.parent.mkdir(parents=True, exist_ok=True)
    OUT_RECORD.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    print(json.dumps({
        "state_file": "state/evaluation.json",
        "refs_added": len(add),
        "refs_before": old_n,
        "refs_after": new_n,
        "record": str(OUT_RECORD.relative_to(REPO)),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
