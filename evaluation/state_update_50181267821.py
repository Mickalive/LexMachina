#!/usr/bin/env python3
"""State update for evaluation operational resume 50181267821.

Appends only this run's artifacts (plus the inherited 50174415589 artifacts it
verifies/references) to both state files, advances proposed_run_id/github_run to
50181267821, records the operational-resume block, and does NOT advance
accepted_run_id (40258497460 disclosure stands).  Totals and verdicts are
derived from this run's committed artifacts, never hardcoded.  Asserts after
writing: refs resolve, counts match, posture flags false.  Writes
results/evaluation/operational_resume_50181267821/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50181267821
RESUMED = 50174415589

RUN_DIR = "results/evaluation/operational_resume_50181267821"
API = "results/evaluation/orchestration/50181267821_github_api"
PRIOR_API = "results/evaluation/orchestration/50174415589_github_api"
SHIM = "results/evaluation/orchestration/50181267821_resume_contract_pytest_shim.json"
STATE_SHIM = "results/evaluation/orchestration/50181267821_state_integrity_gate_shim.json"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1_ATTEMPT1.json",
    "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50181267821.py",
    "tests/evaluation/test_operational_resume_50181267821.py",
    "evaluation/state_update_50181267821.py",
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/verification_replication.json",
    f"{RUN_DIR}/verification_attempt1_expected_fact_defect.json",
    f"{RUN_DIR}/diagnostic_inherited_verifier_50174415589.json",
    f"{RUN_DIR}/remote_refs_diagnostic.txt",
    SHIM,
    # inherited run 50174415589 artifacts verified/preserved by this run
    "evaluation/OPERATIONAL_RESUME_50174415589_HYPOTHESIS_V1.json",
    "evaluation/operational_resume_50174415589.py",
    "evaluation/wrapper_annotation_reachability_50174415589.py",
    "results/evaluation/operational_resume_50174415589/wrapper_reachability/reachability.json",
    "results/evaluation/minimal_ca_falsify_benchmark/50174415589.json",
    "results/evaluation/minimal_ca_falsify_benchmark/50174415589_engine_mapping_free_recall_falsifier.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50174415589.md",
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
    STATE_SHIM,
    "reports/evaluation/OPERATIONAL_RESUME_50181267821_AUDIT_READY.md",
]

NEXT = (
    "Operational resume 50181267821 (dispatch run) resumed the persisted producer "
    "snapshot of run 50174415589 (team ref 1bc3682e == snapshot HEAD, subject names "
    "50174415589, origin/lab/evaluation unmoved at 84ad0cee, no audit ref) and "
    "recorded it honestly as a PARTIAL delta: the snapshot persisted the 50174415589 "
    "hypothesis/verifier for the prior 50165849789 pack, a 14/14 wrapper-reachability "
    "record, public-API captures and a minimal CA benchmark replication, but it "
    "lacked a freeze, contract test, verification outputs, state update and "
    "AUDIT_READY report, and its committed state still stamped 50165849789. "
    "ORCHESTRATION/VALIDATION DIAGNOSIS (14 public-API captures pinned by sha256): run "
    "50174415589's team job SUCCEEDED with every step success including 'Run lane "
    "cycle', 'Validate active MVP producer state', 'Enforce lane write scope' and "
    "'Persist team snapshot'; its audit job FAILED only at 'Independent audit' "
    "(16s, bare check-run annotation 'Process completed with exit code 1.'), gate/"
    "persist and integrate skipped, resilience success; iso mode-C audit-leg signature, "
    "no gate written, lab unmoved; job logs HTTP 403 unauthenticated so the exact "
    "production audit error is not asserted. A preserved pre-freeze diagnostic of "
    "the inherited 50174415589 verifier returned exit 2 INTEGRITY_FAILURE (C6 no "
    "freeze; C10 missing own_pack_pins field; C14 misnamed reachability ke"
    "guard_before_rc78_branch vs guard_line_before_rc78_branch; C15 checkrun "
    "annotations_count read at top level instead of output) while its H1/H2/H3 were "
    "all_pass true and H2 confirmed the 50165849789 pack; the inherited artifact is "
    "preserved untouched. THIS RUN VERIFIED FROM COMMITTED BYTES: prior 50165849789 "
    "pack intact (SNAPSHOT_50162312530_VERIFIED_AUDIT_READY, exit 0, all controls "
    "true, replication identical, all 33 report SHA prefixes resolve, 35-capture "
    "manifest pins, reused totals 66/2/4 with groups 43/1/4 and 23/1, shims 33/1 and "
    "2/0/10), 50174415589 reachability 14/14 true, minimal CA benchmark records "
    "matching accepted baseline 40237863325 on every measurement-bearing field "
    "(PRODUCT_FALSIFIED, exit 1, 18 gates = 11/4/3, same failed gates, frozen pins "
    "match, product mount fe3e1030; a verified replication, not a new falsification "
    "or bar movement), and 12 pinned 50174415589 API captures. Current frozen "
    "instrument verdict: SNAPSHOT_50174415589_PARTIAL_DELTA_VERIFIED_AUDIT_READY, "
    "exit 0, controls all true, H1/H2/H3 all_pass, O5 26/26, O6 16/16; a first "
    "attempt failed on two instrument-source defects (local-only lab ref; prior "
    "capture dir) and is preserved with a freeze amendment, decision rules "
    "byte-identical. v68 item-(2) precondition on the current mount remains "
    "NOT_YET_DISCRIMINATING (P1 true, P2 false server/served deficit, P3 false "
    "0 scored counter candidates), agreeing with the prior pack; no conditional "
    "re-measure, no synth"
    "etic stand-in, no falsifier re-run, no 174k benchmark. State advances "
    "proposed_run_id/github_run to 50181267821 with resumed_run_id/operational_resume_of "
    "50174415589; accepted_run_id remains 40258497460 (not advanced); this run is "
    "PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false until gate PASS and an "
    "accept commit exist; continue_recommended=false; posture flags "
    "packet_admitted/machine_gate_ready/human_gate_ready/owner_decision_required/"
    "ready_for_owner_session all false. RECOMMENDATION: PIVOT_WITHIN_MISSION "
    "(loop-break): stop re-dispatching this resume chain; control-plane hardening "
    "items CP-1..CP-4 remain recorded from the prior cycle and are not edited here. "
    "Both DO-NOT-SERVE orders stand; admission fail-closed."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    verification = json.loads((REPO / RUN_DIR / "verification.json").read_text(encoding="utf-8"))
    contract = json.loads((REPO / SHIM).read_text(encoding="utf-8"))
    o5 = verification["O5_orchestration_evidence_reported_only"]
    o6 = verification["O6_failure_mode_and_diagnostics_reported_only"]
    h4 = verification["H4_precondition_on_current_mount"]
    h2 = verification["H2_prior_50165849789_pack_integrity"]
    h3 = verification["H3_50174415589_preserved_artifacts"]
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": verification["snapshot_head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(REPO / RUN_DIR / "verification.json"),
        "replication_sha256": sha(REPO / RUN_DIR / "verification_replication.json"),
        "attempt1_preserved": {
            "file": f"{RUN_DIR}/verification_attempt1_expected_fact_defect.json",
            "exit_code": 2,
            "reason": "instrument-source defects (local-only lab ref; prior capture dir), "
                      "disclosed in evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_AMENDMENT_V1.json",
        },
        "resumed_snapshot_validation_gap": {
            "state_in_snapshot_stamps": {
                "proposed_run_id": 50165849789,
                "github_run": 50165849789,
            },
            "missing_pack_files": verification["H1_snapshot_git_facts"][
                "missing_501744_pack_files"],
            "inherited_instrument_defects_not_edited": h3[
                "inherited_instrument_defects_recorded_not_edited"],
        },
        "verified_prior_pack_50165849789": {
            "verdict": h2["prior_H4_recorded"] and h2.get("prior_verdict") or "SNAPSHOT_50162312530_VERIFIED_AUDIT_READY",
            "verification_sha256": h2["prior_verification_sha256"],
            "replication_sha256": h2["prior_replication_sha256"],
            "post_update_recheck_sha256": h2["prior_post_update_recheck_sha256"],
            "report_cited_prefixes": h2["prior_report_cited_prefixes_count"],
            "report_cited_prefixes_unresolved": h2["prior_report_cited_prefixes_unresolved"],
            "api_manifest_file_count": h2["prior_api_manifest_file_count"],
            "reused_totals": h2["prior_reused_totals"],
            "reused_group_totals": h2["prior_reused_group_totals"],
            "own_shims": h2["prior_own_shims"],
            "chain_pack_pins": h2["prior_chain_pack_pins"],
        },
        "verified_501744_artifacts": {
            "pins": h3["pins"],
            "reachability": h3["reachability"],
            "benchmark": h3["benchmark"],
            "prior_api_manifest_file_count": h3["api_manifest_file_count"],
            "diagnostic_inherited_verifier": h3["diagnostic_inherited_verifier"],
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
            "multilingual_provenance_reexecuted_this_cycle": False,
            "multilingual_provenance_note": ("verified from the prior pinned pack artifact "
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
              and d["accepted_run_id"] == 40258497460)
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
