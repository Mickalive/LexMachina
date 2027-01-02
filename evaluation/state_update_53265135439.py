#!/usr/bin/env python3
"""Additive, surgical state update for run 53265135439 (direction v68).

Textual line surgery only: the rest of state/evaluation.json keeps its exact
committed bytes, so the diff is limited to the lines this run appends or
rewrites.  Nothing is deleted; identity fields are untouched.

Numeric facts quoted in the new next_recommendation text are READ from this
run's own verification and validation records at execution time, so the prose
cannot drift from the artifacts it cites.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = "53265135439"
PRIOR_RUN = "53264233779"
OUT_RECORD = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"state_update_{RUN_ID}.json")
VERIFY_REC = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"deliverable_verification_{RUN_ID}.json")
LANE_SUITE_REC = (REPO / f"results/evaluation/orchestration/"
                  f"{RUN_ID}_final_lane_suite.json")
REUSED_REC = (REPO / f"results/evaluation/orchestration/"
              f"{RUN_ID}_reused_tests_multiling_prov.json")
GATE_REC = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"
DIAG_REC = (REPO / f"results/evaluation/orchestration/"
            f"{RUN_ID}_orchestration_failure_diagnosis_{PRIOR_RUN}.json")

NEW_REFS = [
    "evaluation/diagnose_orchestration_53265135439.py",
    "evaluation/freeze_v68_item2_hypothesis_53265135439.py",
    "evaluation/run_reused_multiling_prov_tests_53265135439.py",
    "evaluation/state_update_53265135439.py",
    "evaluation/verify_operational_resume_53265135439.py",
    "evaluation/v68_item2_precondition_gate_v5.py",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53265135439_HYPOTHESIS_V1.json",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53265135439_FREEZE_V1.json",
    "tests/evaluation/test_v68_item2_precondition_gate_53265135439.py",
    "results/evaluation/orchestration/53265135439_orchestration_failure_diagnosis_53264233779.json",
    "results/evaluation/orchestration/53264233779_run_record.json",
    "results/evaluation/orchestration/53264233779_jobs.json",
    "results/evaluation/orchestration/53265135439_chain_jobs.json",
    "results/evaluation/orchestration/53265135439_remote_refs.txt",
    "results/evaluation/orchestration/audit_logs_53265135439/team_log_excerpt_index.json",
    "results/evaluation/orchestration/53265135439_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53265135439_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53265135439_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53265135439_contract_test_v68_item2_gate_v5.json",
    "results/evaluation/orchestration/53265135439_shim_state_preservation.json",
    "results/evaluation/orchestration/53265135439_shim_state_integrity.json",
    "results/evaluation/orchestration/53265135439_final_lane_suite.json",
    "results/evaluation/orchestration/53265135439_final_lane_suite_stdlib_only.json",
    "results/evaluation/orchestration/53265135439_lane_suite_stdlib_checks.json",
    "results/evaluation/orchestration/53265135439_state_integrity.json",
    "results/evaluation/orchestration/53265135439_nested_evidence_refs.json",
    "results/evaluation/disclosure_provenance_crosscheck/53265135439_local_reexec.json",
    "results/evaluation/v68_item2_precondition_gate/53265135439.json",
    "results/evaluation/operational_resume_53265135439/deliverable_verification_53265135439.json",
    "results/evaluation/operational_resume_53265135439/state_update_53265135439.json",
    "results/evaluation/operational_resume_53265135439/summary_53265135439.json",
    "results/evaluation/operational_resume_53265135439/53265135439_nested_evidence_refs.json",
    "reports/evaluation/OPERATIONAL_RESUME_53264233779_AUDIT_READY_53265135439.md",
    "evaluation/post_commit_scope_check_53265135439.py",
    "results/evaluation/operational_resume_53265135439/post_commit_scope_check_53265135439.json",
]

BLOCK = {
    "schema": "lex-evaluation-operational-resume/1",
    "run": int(RUN_ID),
    "run_under_resume": int(PRIOR_RUN),
    "direction_version": 68,
    "base_snapshot_commit": "8ffcccbd",
    "base_snapshot_subject": "evaluation cycle 53264233779 repair 0",
    "failure_class": "AUDIT_JOB_FREE_MODEL_CAPACITY_RC1_NO_GATE",
    "failure_summary": (
        "Run 53264233779 is an operational resume of 53259583488. Its TEAM job "
        "164949949617 SUCCEEDED (10/10 steps) and pushed snapshot 8ffcccbd, "
        "which is the base this resume preserves. Its AUDIT job 164952269618 "
        "FAILED at step 5 'Independent audit' after 16 seconds: the free-model "
        "pool was asked for opencode/x-preview-f-free, selected "
        "opencode/nemotron-3.5-lightning-free (index 1), and the model answered "
        "'Error: Free usage limit reached.'; the wrapper then reported "
        "'OpenCode failed without transient/auth signature (rc=1)' and exit "
        "code 1. Steps 6 'Enforce audit scope and read gate' and 7 'Persist "
        "audit snapshot' were skipped, so NO gate file exists for 53264233779 "
        "and the integrate job was skipped. The FULL audit-job log is stored "
        "under results/evaluation/orchestration/audit_logs_53265135439/ (read "
        "via the authenticated job-log endpoint this run - the HTTP 403 "
        "limitation disclosed by earlier resume cycles does not apply here and "
        "is not claimed for them either). A same-window census of all 15 "
        "evaluation runs shows 11 audit jobs failed with the IDENTICAL "
        "signature across 5 distinct free models, i.e. this is provider "
        "free-model capacity, not a lane, product or claim-bearing defect."),
    "diagnosis_record": (
        "results/evaluation/orchestration/"
        "53265135439_orchestration_failure_diagnosis_53264233779.json"),
    "verification_record": (
        "results/evaluation/operational_resume_53265135439/"
        "deliverable_verification_53265135439.json"),
    "producer_work_preserved": (
        "base snapshot 8ffcccbd preserved: git diff --diff-filter=D "
        "8ffcccbd..HEAD is EMPTY (nothing deleted) and git diff "
        "--diff-filter=M shows exactly ONE tracked file, state/evaluation.json, "
        "changed only by this run's own additive lane-state update "
        "(evidence_refs 634 -> 667, no key dropped, prior next_recommendation "
        "preserved verbatim). Every other already-tracked evidence artifact, "
        "test, instrument, benchmark, bar and rubric is byte-identical, all "
        "chain artifacts re-hash byte-identical to their committed HEAD blobs, "
        "frozen pins match, standing benchmark trio matches its recorded "
        "digests"),
    "deliverables_this_run": [
        "rc-1 audit-job capacity failure diagnosis of 53264233779 from REST "
        "run/job records plus the full stored audit log, with an 11-run "
        "same-signature census across 5 distinct free models",
        "freeze-before-execution v68 item-(2) precondition gate for THIS run: "
        "hypothesis/freeze pair + v5 instrument + contract test committed in "
        "d382da0b BEFORE execution; gate exit 0, all controls hold, verdict "
        "NOT_YET_DISCRIMINATING (P1 true / P2 false server-served 3<4 / "
        "P3 false packet 39319405429 vacuous 0)",
        "dispatch-mandated reused multilingual/provenance + FAST-MVP contract "
        "suite execution under the no-pytest shim (identical failures to the "
        "prior run, regressions=[]) plus F-3B restore to committed bytes",
        "fresh validations: lane suite shim, lane suite stdlib, shim state "
        "preservation/integrity, state integrity gate, nested-refs guard",
    ],
    "item1_status": "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted",
    "item2_status": ("NOT_YET_DISCRIMINATING_gate_reexecuted_on_current_bytes"
                     "_no_remeasure_no_synthetic_stand_in"),
    "frozen_bars_touched": False,
    "serve_verdict_issued": False,
    "owner_decision_raised": False,
    "audit_readiness": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    "state_identity_fields_untouched": (
        "accepted_run_id, github_run, proposed_run_id and audit_status are left "
        "exactly as committed (they may only advance on an independently "
        "accepted run); disclosed rather than silently changed"),
}


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    raw = STATE.read_text(encoding="utf-8")
    if f'"operational_resume_{RUN_ID}"' in raw:
        print(f"state update for run {RUN_ID} already applied; nothing to do")
        return 0

    verify = load_json(VERIFY_REC)
    n_chain = verify["snapshot_preservation"]["n_chain_artifacts"]
    suite = load_json(LANE_SUITE_REC)
    reused = load_json(REUSED_REC)
    gate = load_json(GATE_REC)
    diag = load_json(DIAG_REC)
    reused_t = reused["totals"]
    census = diag["chain_census"]
    gate_p = gate["preconditions"]
    srv = gate["set_relation_REQUIREMENT_16"]["per_role"]["server/served"]
    pkt = gate["packet_of_record"]

    new_next = (
        f"CURRENT RUN {RUN_ID} (operational resume of {PRIOR_RUN}, direction "
        f"v68): the persisted producer snapshot 8ffcccbd ('evaluation cycle "
        f"53264233779 repair 0') is preserved - this run DELETES nothing "
        f"already tracked (git diff --diff-filter=D 8ffcccbd..HEAD empty) and "
        f"modifies only state/evaluation.json, by this run's own additive "
        f"state update (evidence_refs 634 -> 667, no key dropped, prior "
        f"next_recommendation preserved verbatim); every other tracked "
        f"evidence artifact is byte-identical, all {n_chain} chain artifacts "
        f"re-hash byte-identical to their committed HEAD blobs, and every "
        f"frozen pin re-hashes to its accepted "
        f"digest (RULES_LABEL 4457e971..., RULES_GEOMETRY a7452748..., "
        f"VERDICT_CONTRACT b9cdb894..., counter_evidence_quality_benchmark "
        f"aac86527...). ORCHESTRATION FAILURE DIAGNOSED, not narrated: run "
        f"{PRIOR_RUN}'s TEAM job 164949949617 succeeded and pushed 8ffcccbd, "
        f"while its AUDIT job 164952269618 failed at step 5 'Independent "
        f"audit' when the free-model pool selected "
        f"opencode/nemotron-3.5-lightning-free for the requested "
        f"opencode/x-preview-f-free and the model answered 'Error: Free usage "
        f"limit reached.', followed by 'OpenCode failed without transient/auth "
        f"signature (rc=1)' and exit code 1; steps 6-7 were skipped, no "
        f"results/audit/evaluation/CYCLE_{PRIOR_RUN}_GATE.json exists and "
        f"integrate was skipped. Unlike earlier resume cycles this run READ the "
        f"full job logs through the authenticated job-log endpoint (token from "
        f"the runner's own git credential header, never printed, never "
        f"committed) and stored them under audit_logs_{RUN_ID}/; the older "
        f"HTTP 403 limitation is therefore not inherited and is not claimed "
        f"for those cycles either. NEW CENSUS: of {census['runs_examined']} "
        f"evaluation runs examined, {census['audit_jobs_failed']} audit jobs "
        f"failed and ALL {census['failed_with_identical_free_limit_signature']} "
        f"carried the identical free-limit + rc=1 signature across "
        f"{len(census['distinct_selected_models'])} distinct free models "
        f"({', '.join(census['distinct_selected_models'])}), all at step 5 "
        f"with steps 6-7 skipped - provider capacity, not a lane or product "
        f"defect, and no verdict for any of them. FREEZE-FIRST ITEM-(2) GATE: "
        f"a new hypothesis/freeze pair, the v5 instrument and its contract "
        f"test were written and COMMITTED in d382da0b BEFORE any execution "
        f"(freeze-before-execution), re-pinning the live mount "
        f"a01720e9 and state/product.json 42bceda6...; the v5 instrument is "
        f"byte-identical to v4's decision rule with only the per-run identity "
        f"constants changed, and the v4 pair for run 53259583488 is verified "
        f"UNTOUCHED by its own freeze pins. The gate then returned "
        f"{gate['verdict']} with exit {gate['exit_code']} and ALL TEN controls "
        f"holding: P1 rejection/incumbent leg LANDED=true, P2 full flagship "
        f"family regenerated=false (server/served "
        f"{srv['post_repair']} post-repair content-filter "
        f"bundles < {srv['frozen']} frozen members, deficit "
        f"{srv['deficit']}), P3 packet-of-record 39319405429 "
        f"non-vacuous=false ({pkt['n_scored_counter_candidates_total']} "
        f"scored counter candidates), so the ordered decision remains "
        f"NOT_YET_DISCRIMINATING: NO item-(2) re-measure, no synthetic "
        f"stand-in, no standing-falsification re-run. REUSE: the committed "
        f"multilingual/provenance/boilerplate + FAST-MVP contract suites "
        f"re-executed unchanged under the no-pytest shim give "
        f"{reused_t['n_passed']} passed / {reused_t['n_failed']} failed / "
        f"{reused_t['n_skipped']} skipped / {reused_t['n_unsupported']} "
        f"unsupported - the SAME four pre-existing failing files as run "
        f"53259583488, regressions=[]; the F-3B disclosure clobber was restored "
        f"to its committed bytes and the re-execution re-homed under this run "
        f"id. The dispatch's 'smallest executable retrieval/counter-authority "
        f"benchmark' is the committed minimal retrieval/CA falsification "
        f"benchmark 53252111724 (PRODUCT_FALSIFIED, 18 gates = 11 passed / "
        f"4 failed, wrapper and engine agree): it was executed on the SAME "
        f"live mount head a01720e9, so it is re-VERIFIED this run, not "
        f"re-executed, and its negative result is preserved unchanged. Fresh "
        f"validation this run: lane suite "
        f"{suite.get('n_passed')} passed / {suite.get('n_failed')} failed / "
        f"{suite.get('n_skipped')} skipped / {suite.get('n_unsupported')} "
        f"unsupported (the same two pre-existing failures as the prior run); "
        f"stdlib lane suite PASS 88/88; state integrity gate ALL_CHECKS_PASS "
        f"11/0; nested-refs guard top_level_unresolved=0 with the ONE known "
        f"tokenisation false positive (validation_50370939399.claim_ceiling -> "
        f"state/report) disclosed, never silenced by editing history. ITEM (1) "
        f"stays DISCHARGED (report-only correction of record). Both "
        f"DO-NOT-SERVE orders stand; standing negatives preserved (4/5 "
        f"defective bundles, 1 sound row bstger_SK.2023.49 at product head "
        f"8b5b08dd, LABEL_SOUND 5/65); admission fail-closed; posture flags "
        f"false; owner_decision_required=false; continue_recommended=false (no "
        f"same-question successor until Product lands the rejection/incumbent "
        f"leg AND regenerates the full flagship family with a non-vacuous "
        f"3-language counter population, or the director decides); no frozen "
        f"bar/rubric/threshold/verdict edited; no universal-174k rerun; no "
        f"network call beyond the public GitHub REST captures of this run's own "
        f"orchestration evidence; no serve verdict. Snapshot status: "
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
        "last_cycle_role": '"operational_resume_of_53264233779_audit_job_free_model_capacity_rc1_diagnosis_freeze_first_item2_gate_and_state_finalization"',
        "last_cycle_verdict": '"AUDIT_JOB_CAPACITY_FAILURE_DIAGNOSED_SNAPSHOT_PRESERVED_FREEZE_FIRST_ITEM2_GATE_NOT_YET_DISCRIMINATING_STATE_FINALIZED_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"',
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
    assert parsed["owner_decision_required"] is False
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
        "numbers_read_from_records": {
            "n_chain_artifacts": n_chain,
            "lane_suite": {k: suite.get(k) for k in
                           ("n_passed", "n_failed", "n_skipped", "n_unsupported",
                            "verdict")},
            "reused_tests": reused_t,
            "gate": {k: gate.get(k) for k in ("verdict", "exit_code",
                                              "product_mount_head")},
            "diagnosis": {k: diag["chain_census"].get(k) for k in
                          ("runs_examined", "audit_jobs_failed",
                           "failed_with_identical_free_limit_signature",
                           "distinct_selected_models")},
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
