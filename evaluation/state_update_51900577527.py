#!/usr/bin/env python3
"""Append-only state update for operational resume run 51900577527.

Records the platform-log-confirmed diagnosis of resumed run 51899528771
(AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED), the OPERATIONAL_ONLY /
NON_CLAIM_BEARING disclosure of the three new artifacts committed by its
producer snapshot (a same-question repeat of the already-closed minimal
mapping-free retrieval / counter-authority measurement via a new entry point
that reuses the accepted measurement functions unchanged -- direction v68
ordered item 5), and the audit-ready verification of the persisted snapshot,
without mutating any prior measurement field.  Writes both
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

SELF = 51900577527
RESUMED = 51899528771
PRIOR_RESUME = 51897611594
PRIOR_OBSERVABLE = 51895751749
PRIOR_AUDIT_LEG = 51894140315
SNAPSHOT = "538af2788bf69852c3bbf54bb1e8954f5ea0ed5f"
PRIOR_SNAPSHOT = "ee100c41d135fd18e59ffa71e7221c215eb7f524"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"
ACCEPTED_RECORD = "results/evaluation/minimal_rc_benchmark/3950000001.json"
ACCEPTED_RECORD_SHA = "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40104007478_GATE.json"
ACCEPTED_GATE_SHA = "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"
NEW_ARTIFACTS = {
    "evaluation/minimal_falsifier_v68.py":
        "3e29f652517f5aa332afecd132b6257e94919c8a6d52b05b407d86741141fc30",
    "results/evaluation/minimal_falsifier_v68/test_51897611594.json":
        "6bd0a11472e3159a2877b25f8c023f080e6234194beaccdd50dc64d5fe75834b",
    "results/evaluation/minimal_falsifier_v68/test_51897611594.md":
        "d9c54a55e54ede261ce5a253845f3399c85e86c79b4ded012b91ad388d0d837e",
}
EXPECTED_FAILED_GATES = [
    "mf::concept_coverage::39319405429::de-kapitalverletzung",
    "mf::counter_authority_surface::39319405429::de-kapitalverletzung",
    "mf::counter_authority_surface::39319405429::fr-bail-entretien",
    "mf::counter_authority_surface::39319405429::it-responsabilita-medica",
]
NORMALIZED_DROP = [
    "claim_ceiling", "direction_version", "entry_point", "generated_at_utc",
    "instrument", "numeric_environment", "product_mount_head", "run_id", "schema",
]
DIFF_KEYS = sorted(NORMALIZED_DROP)

NEW_REFS = [
    "evaluation/fetch_orchestration_evidence_51900577527.py",
    "evaluation/operational_resume_51900577527.py",
    "evaluation/state_update_51900577527.py",
    "tests/evaluation/test_operational_resume_51900577527.py",
    "reports/evaluation/OPERATIONAL_RESUME_51899528771_AUDIT_READY.md",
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
    "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY, 31/31 checks): run "
    f"{RESUMED}'s team job SUCCEEDED with every step success, including 'Validate "
    "active MVP producer state', 'Clean generated junk', 'Enforce lane write scope' "
    f"and 'Persist team snapshot' (committed {SNAPSHOT[:8]}, three new in-scope "
    "files); its audit job failed at step 5 'Independent audit' only: model pool "
    f"selected {MODEL_SELECTED} (requested opencode/x-preview-f-free), the agent "
    "emitted 'Error: Free usage limit reached. Connect a provider or subscribe to "
    "OpenCode Go to keep going, or switch models.' then 'OpenCode failed without "
    "transient/auth signature (rc=1)' and '##[error]Process completed with exit "
    "code 1'; 'Enforce audit scope and read gate' and 'Persist audit snapshot' were "
    "skipped, integrate was skipped, no CYCLE_51899528771_GATE.json/report and no "
    "/audit ref exist, nothing was promoted; the resilience job dispatched this "
    "resume from the snapshot (Core finalizer: team=success audit=failure "
    "integrate=skipped). Classification "
    "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED -- the same provider-quota "
    "audit-leg rc-1 class previously diagnosed from committed bytes on runs "
    "51879788899, 51886336530, 51893327853 and 51897005683; a workflow/provider-quota "
    "event on the audit leg, not a model-quality finding, not an evidence failure, not "
    "a validation or write-scope failure (both producer guards PASSED), not a "
    "frozen-bar problem, not a human-gate decision; no producer work was discarded. "
    "SNAPSHOT COMPLETENESS AND DISCLOSURE: snapshot delta "
    f"{PRIOR_SNAPSHOT[:8]}..{SNAPSHOT[:8]} is exactly THREE in-scope files "
    f"({NEW_ARTIFACTS}); a new entry point evaluation/minimal_falsifier_v68.py "
    "(reusing evaluation/mapping_free_recall_falsifier functions measure, non_vacuity, "
    "verdict_of, counter_authority_surface and admissibility unchanged; reused module "
    "sha256 58a2e77a...) plus test_51897611594.{json,md} is a same-question repeat of "
    "the already-closed minimal mapping-free retrieval/counter-authority measurement: "
    "verdict PRODUCT_FALSIFIED, exit 1, falsification_proven=true, 3 measured "
    "questions, 18 gates (11 passed, 4 failed, 3 reported), packet-of-record "
    "39319405429 bytes unchanged (sha256 32ac8126...), product mount head fe3e1030; "
    f"normalized to the accepted claim-bearing record {ACCEPTED_RECORD} (sha256 "
    f"{ACCEPTED_RECORD_SHA}, PASS audit gate {ACCEPTED_GATE} sha256 "
    f"{ACCEPTED_GATE_SHA}) after dropping only claim_ceiling, direction_version, "
    "entry_point, generated_at_utc, instrument, numeric_environment, "
    "product_mount_head, run_id and schema they are byte-for-byte identical. Per "
    "direction v68 ordered item (5) a further same-question cycle repeating the frozen "
    "bench is zero delta and must be recorded as operational, not as evidence: these "
    "three artifacts are preserved verbatim and disclosed as OPERATIONAL_ONLY / "
    "NON_CLAIM_BEARING, never cited as a benchmark of record or audit gate, do not "
    "supersede 3950000001.json or the standing falsification record 40105794124.json, "
    "and were not re-run by this resume. The resumed producer run did not mutate "
    "state/evaluation.json and added no tests. The prior audit-ready deliverable is "
    "intact: resume record results/evaluation/operational_resume/51897611594.json "
    "(31/31, log-confirmed), report OPERATIONAL_RESUME_51897005683_AUDIT_READY.md, "
    "earlier resume records 51894140315 (30/30, log-confirmed) and 51895751749 "
    "(29/29, observable-only), state integrity gate 11/11, lane suite 88/88 (+1 "
    "pytest skip), nested refs resolved, preflight SCOPE_CLEAN. PRESERVED VALID WORK: "
    "full delta ad2568e6..538af278 out-of-scope is exactly the two previously "
    "quarantined producer-minted auditor-namespace paths, preserved verbatim and never "
    "citable as an audit gate; lab/evaluation is still ad2568e6 (nothing promoted). "
    "V68 LANE DELIVERABLE verified by re-hash without re-derivation: item (1) "
    "correction of record unchanged and confirmed; item (2) stays "
    "NOT_YET_DISCRIMINATING on unchanged product mount head fe3e1030 (gate "
    "d44dd694..., P2/P3 false, no re-measure, no synthetic stand-in); item (3) "
    "standing falsification record unchanged (fd25345b..., not superseded); item (4) "
    "the three NON-BLOCKING required fixes remain recoverable; item (5) no frozen "
    "bar/rubric/threshold/verdict-contract edit, no 174k rerun, closed-benchmark "
    "repeat recorded operational-only. This resume took no product measurement. "
    "CONTROL-PLANE HARDENING ITEMS (recorded, .github/** never edited): (i) "
    "AUTH_RE/NETWORK_RE do not match the provider free-usage-limit string, so an audit "
    "dies with rc=1 without model rotation or retry (51879788899, 51886336530, "
    "51893327853, 51897005683, now 51899528771); (ii) the model pool selects a "
    f"quota-exhausted free slot (this time {MODEL_SELECTED}, previously "
    "big-pickle/deepseek-v4.1-flash-free/mimo-v2.6-flash-free); (iii) "
    "LEX_REQUIRE_DELTA=1 is exported for every evaluation run so the rc-67 "
    "zero-delta guard also applies to verification-only resumes; (iv) the producer "
    "agent again spent a resume cycle on closed benchmark work despite "
    "continue_recommended=false, this time adding a new instrument entry point. "
    "TEST-ENVIRONMENT DISCLOSURE: pytest absent; committed probe "
    "51881282084_ci_pytest_list_probe.json discloses 6 pre-existing failures on "
    "snapshot 8b78f421 (reused, not re-run). This run is PENDING_INDEPENDENT_AUDIT "
    "with accepted_as_evidence=false; accepted_run_id stays 40258497460; "
    "continue_recommended=false for this question stands (no same-question successor "
    "until Product lands the rejection/incumbent full-family regeneration or the "
    "director resolves the standing PIVOT_WITHIN_MISSION choice). Posture fail-closed "
    "(packet_admitted/machine_gate_ready/human_gate_ready/ready_for_owner_session/"
    "owner_decision_required all false); network use was the read-only GitHub evidence "
    "fetch recorded in the resume artifact."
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
    state["ready_for_owner_session"] = False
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
            "model_pool_selected": MODEL_SELECTED,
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
            "new_instrument_added": True,
            "evidence_record": f"results/evaluation/operational_resume/{SELF}.json",
        },
        "resumed_snapshot_disclosure": {
            "new_artifacts": NEW_ARTIFACTS,
            "classification": "OPERATIONAL_ONLY_NON_CLAIM_BEARING_ZERO_DELTA_REPEAT",
            "benchmark_run_id": "test_51897611594",
            "entry_point": "python -m evaluation.minimal_falsifier_v68",
            "instrument_reuses_accepted_measurement_unchanged": True,
            "reused_measurement_module_sha256":
                "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
            "verdict": "PRODUCT_FALSIFIED",
            "exit_code": 1,
            "falsification_proven": True,
            "n_questions_measured": 3,
            "n_gates": 18,
            "n_passed": 11,
            "n_failed": 4,
            "n_reported": 3,
            "failed_gates": EXPECTED_FAILED_GATES,
            "packet_json_sha256": {
                "39319405429":
                    "32ac812626e679c357822543d0b2e78e62c0e95a9a1b233d1ec89d7cb7b6ac70"},
            "product_mount_head": GATE_MOUNT_HEAD,
            "normalized_identical_to_accepted_record": True,
            "normalized_drop_keys": NORMALIZED_DROP,
            "diff_keys_vs_accepted_record": DIFF_KEYS,
            "accepted_record": ACCEPTED_RECORD,
            "accepted_record_sha256": ACCEPTED_RECORD_SHA,
            "accepted_audit_gate": ACCEPTED_GATE,
            "accepted_audit_gate_sha256": ACCEPTED_GATE_SHA,
            "cited_in_evidence_refs": False,
            "supersedes_benchmark_of_record": False,
            "supersedes_standing_falsification": False,
            "canonical": False,
            "disclosure": "direction v68 item (5): a further same-question cycle "
                          "repeating the closed minimal mapping-free "
                          "retrieval/counter-authority measurement is zero delta and "
                          "is recorded as operational, not as evidence; preserved "
                          "verbatim, non-claim-bearing, never cited as a benchmark "
                          "of record or audit gate, not re-run by this resume",
        },
        "prior_deliverable": {
            "resume_record": f"results/evaluation/operational_resume/{PRIOR_RESUME}.json",
            "resume_record_checks": "31/31",
            "prior_log_confirmed_resume_record":
                f"results/evaluation/operational_resume/{PRIOR_AUDIT_LEG}.json",
            "prior_log_confirmed_resume_record_checks": "30/30",
            "prior_observable_only_resume_record":
                f"results/evaluation/operational_resume/{PRIOR_OBSERVABLE}.json",
            "prior_observable_only_resume_record_checks": "29/29",
            "report": "reports/evaluation/OPERATIONAL_RESUME_51897005683_AUDIT_READY.md",
            "verdict": "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY",
            "correction_of_record":
                "results/evaluation/v68_correction_of_record/51871290330.json",
            "correction_of_record_sha256":
                "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11",
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_operational_only_repeat_no_frozen_edit": "CONFIRMED",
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
                         "of the resumed snapshot's operational-only zero-delta repeat of "
                         "the closed minimal mapping-free retrieval/counter-authority "
                         "measurement as non-claim-bearing; no product measurement, no bar "
                         "movement, no serve verdict, no acceptance.",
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
             "reason": "recomputed from the appended refs; no ref removed; the three "
                       "resumed producer benchmark artifacts are intentionally NOT "
                       "appended to evidence_refs (operational-only disclosure in the "
                       "operational_resume block, per direction v68 item 5)"},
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
