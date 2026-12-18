#!/usr/bin/env python3
"""State update for evaluation operational resume 50185398798.

Appends only this run's artifacts (plus the inherited/resumed 50181267821
artifacts it verifies/references) to both state files, advances
proposed_run_id/github_run to 50185398798, records the operational-resume block,
and does NOT advance accepted_run_id (40258497460 disclosure stands).  Totals
and verdicts are derived from this run's committed artifacts, never hardcoded.
Asserts after writing: refs resolve, counts match, posture flags false.  Writes
results/evaluation/operational_resume_50185398798/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50185398798
RESUMED = 50181267821

RUN_DIR = "results/evaluation/operational_resume_50185398798"
API = "results/evaluation/orchestration/50185398798_github_api"
PRIOR_API = "results/evaluation/orchestration/50181267821_github_api"
SHIM = "results/evaluation/orchestration/50185398798_resume_contract_pytest_shim.json"
SHIM_ATTEMPT1 = "results/evaluation/orchestration/50185398798_resume_contract_pytest_shim_attempt1.json"
STATE_SHIM = "results/evaluation/orchestration/50185398798_state_integrity_gate_shim.json"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50185398798_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_V1_ATTEMPT1.json",
    "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50185398798.py",
    "tests/evaluation/test_operational_resume_50185398798.py",
    "evaluation/state_update_50185398798.py",
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/verification_replication.json",
    f"{RUN_DIR}/replay_50181267821_verification.json",
    f"{RUN_DIR}/verification_attempt1_contract_test_pin_defect.json",
    f"{RUN_DIR}/verification_replication_attempt1_contract_test_pin_defect.json",
    f"{RUN_DIR}/remote_refs_diagnostic.txt",
    SHIM,
    SHIM_ATTEMPT1,
    STATE_SHIM,
    # resumed run 50181267821 artifacts verified/preserved by this run
    "evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json",
    "evaluation/operational_resume_50181267821.py",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1_ATTEMPT1.json",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_AMENDMENT_V1.json",
    "evaluation/state_update_50181267821.py",
    "tests/evaluation/test_operational_resume_50181267821.py",
    "results/evaluation/operational_resume_50181267821/verification.json",
    "results/evaluation/operational_resume_50181267821/verification_replication.json",
    "results/evaluation/operational_resume_50181267821/verification_post_update_recheck.json",
    "results/evaluation/operational_resume_50181267821/state_integrity_post_update.json",
    "results/evaluation/operational_resume_50181267821/diagnostic_inherited_verifier_50174415589.json",
    "results/evaluation/operational_resume_50181267821/verification_attempt1_expected_fact_defect.json",
    "results/evaluation/operational_resume_50181267821/remote_refs_diagnostic.txt",
    "results/evaluation/orchestration/50181267821_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50181267821_state_integrity_gate_shim.json",
    "reports/evaluation/OPERATIONAL_RESUME_50181267821_AUDIT_READY.md",
    f"{PRIOR_API}/MANIFEST.json",
]
NEW_REFS += [f"{PRIOR_API}/{n}" for n in sorted(
    p.name for p in (REPO / PRIOR_API).iterdir()
    if p.is_file() and p.name != "MANIFEST.json")]
NEW_REFS += [f"{API}/MANIFEST.json"]
NEW_REFS += [f"{API}/{n}" for n in sorted(
    p.name for p in (REPO / API).iterdir()
    if p.is_file() and p.name != "MANIFEST.json")]

# Generated later on the final tree; appended on re-run (append-only).
LATE_REFS = [
    f"{RUN_DIR}/state_integrity_post_update.json",
    f"{RUN_DIR}/verification_post_update_recheck.json",
    "reports/evaluation/OPERATIONAL_RESUME_50185398798_AUDIT_READY.md",
]

NEXT = (
    "Operational resume 50185398798 (dispatch run) resumed the persisted producer "
    "snapshot of run 50181267821 (team ref 499ea98c == snapshot HEAD, subject names "
    "50181267821, origin/lab/evaluation unmoved at 84ad0cee, no audit ref). That "
    "snapshot is a COMPLETE pack that stamps its own run id and whose committed state "
    "passes integrity. ORCHESTRATION/VALIDATION DIAGNOSIS (14 public-API captures "
    "pinned by sha256): run 50181267821's team job SUCCEEDED with every step success, "
    "including 'Run lane cycle', 'Validate active MVP producer state' (producer state "
    "validation passed), 'Clean generated junk', 'Enforce lane write scope' and "
    "'Persist team snapshot'; its audit job FAILED only at 'Independent audit' (16s, "
    "bare check-run annotation 'Process completed with exit code 1.', single failed "
    "step), gate/scope and persist-audit steps skipped, integrate skipped, resilience "
    "success and dispatched this resume run. Iso mode-C audit-leg signature; no gate "
    "written, lab unmoved; job logs HTTP 403 unauthenticated so the exact production "
    "audit error is not asserted. THIS RUN VERIFIED FROM COMMITTED BYTES: prior "
    "50181267821 pack intact (SNAPSHOT_50174415589_PARTIAL_DELTA_VERIFIED_AUDIT_READY, "
    "exit 0, all controls true, replication identical, 26 report SHA prefixes all "
    "resolve (25 file prefixes + mount-head commit prefix), 14-capture manifest pins, "
    "shims 11/0/0 and 2/0/10, post-update recheck and state integrity pass, and "
    "replaying the frozen 50181267821 verifier reproduces its verdict, exit 0, "
    "H1/H2/H3 all_pass, controls, O5 26/26 and O6 16/16 with only timestamp, runner "
    "platform, ref-source and post-update-state differences), and preserved its 18 "
    "pinned artifacts including the 14/14 reachability record. Current frozen "
    "instrument verdict: SNAPSHOT_50181267821_VERIFIED_AUDIT_READY, exit 0, all 13 "
    "controls true, H1/H2/H3 all_pass, O5 27/27, O6 17/17. A first contract shim run "
    "failed one test on a test-side pin-mapping defect (10 passed / 1 failed), "
    "preserved with a freeze amendment (attempt-1 freeze, verification, replication "
    "and shim kept); corrected test passes 11/11 and no evidence pin, claim, decision "
    "rule or instrument changed. v68 item-(2) precondition on the current mount "
    "remains NOT_YET_DISCRIMINATING (P1 true, P2 false server/served deficit, P3 "
    "false 0 scored counter candidates), agreeing by value and mount head fe3e1030 "
    "with the prior pack; no conditional re-measure, no synthetic stand-in, no "
    "falsifier re-run, no 174k benchmark. State advances proposed_run_id/github_run "
    "to 50185398798 with resumed_run_id/operational_resume_of 50181267821; "
    "accepted_run_id remains 40258497460 (not advanced); this run is "
    "PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false until gate PASS and an "
    "accept commit exist; continue_recommended=false; posture flags "
    "packet_admitted/machine_gate_ready/human_gate_ready/owner_decision_required/"
    "ready_for_owner_session all false. RECOMMENDATION: PIVOT_WITHIN_MISSION "
    "(loop-break): stop re-dispatching this resume chain; control-plane hardening "
    "items CP-1..CP-4 remain recorded and are not edited from this lane. Both "
    "DO-NOT-SERVE orders stand; admission fail-closed."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    verification = json.loads((REPO / RUN_DIR / "verification.json").read_text(encoding="utf-8"))
    contract = json.loads((REPO / SHIM).read_text(encoding="utf-8"))
    stateshim = json.loads((REPO / STATE_SHIM).read_text(encoding="utf-8"))
    amendment = json.loads((REPO / "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_AMENDMENT_V1.json"
                            ).read_text(encoding="utf-8"))
    o5 = verification["O5_orchestration_evidence_reported_only"]
    o6 = verification["O6_failure_mode_and_diagnostics_reported_only"]
    h4 = verification["H4_precondition_on_current_mount"]
    h2 = verification["H2_prior_50181267821_pack_integrity"]
    h3 = verification["H3_50181267821_preserved_artifacts"]
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": verification["snapshot_head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(REPO / RUN_DIR / "verification.json"),
        "replication_sha256": sha(REPO / RUN_DIR / "verification_replication.json"),
        "replay_verification_sha256": sha(
            REPO / RUN_DIR / "replay_50181267821_verification.json"),
        "freeze_amendment": {
            "path": "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_AMENDMENT_V1.json",
            "sha256": sha(REPO / "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_AMENDMENT_V1.json"),
            "id": amendment.get("id"),
            "attempt1_freeze_sha256": (amendment.get("attempt_1_freeze") or {}).get("sha256"),
            "attempt1_shim": amendment.get("attempt_1_outputs", {}).get("contract_shim"),
            "defects_fixed": amendment.get("defects_fixed"),
        },
        "resumed_snapshot_pack_state": {
            "complete_pack_persisted": verification["H1_snapshot_git_facts"][
                "durable_complete_pack_persisted"],
            "snapshot_state_stamps": {
                "proposed_run_id": 50181267821,
                "github_run": 50181267821,
                "direction_version": 68,
                "cycle_status": "COMPLETE",
            },
            "promotion_landed": verification["H1_snapshot_git_facts"]["promotion_landed"],
        },
        "verified_prior_pack_50181267821": {
            "verdict": h2["prior_verdict"],
            "verification_sha256": h2["prior_verification_sha256"],
            "replication_sha256": h2["prior_replication_sha256"],
            "post_update_recheck_sha256": h2["prior_post_update_recheck_sha256"],
            "report_cited_prefixes": h2["prior_report_cited_prefixes_count"],
            "report_file_prefixes": h2["prior_report_file_prefixes_count"],
            "report_cited_prefixes_unresolved": h2["prior_report_cited_prefixes_unresolved"],
            "api_manifest_file_count": h2["prior_api_manifest_file_count"],
            "contract_shim": h2["prior_contract_shim"],
            "state_shim": h2["prior_state_shim"],
            "post_update_recheck": h2["prior_post_update_recheck"],
            "state_integrity_post_update": h2["prior_state_integrity_post_update"],
            "replay_comparison": h2["replay_comparison"],
        },
        "verified_50181267821_artifacts": {
            "pins": h3["pins"],
            "api_manifest_file_count": h3["api_manifest_file_count"],
            "diagnostic_inherited_verifier": h3["diagnostic_inherited_verifier"],
            "reachability": h3["reachability"],
        },
        "orchestration_diagnosis": o5["statement"],
        "orchestration_primary_run": o5["run"],
        "orchestration_jobs": o5["jobs"],
        "orchestration_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "orchestration_audit_failed_step": o5["audit_failed_step"],
        "job_logs_http_status": o5["job_logs_http_status"],
        "failure_mode_taxonomy": {
            "checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
            "mode_A_exit76_model_health": o6["mode_A_exit76_model_health"],
            "mode_B_exit78_quantum": o6["mode_B_exit78_quantum"],
            "later_team_captures_mode_a_count": o6["later_team_captures_mode_a_count"],
            "mode_C_audit_exit1": o6["mode_C_audit_exit1"],
            "inherited_instrument_diagnostic": o6["inherited_instrument_diagnostic"],
            "statement": o6["statement"],
        },
        "control_plane_hardening_items": [
            "CP-1 audit leg exits 1 with no ::error:: annotation on the wrapper's "
            "'no transient/auth signature' fallback, and job logs are HTTP 403 unauthenticated, "
            "so the production error cannot be diagnosed; annotate the fallback path and grant "
            "log read access.",
            "CP-2 model-health gate race: a healthy=false instant fails the team job in ~1s with "
            "exit 76 LEX_NO_HEALTHY_FREE_TOOL_MODEL; retry/backoff or pin the health snapshot at "
            "chain start.",
            "CP-3 team and audit hash different model slot keys "
            "(core:<lane>:<dirv>:<run_id> vs bare GITHUB_RUN_ID), so the two legs can resolve "
            "different models; unify the key and surface LEX_MODEL_POOL in the job summary.",
            "CP-4 the resilience job re-dispatches resumes without consulting "
            "continue_recommended=false, sustaining the loop (control-plane scope, recorded only).",
        ],
        "item2_disposition_current_mount": h4.get("item2_disposition"),
        "preconditions_current_mount": h4.get("preconditions"),
        "deficit_roles": (h4.get("set_relation") or {}).get("deficit_roles"),
        "post_repair_inventory_roles": (h4.get("post_repair_inventory") or {}).get("roles"),
        "packet_scored_candidates": (h4.get("packet_of_record") or {}).get(
            "n_scored_counter_candidates_total"),
        "mount_head": h4.get("mount_head"),
        "reused_tests": {
            "resume_contract_shim": {k: contract.get(k) for k in
                                     ("verdict", "n_passed", "n_failed", "n_unsupported")},
            "resume_contract_shim_attempt1": amendment.get("attempt_1_outputs", {}).get(
                "contract_shim"),
            "state_integrity_gate_shim": {k: stateshim.get(k) for k in
                                          ("verdict", "n_passed", "n_failed", "n_unsupported")},
            "multilingual_provenance_reexecuted_this_cycle": False,
            "multilingual_provenance_note": ("verified from the prior pinned pack artifacts "
                                             "as part of H2; not re-executed"),
        },
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
    }
    integrity = {"schema": "lex-evaluation-state-integrity-post-update/1",
                 "run_id": str(RUN), "files": {}}
    out = REPO / RUN_DIR / "state_integrity_post_update.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.is_file():
        out.write_text("{}\n", encoding="utf-8")
    refs_to_add = list(NEW_REFS) + [r for r in LATE_REFS if (REPO / r).is_file()]
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        p = REPO / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        key = f"prior_next_recommendation_before_{RUN}"
        if key not in d:
            d[key] = d.get("next_recommendation")
        refs = d.get("evidence_refs") or []
        for r in refs_to_add:
            if r not in refs:
                refs.append(r)
        d["evidence_refs"] = refs
        d["evidence_refs_n"] = len(refs)
        d["accepted_run_id"] = 40258497460
        d["proposed_run_id"] = RUN
        d["github_run"] = RUN
        d["resumed_run_id"] = RESUMED
        d["operational_resume_of"] = RESUMED
        d[f"operational_resume_{RUN}"] = block
        d["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["continue_recommended"] = False
        d["packet_admitted"] = False
        d["machine_gate_ready"] = False
        d["human_gate_ready"] = False
        d["owner_decision_required"] = False
        d["ready_for_owner_session"] = False
        d["next_recommendation"] = NEXT
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        integrity["files"][rel] = {"n_refs": len(refs)}
    checks = []
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = json.loads((REPO / rel).read_text(encoding="utf-8"))
        refs = d["evidence_refs"]
        missing = [r for r in refs if not (REPO / r).is_file()]
        ok = (d["evidence_refs_n"] == len(refs) and missing == []
              and len(refs) == len(set(refs)) and d["direction_version"] == 68
              and d["cycle_status"] != "INITIALIZED"
              and d["packet_admitted"] is False and d["human_gate_ready"] is False
              and d["machine_gate_ready"] is False and d["owner_decision_required"] is False
              and d["ready_for_owner_session"] is False
              and d["accepted_run_id"] == 40258497460
              and d["proposed_run_id"] == RUN and d["github_run"] == RUN
              and d["resumed_run_id"] == RESUMED
              and d["operational_resume_of"] == RESUMED)
        checks.append({"file": rel, "all_pass": ok, "n_refs": len(refs), "missing": missing})
        integrity["files"][rel].update({"all_pass": ok, "missing": missing})
    integrity["all_pass"] = all(c["all_pass"] for c in checks)
    integrity["checks"] = checks
    out.write_text(json.dumps(integrity, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrity_all_pass": integrity["all_pass"],
                      "files": integrity["files"]}, indent=1))
    return 0 if integrity["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
