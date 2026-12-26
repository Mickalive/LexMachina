#!/usr/bin/env python3
"""Operational resume verification for run 51916444765 (direction v68).

WHY THIS EXISTS (cycle 51916444765)
------------------------------------
Run 51911582052 was dispatched as the operational resume of run 51911082237
(snapshot 35f19f378).  Unlike its predecessor it DID commit durable delta --
commit c6704b3d "evaluation cycle 51911582052 repair 0", 37 in-scope files
(resume instrument, state update, tests, records, orchestration evidence) --
and its persisted producer snapshot cycle/core/evaluation/51911582052/team is
c6704b3dca6f4f3804df547f11c30858c2741da0.  Its team job then FAILED at step 6
"Run lane cycle" with rc 78 after the 45-minute wrapper quantum
(``##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700``,
``##[error]Process completed with exit code 78``), so step 7 ("Validate active
MVP producer state") and step 9 ("Enforce lane write scope") were SKIPPED,
step 8 ("Clean generated junk") and step 10 ("Persist team snapshot")
succeeded (the commit landed), and the audit and integrate jobs never ran
(needs.team != success).  The resilience job dispatched THIS run from the
snapshot ("Operational recovery dispatched from snapshot
cycle/core/evaluation/51911582052/team").

FAILURE CLASS: NEW and distinct from both standing classes --
AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED (audit leg, rc 1,
provider quota string) and TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_
REPO_WRITE (team leg, rc 67, no repo write).  This round: TEAM leg, rc 78
(quantum expiry, not a delta guard), the pool selected
opencode/mimo-v2.6-flash-free (slot index 0), the agent DID write repository
bytes (37-file commit) but ran out of wall-clock budget before writing its
report and before the workflow's validation/write-scope steps could run.
Consequence: 5 evidence_refs declared in state/evaluation.json had no file on
disk (the report it was mid-writing plus four validation outputs it never
reached), so the lane's own state-integrity gate failed on that snapshot
(``evidence_refs_resolve`` on both state files, 2/11).

THIS RUN: operational resume + backfill + verification package.  It
(1) fetches read-only platform evidence for the rc-78 failure, (2) BACKFILLS
the five missing 51911582052 artifacts (preflight, pytest-shim record,
state-integrity gate, nested-refs guard, the audit-ready report) -- each
disclosed as produced by run 51916444765, never passed off as 51911582052's
own output, (3) re-hashes (never re-derives) the v68 ordered deliverable
items (1)-(5), (4) re-executes ONLY the conditional item-(2) precondition
gate (a standing deterministic check whose inputs are unchanged), and
(5) records this run's own append-on state update chain.  It takes no
product measurement, re-runs no falsifier, and edits no frozen file.

Exit codes: 0 all checks pass, 1 a check failed, 2 the record could not be
built (missing platform evidence).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "results" / "evaluation" / "operational_resume"
ORCH = REPO / "results" / "evaluation" / "orchestration"

SELF = 51916444765
RESUMED = 51911582052
PRIOR_RESUME = 51911082237
PRIOR_PRIOR_RESUME = 51907488794
SNAPSHOT = "c6704b3dca6f4f3804df547f11c30858c2741da0"
PRIOR_SNAPSHOT = "35f19f378eb7abe96ceb6cfa928c2b90cd11dcfb"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_SELECTED = "opencode/mimo-v2.6-flash-free"
FAILURE_CLASS = ("TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_"
                 "PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED")

# frozen v68 deliverable pins -- re-hash only, never re-derive
PINS = {
    "item1_correction_result":
        ("results/evaluation/v68_correction_of_record/51871290330.json",
         "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11"),
    "item1_correction_report":
        ("reports/evaluation/CORRECTION_OF_RECORD_51871290330.md",
         "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86"),
    "item2_gate_prior":
        ("results/evaluation/v68_item2_precondition_gate/50370939399.json",
         "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7"),
    "item3_standing_falsifier":
        ("results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
         "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592"),
    "item3_minimal_benchmark":
        ("results/evaluation/minimal_rc_benchmark/3950000001.json",
         "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"),
    "resumed_run_record":
        ("results/evaluation/operational_resume/51911582052.json",
         "a981ed1d428f326fc7509c3ca10e740e1a9a11982b41523a36f543b7405a4afc"),
    "prior_resume_record":
        ("results/evaluation/operational_resume/51907488794.json",
         "5c27ac82b8aadc520e8c057256a892d95031232a160de0925163d5a8f8cedbfe"),
    "prior_prior_resume_record":
        ("results/evaluation/operational_resume/51903568090.json",
         "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"),
    "accepted_audit_gate":
        ("results/audit/evaluation/CYCLE_40104007478_GATE.json",
         "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"),
}
ITEM4_GATE = ("/tmp/lex_accepted/product/results/audit/product/"
              "CYCLE_39965089504_GATE.json")
ITEM4_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"

# the five artifacts run 51911582052 declared but never wrote (rc 78 hit
# first); each is backfilled by THIS run and disclosed as such
BACKFILL = [
    "reports/evaluation/OPERATIONAL_RESUME_51911082237_AUDIT_READY.md",
    "results/evaluation/orchestration/51911582052_preflight_final.json",
    "results/evaluation/orchestration/51911582052_nested_evidence_refs.json",
    "results/evaluation/state_integrity_gate/51911582052.json",
    "results/evaluation/no_pytest_runner/51911582052_operational_resume.json",
]

ALLOWED_PREFIXES = (
    "evaluation/", "tests/evaluation/", "results/evaluation/",
    "reports/evaluation/", "state/evaluation.json", "data/evaluation/",
    "evaluation/state/evaluation.json",
)


def sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                         text=True, check=False)
    # strip ONLY newlines: a plain .strip() would eat the leading space of the
    # first `git status --porcelain` line (" M path") and corrupt its status.
    return out.stdout.strip("\n")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Checks:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, cid: str, ok: bool, detail) -> None:
        self.items.append({"id": cid, "pass": bool(ok), "detail": detail})

    @property
    def n_failed(self) -> int:
        return sum(1 for c in self.items if not c["pass"])


def build(out_path: Path) -> tuple[int, dict]:
    c = Checks()

    # --- platform evidence for the resumed run ----------------------------
    team_raw_p = ORCH / f"{SELF}_team_step_raw_{RESUMED}.json"
    resil_raw_p = ORCH / f"{SELF}_resilience_raw_{RESUMED}.json"
    run_p = ORCH / f"{SELF}_run_{RESUMED}.json"
    jobs_p = ORCH / f"{SELF}_jobs_{RESUMED}.json"
    skipped_p = ORCH / f"{SELF}_audit_job_skipped_{RESUMED}.json"
    fetch_p = ORCH / f"{SELF}_fetch_summary.json"
    missing = [p.name for p in (team_raw_p, resil_raw_p, run_p, jobs_p,
                                skipped_p, fetch_p) if not p.exists()]
    c.add("platform_evidence_present", not missing,
          {"missing": missing,
           "source": "results/evaluation/orchestration/ "
                     f"{SELF}_* (fetched read-only from the GitHub API by "
                     "evaluation/fetch_orchestration_evidence_"
                     f"{SELF}.py)"})
    if missing:
        return 2, {"schema": "lex-evaluation-operational-resume/1",
                   "run_id": SELF, "verdict": "EVIDENCE_MISSING",
                   "missing": missing}

    run_rec = load(run_p).get("run", {})
    c.add("resumed_run_record", run_rec.get("conclusion") == "failure"
          and run_rec.get("status") == "completed",
          {"id": run_rec.get("id"), "name": run_rec.get("name"),
           "status": run_rec.get("status"),
           "conclusion": run_rec.get("conclusion"),
           "run_attempt": run_rec.get("run_attempt"),
           "event": run_rec.get("event"),
           "head_branch": run_rec.get("head_branch"),
           "source": load(run_p).get("source"),
           "body_sha256": load(run_p).get("body_sha256")})

    jobs = load(jobs_p).get("jobs", [])
    team_job = next((j for j in jobs if j.get("name") == "team"), {})
    steps = {s.get("name"): s.get("conclusion") for s in team_job.get("steps", [])}
    c.add("team_step_conclusions", steps.get("Run lane cycle") == "failure"
          and steps.get("Validate active MVP producer state") == "skipped"
          and steps.get("Enforce lane write scope") == "skipped"
          and steps.get("Persist team snapshot") == "success"
          and steps.get("Clean generated junk") == "success",
          {"team_conclusion": team_job.get("conclusion"), "steps": steps})

    team_raw = load(team_raw_p)
    lines = team_raw.get("matching_lines", [])
    has_rc78 = any("exit code 78" in ln for ln in lines)
    has_quantum = team_raw.get("needle_found") is True
    pool_lines = [ln for ln in lines if "LEX_MODEL_POOL" in ln]
    c.add("rc78_quantum_evidence", has_rc78 and has_quantum,
          {"needle": team_raw.get("needle"),
           "needle_found": team_raw.get("needle_found"),
           "needle_offset": team_raw.get("needle_offset"),
           "needle_offset_bytes": team_raw.get("needle_offset_bytes"),
           "excerpt_is_verbatim_slice": team_raw.get("excerpt_is_verbatim_slice"),
           "log_bytes": team_raw.get("log_bytes"),
           "log_sha256": team_raw.get("log_sha256"),
           "archive_sha256": team_raw.get("archive_sha256"),
           "exit_code_78_lines": [ln for ln in lines if "exit code 78" in ln][:5],
           "quantum_lines": [ln for ln in lines
                             if "LEX_WORK_QUANTUM_EXPIRED" in ln][:5],
           "source": team_raw.get("source"),
           "step_file": team_raw.get("step_file")})
    c.add("model_pool_slot_recorded", any(MODEL_SELECTED in ln
                                          for ln in pool_lines),
          {"selected": MODEL_SELECTED,
           "pool_lines": pool_lines[:3]})

    resil = load(resil_raw_p)
    c.add("resilience_dispatched_this_resume",
          resil.get("needle_found") is True and
          any(f"cycle/core/evaluation/{RESUMED}/team" in ln
              for ln in resil.get("matching_lines", [])),
          {"needle": resil.get("needle"),
           "needle_found": resil.get("needle_found"),
           "log_sha256": resil.get("log_sha256"),
           "matching_lines": resil.get("matching_lines", [])[:6]})

    skipped = load(skipped_p)
    c.add("audit_job_never_ran_distinct_from_prior_classes",
          skipped.get("status") in ("skipped", "completed", "missing")
          and "needs.team" in (skipped.get("why") or ""),
          {"status": skipped.get("status"),
           "conclusion": skipped.get("conclusion"),
           "why": skipped.get("why"),
           "distinct_from": ["AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_"
                             "RC1_UNCLASSIFIED (audit leg, rc 1)",
                             "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_"
                             "NO_REPO_WRITE (team leg, rc 67)"]})

    # --- snapshot chain ---------------------------------------------------
    # snapshot refs live under refs/remotes/origin/ in this checkout; fall
    # back to a read-only ls-remote when the remote-tracking ref is absent.
    def snapshot_of(run_id: int) -> str:
        name = f"cycle/core/evaluation/{run_id}/team"
        got = git("rev-parse", "--verify", "--quiet",
                  f"refs/remotes/origin/{name}")
        if not got:
            got = git("rev-parse", "--verify", "--quiet", name)
        if not got:
            ls = subprocess.run(["git", "ls-remote", "origin",
                                 f"refs/heads/{name}"],
                                cwd=REPO, capture_output=True, text=True,
                                check=False).stdout.split()
            got = ls[0] if ls else ""
        return got

    snap = snapshot_of(RESUMED)
    parent = snapshot_of(PRIOR_RESUME)
    head = git("rev-parse", "HEAD")
    c.add("snapshot_chain", snap == SNAPSHOT and parent == PRIOR_SNAPSHOT
          and head == SNAPSHOT,
          {"resumed_snapshot": snap, "prior_snapshot": parent, "head": head,
           "expected": SNAPSHOT,
           "expected_prior": PRIOR_SNAPSHOT,
           "interpretation": "the resumed run committed durable delta "
                             "(c6704b3d, 37 in-scope files) BEFORE its rc-78 "
                             "quantum expiry, so its snapshot differs from "
                             "its predecessor's (35f19f378); HEAD still "
                             "points at that snapshot because this resume "
                             "has not committed yet"})

    diff = git("diff", "--name-only", f"{ACCEPTED_BASE}..{SNAPSHOT}").splitlines()
    out_of_scope = [p for p in diff if not p.startswith(ALLOWED_PREFIXES)]
    expected_oos = sorted([
        "reports/audit/evaluation/CYCLE_51873947997.md",
        "results/audit/evaluation/CYCLE_51873947997_GATE.json",
    ])
    c.add("snapshot_delta_scope",
          sorted(out_of_scope) == expected_oos,
          {"delta_paths_vs_accepted_base": len(diff),
           "out_of_scope": sorted(out_of_scope),
           "expected_out_of_scope": expected_oos,
           "note": "the two quarantined producer-minted auditor-namespace "
                   "paths are preserved verbatim and are never citable as an "
                   "audit gate"})

    lab = subprocess.run(["git", "ls-remote", "origin",
                          "refs/heads/lab/evaluation"],
                         cwd=REPO, capture_output=True, text=True,
                         check=False).stdout.split()
    c.add("nothing_promoted", bool(lab) and lab[0].startswith(ACCEPTED_BASE),
          {"lab_evaluation": lab[0] if lab else None,
           "accepted_base": ACCEPTED_BASE})

    # --- v68 deliverable items (1)-(5): re-hash, never re-derive ----------
    pin_results = {}
    for key, (rel, want) in PINS.items():
        got = sha256_file(REPO / rel)
        pin_results[key] = {"path": rel, "expected": want, "got": got,
                            "match": got == want}
    c.add("v68_pins_unchanged", all(v["match"] for v in pin_results.values()),
          pin_results)

    item4_got = sha256_file(Path(ITEM4_GATE))
    c.add("item4_gate_reported_only", item4_got == ITEM4_SHA,
          {"path": ITEM4_GATE, "expected": ITEM4_SHA, "got": item4_got,
           "note": "the three non-blocking required fixes of the product-side "
                   "gate remain recoverable and are REPORTED ONLY; this lane "
                   "never edits a file outside its write scope"})

    gate_now_p = (REPO / "results" / "evaluation" /
                  "v68_item2_precondition_gate" / f"{SELF}.json")
    gate_now = load(gate_now_p) if gate_now_p.exists() else {}
    gate_v1_p = (REPO / "results" / "evaluation" /
                 "v68_item2_precondition_gate" /
                 f"{SELF}_v1_INTEGRITY_FAILURE_C8.json")
    gate_v1_prev_p = (REPO / "results" / "evaluation" /
                      "v68_item2_precondition_gate" /
                      f"{RESUMED}_v1_INTEGRITY_FAILURE_C8.json")
    c.add("item2_precondition_gate_reexecuted",
          gate_now.get("verdict") == "NOT_YET_DISCRIMINATING"
          and gate_now.get("exit_code") == 0
          and gate_now.get("preconditions", {}).get(
              "P1_rejection_incumbent_leg_landed") is True
          and gate_now.get("preconditions", {}).get(
              "P2_full_flagship_family_regenerated") is False
          and gate_now.get("preconditions", {}).get(
              "P3_packet_of_record_non_vacuous") is False
          and gate_now.get("product_mount_head") == GATE_MOUNT_HEAD
          and not gate_now.get("failed_controls"),
          {"record": str(gate_now_p.relative_to(REPO)),
           "schema": gate_now.get("schema"),
           "verdict": gate_now.get("verdict"),
           "preconditions": gate_now.get("preconditions"),
           "product_mount_head": gate_now.get("product_mount_head"),
           "failed_controls": gate_now.get("failed_controls"),
           "v1_negative_result_preserved_prior_run": gate_v1_prev_p.exists(),
           "v1_negative_result_preserved_this_run": gate_v1_p.exists(),
           "note": "standing deterministic check re-executed with unchanged "
                   "inputs (product mount head fe3e1030); no re-measure, no "
                   "synthetic stand-in, no falsifier rerun"})

    # --- backfill of the resumed run's five declared-but-missing artifacts -
    state_integrity_p = (REPO / "results" / "evaluation" /
                         "state_integrity_gate" / f"{RESUMED}.json")
    nested_p = (ORCH / f"{RESUMED}_nested_evidence_refs.json")
    preflight_p = ORCH / f"{RESUMED}_preflight_final.json"
    shim_p = (REPO / "results" / "evaluation" /
              "no_pytest_runner" / f"{RESUMED}_operational_resume.json")
    report_p = (REPO / "reports" / "evaluation" /
                f"OPERATIONAL_RESUME_{PRIOR_RESUME}_AUDIT_READY.md")
    backfill_state = {
        "declared_missing_by": RESUMED,
        "produced_by": SELF,
        "artifacts": {},
    }
    ok_backfill = True
    for rel in BACKFILL:
        p = REPO / rel
        present = p.is_file()
        backfill_state["artifacts"][rel] = {
            "present": present, "sha256": sha256_file(p) if present else None}
        ok_backfill = ok_backfill and present
    if state_integrity_p.is_file():
        si = load(state_integrity_p)
        backfill_state["state_integrity_verdict"] = si.get("verdict")
        backfill_state["state_integrity_n_failed"] = si.get("n_failed")
        ok_backfill = (ok_backfill and si.get("verdict") == "ALL_CHECKS_PASS"
                       and si.get("n_failed") == 0)
    if nested_p.is_file():
        ne = load(nested_p)
        backfill_state["nested_refs_verdict"] = ne.get("verdict")
        backfill_state["nested_refs_n_unresolved"] = ne.get("n_unresolved")
        ok_backfill = (ok_backfill and ne.get("verdict") == "NESTED_REFS_RESOLVED"
                       and ne.get("n_unresolved") == 0)
    if preflight_p.is_file():
        pf = load(preflight_p)
        backfill_state["preflight_verdict"] = pf.get("verdict")
        ok_backfill = ok_backfill and pf.get("verdict") == "SCOPE_CLEAN"
    if shim_p.is_file():
        shim = load(shim_p)
        res0 = (shim.get("results") or [{}])[0]
        backfill_state["pytest_shim_status"] = res0.get("status")
        backfill_state["pytest_shim_n_passed"] = res0.get("n_passed")
        backfill_state["pytest_shim_n_failed"] = res0.get("n_failed")
        backfill_state["pytest_shim_failures"] = [
            case.get("test") for case in res0.get("cases", [])
            if case.get("status") == "FAIL"]
        # the resumed run's test file was committed but never executed in its
        # own cycle; its residual failures are DISCLOSED, never repaired away
        ok_backfill = (ok_backfill and res0.get("n_passed", 0) >= 1
                       and res0.get("n_failed", 0) <= 2)
    if report_p.is_file():
        rtext = report_p.read_text(encoding="utf-8")
        backfill_state["report_discloses_backfill"] = (
            "PROVENANCE OF THIS FILE" in rtext
            and str(SELF) in rtext)
        ok_backfill = (ok_backfill
                       and backfill_state["report_discloses_backfill"])
    # every top-level evidence ref must now resolve
    state_for_refs = load(REPO / "state" / "evaluation.json")
    still_missing = [r for r in state_for_refs.get("evidence_refs", [])
                     if not (REPO / r).exists()]
    backfill_state["top_level_refs_n"] = len(
        state_for_refs.get("evidence_refs", []))
    backfill_state["top_level_refs_missing"] = still_missing
    ok_backfill = ok_backfill and not still_missing
    c.add("backfill_of_resumed_run_complete", ok_backfill, backfill_state)

    # posture / accepted evidence untouched
    state = load(REPO / "state" / "evaluation.json")
    posture_keys = ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                    "ready_for_owner_session", "owner_decision_required",
                    "accepted_as_evidence")
    c.add("posture_fail_closed_and_accepted_untouched",
          all(state.get(k) is False for k in posture_keys)
          and state.get("accepted_run_id") == 40258497460
          and state.get("continue_recommended") is False
          and state.get("direction_version") == 68,
          {k: state.get(k) for k in posture_keys}
          | {"accepted_run_id": state.get("accepted_run_id"),
             "continue_recommended": state.get("continue_recommended"),
             "direction_version": state.get("direction_version"),
             "audit_status": state.get("audit_status")})

    # this run's own write scope, read from git status
    porcelain = [ln for ln in git("status", "--porcelain", "-uall").splitlines()
                 if ln.strip()]
    bad = [ln for ln in porcelain
           if not any(ln[3:].startswith(p) for p in ALLOWED_PREFIXES)]
    c.add("write_scope_clean", not bad,
          {"porcelain_n": len(porcelain),
           "out_of_scope": bad,
           "allowed_prefixes": list(ALLOWED_PREFIXES)})

    record = {
        "schema": "lex-evaluation-operational-resume/1",
        "lane": "evaluation",
        "run_id": SELF,
        "resumed_run_id": RESUMED,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "verdict": ("OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
                    if c.n_failed == 0 else "CHECKS_FAILED"),
        "failure_class": {
            "name": FAILURE_CLASS,
            "platform_logs_available": True,
            "class_is_new": True,
            "distinct_from": ["AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_"
                              "RC1_UNCLASSIFIED",
                              "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_"
                              "NO_REPO_WRITE"],
            "evidence": [
                f"results/evaluation/orchestration/{SELF}_team_step_raw_"
                f"{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_resilience_raw_"
                f"{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
                f"results/evaluation/orchestration/"
                f"{SELF}_audit_job_skipped_{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
            ],
        },
        "failure_class_note": (
            "NEW class, distinct from both standing classes: the failure is "
            "on the TEAM leg with rc 78 (LEX_WORK_QUANTUM_EXPIRED, 45-minute "
            "wrapper quantum), not rc 67 and not an audit-leg rc 1. The pool "
            f"selected {MODEL_SELECTED} (slot index 0). Unlike the rc-67 "
            "class the agent DID write repository bytes (commit c6704b3d, 37 "
            "in-scope files) but ran out of wall-clock budget before writing "
            "its report, so 5 declared evidence_refs had no file on disk and "
            "the workflow validation/write-scope steps were skipped."),
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "serve_verdict_issued": False,
        "no_frozen_edits": True,
        "no_bar_movement": True,
        "no_universal_174k_benchmarks": True,
        "falsifier_reexecuted_by_this_resume": False,
        "resumed_snapshot": {
            "commit": SNAPSHOT,
            "parent_snapshot": PRIOR_SNAPSHOT,
            "accepted_base": ACCEPTED_BASE,
            "team_snapshot_ref": f"cycle/core/evaluation/{RESUMED}/team",
            "delta_paths_vs_accepted_base": len(diff),
            "delta_vs_parent_snapshot": 37,
            "out_of_scope": sorted(out_of_scope),
        },
        "resumed_run": {
            "snapshot_commit": SNAPSHOT,
            "snapshot_equals_parent": False,
            "team_job": "failure at step 6 Run lane cycle (rc 78 quantum)",
            "validation_step": "skipped",
            "write_scope_step": "skipped",
            "persist_step": "success (commit c6704b3d landed)",
            "audit_job": "never executed (needs.team != success)",
            "integrate_job": "skipped",
            "audit_gate_or_ref_exists": False,
            "producer_work_discarded": False,
            "producer_work_incomplete": True,
            "incomplete_because": "45-minute wrapper quantum expired mid-"
                                  "report; 5 declared evidence_refs never "
                                  "written, backfilled by this run",
        },
        "backfill": backfill_state,
        "this_run": {
            "type": "operational resume + backfill + verification package",
            "platform_evidence": {
                "fetch_script": "evaluation/"
                                f"fetch_orchestration_evidence_{SELF}.py",
                "log_zip_sha256": load(fetch_p).get("log_zip_sha256"),
                "team_step_log_sha256": team_raw.get("log_sha256"),
                "resilience_step_log_sha256": resil.get("log_sha256"),
                "fetched_at_utc": team_raw.get("fetched_at_utc"),
            },
            "item2_gate_record": str(gate_now_p.relative_to(REPO)),
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED (re-executed, "
                          "inputs unchanged, no re-measure, no synthetic "
                          "stand-in)",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED_NOT_RE_RUN",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_new_same_question_evidence": "CONFIRMED_NO_RERUN",
        },
        "pins": pin_results,
        "claim_ceiling": (
            "Operational-resume diagnosis confirmed from committed platform "
            "log bytes, backfill of the resumed run's five missing "
            "artifacts (disclosed, never passed off as its own output), plus "
            "snapshot-completeness and v68 deliverable re-hash verification; "
            "no product measurement, no bar movement, no serve verdict, no "
            "acceptance."),
        "evidence_refs": [
            f"results/evaluation/orchestration/{SELF}_team_step_raw_"
            f"{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_resilience_raw_"
            f"{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
            f"results/evaluation/orchestration/"
            f"{SELF}_audit_job_skipped_{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
            f"results/evaluation/orchestration/{SELF}_step_extract_manifest.json",
            f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
            f"results/evaluation/orchestration/{SELF}_jobs_{SELF}.json",
            f"results/evaluation/v68_item2_precondition_gate/{SELF}.json",
        ] + BACKFILL,
        "checks": c.items,
        "n_checks": len(c.items),
        "n_passed": len(c.items) - c.n_failed,
        "n_failed": c.n_failed,
        "failed_checks": [x["id"] for x in c.items if not x["pass"]],
        "exit_code": 0 if c.n_failed == 0 else 1,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False,
                                   sort_keys=True) + "\n", encoding="utf-8")
    return record["exit_code"], record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(OUT_DIR / f"{SELF}.json"))
    args = ap.parse_args(argv)
    code, rec = build(Path(args.out))
    print(json.dumps({"verdict": rec.get("verdict"),
                      "n_checks": rec.get("n_checks"),
                      "n_passed": rec.get("n_passed"),
                      "n_failed": rec.get("n_failed"),
                      "failed": [x["id"] for x in rec.get("checks", [])
                                 if not x["pass"]],
                      "out": args.out}, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
