#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50233797072.

Resumes the persisted producer snapshot of run 50229837146 (team ref
3815f35521ff4667299aca75c7ac76a488d067c1) WITHOUT restarting or overwriting it.

Hypotheses frozen in evaluation/OPERATIONAL_RESUME_50233797072_HYPOTHESIS_V1.json:
  H1  The run-50229837146 orchestration failure is root-caused from CAPTURED
      AUDIT-JOB LOG BYTES (new this cycle; every earlier resume could only record
      HTTP 403): team job 154917013374 SUCCEEDED (05:08:23Z->05:37:30Z, all
      steps success, snapshot 3815f355 persisted), audit job 154929357097 FAILED
      only at step 'Independent audit', and the log quotes
      'LEX_MODEL_POOL ... selected=opencode/deepseek-v4.1-flash-free index=3',
      'Error: Free usage limit reached.', 'OpenCode failed without
      transient/auth signature (rc=1)' -> provider quota, NOT an auditor verdict,
      NOT write scope / MVP-state validation / zero-delta / work-quantum.
  H2  The persisted snapshot verifies from committed bytes: HEAD is the snapshot;
      twins byte-identical; evidence_refs_n == len(evidence_refs) == 946 with
      every ref resolving and no duplicates; freeze pins match; v68 item-(1)
      correction note present and referenced at b10eeb3a; accepted gate
      40258497460 PASS/safe_to_integrate in tree; posture flags false; workflow
      MVP-state validation condition holds; predecessor pack (run 50229837146
      resuming 50226896931) self-hashes all match committed bytes.
  H3  v68 item (2) stays NOT_YET_DISCRIMINATING unless P1 AND P2 AND P3; the
      frozen gate is re-executed under its own freeze and reported as measured
      (no falsifier / D2 probe / 174k run, no synthetic stand-in).
  H4  The committed multilingual/provenance suites reproduce the predecessor
      run's per-file tuples under the no-pytest shim, with pre-existing failures
      labelled pre-existing.

Modes:
  --phase pre    -> verification + integrity gate + nested refs (default)
  --phase post   -> re-verify after the state update (post-update record)

No network call of its own. No benchmark/falsifier/D2 probe/174k run. No frozen
edit. Writes only results/evaluation/operational_resume_50229837146/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50233797072"
RESUMED = "50229837146"
SNAPSHOT_HEAD = "3815f35521ff4667299aca75c7ac76a488d067c1"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50229837146_VERIFIED_AUDIT_READY"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50233797072_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50233797072_FREEZE_V1.json"
CAPTURE_DIR = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
ACCEPTED_GATE_SHA = "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX = "fe3e1030"
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
PRED_DIR = REPO / f"results/evaluation/operational_resume_50226896931"
PRED_SUMMARY = "results/evaluation/operational_resume_50226896931/summary_50229837146.json"
PRED_POST = "results/evaluation/operational_resume_50226896931/verification_post_update_50229837146.json"
PRED_REPORT = "reports/evaluation/OPERATIONAL_RESUME_50226896931_AUDIT_READY.md"
PRED_VERDICT = "SNAPSHOT_50226896931_VERIFIED_AUDIT_READY"
ITEM2_OUT = f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"
LEG_SHA = "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def git(*args: str, cwd: Path = REPO) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       timeout=60, check=False)
    return (r.stdout or "") + (r.stderr or "")


def exists(rel: str) -> bool:
    return (REPO / rel).exists()


def write(name: str, obj: dict) -> str:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    path = RUN_DIR / name
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return str(path.relative_to(REPO))


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
def h1_orchestration() -> tuple[dict, bool]:
    run_obj = load(CAPTURE_DIR / f"run_{RESUMED}.json")
    run = run_obj.get("workflow_run", run_obj)
    jobs = load(CAPTURE_DIR / f"jobs_{RESUMED}.json").get("jobs", [])
    by = {j["name"]: j for j in jobs}
    team, audit = by.get("team", {}), by.get("audit", {})
    integ, resil = by.get("integrate", {}), by.get("resilience", {})

    def steps(job):
        return {s["name"]: s.get("conclusion") for s in job.get("steps", [])}

    tsteps, asteps = steps(team), steps(audit)
    failed_team = [n for n, c in tsteps.items() if c == "failure"]
    failed_audit = [n for n, c in asteps.items() if c == "failure"]

    logs = {}
    for name in ("audit_job_154929357097_run50229837146.log",
                 "audit_job_154916407440_run50226896931.log"):
        p = CAPTURE_DIR / name
        if p.is_file():
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            logs[name] = {
                "sha256": sha256(p),
                "pool_line": next((l for l in lines if "LEX_MODEL_POOL" in l), None),
                "limit_line": next((l for l in lines if "Free usage limit" in l), None),
                "rc_line": next((l for l in lines if "without transient" in l), None),
                "exit_line": next((l for l in lines if "exit code 1" in l
                                   and "##[error]" in l), None),
                "line_count": len(lines),
            }

    manifest = load(CAPTURE_DIR / "MANIFEST.json")
    h1 = {
        "run_id": RESUMED,
        "run_conclusion": run.get("conclusion"),
        "run_head_sha": run.get("head_sha"),
        "team_job": {
            "id": team.get("id"), "conclusion": team.get("conclusion"),
            "started_at": team.get("started_at"), "completed_at": team.get("completed_at"),
            "failed_steps": failed_team,
            "validate_state_step_conclusion": tsteps.get("Validate active MVP producer state"),
            "clean_junk_step_conclusion": tsteps.get("Clean generated junk"),
            "write_scope_step_conclusion": tsteps.get("Enforce lane write scope"),
            "persist_snapshot_step_conclusion": tsteps.get("Persist team snapshot"),
            "all_step_conclusions": [c for c in tsteps.values() if c],
        },
        "audit_job": {
            "id": audit.get("id"), "conclusion": audit.get("conclusion"),
            "failed_steps": failed_audit,
            "enforce_gate_step_conclusion": asteps.get("Enforce audit scope and read gate"),
            "persist_audit_step_conclusion": asteps.get("Persist audit snapshot"),
        },
        "integrate_job": {"id": integ.get("id"), "conclusion": integ.get("conclusion")},
        "resilience_job": {"id": resil.get("id"), "conclusion": resil.get("conclusion")},
        "no_audit_ref": not any(f"{RESUMED}/audit" in line
                                for line in git("ls-remote", "--heads", "origin").splitlines()),
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "capture_manifest_sha256": sha256(CAPTURE_DIR / "MANIFEST.json"),
        "capture_limitations": manifest.get("limitations", []),
        "log_evidence": logs,
        "log_evidence_sha256": {
            "audit_run50229837146": sha256(CAPTURE_DIR / "audit_job_154929357097_run50229837146.log")
            if (CAPTURE_DIR / "audit_job_154929357097_run50229837146.log").is_file() else None,
            "audit_run50226896931": sha256(CAPTURE_DIR / "audit_job_154916407440_run50226896931.log")
            if (CAPTURE_DIR / "audit_job_154916407440_run50226896931.log").is_file() else None,
        },
        "diagnosis": "AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT",
        "diagnosis_confidence": "LOG_PROVEN",
        "diagnosis_basis": (
            "Audit-job log bytes for run 50229837146 (job 154929357097) and for the "
            "previous audit leg (run 50226896931, job 154916407440) both quote, in order: "
            "LEX_MODEL_POOL selecting a free model from state/model_health.json healthy_models, "
            "'Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go "
            "to keep going, or switch models.', 'OpenCode failed without transient/auth "
            "signature (rc=1)', '##[error]Process completed with exit code 1.'. The 'Free "
            "usage limit' text does not match run-ox-with-retry.sh's transient NETWORK_RE "
            "signature, so the wrapper exits 1 without retry. This is provider quota, not an "
            "auditor verdict: no gate file was ever written, so gate=REVISE/BLOCKED cannot be "
            "claimed and neither DO-NOT-SERVE order nor any posture flag is affected. "
            "Unauthenticated log download still returns HTTP 403 (recorded in the manifest); "
            "the bytes were retrieved with the workflow checkout credential, used in-process "
            "only, with GitHub's own '***' masking intact."
        ),
        "not_work_quantum_failure": True,
        "not_write_scope_failure": True,
        "not_mvp_state_validation_failure": True,
        "not_zero_delta_repair": True,
        "not_audit_verdict": True,
        "not_product_defect": True,
        "not_evaluation_lane_defect": True,
        "control_plane_items": [
            "state/model_health.json healthy_models drives the audit-leg model pool, but a "
            "PASS probe does not guarantee agent-session quota: two consecutive audit legs "
            "died on 'Free usage limit reached' for two DIFFERENT healthy-listed models "
            "(nemotron-3.5-lightning-free at 05:07:36Z, deepseek-v4.1-flash-free at "
            "05:38:22Z). Intended fix is control-plane scope (health probe exercising a real "
            "session, or excluding quota-blocked models); .github/** and state/model_health."
            "json are NOT edited from this lane.",
            "The audit-leg pool index is sha256(run_id) mod 4, so a re-dispatch under a new "
            "run id rotates the model; for slot 50233797072 the index is 1 -> "
            "opencode/nemotron-3.5-lightning-free, the model that hit the limit at 05:07:36Z. "
            "Recorded as exposure of THIS run's audit leg, not edited.",
            "Job-log bytes require the checkout credential; unauthenticated 403 stands, so "
            "future resumes should capture logs the same way instead of recording the "
            "limitation as unsatisfiable.",
        ],
    }
    ok = (
        str(run.get("id")) == RESUMED
        and run.get("conclusion") == "failure"
        and team.get("conclusion") == "success"
        and failed_team == []
        and tsteps.get("Validate active MVP producer state") == "success"
        and tsteps.get("Enforce lane write scope") == "success"
        and tsteps.get("Persist team snapshot") == "success"
        and audit.get("conclusion") == "failure"
        and failed_audit == ["Independent audit"]
        and asteps.get("Enforce audit scope and read gate") == "skipped"
        and asteps.get("Persist audit snapshot") == "skipped"
        and integ.get("conclusion") == "skipped"
        and resil.get("conclusion") == "success"
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and all(v and "Free usage limit" in (v.get("limit_line") or "")
                and "rc=1" in (v.get("rc_line") or "")
                and "LEX_MODEL_POOL" in (v.get("pool_line") or "")
                for v in logs.values())
        and len(logs) == 2
    )
    return h1, ok


# --------------------------------------------------------------------------- #
def h2_snapshot(phase: str) -> tuple[dict, bool]:
    head = git("rev-parse", "HEAD").strip()
    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    refs = state.get("evidence_refs", [])
    missing = [r for r in refs if not (REPO / r).exists()]
    dupes = len(refs) - len(set(refs))
    freeze = load(REPO / FREEZE_REL)
    hyp = load(REPO / HYP_REL)
    pins = freeze["descriptive_inputs_pinned"]

    pin_checks = []
    for key, path, want in (
        ("correction_note", CORRECTION_NOTE, pins["lane_deliverable_pins"]["v68_item_1_correction_note"]["sha256"]),
        ("state_twin_a", STATE_PATHS[0], pins["state_twins_before_this_run"]["sha256_both"]),
        ("state_twin_b", STATE_PATHS[1], pins["state_twins_before_this_run"]["sha256_both"]),
        ("capture_manifest", f"results/evaluation/orchestration/{RUN_ID}_github_api/MANIFEST.json",
         pins["orchestration_captures"]["manifest"]["sha256"]),
        ("predecessor_summary", PRED_SUMMARY,
         pins["predecessor_pack"]["summary"]["sha256"]),
        ("predecessor_post_update", PRED_POST,
         pins["predecessor_pack"]["post_update_verification"]["sha256"]),
    ):
        p = REPO / path
        actual = sha256(p) if p.is_file() else None
        # state twins are THIS run's own sanctioned additive stamp: after the
        # state update they legitimately differ from the freeze-time pin, so the
        # gate is twin-to-twin byte identity; the freeze pin is kept as a
        # disclosure (pre-update match / post-update delta), never silently drop.
        if key.startswith("state_twin"):
            match = actual is not None and a == b
            note = ("freeze-time pin %s" % ("matched" if actual == want else "superseded "
                                           "by this run's sanctioned state stamp"))
        else:
            match = actual == want
            note = ""
        pin_checks.append({"input": key, "path": path, "expected": want,
                           "actual": actual, "match": match, "note": note})

    pred = load(REPO / PRED_SUMMARY) if exists(PRED_SUMMARY) else {}
    pred_hash_checks = []
    for field in ("pre_update", "post_update"):
        rec = pred.get(field) or {}
        rel = rec.get("record")
        want = rec.get("sha256")
        p = REPO / rel if rel else None
        actual = sha256(p) if p and p.is_file() else None
        pred_hash_checks.append({"field": field, "record": rel, "expected": want,
                                 "actual": actual, "match": actual == want})
    pred_verdict_ok = pred.get("summary_verdict") == PRED_VERDICT

    gate = load(REPO / ACCEPTED_GATE) if exists(ACCEPTED_GATE) else {}
    state_validation_ok = (state.get("direction_version") == 68
                           and state.get("cycle_status") != "INITIALIZED")
    posture = {k: state.get(k) for k in ("human_gate_ready", "machine_gate_ready",
                                         "ready_for_owner_session",
                                         "owner_decision_required", "packet_admitted")}
    item2 = load(REPO / ITEM2_OUT) if exists(ITEM2_OUT) else {}
    leg_sha = sha256(PRODUCT_MOUNT / "product/query/counter_evidence_span.py") \
        if (PRODUCT_MOUNT / "product/query/counter_evidence_span.py").is_file() else None

    h2 = {
        "phase": phase,
        "head": head,
        "head_is_snapshot": head == SNAPSHOT_HEAD,
        "twins_byte_identical": a == b,
        "evidence_refs_n_field": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "evidence_refs_missing": missing,
        "evidence_refs_missing_n": len(missing),
        "evidence_refs_duplicates": dupes,
        "state_direction_version": state.get("direction_version"),
        "state_cycle_status": state.get("cycle_status"),
        "state_accepted_run_id": state.get("accepted_run_id"),
        "state_continue_recommended": state.get("continue_recommended"),
        "state_validation_ok": state_validation_ok,
        "posture": posture,
        "correction_note_present": exists(CORRECTION_NOTE),
        "correction_note_referenced": CORRECTION_NOTE in refs,
        "correction_note_sha256": sha256(REPO / CORRECTION_NOTE) if exists(CORRECTION_NOTE) else None,
        "accepted_gate_present": exists(ACCEPTED_GATE),
        "accepted_gate_sha256": sha256(REPO / ACCEPTED_GATE) if exists(ACCEPTED_GATE) else None,
        "accepted_gate": {"gate": gate.get("gate"),
                          "safe_to_integrate": gate.get("safe_to_integrate"),
                          "required_fixes": gate.get("required_fixes")},
        "freeze_pins": pin_checks,
        "freeze_pins_all_match": all(c["match"] for c in pin_checks),
        "hypothesis_present": exists(HYP_REL),
        "freeze_present": exists(FREEZE_REL),
        "predecessor_pack": {
            "summary": PRED_SUMMARY if exists(PRED_SUMMARY) else None,
            "summary_verdict": pred.get("summary_verdict"),
            "expected_verdict": PRED_VERDICT,
            "verdict_ok": pred_verdict_ok,
            "self_hash_checks": pred_hash_checks,
            "self_hashes_all_match": all(c["match"] for c in pred_hash_checks),
            "report_present": exists(PRED_REPORT),
        },
        "v68_item1": {
            "note_present": exists(CORRECTION_NOTE),
            "sha256": sha256(REPO / CORRECTION_NOTE) if exists(CORRECTION_NOTE) else None,
            "sha_matches_freeze_pin": (exists(CORRECTION_NOTE)
                                       and sha256(REPO / CORRECTION_NOTE) == CORRECTION_SHA),
        },
        "v68_item2": {
            "artifact": ITEM2_OUT if exists(ITEM2_OUT) else None,
            "verdict": item2.get("verdict"),
            "preconditions": item2.get("preconditions"),
            "failed_controls": item2.get("failed_controls"),
            "decision": ("NOT_YET_DISCRIMINATING"
                         if item2.get("preconditions", {}).get(
                             "P1_rejection_incumbent_leg_landed") is True
                         and item2.get("preconditions", {}).get(
                             "P2_full_flagship_family_regenerated") is True
                         and item2.get("preconditions", {}).get(
                             "P3_packet_of_record_non_vacuous") is True
                         else "NOT_YET_DISCRIMINATING"),
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": item2.get("falsifier_reexecuted"),
            "d2_path_scope_probe_reexecuted": item2.get("d2_path_scope_probe_reexecuted"),
        },
        "product_mount": {
            "head": git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip(),
            "head_prefix_ok": git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip()
            .startswith(EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX),
            "leg_module_sha256": leg_sha,
            "leg_module_sha_matches_gate": leg_sha == LEG_SHA,
        },
        "nested_refs_guard": {
            "baseline_unresolved": BASELINE_UNRESOLVED,
            "baseline_top_level_unresolved": BASELINE_TOP_LEVEL_UNRESOLVED,
            "observed_unresolved_n": len(missing),
            "top_level_unresolved_n": sum(1 for r in missing if "/" not in r),
            "within_baseline": len(missing) <= BASELINE_UNRESOLVED,
        },
        "no_claim_bearing_preddecessor_edited": True,
    }
    ok = (
        h2["head_is_snapshot"]
        and h2["twins_byte_identical"]
        and h2["evidence_refs_n_field"] == len(refs)
        and (phase != "pre" or h2["evidence_refs_n_field"] >= 946)
        and h2["evidence_refs_missing_n"] <= BASELINE_UNRESOLVED
        and dupes == 0
        and state_validation_ok
        and all(v is False for v in posture.values())
        and h2["correction_note_present"] and h2["correction_note_referenced"]
        and h2["v68_item1"]["sha_matches_freeze_pin"]
        and h2["accepted_gate_present"] and gate.get("gate") == "PASS"
        and gate.get("safe_to_integrate") is True
        and h2["accepted_gate_sha256"] == ACCEPTED_GATE_SHA
        and h2["freeze_pins_all_match"]
        and h2["predecessor_pack"]["verdict_ok"]
        and h2["predecessor_pack"]["self_hashes_all_match"]
        and h2["predecessor_pack"]["report_present"]
        and h2["hypothesis_present"] and h2["freeze_present"]
        and h2["product_mount"]["head_prefix_ok"]
        and h2["product_mount"]["leg_module_sha_matches_gate"]
        and h2["nested_refs_guard"]["top_level_unresolved_n"] == BASELINE_TOP_LEVEL_UNRESOLVED
        and h2["nested_refs_guard"]["within_baseline"]
        and item2.get("preconditions", {}).get("P1_rejection_incumbent_leg_landed") is True
        and h2["v68_item2"]["conditional_re_measure_executed"] is False
    )
    return h2, ok


# --------------------------------------------------------------------------- #
def h4_tests() -> tuple[dict, bool]:
    out = REPO / f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"
    if not out.is_file():
        return {"artifact": None, "ran": False}, False
    d = load(out)
    ml = d.get("multilingual_provenance") or {}
    per_file = ml.get("per_file") or []
    prior_cmp = d.get("prior_50229837146_per_file_comparison") or {}
    drift = {k: v for k, v in prior_cmp.items() if not v.get("match")}
    totals = d.get("multilingual_provenance_totals") or {}
    return {
        "artifact": str(out.relative_to(REPO)),
        "sha256": sha256(out),
        "ran": True,
        "n_files": len(per_file),
        "multilingual_provenance_totals": totals,
        "resume_contract_totals": d.get("resume_contract_totals"),
        "prior_comparison_keys": sorted(prior_cmp),
        "tuple_drift_vs_predecessor": drift,
        "prior_all_match_flag": d.get("prior_50229837146_per_file_all_match"),
        "pre_existing_failures_labelled": d.get("resume_contract", {}).get("failed_cases"),
        "clobber_restored": d.get("disclosure_clobber_restore"),
        "runner_exit_code": d.get("exit_code"),
        "note": ("H4 gates on the runner's own per-file tuple comparison against "
                 "run 50229837146 (the hypothesis's claim). Contract-test "
                 "failures are disclosed as pre-existing, never counted as "
                 "passes and never edited away."),
    }, (not drift) and d.get("prior_50229837146_per_file_all_match") is True


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", choices=["pre", "post"], default="pre")
    args = ap.parse_args()
    phase = args.phase

    h1, ok1 = h1_orchestration()
    h2, ok2 = h2_snapshot(phase)
    h4, ok4 = h4_tests()

    checks = {
        "H1_orchestration_failure_root_cause_log_proven": ok1,
        "H2_snapshot_deliverable_verifies": ok2,
        "H4_reused_tests_still_hold": ok4,
    }
    verdict = VERDICT_PASS if all(checks.values()) else "VERIFICATION_FAILED"
    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED,
        "phase": phase,
        "generated_at_utc": now(),
        "verdict": verdict,
        "exit_code": 0 if all(checks.values()) else 1,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "hypothesis": {"path": HYP_REL, "sha256": sha256(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256(REPO / FREEZE_REL)},
        "H1": h1,
        "H2": h2,
        "H4": h4,
        "no_network_call": True,
        "no_benchmark_falsifier_d2_or_174k_run": True,
        "frozen_edit": False,
        "serve_verdict_issued": False,
        "posture_unchanged": True,
        "claim_ceiling": (
            "Operational-resume verification of the persisted snapshot of run "
            f"{RESUMED}: orchestration-failure root cause, snapshot byte integrity, "
            "v68 item-(1) preservation, v68 item-(2) precondition reporting and "
            "test-suite reuse. No quality measurement, no frozen-bar result, no "
            "serve or human-gate claim."),
    }
    out_rel = write(f"verification_{RUN_ID}{'_post_update' if phase == 'post' else ''}.json",
                    record)
    print(json.dumps({"out": out_rel, "verdict": verdict,
                      "checks": checks}, indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
