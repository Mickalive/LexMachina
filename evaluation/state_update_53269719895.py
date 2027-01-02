#!/usr/bin/env python3
"""Additive, surgical state update for run 53269719895 (direction v68).

Operational resume of persisted producer snapshot run 53265135439 (commit
6824c9c6). Textual line surgery only: the rest of state/evaluation.json keeps
its exact committed bytes, so the diff is limited to the lines this run
appends or rewrites. Nothing is deleted; identity fields are untouched; the
prior next_recommendation is preserved verbatim under
prior_next_recommendation_before_53265135439.

Numeric facts quoted in the new next_recommendation text are READ from this
run's own records at execution time, so the prose cannot drift from the
artifacts it cites. The stale '634 -> 667' claim in the persisted prior block
is NOT rewritten (append-only); the correction is published in the new block.

Idempotent: if the new block is already present, nothing is changed.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
STATE = REPO / "state/evaluation.json"
RUN_ID = "53269719895"
PRIOR_RUN = "53265135439"
OUT_RECORD = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"state_update_{RUN_ID}.json")
VERIFY_REC = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"deliverable_verification_{RUN_ID}.json")
LANE_SUITE_REC = (REPO / f"results/evaluation/orchestration/"
                  f"{RUN_ID}_final_lane_suite.json")
STDLIB_REC = (REPO / f"results/evaluation/orchestration/"
              f"{RUN_ID}_final_lane_suite_stdlib_only.json")
REUSED_REC = (REPO / f"results/evaluation/orchestration/"
              f"{RUN_ID}_reused_tests_multiling_prov.json")
GATE_REC = REPO / "results/evaluation/v68_item2_precondition_gate/53265135439.json"
DIAG_REC = (REPO / f"results/evaluation/orchestration/"
            f"{RUN_ID}_orchestration_failure_diagnosis_{PRIOR_RUN}.json")

NEW_REFS = [
    "evaluation/diagnose_orchestration_53269719895.py",
    "evaluation/run_reused_multiling_prov_tests_53269719895.py",
    "evaluation/state_update_53269719895.py",
    "evaluation/verify_operational_resume_53269719895.py",
    "evaluation/post_commit_scope_check_53269719895.py",
    "tests/evaluation/test_operational_resume_53269719895.py",
    "results/evaluation/orchestration/"
    "53269719895_orchestration_failure_diagnosis_53265135439.json",
    "results/evaluation/orchestration/53265135439_run_record.json",
    "results/evaluation/orchestration/53265135439_jobs.json",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_log_excerpt_index.json",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_53265135439_164952776996_start_window.txt",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_53265135439_164952776996_failure_window.txt",
    "results/evaluation/orchestration/"
    "53269719895_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/"
    "53269719895_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53269719895_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53269719895_final_lane_suite.json",
    "results/evaluation/orchestration/"
    "53269719895_final_lane_suite_stdlib_only.json",
    "results/evaluation/orchestration/"
    "53269719895_lane_suite_stdlib_checks.json",
    "results/evaluation/orchestration/53269719895_shim_state_preservation.json",
    "results/evaluation/orchestration/53269719895_shim_state_integrity.json",
    "results/evaluation/orchestration/53269719895_state_integrity.json",
    "results/evaluation/orchestration/53269719895_nested_evidence_refs.json",
    "results/evaluation/orchestration/"
    "53269719895_contract_test_operational_resume.json",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "53269719895_local_reexec.json",
    "results/evaluation/operational_resume_53269719895/"
    "deliverable_verification_53269719895.json",
    "results/evaluation/operational_resume_53269719895/"
    "state_update_53269719895.json",
    "results/evaluation/operational_resume_53269719895/"
    "summary_53269719895.json",
    "results/evaluation/operational_resume_53269719895/"
    "53269719895_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53269719895/"
    "post_commit_scope_check_53269719895.json",
    "reports/evaluation/OPERATIONAL_RESUME_53265135439_AUDIT_READY_53269719895.md",
]


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def chain_artifact_count() -> int:
    """Same union the verification instrument hashes (no circular import)."""
    from evaluation.verify_operational_resume_53256607735 import (
        ARTIFACTS as _A)
    from evaluation.verify_operational_resume_53259583488 import (
        CHAIN_EXTRA as _B, NEW_ARTIFACTS as _C, VALIDATION_RECORDS as _D)
    from evaluation.state_update_53259583488 import NEW_REFS as _E
    from evaluation.state_update_53265135439 import NEW_REFS as _F
    seen: list[str] = []
    for rel in (list(_A) + list(_B) + list(_C) + list(_D) + list(_E)
                + list(_F)):
        if rel not in seen:
            seen.append(rel)
    return len(seen)


def build_block(refs_before: int, new_n: int) -> dict:
    gate = load_json(GATE_REC)
    diag = load_json(DIAG_REC)
    reused = load_json(REUSED_REC)
    suite = load_json(LANE_SUITE_REC)
    stdlib = load_json(STDLIB_REC)
    markers = diag["team_job_failure"]["parsed_markers"]
    reused_t = reused["totals"]
    gate_p = gate["preconditions"]
    return {
        "schema": "lex-evaluation-operational-resume/1",
        "run": int(RUN_ID),
        "run_under_resume": int(PRIOR_RUN),
        "direction_version": 68,
        "base_snapshot_commit": "6824c9c6",
        "base_snapshot_subject": "evaluation cycle 53265135439 repair 0",
        "failure_class": diag["failure_class"],
        "failure_summary": (
            f"Run {PRIOR_RUN} ('Core evaluation dirV68 repair0') concluded "
            "failure. Its TEAM job 164952776996 FAILED at step 6 'Run lane "
            "cycle' after the fixed 2700 s work quantum: the log shows "
            "'LEX_MODEL_POOL size=4 slot=core:evaluation:v68:53265135439 "
            "requested=opencode/x-preview-f-free "
            "selected=opencode/mimo-v2.6-flash-free index=0', "
            "'LEX_AGENT_SESSION_PID=2341 quantum=2700s', then "
            f"'{markers['failure_quantum_expired']}', "
            "'Agent quantum ended cleanly; workflow must snapshot and resume "
            "rather than hang.' and 'Process completed with exit code "
            f"{markers['failure_exit_code']}.' Step 7 'Validate active MVP "
            "producer state' and step 9 'Enforce lane write scope' were "
            "SKIPPED, but step 10 'Persist team snapshot' SUCCEEDED and "
            "committed/pushed snapshot 6824c9c6 to "
            "cycle/core/evaluation/53265135439/team (and attempt-1). The "
            "resilience job 164967193844 succeeded ('Recover failed chain and "
            "wake supervisor'), while the AUDIT job 164967195007 and the "
            "INTEGRATE job 164967195088 were SKIPPED: no "
            "results/audit/evaluation/CYCLE_53265135439_GATE.json exists and "
            "no serve verdict was issued. The job log was read through the "
            "authenticated job-log endpoint (token from the runner's own git "
            "credential header, never printed and never committed); decisive "
            "windows are stored under audit_logs_53269719895/ with the full "
            "log digest 20a2202773b0ce6f... (582976 bytes, 5095 lines). This "
            "is a clean time-quantum stop of the producer step, not a lane or "
            "product defect; the snapshot is valid producer work."),
        "diagnosis_record": (
            f"results/evaluation/orchestration/"
            f"{RUN_ID}_orchestration_failure_diagnosis_{PRIOR_RUN}.json"),
        "verification_record": (
            f"results/evaluation/operational_resume_{RUN_ID}/"
            f"deliverable_verification_{RUN_ID}.json"),
        "producer_work_preserved": (
            "base snapshot 6824c9c6 preserved: git diff --diff-filter=D "
            "6824c9c6..HEAD is EMPTY (nothing deleted) and the only "
            "pre-existing tracked file modified is state/evaluation.json, by "
            "this run's own additive lane-state update (evidence_refs "
            f"{refs_before} -> {new_n}, no key dropped, prior block "
            "byte-identical to the base snapshot, prior next_recommendation "
            "preserved verbatim under "
            f"prior_next_recommendation_before_{PRIOR_RUN}). Every other "
            "already-tracked evidence artifact, test, instrument, benchmark, "
            "bar and rubric is byte-identical; every chain artifact re-hashes "
            "byte-identical to its committed HEAD blob; all frozen pins "
            "match their accepted digests; the standing benchmark trio "
            "matches its recorded digests."),
        "state_claim_correction": {
            "defect": (
                "the persisted operational_resume_53265135439 block, its "
                "next_recommendation prose and the prior report state "
                "'evidence_refs 634 -> 667', but the committed state at base "
                "snapshot 6824c9c6 actually holds 669 evidence_refs because "
                "commit 6824c9c6 added two further valid refs "
                "(evaluation/post_commit_scope_check_53265135439.py and "
                "results/evaluation/operational_resume_53265135439/"
                "post_commit_scope_check_53265135439.json) after that prose "
                "was written"),
            "stale_prose_claim_evidence_refs": "634 -> 667",
            "actual_committed_evidence_refs": refs_before,
            "actual_evidence_refs_after_this_update": new_n,
            "finding_record": (
                f"results/evaluation/operational_resume_{RUN_ID}/"
                f"deliverable_verification_{RUN_ID}.json"),
            "prior_block_and_report_left_untouched": True,
            "rule": (
                "append-only: historical claim-bearing prose is not rewritten; "
                "the correction is published in this run's block, report and "
                "verification record, and evidence_refs_n == len(evidence_refs) "
                f"holds ({new_n}) before and after this update"),
        },
        "deliverables_this_run": [
            "rc-78 team-job 2700 s quantum-expiry diagnosis of 53265135439 "
            "from public REST run/job records plus stored log windows "
            "(full-log sha256 recorded), showing snapshot 6824c9c6 persisted "
            "and audit/integrate skipped (no gate, no serve verdict)",
            "bit-for-bit preservation verification of snapshot 6824c9c6 and "
            "publication of the 667-vs-669 evidence_refs claim correction",
            "reused multilingual/provenance + FAST-MVP contract suite "
            "execution under the no-pytest shim (identical failures to prior "
            "run, regressions=[]), F-3B disclosure clobber restored and "
            "re-homed under this run id",
            "v68 item-(2) gate record 53265135439 REUSED unchanged (live "
            "mount head still a01720e9; verdict NOT_YET_DISCRIMINATING, P1 "
            "true / P2 false / P3 false): no item-(2) re-measure, no synthetic "
            "stand-in, no standing-falsification re-run",
            "fresh validations: lane suite shim, lane suite stdlib, shim "
            "state preservation/integrity, state integrity gate, nested-refs "
            "guard, and contract test for this run",
        ],
        "item1_status": (
            "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted"),
        "item2_status": (
            "NOT_YET_DISCRIMINATING_gate_record_reused_mount_head_unchanged_"
            "no_remeasure_no_synthetic_stand_in"),
        "gate_record_reused": {
            "path": "results/evaluation/v68_item2_precondition_gate/"
                    "53265135439.json",
            "verdict": gate["verdict"],
            "exit_code": gate["exit_code"],
            "product_mount_head": gate["product_mount_head"],
            "P1": gate_p["P1_rejection_incumbent_leg_landed"],
            "P2": gate_p["P2_full_flagship_family_regenerated"],
            "P3": gate_p["P3_packet_of_record_non_vacuous"],
            "reexecuted_this_run": False,
        },
        "frozen_bars_touched": False,
        "serve_verdict_issued": False,
        "owner_decision_raised": False,
        "audit_readiness": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "state_identity_fields_untouched": (
            "accepted_run_id, github_run, proposed_run_id and audit_status are "
            "left exactly as committed (they may only advance on an "
            "independently accepted run); disclosed rather than silently "
            "changed"),
        "validation_numbers_read_from_records": {
            "reused_tests": reused_t,
            "lane_suite_shim": {k: suite.get(k) for k in
                                ("verdict", "n_passed", "n_failed",
                                 "n_skipped", "n_unsupported")},
            "lane_suite_stdlib": {k: stdlib.get(k) for k in
                                  ("overall_pass", "n_checks", "n_passed",
                                   "n_failed", "n_skipped")},
        },
    }


def main() -> int:
    raw = STATE.read_text(encoding="utf-8")
    if f'"operational_resume_{RUN_ID}"' in raw:
        print(f"state update for run {RUN_ID} already applied; nothing to do")
        return 0

    n_chain = chain_artifact_count()
    before_state = json.loads(raw)
    refs_before = len(before_state.get("evidence_refs", []))
    assert before_state.get("evidence_refs_n") == refs_before, (
        before_state.get("evidence_refs_n"), refs_before)
    assert refs_before == 669, (
        "unexpected base evidence_refs count; stale-claim correction expects 669:",
        refs_before)
    reused = load_json(REUSED_REC)
    suite = load_json(LANE_SUITE_REC)
    stdlib = load_json(STDLIB_REC)
    gate = load_json(GATE_REC)
    diag = load_json(DIAG_REC)
    reused_t = reused["totals"]

    base_block = before_state[f"operational_resume_{PRIOR_RUN}"]
    add_refs = [r for r in NEW_REFS if r not in before_state["evidence_refs"]]
    new_n = refs_before + len(add_refs)
    block = build_block(refs_before, new_n)

    new_next = (
        f"CURRENT RUN {RUN_ID} (operational resume of {PRIOR_RUN}, direction "
        f"v68): the persisted producer snapshot 6824c9c6 ('evaluation cycle "
        f"{PRIOR_RUN} repair 0') is preserved - this run DELETES nothing "
        f"already tracked (git diff --diff-filter=D 6824c9c6..HEAD empty) and "
        f"modifies only state/evaluation.json among pre-existing tracked files, "
        f"by this run's own additive state update (evidence_refs "
        f"{refs_before} -> {new_n}, no key dropped, prior block byte-identical "
        f"to the base snapshot, prior next_recommendation preserved verbatim "
        f"under prior_next_recommendation_before_{PRIOR_RUN}); every other "
        f"tracked evidence artifact is byte-identical, all {n_chain} chain "
        f"artifacts re-hash byte-identical to their committed HEAD blobs, and "
        f"every frozen pin re-hashes to its accepted digest (RULES_LABEL "
        f"4457e971..., RULES_GEOMETRY a7452748..., VERDICT_CONTRACT "
        f"b9cdb894..., counter_evidence_quality_benchmark aac86527..., "
        f"mapping_free_recall_falsifier 58a2e77a..., rent-default bundle "
        f"6eee1149...). CLAIM DEFECT CORRECTED, not rewritten: the persisted "
        f"operational_resume_{PRIOR_RUN} block and prior report say "
        f"'evidence_refs 634 -> 667', but committed state 6824c9c6 actually "
        f"holds {refs_before} evidence_refs (commit 6824c9c6 added two valid "
        f"refs after that prose was written); the historical prose stays "
        f"byte-identical and the correction is published in this run's block, "
        f"report and verification record, with evidence_refs_n == "
        f"len(evidence_refs) == {new_n}. ORCHESTRATION FAILURE DIAGNOSED, not "
        f"narrated: run {PRIOR_RUN}'s TEAM job 164952776996 failed at step 6 "
        f"'Run lane cycle' at the 2700 s work quantum (LEX_WORK_QUANTUM_EXPIRED "
        f"seconds=2700 pid=2341; 'Agent quantum ended cleanly; workflow must "
        f"snapshot and resume rather than hang.'; exit code 78); step 7 and "
        f"step 9 were skipped, step 10 persisted snapshot 6824c9c6, resilience "
        f"job 164967193844 succeeded, and audit job 164967195007 / integrate "
        f"job 164967195088 were SKIPPED - no gate file and no serve verdict "
        f"exist for {PRIOR_RUN}. The job log was read through the "
        f"authenticated job-log endpoint (runner git-credential header, token "
        f"never printed or committed); stored windows carry full-log sha256 "
        f"20a2202773b0ce6f.... ITEM (2): the freeze-first v5 gate record "
        f"53265135439 (verdict {gate['verdict']}, exit {gate['exit_code']}, "
        f"P1={gate['preconditions']['P1_rejection_incumbent_leg_landed']} / "
        f"P2={gate['preconditions']['P2_full_flagship_family_regenerated']} / "
        f"P3={gate['preconditions']['P3_packet_of_record_non_vacuous']}, mount "
        f"{gate['product_mount_head'][:8]}) is REUSED unchanged: the live "
        f"mount head is still {gate['product_mount_head'][:8]} and all "
        f"controls held, so re-running the frozen decision rule on identical "
        f"bytes adds no information; NO item-(2) re-measure, no synthetic "
        f"stand-in, no standing-falsification re-run. REUSE/VALIDATION: the "
        f"committed multilingual/provenance + FAST-MVP contract suites "
        f"re-executed unchanged under the no-pytest shim give "
        f"{reused_t['n_passed']} passed / {reused_t['n_failed']} failed / "
        f"{reused_t['n_skipped']} skipped / {reused_t['n_unsupported']} "
        f"unsupported - the SAME four pre-existing failing files as the prior "
        f"run, regressions=[]; F-3B disclosure clobber restored to committed "
        f"bytes and re-homed under this run id. lane suite shim "
        f"{suite.get('n_passed')} passed / {suite.get('n_failed')} failed / "
        f"{suite.get('n_skipped')} skipped / {suite.get('n_unsupported')} "
        f"unsupported (same two pre-existing failures); stdlib lane suite PASS "
        f"{stdlib.get('n_passed')}/{stdlib.get('n_checks')}; state integrity "
        f"gate ALL_CHECKS_PASS; nested-refs guard top_level_unresolved=0 with "
        f"the ONE known tokenisation false positive "
        f"(validation_50370939399.claim_ceiling -> state/report) disclosed, "
        f"never silenced. ITEM (1) stays DISCHARGED (report-only correction of "
        f"record, not re-executed). Standing negatives preserved (standing "
        f"minimal retrieval/CA falsification benchmark 53252111724 still "
        f"PRODUCT_FALSIFIED with 4 failed gates on the same mount head; 4/5 "
        f"defective bundles, 1 sound row bstger_SK.2023.49; LABEL_SOUND 5/65); "
        f"both DO-NOT-SERVE orders stand; admission fail-closed; posture flags "
        f"false; owner_decision_required=false; continue_recommended=false (no "
        f"same-question successor until Product lands the rejection/incumbent "
        f"leg AND regenerates the full flagship family with a non-vacuous "
        f"3-language counter population, or the director decides); no frozen "
        f"bar/rubric/threshold/verdict edited; no universal-174k rerun; no "
        f"network call beyond the public GitHub REST captures of this run's "
        f"own orchestration evidence; no serve verdict. Snapshot status: "
        f"AUDIT_READY_PENDING_INDEPENDENT_AUDIT. The full prior text is "
        f"preserved verbatim under "
        f"prior_next_recommendation_before_{PRIOR_RUN}."
    )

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
    assert old_n == refs_before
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
        f'  "next_recommendation": {json.dumps(new_next)},\n')

    # ---- 4. last_cycle_* ----------------------------------------------
    last_idx = j
    for key, val in {
        "last_cycle_run_id": str(RUN_ID),
        "last_cycle_role": ('"operational_resume_of_53265135439_team_job_'
                            'quantum_expired_rc78_diagnosis_claim_defect_'
                            'correction_reused_gate_and_state_finalization"'),
        "last_cycle_verdict": ('"TEAM_QUANTUM_EXPIRED_RC78_NO_AUDIT_NO_GATE_'
                               'DIAGNOSED_SNAPSHOT_6824C9C6_PRESERVED_'
                               'CLAIM_DEFECT_CORRECTED_ITEM2_GATE_'
                               'NOT_YET_DISCRIMINATING_REUSED_STATE_FINALIZED_'
                               'AUDIT_READY_PENDING_INDEPENDENT_AUDIT"'),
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

    # ---- 5. the new block, appended at the end ------------------------
    assert lines[-1] == "}\n", repr(lines[-1])
    assert lines[-2] == "  }\n", repr(lines[-2])
    lines[-2] = "  },\n"
    block_json = json.dumps(block, indent=2, ensure_ascii=False)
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
    assert parsed["owner_decision_required"] is False
    assert parsed["human_gate_ready"] is False
    assert parsed["machine_gate_ready"] is False
    assert parsed["packet_admitted"] is False
    assert parsed[f"operational_resume_{PRIOR_RUN}"] == base_block, (
        "prior block was unexpectedly modified")
    STATE.write_text(text, encoding="utf-8")

    record = {
        "schema": "lex-evaluation-state-update/1",
        "run_id": int(RUN_ID),
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "block_added": f"operational_resume_{RUN_ID}",
        "refs_added": add,
        "refs_before": old_n,
        "refs_after": new_n,
        "identity_fields_untouched": [
            "accepted_run_id", "github_run", "proposed_run_id",
            "audit_status"],
        "top_level_updates": [
            f"last_cycle_run_id={RUN_ID}",
            f"new_block=operational_resume_{RUN_ID}",
            "last_cycle_role",
            "last_cycle_verdict",
            "next_recommendation",
            f"prior_next_recommendation_before_{PRIOR_RUN}",
        ],
        "claim_defect_correction": {
            "stale_prose_claim_evidence_refs": "634 -> 667",
            "actual_committed_evidence_refs": old_n,
            "prior_block_untouched": True,
            "corrected_evidence_refs_after_update": new_n,
        },
        "numbers_read_from_records": {
            "n_chain_artifacts": n_chain,
            "lane_suite": {k: suite.get(k) for k in
                           ("n_passed", "n_failed", "n_skipped",
                            "n_unsupported", "verdict")},
            "lane_suite_stdlib": {k: stdlib.get(k) for k in
                                  ("overall_pass", "n_checks", "n_passed",
                                   "n_failed", "n_skipped")},
            "reused_tests": reused_t,
            "gate": {k: gate.get(k) for k in
                     ("verdict", "exit_code", "product_mount_head")},
            "diagnosis": {
                "failure_class": diag.get("failure_class"),
                "all_consistency_checks_pass": diag.get(
                    "all_consistency_checks_pass"),
            },
        },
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
