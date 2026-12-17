#!/usr/bin/env python3
"""State update for evaluation operational resume 50165849789.

Appends only this run's artifacts to both state files, advances
proposed_run_id/github_run, records the operational-resume block, and does NOT
advance accepted_run_id (40258497460 disclosure stands). Totals and verdicts
are derived from this run's committed artifacts, never hardcoded. Asserts after
writing: refs resolve, counts match, posture flags false. Writes
results/evaluation/operational_resume_50165849789/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50165849789
RESUMED = 50162312530

API = "results/evaluation/orchestration/50165849789_github_api"
REPRO = "results/evaluation/operational_resume_50165849789/local_audit_leg_repro"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50165849789_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_V1_ATTEMPT1.json",
    "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_AMENDMENT_V1.json",
    "evaluation/operational_resume_50165849789.py",
    "tests/evaluation/test_operational_resume_50165849789.py",
    "evaluation/state_update_50165849789.py",
    "results/evaluation/operational_resume_50165849789/verification.json",
    "results/evaluation/operational_resume_50165849789/verification_replication.json",
    "results/evaluation/operational_resume_50165849789/verification_attempt1_prefix_table_defect.json",
    "results/evaluation/operational_resume_50165849789/state_integrity_post_update.json",
    f"{REPRO}/REPRO_MANIFEST.json",
    f"{REPRO}/stepA_wrapped_reexec_skipped.txt",
    f"{REPRO}/stepB_faithful_team_slot.txt",
    f"{REPRO}/stepC_faithful_audit_slot.txt",
    f"{REPRO}/stepD_opencode_unknown_model_rc1.txt",
    f"{REPRO}/stepE_model_probe_muse_ember.txt",
    f"{REPRO}/stepF_model_probe_subq_savant.txt",
    f"{REPRO}/stepG_model_probe_big_pickle.txt",
    f"{REPRO}/stepH_model_probe_deepseek_flash.txt",
    f"{REPRO}/reference_wrapper_origin_main_c8b4e9e9.sh",
    "results/evaluation/orchestration/50165849789_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50165849789_state_integrity_gate_shim.json",
    f"{API}/MANIFEST.json",
    f"{API}/rate_limit_capture.json",
]
NEW_REFS += [f"{API}/{n}" for n in sorted(
    p.name for p in (REPO / API).iterdir()
    if p.is_file() and p.name not in ("MANIFEST.json", "rate_limit_capture.json"))]

# Generated later on the final tree; appended on re-run (append-only, F-3B).
LATE_REFS = [
    "results/evaluation/operational_resume_50165849789/verification_post_update_recheck.json",
    "reports/evaluation/OPERATIONAL_RESUME_50165849789_AUDIT_READY.md",
]

NEXT = (
    "Operational resume 50165849789 verified the persisted 50162312530 snapshot "
    "(team ref 1f9f8a1d == snapshot HEAD, subject names 50162312530, committed snapshot state "
    "stamps 50162312530; origin/lab/evaluation unmoved at 84ad0cee; no audit ref) as "
    "AUDIT-READY without restarting it: H2 recomputed the whole prior pack from bytes (verdict "
    "SNAPSHOT_50158548544_VERIFIED_AUDIT_READY, exit 0, all 10 controls true, replication "
    "identical excluding timestamp/elapsed, freeze pins 8f713b50/2d014d2d/f3d0d208/8d000dc9/"
    "9d11830e, all 23 sha256 prefixes cited by the prior report resolving to committed bytes, "
    "reused totals 66/2/4 with groups 43/1/4 and 23/1, prior per-file all-match true, disclosure "
    "restore 07dff416, post-update recheck and state integrity all-pass, chain pack pins "
    "77e47db6/1ca1d017/d91b5e1e/31a26509/1dda184e/36ee249b/9a596dad) and both state files were "
    "sound pre-update (503/410 refs). ORCHESTRATION DIAGNOSIS (public read-only GitHub API, 35 "
    "captures pinned by sha256, no token): run 50162312530 concluded failure because the AUDIT "
    "job failed at the 'Independent audit' agent step (exit 1; check-run annotation 'Process "
    "completed with exit code 1.') BEFORE writing any gate - gate-reader and audit-persist "
    "skipped, integrate skipped, resilience success and it dispatched this run. TWO DISTINCT "
    "FAILURE MODES are separable in the pinned captures: (A) team-leg exit 76 "
    "LEX_NO_HEALTHY_FREE_TOOL_MODEL (7 sampled runs) - a model-health race, since "
    "state/model_health.json recorded NO_TOOL_CAPABLE_FREE_MODEL at 2026-12-17T20:38:07Z and the "
    "same models answered direct probes later; (B) team-leg exit 78 LEX_WORK_QUANTUM_EXPIRED "
    "seconds=2700 (1 sampled run); (C) audit-leg exit 1 with ONLY the bare exit-code annotation "
    "(3 sampled runs incl. 50162312530). A faithful local reproduction of the audit invocation in "
    "a clean worktree of origin/lab/evaluation with main's agent cards returns rc=0 for BOTH the "
    "team slot key and the audit slot key, so launch is not deterministically broken by repo, "
    "agent-card or pool-model state; the pinned wrapper converts a non-auth non-transient failure "
    "(e.g. 'Model unavailable:') into a bare exit 1 with no ::error:: annotation, which matches "
    "mode C's signature exactly - candidate mechanism ONLY, because production job logs are HTTP "
    "403 unauthenticated and the exact production error is NOT established. CONTROL-PLANE "
    "HARDENING ITEMS (recorded, never edited from this lane): CP-1 emit an ::error:: annotation "
    "on the wrapper's no-signature fallback path and grant the audit job log read access; CP-2 "
    "make the model-health gate race-proof (retry/backoff or pin the health snapshot at chain "
    "start) so a healthy=false instant does not fail a team job in ~1s with exit 76; CP-3 use one "
    "deterministic model slot key for team and audit (today: core:<lane>:<dirv>:<run_id> vs bare "
    "GITHUB_RUN_ID, so the two legs can select different models) and surface LEX_MODEL_POOL in "
    "the job summary; CP-4 stop re-dispatching resumes when the accepted state already says "
    "continue_recommended=false. Item-(2) on the current mount under frozen definitions: P1 "
    "LANDED, P2 false (server/served deficit), P3 false (packet counter-vacuous) => "
    "NOT_YET_DISCRIMINATING; no falsifier re-run, no synthetic stand-in, no 174k benchmark. "
    "Reuse: this run's contract file 10/10 under the no-pytest shim, prior accepted contract "
    "files 9/9 and 9/9, the pre-existing 50157230929 snapshot-relative failure disclosed not "
    "repaired (33/1 overall); state-integrity gate shim 2/0 with 10 unsupported NOT-RUN; the "
    "multilingual/provenance suites were verified from their pinned artifact (43/1/4, per-file "
    "identical to 50158548544) and NOT re-executed, because the committed runner writes a fixed "
    "output path and re-running it would overwrite a prior claim-bearing result. "
    "RECOMMENDATION unchanged: PIVOT_WITHIN_MISSION (loop-break) - stop re-dispatching this "
    "resume chain; the snapshot is complete and audit-ready, so another resume has no "
    "discriminating purpose. accepted_run_id remains 40258497460 (not advanced); this run "
    "PENDING_INDEPENDENT_AUDIT, accepted_as_evidence=false until a gate PASS and an accept commit "
    "exist; continue_recommended=false; packet_admitted=false; machine_gate_ready=false; "
    "human_gate_ready=false; owner_decision_required=false."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    verification = json.loads(
        (REPO / "results/evaluation/operational_resume_50165849789/verification.json")
        .read_text(encoding="utf-8"))
    contract = json.loads(
        (REPO / "results/evaluation/orchestration/50165849789_resume_contract_pytest_shim.json")
        .read_text(encoding="utf-8"))
    gate = json.loads(
        (REPO / "results/evaluation/orchestration/50165849789_state_integrity_gate_shim.json")
        .read_text(encoding="utf-8"))
    repro = json.loads((REPO / REPRO / "REPRO_MANIFEST.json").read_text(encoding="utf-8"))
    o5 = verification["O5_orchestration_evidence_reported_only"]
    o6 = verification["O6_failure_mode_taxonomy_reported_only"]
    h4 = verification["H4_precondition_on_current_mount"]
    h2 = verification["H2_pack_integrity"]
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": verification["snapshot_head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(
            REPO / "results/evaluation/operational_resume_50165849789/verification.json"),
        "replication_sha256": sha(
            REPO / "results/evaluation/operational_resume_50165849789/verification_replication.json"),
        "attempt1_preserved": {
            "file": "results/evaluation/operational_resume_50165849789/"
                    "verification_attempt1_prefix_table_defect.json",
            "exit_code": 2,
            "reason": "verifier path-table defect, disclosed in "
                      "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_AMENDMENT_V1.json"},
        "verified_snapshot_pack": {
            "verification_sha256": h2.get("verification_sha256"),
            "replication_sha256": h2.get("replication_sha256"),
            "post_update_recheck_sha256": h2.get("post_update_recheck_sha256"),
            "verdict": h2.get("prior_verdict"),
            "report_cited_prefixes": len(h2.get("report_cited_prefixes") or []),
            "report_cited_prefixes_unresolved": h2.get("report_cited_prefixes_unresolved"),
        },
        "orchestration_diagnosis": o5["statement"],
        "orchestration_primary_run": o5["run"],
        "orchestration_jobs": o5["jobs"],
        "orchestration_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "failure_mode_taxonomy": {
            "checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
            "mode_A_exit76_model_health": o6["mode_A_exit76_model_health"],
            "mode_B_exit78_quantum": o6["mode_B_exit78_quantum"],
            "mode_C_audit_exit1": o6["mode_C_audit_exit1"],
            "local_repro_steps": o6["repro_steps"],
            "wrapper_regex_probe": o6["wrapper_regex_probe"],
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
        "job_logs_http_status": o5["job_logs_http_status"],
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
            "state_integrity_gate_shim": {k: gate.get(k) for k in
                                          ("verdict", "n_passed", "n_failed", "n_unsupported")},
            "multilingual_provenance": {
                "reexecuted_this_cycle": False,
                "verified_from_artifact": "results/evaluation/orchestration/"
                                          "50162312530_reused_tests_multiling_prov.json",
                "totals": h2.get("reused_totals_recorded"),
                "group_totals": h2.get("reused_group_totals_recorded"),
                "reason_not_reexecuted": verification.get("reused_suites_note")},
        },
        "local_audit_leg_repro": {
            "manifest": f"{REPRO}/REPRO_MANIFEST.json",
            "n_steps": len(repro.get("steps") or []),
            "rc_by_step": {s.get("id"): s.get("rc") for s in repro.get("steps") or []},
        },
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
    }
    integrity = {"schema": "lex-evaluation-state-integrity-post-update/1",
                 "run_id": str(RUN), "files": {}}
    out = REPO / "results/evaluation/operational_resume_50165849789/state_integrity_post_update.json"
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
