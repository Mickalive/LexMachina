#!/usr/bin/env python3
"""Append-only state update for operational resume run 51894140315.

Records the platform-log-confirmed diagnosis of resumed run 51893327853
(AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED), the disclosure of its
single new non-canonical mount-pinned exploratory artifact
(test_verify_bypass.json), and the audit-ready verification of the persisted
snapshot, without mutating any prior measurement field.  Writes both
state/evaluation.json and evaluation/state/evaluation.json.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "state" / "evaluation.json"
LANE = REPO / "evaluation" / "state" / "evaluation.json"

SELF = 51894140315
RESUMED = 51893327853
PRIOR_RESUME = 51891621989
PRIOR_AUDIT_LEG = 51889945393
SNAPSHOT = "9fcd18b603eb21e25b736901a7b5b0e450006abe"
PRIOR_SNAPSHOT = "c1c3cce2825b3f88a9e4a1c61608a442acb46fc0"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
BYPASS = ("results/evaluation/bypass_clause_correction/test_verify_bypass/"
          "test_verify_bypass.json")
BYPASS_SHA = "f120cc13b344ecfe9478a5bf86861c8618d64c611d4345f8d8d3712d895f2671"

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51894140315.py",
    "evaluation/operational_resume_51894140315.py",
    "evaluation/state_update_51894140315.py",
    "tests/evaluation/test_operational_resume_51894140315.py",
    "reports/evaluation/OPERATIONAL_RESUME_51893327853_AUDIT_READY.md",
    f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
    f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_audit_step_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_resilience_raw_{RESUMED}.json",
    f"results/evaluation/orchestration/{SELF}_preflight_live.json",
    f"results/evaluation/orchestration/{SELF}_preflight_final.json",
    f"results/evaluation/orchestration/{SELF}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume/{SELF}.json",
    f"results/evaluation/lane_suite/{SELF}.json",
    f"results/evaluation/state_integrity_gate/{SELF}_prestate.json",
    f"results/evaluation/state_integrity_gate/{SELF}.json",
]

NEXT_REC = (
    f"Cycle {SELF} is an OPERATIONAL RESUME of the audit-leg-failed run {RESUMED} "
    f"(snapshot {SNAPSHOT[:8]} == cycle/core/evaluation/{RESUMED}/team) and does NOT "
    "restart the lane. DIAGNOSIS (confirmed from committed platform log bytes under "
    f"results/evaluation/orchestration/{SELF}_*, verdict "
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY): run "
    f"{RESUMED}'s team job SUCCEEDED with every step success, including 'Validate "
    "active MVP producer state', 'Clean generated junk', 'Enforce lane write scope' "
    f"and 'Persist team snapshot' (committed {SNAPSHOT[:8]}, one new in-scope file); "
    "its audit job failed at step 5 'Independent audit' only: model pool selected "
    "opencode/deepseek-v4.1-flash-free (requested opencode/x-preview-f-free), the "
    "agent emitted 'Error: Free usage limit reached. Connect a provider or subscribe "
    "to OpenCode Go to keep going, or switch models.' then 'OpenCode failed without "
    "transient/auth signature (rc=1)' and '##[error]Process completed with exit "
    "code 1'; 'Enforce audit scope and read gate' and 'Persist audit snapshot' were "
    "skipped, integrate was skipped, no CYCLE_51893327853_GATE.json/report and no "
    "/audit ref exist, nothing was promoted; the resilience job dispatched this "
    "resume from the snapshot (Core finalizer: team=success audit=failure "
    "integrate=skipped). Classification "
    "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED -- the same provider-quota "
    "audit-leg rc-1 class first diagnosed by run 51881282084 on run 51879788899 and "
    "again on run 51886336530; a workflow/provider-quota event on the audit leg, not "
    "a model-quality finding, not an evidence failure, not a validation or "
    "write-scope failure (both producer guards PASSED), not a frozen-bar problem, "
    "not a human-gate decision; no producer work was discarded. SNAPSHOT COMPLETENESS "
    "AND DISCLOSURE: snapshot delta c1c3cce2..9fcd18b6 is exactly ONE in-scope file, "
    f"{BYPASS} (sha256 {BYPASS_SHA}), an exploratory mount-pinned re-run of the "
    "provenance instrument against current mount head fe3e1030 (verdict "
    "CORRECTION_NOT_CONFIRMED, exit 1, 8/11 claims, 5/5 controls; failed claims "
    "CC6_accepted_code_path_file_line, CC7_51d306c_diff_provenance, "
    "CC11_item2_gate_status because the mount has moved past accepted head 8b5b08dd: "
    "the 51d306c object is absent, code lines moved and the family regenerated). That "
    "artifact is preserved verbatim and disclosed as NON-CANONICAL, not claim-bearing, "
    "not an audit gate, never the correction of record; the canonical correction of "
    "record remains results/evaluation/v68_correction_of_record/51871290330.json "
    "(f57bbb11...) and reports/evaluation/CORRECTION_OF_RECORD_51871290330.md "
    "(f4bd0ef8...). The prior audit-ready deliverable is intact: resume record "
    "results/evaluation/operational_resume/51891621989.json 30/30, report "
    "reports/evaluation/OPERATIONAL_RESUME_51889945393_AUDIT_READY.md complete, "
    "state integrity gate 11/11, lane suite 88/88, nested refs resolved, preflight "
    "SCOPE_CLEAN. PRESERVED VALID WORK: full delta ad2568e6..9fcd18b6 out-of-scope "
    "is exactly the two previously quarantined producer-minted auditor-namespace "
    "paths, preserved verbatim and never citable as an audit gate; lab/evaluation is "
    "still ad2568e6 (nothing promoted). V68 LANE DELIVERABLE verified by re-hash "
    "without re-derivation: item (1) correction of record unchanged and confirmed; "
    "item (2) stays NOT_YET_DISCRIMINATING on unchanged product mount head fe3e1030 "
    "(gate d44dd694..., P2/P3 false, no re-measure, no synthetic stand-in); item (3) "
    "standing falsification record unchanged (fd25345b..., not re-run); item (4) the "
    "three NON-BLOCKING required fixes remain recoverable; item (5) no frozen "
    "bar/rubric/threshold/verdict-contract edit, no 174k rerun, no zero-delta "
    "re-derivation. No new measurement was taken. CONTROL-PLANE HARDENING ITEMS "
    "(recorded, .github/** never edited): (i) AUTH_RE/NETWORK_RE do not match the "
    "provider free-usage-limit string, so an audit dies with rc=1 without model "
    "rotation or retry (51879788899, 51886336530, now 51893327853); (ii) the model "
    "pool selects a quota-exhausted free slot (this time "
    "opencode/deepseek-v4.1-flash-free, previously opencode/mimo-v2.6-flash-free); "
    "(iii) LEX_REQUIRE_DELTA=1 is exported for every evaluation run so the rc-67 "
    "zero-delta guard also applies to verification-only resumes. TEST-ENVIRONMENT "
    "DISCLOSURE: pytest absent; committed probe 51881282084_ci_pytest_list_probe.json "
    "discloses 6 pre-existing failures on snapshot 8b78f421 (reused, not re-run). "
    "This run is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false; "
    "accepted_run_id stays 40258497460; continue_recommended=false for this question "
    "stands (no same-question successor until Product lands the rejection/incumbent "
    "full-family regeneration or the director resolves the standing "
    "PIVOT_WITHIN_MISSION choice). Posture fail-closed (packet_admitted/"
    "machine_gate_ready/human_gate_ready/ready_for_owner_session/"
    "owner_decision_required all false); network use was the read-only GitHub "
    "evidence fetch recorded in the resume artifact."
)


def transform(state: dict) -> dict:
    already = f"state_update_{SELF}" in state
    if "next_recommendation" in state and not already:
        state[f"prior_next_recommendation_before_{SELF}"] = state["next_recommendation"]
    if "proposed_run_id" in state and not already:
        state[f"prior_proposed_run_id_before_{SELF}"] = state["proposed_run_id"]
    if "github_run" in state and not already:
        state[f"prior_github_run_before_{SELF}"] = state["github_run"]
    state["next_recommendation"] = NEXT_REC

    refs = state.get("evidence_refs") or []
    seen = set(refs)
    for r in NEW_REFS:
        if r not in seen:
            refs.append(r)
            seen.add(r)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    state["github_run"] = SELF
    if "proposed_run_id" in state:
        state["proposed_run_id"] = SELF
    state["direction_version"] = 68
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["accepted_run_id"] = 40258497460
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["pending_independent_audit"] = True
    state["accepted_as_evidence"] = False
    state["owner_decision_required"] = False
    state["human_gate_ready"] = False
    state["machine_gate_ready"] = False
    state["packet_admitted"] = False
    state["no_universal_174k_benchmarks"] = True

    state[f"operational_resume_{SELF}"] = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": SELF,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": SNAPSHOT,
        "parent_snapshot_commit": PRIOR_SNAPSHOT,
        "direction_version": 68,
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
            "platform_logs_available": True,
            "failing_step": "Independent audit (audit job step 5, exit 1)",
            "wrapper_signal": "OpenCode failed without transient/auth signature (rc=1); "
                              "Error: Free usage limit reached",
            "model_pool_requested": "opencode/x-preview-f-free",
            "model_pool_selected": "opencode/deepseek-v4.1-flash-free",
            "team_job_conclusion": "success",
            "validation_step_passed": True,
            "write_scope_step_passed": True,
            "audit_step_failed": True,
            "audit_scope_gate_step_skipped": True,
            "audit_persist_step_skipped": True,
            "integrate_skipped": True,
            "audit_ref_exists": False,
            "producer_work_discarded": False,
            "deliverable_was_already_complete": True,
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
        },
        "resumed_snapshot_disclosure": {
            "only_new_artifact": BYPASS,
            "only_new_artifact_sha256": BYPASS_SHA,
            "verdict": "CORRECTION_NOT_CONFIRMED",
            "exit_code": 1,
            "claims": "8/11",
            "controls": "5/5",
            "failed_claims": ["CC6_accepted_code_path_file_line",
                              "CC7_51d306c_diff_provenance",
                              "CC11_item2_gate_status"],
            "product_mount_head": GATE_MOUNT_HEAD,
            "canonical": False,
            "disclosure": "exploratory mount-pinned provenance re-run; non-canonical; "
                          "not the correction of record; preserved verbatim, not re-run",
        },
        "prior_deliverable": {
            "resume_record": f"results/evaluation/operational_resume/{PRIOR_RESUME}.json",
            "report": "reports/evaluation/OPERATIONAL_RESUME_51889945393_AUDIT_READY.md",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "checks": "30/30",
            "correction_of_record": "results/evaluation/v68_correction_of_record/51871290330.json",
            "correction_of_record_sha256":
                "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
            "missing_platform_logs_diagnosis_of_51889945393_at_the_time": True,
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_RERUN",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_rerun_no_frozen_edit": "CONFIRMED",
        },
        "test_environment_disclosure": {
            "record": "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json",
            "reused_not_rerun": True,
            "pytest_installed_by_this_run": False,
            "n_failed_pre_existing": 6,
            "classification": "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT",
            "action": "disclosed, not fixed",
        },
        "claim_ceiling": "Operational-resume diagnosis confirmed from committed platform "
                         "log bytes plus snapshot completeness verification and disclosure "
                         "of the non-canonical exploratory bypass artifact; no product "
                         "measurement, no bar movement, no serve verdict, no acceptance.",
    }

    state[f"state_update_{SELF}"] = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "run_id": SELF,
        "claim_bearing_run": SELF,
        "operational_only": True,
        "direction_version": 68,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "accepted_run_id_unchanged": state.get("accepted_run_id"),
        "github_run": SELF,
        "proposed_run_id": SELF,
        "cycle_status": "COMPLETE",
        "continue_recommended": state.get("continue_recommended"),
        "appended_evidence_refs": list(NEW_REFS),
        "evidence_refs_n_after": len(refs),
        "state_hygiene_edits": [
            {"key": "next_recommendation",
             "preserved_at": f"prior_next_recommendation_before_{SELF}",
             "reason": "append-only: the superseded recommendation is kept verbatim"},
            {"key": "github_run / proposed_run_id",
             "preserved_at": f"prior_github_run_before_{SELF} / prior_proposed_run_id_before_{SELF}",
             "reason": "mutable run-pointer keys naming the cycle that last touched the "
                       "file; updated by every cycle by contract. Not claim-bearing: the "
                       "claim-bearing history lives in the per-run blocks, all preserved."},
            {"key": "evidence_refs_n",
             "preserved_at": "n/a (monotone counter, grows append-only)",
             "reason": "recomputed from the appended refs; no ref removed"},
            {"key": "audit_status / pending_independent_audit / accepted_as_evidence / "
                    "cycle_status / direction_version / continue_recommended",
             "preserved_at": "per-run blocks and prior_next_recommendation",
             "reason": "fail-closed posture keys re-asserted to their standing values; "
                       "no verdict flipped and no prior value differed"},
        ],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim_ceiling": "State bookkeeping only; not a measurement.",
    }
    return state


def dump(state: dict) -> str:
    return json.dumps(state, indent=2, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    report = {}
    for path in (ROOT, LANE):
        before = path.read_text(encoding="utf-8")
        state = json.loads(before)
        out = dump(transform(state))
        json.loads(out)
        report[str(path.relative_to(REPO))] = {
            "bytes_before": len(before),
            "bytes_after": len(out),
            "evidence_refs_n": json.loads(out)["evidence_refs_n"],
            "github_run": json.loads(out)["github_run"],
        }
        if not args.check:
            path.write_text(out, encoding="utf-8")
    print(json.dumps({"verdict": "STATE_UPDATED" if not args.check else "STATE_CHECK",
                      "files": report}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
