#!/usr/bin/env python3
"""State update for evaluation operational resume 50198420080.

Adds this run's artifacts to both state files (keeping the two copies
byte-identical), repairs the two snapshot bookkeeping defects left by run
50196463343 (evidence_refs_n 686 vs 688; run ids not advanced) additively,
records the operational-resume block, and does NOT advance accepted_run_id
(40258497460 disclosure stands). Writes
results/evaluation/operational_resume_50196463343/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50198420080
RESUMED = 50196463343
RUN_DIR = "results/evaluation/operational_resume_50196463343"
API = "results/evaluation/orchestration/50198420080_github_api"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_50196463343_AUDIT_READY.md"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50198420080_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50198420080_FREEZE_V1.json",
    "evaluation/operational_resume_50196463343.py",
    "tests/evaluation/test_operational_resume_50196463343.py",
    "evaluation/state_update_50198420080.py",
    REPORT,
    f"{RUN_DIR}/verification.json",
    f"{RUN_DIR}/verification_replication.json",
    f"{RUN_DIR}/remote_refs_diagnostic.txt",
    f"{API}/MANIFEST.json",
]
NEW_REFS += [f"{API}/{n}" for n in sorted(
    p.name for p in (REPO / API).iterdir()
    if p.is_file() and p.name != "MANIFEST.json")]
NEW_REFS = list(dict.fromkeys(NEW_REFS))

LATE_REFS = [
    f"{RUN_DIR}/state_integrity_post_update.json",
    f"{RUN_DIR}/verification_post_update_recheck.json",
]

NEXT = (
    "Operational resume 50198420080 resumed the persisted producer snapshot of run "
    "50196463343 (team ref 8f47ad5c == snapshot HEAD, subject names 50196463343, "
    "origin/lab/evaluation unmoved at 84ad0cee, no audit ref). ORCHESTRATION DIAGNOSIS "
    "(pinned public-API captures, 14 files): the team job SUCCEEDED with all steps "
    "success including 'Run lane cycle', 'Validate active MVP producer state' and "
    "'Enforce lane write scope' and persisted commit 8f47ad5c; the audit job FAILED "
    "only at 'Independent audit' (16 s) with one bare failure annotation 'Process "
    "completed with exit code 1.' at .github line 39; gate-reader/persist and "
    "integrate were skipped; resilience succeeded and dispatched this resume. This is "
    "the same mode-C audit-leg signature recorded for prior runs; production job logs "
    "are HTTP 403 unauthenticated so the exact audit error is NOT asserted. THIS RUN "
    "VERIFIED FROM COMMITTED BYTES: the 50195507027 verification.json and AUDIT_READY "
    "report are preserved and internally consistent (core_ok=true, verdict "
    "SNAPSHOT_50189253107_VERIFIED_AUDIT_READY_CORRECTION_DELIVERABLE_PRESENT); the "
    "v68 item-(1) correction note is present with sha256 b10eeb3a and required phrases; "
    "the accepted bundle 20261024T142517Z/rent-default.bundle.json has sha256 6eee1149 "
    "with counter_evidence_span applied=true, n_candidates=1, n_selected=0, abstained "
    "gr_gerichte_ERZ 2010 25 with pivot_absent, and that row remains "
    "counter_evidence_verified=true with the trilingual Graubunden letterhead; the "
    "standing falsifier 40105794124 is preserved and not re-run. TWO SNAPSHOT "
    "BOOKKEEPING DEFECTS RECORDED AND REPAIRED ADDITIVELY: evidence_refs_n was 686 "
    "while evidence_refs had 688 entries in both state files, and proposed_run_id/"
    "github_run still read 50189253107 while operational_resume_50196463343 recorded "
    "run 50196463343. v68 item-(2) precondition on the current accepted mount remains "
    "NOT_YET_DISCRIMINATING (P1 true, P2 false with server/served deficit, P3 false "
    "0 scored counter candidates; mount head fe3e1030), agreeing with the prior pack; "
    "no conditional re-measure, no synthetic stand-in, no falsifier re-run, no 174k "
    "benchmark. State advances proposed_run_id/github_run to 50198420080 with "
    "resumed_run_id/operational_resume_of 50196463343; accepted_run_id remains "
    "40258497460 (not advanced); this run is PENDING_INDEPENDENT_AUDIT and "
    "accepted_as_evidence=false until gate PASS and an accept commit exist; "
    "continue_recommended=false; posture flags all false. RECOMMENDATION: remain "
    "pivoted/stop re-dispatching this resume chain; the v68 correction deliverable and "
    "standing records are preserved, records are already complete, and the next "
    "discriminating evaluation action is ONLY item-(2) after Product lands the "
    "rejection/incumbent leg AND regenerates the full 15-bundle flagship family. "
    "CP-1..CP-4 remain control-plane hardening items, never edited from this lane. "
    "Both DO-NOT-SERVE orders stand; admission fail-closed."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    ver_path = REPO / RUN_DIR / "verification.json"
    repl_path = REPO / RUN_DIR / "verification_replication.json"
    verification = json.loads(ver_path.read_text(encoding="utf-8"))
    freeze_path = REPO / "evaluation/OPERATIONAL_RESUME_50198420080_FREEZE_V1.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    missing_new = [r for r in NEW_REFS if not (REPO / r).is_file()]
    if missing_new:
        raise SystemExit(f"missing NEW_REFS: {missing_new}")
    refs_to_add = list(NEW_REFS) + [r for r in LATE_REFS if (REPO / r).is_file()]
    refs_to_add = list(dict.fromkeys(refs_to_add))

    h1 = verification["H1_snapshot_git_facts"]
    h2 = verification["H2_prior_verification_and_correction_deliverable"]
    h4 = verification["H4_precondition_on_current_mount"]
    o5 = verification["O5_orchestration_evidence_reported_only"]
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": verification["snapshot_head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(ver_path),
        "replication_sha256": sha(repl_path),
        "freeze_sha256": sha(freeze_path),
        "instrument_sha256": sha(REPO / "evaluation/operational_resume_50196463343.py"),
        "test_sha256": sha(REPO / "tests/evaluation/test_operational_resume_50196463343.py"),
        "hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
        "snapshot_state_defects_recorded_and_repaired": h1.get("snapshot_state_defects"),
        "orchestration_diagnosis": {
            "reported_only": True,
            "run": o5.get("run"),
            "jobs": o5.get("jobs"),
            "audit_failed_step": o5.get("audit_failed_step"),
            "job_logs_http_status": o5.get("job_logs_http_status"),
            "checks_true": f"{o5.get('n_checks_true')}/{o5.get('n_checks')}",
            "statement": o5.get("statement"),
        },
        "v68_item1_correction_deliverable": {
            "correction_note": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
            "correction_note_sha256": (h2.get("correction_note") or {}).get("sha256"),
            "prior_verification_verdict": (h2.get("prior_verification") or {}).get("verdict"),
            "bundle": h2.get("bundle"),
            "measurement_unchanged": True,
            "no_bar_moved": True,
            "no_falsifier_rerun": True,
        },
        "item2_status": h4.get("item2_disposition"),
        "item2_preconditions": h4.get("preconditions"),
        "item2_mount_head": h4.get("mount_head"),
        "item2_note": (
            "P1 true by frozen markers; P2 false server/served deficit; P3 false 0 "
            "scored counter candidates; no conditional re-measure executed."),
        "verification_record": f"{RUN_DIR}/verification.json",
        "audit_ready_report": REPORT,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "claim_ceiling": verification["claim_ceiling"],
    }

    integrity = {
        "schema": "lex-evaluation-state-integrity-post-update/1",
        "run_id": str(RUN),
        "files": {},
    }
    out = REPO / RUN_DIR / "state_integrity_post_update.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.is_file():
        out.write_text("{}\n", encoding="utf-8")

    source = json.loads((REPO / "state/evaluation.json").read_text(encoding="utf-8"))
    refs = list(source.get("evidence_refs") or [])
    for r in refs_to_add:
        if r not in refs:
            refs.append(r)
    source["evidence_refs"] = refs
    source["evidence_refs_n"] = len(refs)
    key = f"prior_next_recommendation_before_{RUN}"
    if key not in source:
        source[key] = source.get("next_recommendation")
    source["accepted_run_id"] = 40258497460
    source["proposed_run_id"] = RUN
    source["github_run"] = RUN
    source["resumed_run_id"] = RESUMED
    source["operational_resume_of"] = RESUMED
    source[f"operational_resume_{RUN}"] = block
    source["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    source["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    source["continue_recommended"] = False
    source["packet_admitted"] = False
    source["machine_gate_ready"] = False
    source["human_gate_ready"] = False
    source["owner_decision_required"] = False
    source["ready_for_owner_session"] = False
    source["next_recommendation"] = NEXT
    payload = json.dumps(source, indent=2, ensure_ascii=False) + "\n"
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        (REPO / rel).write_text(payload, encoding="utf-8")

    checks = []
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = json.loads((REPO / rel).read_text(encoding="utf-8"))
        r = d["evidence_refs"]
        missing = [x for x in r if not (REPO / x).is_file()]
        ok = (
            d["evidence_refs_n"] == len(r) and missing == []
            and len(r) == len(set(r)) and d["direction_version"] == 68
            and d["cycle_status"] != "INITIALIZED" and d["cycle_status"] == "COMPLETE"
            and d["packet_admitted"] is False and d["human_gate_ready"] is False
            and d["machine_gate_ready"] is False and d["owner_decision_required"] is False
            and d["ready_for_owner_session"] is False and d["continue_recommended"] is False
            and d["accepted_run_id"] == 40258497460
            and d["proposed_run_id"] == RUN and d["github_run"] == RUN
            and d["resumed_run_id"] == RESUMED and d["operational_resume_of"] == RESUMED
        )
        checks.append({"file": rel, "all_pass": ok, "n_refs": len(r), "missing": missing})
        integrity["files"][rel] = {"n_refs": len(r), "all_pass": ok, "missing": missing}
    integrity["both_state_files_byte_identical"] = (
        (REPO / "state/evaluation.json").read_bytes()
        == (REPO / "evaluation/state/evaluation.json").read_bytes())
    integrity["all_pass"] = (
        all(c["all_pass"] for c in checks) and integrity["both_state_files_byte_identical"])
    integrity["checks"] = checks
    out.write_text(json.dumps(integrity, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"integrity_all_pass": integrity["all_pass"],
                      "files": integrity["files"],
                      "byte_identical": integrity["both_state_files_byte_identical"]},
                     indent=1))
    return 0 if integrity["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
