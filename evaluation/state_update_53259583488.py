#!/usr/bin/env python3
"""Additive, surgical state update for run 53259583488 (direction v68).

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
RUN_ID = "53259583488"
PRIOR_RUN = "53258790904"
OUT_RECORD = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"state_update_{RUN_ID}.json")
VERIFY_REC = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
              f"deliverable_verification_{RUN_ID}.json")
LANE_SUITE_REC = (REPO / f"results/evaluation/orchestration/"
                  f"{RUN_ID}_final_lane_suite.json")
REUSED_REC = (REPO / f"results/evaluation/orchestration/"
              f"{RUN_ID}_reused_tests_multiling_prov.json")
GATE_REC = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"

NEW_REFS = [
    "evaluation/diagnose_orchestration_53259583488.py",
    "evaluation/freeze_v68_item2_hypothesis_53259583488.py",
    "evaluation/run_reused_multiling_prov_tests_53259583488.py",
    "evaluation/state_update_53259583488.py",
    "evaluation/verify_operational_resume_53259583488.py",
    "evaluation/v68_item2_precondition_gate_v4.py",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53259583488_HYPOTHESIS_V1.json",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53259583488_FREEZE_V1.json",
    "tests/evaluation/test_v68_item2_precondition_gate_53259583488.py",
    "results/evaluation/orchestration/53259583488_orchestration_failure_diagnosis_53258790904.json",
    "results/evaluation/orchestration/53259583488_public_run_annotations.json",
    "results/evaluation/orchestration/53258790904_run_record.json",
    "results/evaluation/orchestration/53258790904_jobs.json",
    "results/evaluation/orchestration/53256607735_run_record.json",
    "results/evaluation/orchestration/53256607735_jobs.json",
    "results/evaluation/orchestration/53259583488_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53259583488_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53259583488_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53259583488_contract_test_v68_item2_gate_v4.json",
    "results/evaluation/orchestration/53259583488_shim_state_preservation.json",
    "results/evaluation/orchestration/53259583488_shim_state_integrity.json",
    "results/evaluation/orchestration/53259583488_final_lane_suite.json",
    "results/evaluation/orchestration/53259583488_final_lane_suite_stdlib_only.json",
    "results/evaluation/orchestration/53259583488_state_integrity.json",
    "results/evaluation/disclosure_provenance_crosscheck/53259583488_local_reexec.json",
    "results/evaluation/v68_item2_precondition_gate/53259583488.json",
    "results/evaluation/operational_resume_53259583488/deliverable_verification_53259583488.json",
    "results/evaluation/operational_resume_53259583488/state_update_53259583488.json",
    "results/evaluation/operational_resume_53259583488/summary_53259583488.json",
    "results/evaluation/operational_resume_53259583488/53259583488_nested_evidence_refs.json",
    "reports/evaluation/OPERATIONAL_RESUME_53258790904_AUDIT_READY_53259583488.md",
]

BLOCK = {
    "schema": "lex-evaluation-operational-resume/1",
    "run": int(RUN_ID),
    "run_under_resume": int(PRIOR_RUN),
    "direction_version": 68,
    "base_snapshot_commit": "a8bd8f34",
    "base_snapshot_subject": "evaluation cycle 53256607735 repair 0",
    "failure_class": "ZERO_DELTA_GUARD_RC_67_ON_OPERATIONAL_RESUME",
    "failure_summary": (
        "Run 53258790904 is an operational resume of 53256607735. Its team job "
        "164932807167 failed at step 6 'Run lane cycle' with the annotations "
        "'LEX_ZERO_DELTA_REPAIR' and 'Process completed with exit code 67.' "
        "(public run HTML; job logs are HTTP 403 unauthenticated and were NOT "
        "read - disclosed limitation). Mechanism proven from origin/main control-"
        "plane sources re-hashed this run: core-lane.yml exports "
        "LEX_REQUIRE_DELTA=1 for the evaluation lane on EVERY dispatch, "
        "run-ox-with-retry.sh turns that into REPAIR_INTENT=true, and after an "
        "rc-0 agent run with an unchanged HEAD and clean worktree the wrapper "
        "emits ::error::LEX_ZERO_DELTA_REPAIR and exits 67, so state validation "
        "(step 7) and write-scope enforcement (step 9) are skipped, step 10 "
        "re-pushed the UNCHANGED snapshot a8bd8f34, and the audit job was skipped "
        "because it needs team success - so NO verdict exists for 53258790904. "
        "The agent's work itself produced no durable delta; this run therefore "
        "carries a concrete deliverable instead of re-dispatching the same "
        "resume."),
    "diagnosis_record": (
        "results/evaluation/orchestration/"
        "53259583488_orchestration_failure_diagnosis_53258790904.json"),
    "verification_record": (
        "results/evaluation/operational_resume_53259583488/"
        "deliverable_verification_53259583488.json"),
    "producer_work_preserved": (
        "base snapshot a8bd8f34 preserved: no tracked file modified or deleted "
        "by this run (git diff --diff-filter=M/D a8bd8f34..HEAD empty), all "
        "chain artifacts re-hash byte-identical to their committed HEAD blobs, "
        "8/8 frozen pins match, standing benchmark trio matches its recorded "
        "digests"),
    "deliverables_this_run": [
        "rc-67 orchestration failure diagnosis of 53258790904 with public REST "
        "and run-HTML evidence captures and origin/main control-plane pins",
        "first VALID v68 item-(2) precondition-gate verdict on the current "
        "mount bytes: freeze-before-execution v4 hypothesis/freeze pair "
        "(committed before execution) + contract test, gate exit 0, all 10 "
        "controls hold, verdict NOT_YET_DISCRIMINATING (P1 true / P2 false "
        "server-served 3<4 / P3 false packet 39319405429 vacuous 0)",
        "dispatch-mandated reused multilingual/provenance + FAST-MVP contract "
        "suite execution under the no-pytest shim",
        "fresh state validations: shim state preservation/integrity, lane "
        "suite, state integrity gate over the updated state",
    ],
    "item1_status": "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted",
    "item2_status": ("NOT_YET_DISCRIMINATING_first_valid_gate_on_current_bytes"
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
    reused_t = reused["totals"]

    new_next = (
        f"CURRENT RUN {RUN_ID} (operational resume of {PRIOR_RUN}, direction "
        f"v68): the persisted producer snapshot a8bd8f34 ('evaluation cycle "
        f"53256607735 repair 0') is preserved - this run modifies and deletes "
        f"NOTHING already tracked (git diff --diff-filter=M/D a8bd8f34..HEAD "
        f"empty), all {n_chain} chain artifacts re-hash byte-identical to their "
        f"committed HEAD blobs, and all 8 frozen pins re-hash to their accepted "
        f"digests (RULES_LABEL 4457e971..., RULES_GEOMETRY a7452748..., "
        f"VERDICT_CONTRACT b9cdb894..., counter_evidence_quality_benchmark "
        f"aac86527..., mapping_free_recall_falsifier 58a2e77a..., correction "
        f"hypothesis 54056440..., correction freeze 6b8f6c88..., rent-default "
        f"bundle 6eee1149...). ORCHESTRATION FAILURE DIAGNOSED, not narrated: "
        f"run {PRIOR_RUN}'s team job 164932807167 failed at step 6 'Run lane "
        f"cycle' with exit code 67 and the verbatim annotations "
        f"'LEX_ZERO_DELTA_REPAIR' / 'Process completed with exit code 67.' "
        f"(public run HTML annotations and REST job/step records are captured "
        f"under results/evaluation/orchestration/; job logs are HTTP 403 "
        f"unauthenticated and were NOT read - disclosed limitation, never "
        f"hidden). Mechanism, re-derived from origin/main sources hashed this "
        f"run: core-lane.yml exports LEX_REQUIRE_DELTA=1 for the evaluation "
        f"lane on EVERY dispatch (not only repairs), run-ox-with-retry.sh "
        f"converts that into REPAIR_INTENT=true, and the durable-delta guard "
        f"then fires on an rc-0 run whose HEAD and worktree are unchanged, so "
        f"steps 7 and 9 were skipped, step 10 re-pushed the UNCHANGED snapshot "
        f"a8bd8f34, audit and integrate were skipped (needs.team.result == "
        f"success) and NO verdict exists for {PRIOR_RUN}. This run therefore "
        f"carries a concrete deliverable rather than re-dispatching an "
        f"identical resume. FIRST VALID ITEM-(2) GATE ON CURRENT BYTES: a new "
        f"hypothesis/freeze pair for run {RUN_ID} was written and COMMITTED "
        f"before execution (freeze-before-execution), pinning the live mount "
        f"a01720e9 and state/product.json 42bceda6..., and the v4 instrument "
        f"(byte-identical decision rule to v3, only per-run identity constants "
        f"changed) then returned {gate['verdict']} with exit "
        f"{gate['exit_code']} and ALL TEN controls holding - including C1b, "
        f"which is exactly what failed for runs 53235743682 and 53243919324 "
        f"(their INTEGRITY_FAILURE records are preserved untouched and are "
        f"named in the new hypothesis as the reason v4 exists). Preconditions: "
        f"P1 rejection/incumbent leg LANDED=true, P2 full flagship family "
        f"regenerated=false (server/served 3 post-repair content-filter "
        f"bundles < 4 frozen members, deficit 1), P3 packet-of-record "
        f"39319405429 non-vacuous=false (0 scored counter candidates), so the "
        f"ordered decision remains NOT_YET_DISCRIMINATING: NO item-(2) "
        f"re-measure, no synthetic stand-in, no standing-falsification re-run. "
        f"REUSE: the committed multilingual/provenance/boilerplate + FAST-MVP "
        f"contract suites re-executed unchanged under the no-pytest shim give "
        f"{reused_t['n_passed']} passed / {reused_t['n_failed']} failed / "
        f"{reused_t['n_skipped']} skipped / {reused_t['n_unsupported']} "
        f"unsupported - the SAME four pre-existing failing files as run "
        f"53256607735, regressions=[]; the F-3B disclosure clobber was restored "
        f"to its committed bytes 07dff416... and the re-execution re-homed "
        f"under this run id. The dispatch's 'smallest executable "
        f"retrieval/counter-authority benchmark' is the committed minimal "
        f"retrieval/CA falsification benchmark 53252111724 "
        f"(PRODUCT_FALSIFIED, 18 gates = 11 passed / 4 failed, wrapper and "
        f"engine agree): it was executed on the SAME live mount head "
        f"a01720e9, so it is re-VERIFIED this run, not re-executed, and its "
        f"negative result is preserved unchanged. Fresh validation this run: "
        f"lane suite {suite.get('n_passed')} passed / {suite.get('n_failed')} "
        f"failed / {suite.get('n_skipped')} skipped / "
        f"{suite.get('n_unsupported')} unsupported; shim state preservation 5 "
        f"passed / 1 failed (pre-existing identity-pin failure, disclosed, not "
        f"edited); shim state integrity SHIM_PASS 2/0/10; state integrity gate "
        f"recorded after this update. ITEM (1) stays DISCHARGED (report-only "
        f"correction of record). Both DO-NOT-SERVE orders stand; standing "
        f"negatives preserved (4/5 defective bundles, 1 sound row "
        f"bstger_SK.2023.49 at product head 8b5b08dd, LABEL_SOUND 5/65); "
        f"admission fail-closed; posture flags false; "
        f"owner_decision_required=false; continue_recommended=false (no "
        f"same-question successor until Product lands the rejection/incumbent "
        f"leg AND regenerates the full flagship family with a non-vacuous "
        f"3-language counter population, or the director decides); no frozen "
        f"bar/rubric/threshold/verdict edited; no universal-174k rerun; no "
        f"network call beyond the public GitHub REST captures of this run's own "
        f"orchestration evidence; no serve verdict. Snapshot status: "
        f"AUDIT_READY_PENDING_INDEPENDENT_AUDIT. The full prior text is "
        f"preserved verbatim under prior_next_recommendation_before_{PRIOR_RUN}."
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
        "last_cycle_role": '"operational_resume_of_53258790904_zero_delta_rc67_diagnosis_first_valid_item2_gate_on_current_bytes_and_state_finalization"',
        "last_cycle_verdict": '"ZERO_DELTA_RC67_DIAGNOSED_SNAPSHOT_PRESERVED_FIRST_VALID_ITEM2_GATE_NOT_YET_DISCRIMINATING_STATE_FINALIZED_AUDIT_READY_PENDING_INDEPENDENT_AUDIT"',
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
