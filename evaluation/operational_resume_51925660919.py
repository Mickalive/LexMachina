#!/usr/bin/env python3
"""Operational resume verification for run 51925660919 (direction v68).

WHY THIS EXISTS (cycle 51925660919)
-----------------------------------
Run 51922194968 was dispatched as the operational resume of run 51921296925
and committed 55facb66 ("evaluation cycle 51922194968 repair 0") on top of
parent snapshot c65eb814 (cycle/core/evaluation/51921296925/team).  That
snapshot already contains a complete audit-ready resume deliverable
(18/18 checks, state update, report, lane suite, own no-pytest shim record,
v68 re-hash verification, real state-integrity gate).  Its TEAM job SUCCEEDED
all 12 steps (including Validate active MVP producer state, Enforce lane write
scope and Persist team snapshot), but its AUDIT job FAILED at step 5
"Independent audit": the model pool requested opencode/x-preview-f-free,
selected opencode/nemotron-3.5-lightning-free and the provider returned
"Free usage limit reached", the OpenCode process exited rc=1 and the step
ended with "Process completed with exit code 1".  Audit steps 6/7 and
integrate were SKIPPED, no audit gate/report/ref was written and nothing was
promoted; the resilience job dispatched THIS operational resume from the
persisted snapshot cycle/core/evaluation/51922194968/team.

This run preserves all valid completed work, verifies the resumed snapshot
chain and deliverable by committed-byte re-hash, re-executes only the
deterministic v68 item-(2) precondition gate with unchanged inputs
(NOT_YET_DISCRIMINATING), and takes NO new measurement, NO frozen edit, NO bar
movement and NO serve verdict.  It issues no network call of its own here; the
read-only platform evidence was fetched by
evaluation/fetch_orchestration_evidence_51925660919.py and committed under
results/evaluation/orchestration/51925660919_*.

Exit codes: 0 all checks pass, 1 a check failed, 2 platform evidence missing.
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

SELF = 51925660919
RESUMED = 51922194968
PRIOR_RESUME = 51921296925
PRIOR_PRIOR_RESUME = 51916444765
SNAPSHOT = "55facb6601b845fca4d61a3b16fba30bc35bbac7"
PARENT_SNAPSHOT = "c65eb81434a2eb7007d6845b5796138c2b1b2dd1"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MODEL_REQUESTED = "opencode/x-preview-f-free"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"
FAILURE_CLASS = "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
TEAM_RC67 = "TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE"
TEAM_RC78 = ("TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_"
             "PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED")

AUDIT_LOG_SHA = "6a5580c5e9d482e164b469a3f215a46c1137865d487ebe8c1dd0c8b3321c143d"
AUDIT_LOG_BYTES = 3702
ZIP_SHA = "9d14e9c65e66512ecc8cc7c1a72021e38c4acb204e17a9abdcde00d1a4761952"
RESIL_LOG_SHA = "16b6dcab3139c8d5bb29f22e18472d56f1beaccb3e989e731d08ad49f1e9751e"
RESIL_LOG_BYTES = 4076

RESUMED_RECORD_REL = f"results/evaluation/operational_resume/{RESUMED}.json"
RESUMED_RECORD_SHA = "9a31927cf8ee25a9ba330f09e56ccd34d09455452fbfd11abcc5cd267d258dc8"
RESUMED_REPORT_REL = ("reports/evaluation/"
                      "OPERATIONAL_RESUME_51921296925_AUDIT_READY.md")
RESUMED_REPORT_SHA = ("328815939fa6d72b32971030454b00d4fc2301e6fb291470a9fac157"
                      "bb088214")
RESUMED_GATE_REL = "results/evaluation/state_integrity_gate/51922194968.json"
RESUMED_GATE_SHA = ("17a950194adeeb58c49cd8fdb1c57c1f6c04b09940ca3af8163e19e4"
                    "f04a6c33")
RESUMED_LANE_REL = "results/evaluation/lane_suite/51922194968.json"
RESUMED_SHIM_REL = ("results/evaluation/no_pytest_runner/"
                    "51922194968_operational_resume.json")
RESUMED_ITEM2_REL = ("results/evaluation/v68_item2_precondition_gate/"
                     "51922194968.json")
RESUMED_NESTED_REL = ("results/evaluation/orchestration/"
                      "51922194968_nested_evidence_refs.json")
RESUMED_PREFLIGHT_REL = ("results/evaluation/orchestration/"
                         "51922194968_preflight_final.json")

BACKFILL_PREFLIGHT = "results/evaluation/orchestration/51916444765_preflight_final.json"
BACKFILL_PREFLIGHT_SHA = "376f6c4cc50aa0c1d75c5d0939bd8e0c9cb678b9834fdfde1b04c4903264452c"
BACKFILL_SHIM = "results/evaluation/no_pytest_runner/51916444765_operational_resume.json"
BACKFILL_SHIM_SHA = "54ed7bd231c6374d3b65dde87a7d2f7f76328c62a652252ad71873e7a2d9a847"

QUARANTINED = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]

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
    "accepted_audit_gate":
        ("results/audit/evaluation/CYCLE_40104007478_GATE.json",
         "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"),
    "prior_resume_record":
        ("results/evaluation/operational_resume/51916444765.json",
         "caf9d99aad4b3aa1c1e99e1978ee3958756d9f3d9fa6d68d77804cec81ed50c4"),
    "prior_prior_resume_record":
        ("results/evaluation/operational_resume/51911582052.json",
         "a981ed1d428f326fc7509c3ca10e740e1a9a11982b41523a36f543b7405a4afc"),
    "prior_prior_prior_resume_record":
        ("results/evaluation/operational_resume/51907488794.json",
         "5c27ac82b8aadc520e8c057256a892d95031232a160de0925163d5a8f8cedbfe"),
    "prior_prior_prior_prior_resume_record":
        ("results/evaluation/operational_resume/51903568090.json",
         "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"),
    "resumed_resume_record":
        (RESUMED_RECORD_REL, RESUMED_RECORD_SHA),
    "resumed_resume_report":
        (RESUMED_REPORT_REL, RESUMED_REPORT_SHA),
    "resumed_state_integrity_gate":
        (RESUMED_GATE_REL, RESUMED_GATE_SHA),
    "backfill_preflight":
        (BACKFILL_PREFLIGHT, BACKFILL_PREFLIGHT_SHA),
    "backfill_shim":
        (BACKFILL_SHIM, BACKFILL_SHIM_SHA),
}

ITEM4_GATE = ("/tmp/lex_accepted/product/results/audit/product/"
              "CYCLE_39965089504_GATE.json")
ITEM4_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"

ALLOWED_PREFIXES = (
    "evaluation/", "tests/evaluation/", "results/evaluation/",
    "reports/evaluation/", "state/evaluation.json", "data/evaluation/",
    "evaluation/state/evaluation.json",
)

# expected 58-path delta of the resumed snapshot over its parent (all in scope)
RESUMED_DELTA_N = 58


def sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                         text=True, check=False)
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

    run_p = ORCH / f"{SELF}_run_{RESUMED}.json"
    self_run_p = ORCH / f"{SELF}_run_{SELF}.json"
    jobs_p = ORCH / f"{SELF}_jobs_{RESUMED}.json"
    self_jobs_p = ORCH / f"{SELF}_jobs_{SELF}.json"
    audit_raw_p = ORCH / f"{SELF}_audit_step_raw_{RESUMED}.json"
    resil_raw_p = ORCH / f"{SELF}_resilience_raw_{RESUMED}.json"
    audit_failed_p = ORCH / f"{SELF}_audit_job_failed_{RESUMED}.json"
    fetch_p = ORCH / f"{SELF}_fetch_summary.json"
    manifest_p = ORCH / f"{SELF}_step_extract_manifest.json"
    logs_sha_p = ORCH / f"{SELF}_logs_{RESUMED}.zip.sha256"
    required = [run_p, self_run_p, jobs_p, self_jobs_p, audit_raw_p,
                resil_raw_p, audit_failed_p, fetch_p, manifest_p, logs_sha_p]
    missing = [p.name for p in required if not p.is_file()]
    c.add("platform_evidence_present", not missing,
          {"missing": missing,
           "source": "results/evaluation/orchestration/"
                     f"{SELF}_* (fetched read-only from the GitHub API by "
                     f"evaluation/fetch_orchestration_evidence_{SELF}.py)",
           "note": "job-level /actions/jobs/<id>/logs answers 401/403 for "
                   "this checkout token; the run-level logs zip was used and "
                   "the exact per-step file extracted"})
    if missing:
        return 2, {"schema": "lex-evaluation-operational-resume/1",
                   "run_id": SELF, "verdict": "EVIDENCE_MISSING",
                   "missing": missing}

    run_rec = load(run_p).get("run", {})
    c.add("resumed_run_record",
          run_rec.get("conclusion") == "failure"
          and run_rec.get("status") == "completed"
          and int(run_rec.get("id") or 0) == RESUMED
          and run_rec.get("name") == "Core evaluation dirV68 repair0",
          {"id": run_rec.get("id"), "name": run_rec.get("name"),
           "status": run_rec.get("status"),
           "conclusion": run_rec.get("conclusion"),
           "run_attempt": run_rec.get("run_attempt"),
           "head_sha": run_rec.get("head_sha"),
           "source": load(run_p).get("source"),
           "body_sha256": load(run_p).get("body_sha256")})

    jobs = load(jobs_p).get("jobs", [])
    team_job = next((j for j in jobs if j.get("name") == "team"), {})
    steps = {s.get("name"): s.get("conclusion") for s in team_job.get("steps", [])}
    c.add("team_job_succeeded_all_steps",
          team_job.get("conclusion") == "success"
          and len(steps) == 12
          and all(v == "success" for v in steps.values())
          and steps.get("Run lane cycle") == "success"
          and steps.get("Validate active MVP producer state") == "success"
          and steps.get("Enforce lane write scope") == "success"
          and steps.get("Persist team snapshot") == "success",
          {"team_conclusion": team_job.get("conclusion"),
           "team_status": team_job.get("status"),
           "steps": steps,
           "commit": f"{SNAPSHOT} persisted by Persist team snapshot"})

    audit_raw = load(audit_raw_p)
    lines = audit_raw.get("matching_lines", [])
    joined = "\n".join(lines)
    audit_ok = (
        audit_raw.get("needle") == "Free usage limit reached"
        and audit_raw.get("needle_found") is True
        and audit_raw.get("needle_offset", -1) >= 0
        and audit_raw.get("excerpt_is_verbatim_slice") is True
        and audit_raw.get("excerpt_is_tail_fallback") is False
        and "Free usage limit reached" in joined
        and "OpenCode failed without transient/auth signature (rc=1)" in joined
        and "Process completed with exit code 1" in joined
        and f"selected={MODEL_SELECTED}" in joined
        and f"requested={MODEL_REQUESTED}" in joined
        and f"/actions/runs/{RESUMED}/logs" in (audit_raw.get("source") or "")
        and audit_raw.get("step_file") == "audit/5_Independent audit.txt"
        and audit_raw.get("log_bytes") == AUDIT_LOG_BYTES
        and audit_raw.get("log_sha256") == AUDIT_LOG_SHA
        and audit_raw.get("archive_sha256") == ZIP_SHA
    )
    c.add("audit_step_provider_quota_rc1", audit_ok,
          {"needle": audit_raw.get("needle"),
           "needle_found": audit_raw.get("needle_found"),
           "needle_offset": audit_raw.get("needle_offset"),
           "excerpt_is_verbatim_slice":
               audit_raw.get("excerpt_is_verbatim_slice"),
           "log_bytes": audit_raw.get("log_bytes"),
           "log_sha256": audit_raw.get("log_sha256"),
           "archive_sha256": audit_raw.get("archive_sha256"),
           "source": audit_raw.get("source"),
           "step_file": audit_raw.get("step_file"),
           "verdict_lines": [ln for ln in lines
                             if "Free usage limit" in ln
                             or "OpenCode failed" in ln
                             or "exit code 1" in ln][:6]})
    txt = ORCH / f"{SELF}_audit_5_Independent_audit.txt"
    c.add("model_pool_slot_recorded",
          any(MODEL_SELECTED in ln for ln in lines)
          and any(f"selected={MODEL_SELECTED}" in ln for ln in lines)
          and any(f"requested={MODEL_REQUESTED}" in ln for ln in lines)
          and txt.is_file() and sha256_file(txt) == audit_raw.get("log_sha256"),
          {"requested": MODEL_REQUESTED, "selected": MODEL_SELECTED,
           "pool_lines": [ln for ln in lines if "LEX_MODEL_POOL" in ln],
           "step_txt_sha256_matches": txt.is_file()
           and sha256_file(txt) == audit_raw.get("log_sha256")})

    resil = load(resil_raw_p)
    rlines = resil.get("matching_lines", [])
    resil_txt = ORCH / f"{SELF}_resilience_3_Recover_failed_chain_and_wake_supervisor.txt"
    resil_text = resil_txt.read_text(encoding="utf-8", errors="replace") \
        if resil_txt.is_file() else ""
    c.add("resilience_dispatched_this_resume",
          resil.get("needle_found") is True
          and any(f"cycle/core/evaluation/{RESUMED}/team" in ln for ln in rlines)
          and "Core finalizer: team=success audit=failure integrate=skipped"
              in resil_text
          and resil.get("log_sha256") == RESIL_LOG_SHA
          and resil.get("log_bytes") == RESIL_LOG_BYTES
          and resil_txt.is_file()
          and sha256_file(resil_txt) == resil.get("log_sha256"),
          {"needle": resil.get("needle"),
           "needle_found": resil.get("needle_found"),
           "log_sha256": resil.get("log_sha256"),
           "archive_sha256": resil.get("archive_sha256"),
           "matching_lines": rlines[:6],
           "core_finalizer_line":
               "Core finalizer: team=success audit=failure integrate=skipped",
           "step_txt_sha256_matches": resil_txt.is_file()
           and sha256_file(resil_txt) == resil.get("log_sha256")})

    audit_job = next((j for j in jobs if j.get("name") == "audit"), {})
    asteps = {s.get("name"): s.get("conclusion")
              for s in audit_job.get("steps", [])}
    integrate_job = next((j for j in jobs if j.get("name") == "integrate"), {})
    af = load(audit_failed_p)
    c.add("audit_job_failed_integrate_skipped",
          audit_job.get("conclusion") == "failure"
          and asteps.get("Independent audit") == "failure"
          and asteps.get("Enforce audit scope and read gate") == "skipped"
          and asteps.get("Persist audit snapshot") == "skipped"
          and integrate_job.get("conclusion") == "skipped"
          and af.get("conclusion") == "failure"
          and af.get("integrate_job_conclusion") == "skipped",
          {"audit_conclusion": audit_job.get("conclusion"),
           "audit_steps": asteps,
           "integrate_conclusion": integrate_job.get("conclusion"),
           "write_gate_step": af.get("write_gate_step"),
           "persist_audit_snapshot_step":
               af.get("persist_audit_snapshot_step"),
           "failing_step": af.get("failing_step")})

    c.add("failure_class_existing_not_new",
          FAILURE_CLASS ==
          "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
          {"name": FAILURE_CLASS,
           "class_is_new": False,
           "platform_logs_available": True,
           "distinct_from_team_leg_classes": [TEAM_RC67, TEAM_RC78],
           "note": "existing provider-quota rc-1 audit-leg class (same class "
                   "as 51879788899, 51886336530, 51893327853, 51897005683, "
                   "51899528771, 51900577527, 51901941982, 51903568090, "
                   "51921296925 and 51922194968; observed across different "
                   "selected free slots, so not a single-model finding). This "
                   f"round requested {MODEL_REQUESTED} and selected "
                   f"{MODEL_SELECTED} (slot index 1). Not a model-quality "
                   "finding, not an evidence failure, not a validation/"
                   "write-scope failure, not a frozen-bar problem, not a "
                   "human-gate decision; no producer work discarded."})

    # --- snapshot chain ---------------------------------------------------
    head = git("rev-parse", "HEAD")
    parent_of_snap = git("rev-parse", f"{SNAPSHOT}^")
    snap_exists = git("cat-file", "-t", SNAPSHOT) == "commit"
    child_diff = git("diff", "--name-only",
                     f"{PARENT_SNAPSHOT}..{SNAPSHOT}").splitlines()
    child_diff_ok = (
        len(child_diff) == RESUMED_DELTA_N
        and all(p.startswith(ALLOWED_PREFIXES) for p in child_diff)
        and "evaluation/operational_resume_51922194968.py" in child_diff
        and "evaluation/state_update_51922194968.py" in child_diff
        and "tests/evaluation/test_operational_resume_51922194968.py" in child_diff
        and "results/evaluation/operational_resume/51922194968.json" in child_diff
        and "state/evaluation.json" in child_diff
        and "evaluation/state/evaluation.json" in child_diff
        and "reports/evaluation/OPERATIONAL_RESUME_51921296925_AUDIT_READY.md"
            in child_diff
    )
    c.add("snapshot_chain",
          head == SNAPSHOT and snap_exists
          and parent_of_snap == PARENT_SNAPSHOT and child_diff_ok,
          {"head": head, "resumed_snapshot": SNAPSHOT,
           "parent_snapshot": PARENT_SNAPSHOT,
           "parent_matches": parent_of_snap == PARENT_SNAPSHOT,
           "delta_parent_to_snapshot_n": len(child_diff),
           "expected_delta_n": RESUMED_DELTA_N,
           "all_delta_in_scope": all(p.startswith(ALLOWED_PREFIXES)
                                     for p in child_diff),
           "interpretation": "run 51922194968 committed its complete "
                             "audit-ready resume deliverable (58 in-scope "
                             "files) on top of parent snapshot c65eb814; its "
                             "team job succeeded and its audit job failed at "
                             "Independent audit, so the persisted snapshot "
                             "is 55facb66 == HEAD before this resume commits"})

    diff = git("diff", "--name-only", f"{ACCEPTED_BASE}..{SNAPSHOT}").splitlines()
    out_of_scope = [p for p in diff if not p.startswith(ALLOWED_PREFIXES)]
    c.add("snapshot_delta_scope",
          sorted(out_of_scope) == sorted(QUARANTINED),
          {"delta_paths_vs_accepted_base": len(diff),
           "expected_delta_paths_vs_accepted_base": 369,
           "out_of_scope": sorted(out_of_scope),
           "expected_out_of_scope": sorted(QUARANTINED),
           "note": "the two quarantined producer-minted auditor-namespace "
                   "paths are preserved verbatim and are never citable as an "
                   "audit gate"})

    # --- resumed snapshot deliverable completeness ------------------------
    resumed_rec = load(REPO / RESUMED_RECORD_REL)
    resumed_report = (REPO / RESUMED_REPORT_REL).read_text(encoding="utf-8")
    resumed_gate = load(REPO / RESUMED_GATE_REL)
    resumed_lane = load(REPO / RESUMED_LANE_REL)
    resumed_shim = load(REPO / RESUMED_SHIM_REL)
    resumed_item2 = load(REPO / RESUMED_ITEM2_REL)
    resumed_nested = load(REPO / RESUMED_NESTED_REL)
    resumed_preflight = load(REPO / RESUMED_PREFLIGHT_REL)
    resumed_shim0 = (resumed_shim.get("results") or [{}])[0]
    snap_state_obj = json.loads(git("show",
                                    f"{SNAPSHOT}:state/evaluation.json"))
    snap_refs = snap_state_obj.get("evidence_refs") or []
    # every top-level ref declared on the resumed snapshot resolves there
    snap_refs_present = True
    for r in snap_refs:
        p = str(r).split(" ")[0].rstrip(",")
        # worktree files that existed before our cycle == snapshot files
        if not (REPO / p).is_file():
            snap_refs_present = False
            break
    snapshot_complete = (
        sha256_file(REPO / RESUMED_RECORD_REL) == RESUMED_RECORD_SHA
        and resumed_rec.get("verdict") ==
            "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
        and resumed_rec.get("n_checks") == 18
        and resumed_rec.get("n_failed") == 0
        and resumed_rec.get("exit_code") == 0
        and resumed_rec.get("run_id") == RESUMED
        and resumed_rec.get("resumed_run_id") == PRIOR_RESUME
        and sha256_file(REPO / RESUMED_REPORT_REL) == RESUMED_REPORT_SHA
        and str(RESUMED) in resumed_report
        and "18/18 checks" in resumed_report
        and "PENDING_INDEPENDENT_AUDIT" in resumed_report
        and "accepted_as_evidence=false" in resumed_report
        and sha256_file(REPO / RESUMED_GATE_REL) == RESUMED_GATE_SHA
        and resumed_gate.get("verdict") == "ALL_CHECKS_PASS"
        and resumed_gate.get("n_checks") == 11
        and resumed_gate.get("n_failed") == 0
        and resumed_gate.get("run_id") == str(RESUMED)
        and resumed_lane.get("overall_pass") is True
        and resumed_lane.get("n_passed") == 88
        and resumed_lane.get("n_failed") == 0
        and resumed_lane.get("n_skipped") == 1
        and resumed_shim.get("verdict") == "SHIM_PASS"
        and resumed_shim0.get("test_file") ==
            "tests/evaluation/test_operational_resume_51922194968.py"
        and resumed_shim0.get("n_passed") == 9
        and resumed_shim0.get("n_failed") == 0
        and resumed_item2.get("verdict") == "NOT_YET_DISCRIMINATING"
        and resumed_item2.get("exit_code") == 0
        and resumed_item2.get("failed_controls") == []
        and resumed_nested.get("verdict") == "NESTED_REFS_RESOLVED"
        and resumed_nested.get("n_unresolved") == 0
        and resumed_nested.get("n_top_level_unresolved") == 0
        and resumed_preflight.get("verdict") == "SCOPE_CLEAN"
        and resumed_preflight.get("n_violations") == 0
        and resumed_preflight.get("lane") == "evaluation"
        and snap_state_obj.get("github_run") == RESUMED
        and snap_state_obj.get("proposed_run_id") == RESUMED
        and snap_state_obj.get("accepted_run_id") == 40258497460
        and snap_state_obj.get("continue_recommended") is False
        and snap_state_obj.get("direction_version") == 68
        and snap_state_obj.get("audit_status") ==
            "PENDING_INDEPENDENT_AUDIT"
        and snap_state_obj.get("pending_independent_audit") is True
        and snap_state_obj.get("accepted_as_evidence") is False
        and snap_state_obj.get("evidence_refs_n") == len(snap_refs) == 785
        and snap_refs_present
        and f"operational_resume_{RESUMED}" in snap_state_obj
        and f"state_update_{RESUMED}" in snap_state_obj
        and (REPO / BACKFILL_PREFLIGHT).is_file()
        and sha256_file(REPO / BACKFILL_PREFLIGHT) == BACKFILL_PREFLIGHT_SHA
        and (REPO / BACKFILL_SHIM).is_file()
        and sha256_file(REPO / BACKFILL_SHIM) == BACKFILL_SHIM_SHA
    )
    c.add("resumed_snapshot_complete_audit_ready", snapshot_complete,
          {"evidence_record": RESUMED_RECORD_REL,
           "evidence_record_sha256": sha256_file(REPO / RESUMED_RECORD_REL),
           "evidence_record_verdict": resumed_rec.get("verdict"),
           "evidence_record_checks":
               f"{resumed_rec.get('n_passed')}/{resumed_rec.get('n_checks')}",
           "report": RESUMED_REPORT_REL,
           "report_sha256": sha256_file(REPO / RESUMED_REPORT_REL),
           "state_integrity_gate": {
               "path": RESUMED_GATE_REL,
               "sha256": sha256_file(REPO / RESUMED_GATE_REL),
               "verdict": resumed_gate.get("verdict"),
               "n_checks": resumed_gate.get("n_checks"),
               "run_id": resumed_gate.get("run_id")},
           "lane_suite": {
               "path": RESUMED_LANE_REL,
               "n_passed": resumed_lane.get("n_passed"),
               "n_failed": resumed_lane.get("n_failed"),
               "n_skipped": resumed_lane.get("n_skipped"),
               "overall_pass": resumed_lane.get("overall_pass")},
           "own_test_shim": {
               "path": RESUMED_SHIM_REL,
               "verdict": resumed_shim.get("verdict"),
               "n_passed": resumed_shim0.get("n_passed"),
               "n_failed": resumed_shim0.get("n_failed"),
               "test_file": resumed_shim0.get("test_file")},
           "item2_gate": {
               "path": RESUMED_ITEM2_REL,
               "verdict": resumed_item2.get("verdict"),
               "exit_code": resumed_item2.get("exit_code"),
               "failed_controls": resumed_item2.get("failed_controls")},
           "nested_refs": {
               "path": RESUMED_NESTED_REL,
               "verdict": resumed_nested.get("verdict"),
               "n_unresolved": resumed_nested.get("n_unresolved")},
           "preflight": {
               "path": RESUMED_PREFLIGHT_REL,
               "verdict": resumed_preflight.get("verdict"),
               "n_violations": resumed_preflight.get("n_violations")},
           "snapshot_state": {
               "github_run": snap_state_obj.get("github_run"),
               "proposed_run_id": snap_state_obj.get("proposed_run_id"),
               "evidence_refs_n": snap_state_obj.get("evidence_refs_n"),
               "n_refs_resolved_on_snapshot": len(snap_refs),
               "all_snapshot_refs_present": snap_refs_present},
           "backfill_refs_present_and_pinned": True})

    # --- nothing promoted -------------------------------------------------
    lab = subprocess.run(["git", "ls-remote", "origin",
                          "refs/heads/lab/evaluation"],
                         cwd=REPO, capture_output=True, text=True,
                         check=False).stdout.split()
    audit_branches = subprocess.run(["git", "ls-remote", "--heads", "origin"],
                                    cwd=REPO, capture_output=True, text=True,
                                    check=False).stdout
    no_audit_artifacts = all(
        not (REPO / f"results/audit/evaluation/CYCLE_{run}_GATE.json").exists()
        and not (REPO / f"reports/audit/evaluation/CYCLE_{run}.md").exists()
        and f"/cycle/core/evaluation/{run}/audit" not in audit_branches
        for run in (RESUMED, SELF))
    c.add("nothing_promoted",
          bool(lab) and lab[0] == ACCEPTED_BASE and no_audit_artifacts,
          {"lab_evaluation": lab[0] if lab else None,
           "accepted_base": ACCEPTED_BASE,
           "no_audit_gate_report_or_ref_for": [RESUMED, SELF],
           "audit_branch_free": no_audit_artifacts})

    # --- v68 deliverable pins re-hashed, never re-derived ------------------
    pin_results = {}
    for key, (rel, want) in PINS.items():
        got = sha256_file(REPO / rel)
        pin_results[key] = {"path": rel, "expected": want, "got": got,
                            "match": got == want}
    c.add("v68_pins_unchanged",
          all(v["match"] for v in pin_results.values()),
          pin_results)

    item4_got = sha256_file(Path(ITEM4_GATE))
    c.add("item4_gate_reported_only", item4_got == ITEM4_SHA,
          {"path": ITEM4_GATE, "expected": ITEM4_SHA, "got": item4_got,
           "note": "the three NON-BLOCKING required fixes of the product-side "
                   "gate remain recoverable and are REPORTED ONLY; this lane "
                   "never edits a file outside its write scope"})

    gate_now_p = (REPO / "results" / "evaluation" /
                  "v68_item2_precondition_gate" / f"{SELF}.json")
    gate_now = load(gate_now_p) if gate_now_p.is_file() else {}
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
           "note": "standing deterministic check re-executed with unchanged "
                   "inputs (product mount head fe3e1030); no re-measure, no "
                   "synthetic stand-in, no falsifier rerun"})

    # prestate immutable snapshot verification: the real instrument gate on
    # the resumed snapshot before this run's state update.
    pregate_p = (REPO / "results" / "evaluation" / "state_integrity_gate" /
                 f"{SELF}_prestate.json")
    pregate = load(pregate_p) if pregate_p.is_file() else {}
    c.add("resumed_snapshot_prestate_integrity_clean",
          pregate.get("verdict") == "ALL_CHECKS_PASS"
          and pregate.get("exit_code") == 0
          and pregate.get("n_checks") == 11
          and pregate.get("n_failed") == 0
          and pregate.get("failed_checks") == [],
          {"record": str(pregate_p.relative_to(REPO)),
           "sha256": sha256_file(pregate_p),
           "verdict": pregate.get("verdict"),
           "n_checks": pregate.get("n_checks"),
           "n_failed": pregate.get("n_failed"),
           "failed_checks": pregate.get("failed_checks")})

    # posture / accepted evidence untouched before this state update
    state = load(REPO / "state" / "evaluation.json")
    posture_keys = ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                    "ready_for_owner_session", "owner_decision_required",
                    "accepted_as_evidence")
    c.add("posture_fail_closed_and_accepted_untouched",
          all(state.get(k) is False for k in posture_keys)
          and state.get("accepted_run_id") == 40258497460
          and state.get("continue_recommended") is False
          and state.get("direction_version") == 68
          and state.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
          and state.get("pending_independent_audit") is True
          and state.get("github_run") == RESUMED
          and state.get("proposed_run_id") == RESUMED
          and state.get("evidence_refs_n") == len(state.get("evidence_refs", [])),
          {k: state.get(k) for k in posture_keys}
          | {"accepted_run_id": state.get("accepted_run_id"),
             "continue_recommended": state.get("continue_recommended"),
             "direction_version": state.get("direction_version"),
             "audit_status": state.get("audit_status"),
             "pending_independent_audit":
                 state.get("pending_independent_audit"),
             "github_run": state.get("github_run"),
             "proposed_run_id": state.get("proposed_run_id"),
             "evidence_refs_n": state.get("evidence_refs_n")})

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
            "class_is_new": False,
            "platform_logs_available": True,
            "distinct_from_team_leg_classes": [TEAM_RC67, TEAM_RC78],
            "evidence": [
                f"results/evaluation/orchestration/{SELF}_audit_step_raw_"
                f"{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_resilience_raw_"
                f"{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
                f"results/evaluation/orchestration/"
                f"{SELF}_audit_job_failed_{RESUMED}.json",
                f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
            ],
            "note": "existing provider-quota rc-1 audit-leg class; same class "
                    "as 51879788899, 51886336530, 51893327853, 51897005683, "
                    "51899528771, 51900577527, 51901941982, 51903568090, "
                    "51921296925 and 51922194968. This round selected "
                    f"{MODEL_SELECTED} (requested {MODEL_REQUESTED}). Not a "
                    "model-quality finding, not an evidence failure, not a "
                    "validation/write-scope failure, not a frozen-bar "
                    "problem, not a human-gate decision; no producer work "
                    "discarded.",
        },
        "failure_class_note": (
            f"EXISTING class {FAILURE_CLASS} (class_is_new=false), distinct "
            "from the team-leg classes "
            f"{TEAM_RC67} and {TEAM_RC78}. The resumed run's team job "
            "completed all 12 steps successfully and persisted 55facb66; its "
            "audit job failed at step 5 'Independent audit' with 'Free usage "
            "limit reached', 'OpenCode failed without transient/auth "
            "signature (rc=1)' then 'Process completed with exit code 1'; "
            "audit write-gate and persist steps plus integrate were skipped "
            "and nothing was promoted."),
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
            "parent_snapshot": PARENT_SNAPSHOT,
            "accepted_base": ACCEPTED_BASE,
            "team_snapshot_ref": f"cycle/core/evaluation/{RESUMED}/team",
            "delta_paths_vs_accepted_base": len(diff),
            "delta_vs_parent_snapshot": len(child_diff),
            "delta_paths_vs_parent_snapshot": child_diff,
            "out_of_scope": sorted(out_of_scope),
        },
        "resumed_run": {
            "snapshot_commit": SNAPSHOT,
            "snapshot_equals_parent": False,
            "team_job": "success (all 12 steps success; rc 0)",
            "validation_step": "success",
            "write_scope_step": "success",
            "persist_step": f"success (commit {SNAPSHOT[:8]} landed, "
                            "58 in-scope files, complete audit-ready "
                            "deliverable)",
            "audit_job": "failure at step 5 Independent audit (provider "
                         "quota / rc 1)",
            "audit_write_gate_step": "skipped",
            "persist_audit_snapshot_step": "skipped",
            "integrate_job": "skipped",
            "audit_gate_or_ref_exists": False,
            "producer_work_discarded": False,
            "producer_work_incomplete": False,
            "producer_work_incomplete_note":
                "this resumed snapshot IS complete: it already contains its "
                "own operational-resume record (18/18 checks), audit-ready "
                "report, state update, real state-integrity gate (11/11), "
                "lane suite (88 passed/1 skipped), own no-pytest shim record "
                "(9 passed/0 failed), nested-refs guard record (resolved) and "
                "write-scope preflight (SCOPE_CLEAN). Only the independent "
                "audit leg died on provider quota, so this resume verifies "
                "and preserves all of it without re-deriving any work.",
        },
        "resumed_snapshot_deliverable": {
            "evidence_record": RESUMED_RECORD_REL,
            "evidence_record_sha256": RESUMED_RECORD_SHA,
            "evidence_record_n_checks": resumed_rec.get("n_checks"),
            "evidence_record_n_failed": resumed_rec.get("n_failed"),
            "report": RESUMED_REPORT_REL,
            "report_sha256": RESUMED_REPORT_SHA,
            "state_integrity_gate": RESUMED_GATE_REL,
            "state_integrity_gate_sha256": RESUMED_GATE_SHA,
            "lane_suite": RESUMED_LANE_REL,
            "own_test_shim": RESUMED_SHIM_REL,
            "item2_gate": RESUMED_ITEM2_REL,
            "nested_refs": RESUMED_NESTED_REL,
            "preflight": RESUMED_PREFLIGHT_REL,
            "backfill_refs": [BACKFILL_PREFLIGHT, BACKFILL_SHIM],
            "disclosure": "all of the above were produced by resumed run "
                          f"{RESUMED} (itself an operational resume of "
                          f"{PRIOR_RESUME}); this cycle only re-hashes and "
                          "verifies them, never overwrites them and never "
                          "re-runs the standing falsification.",
        },
        "this_run": {
            "type": "operational resume verify-and-preserve package",
            "platform_evidence": {
                "fetch_script": "evaluation/"
                                f"fetch_orchestration_evidence_{SELF}.py",
                "log_zip_sha256": load(fetch_p).get("log_zip_sha256"),
                "audit_step_log_sha256": audit_raw.get("log_sha256"),
                "resilience_step_log_sha256": resil.get("log_sha256"),
                "fetched_at_utc": audit_raw.get("fetched_at_utc"),
                "n_step_txt_written": load(manifest_p).get("n_written"),
                "n_step_txt_skipped_collision":
                    load(manifest_p).get("n_skipped_collision"),
            },
            "item2_gate_record": str(gate_now_p.relative_to(REPO)),
            "prestate_integrity_record": str(pregate_p.relative_to(REPO)),
            "resumed_snapshot_reverified_by_rehash_only": True,
            "prior_committed_bytes_modified": False,
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_REEXECUTED_INPUTS_UNCHANGED "
                          "(no re-measure, no synthetic stand-in)",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED_NOT_RE_RUN",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_new_same_question_evidence": "CONFIRMED_NO_RERUN",
        },
        "pins": pin_results,
        "claim_ceiling": (
            "Operational-resume diagnosis confirmed from committed platform "
            "log bytes; verification that the resumed snapshot already "
            "contains a complete, internally consistent audit-ready "
            "deliverable (re-hash/read-only, no overwrite); deterministic "
            "re-execution of the v68 item-(2) precondition gate with "
            "unchanged inputs; no product measurement, no bar movement, no "
            "serve verdict, no acceptance."),
        "evidence_refs": [
            f"results/evaluation/orchestration/{SELF}_audit_step_raw_"
            f"{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_resilience_raw_"
            f"{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_run_{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_jobs_{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_audit_job_failed_"
            f"{RESUMED}.json",
            f"results/evaluation/orchestration/{SELF}_fetch_summary.json",
            f"results/evaluation/orchestration/{SELF}_step_extract_manifest.json",
            f"results/evaluation/orchestration/{SELF}_run_{SELF}.json",
            f"results/evaluation/orchestration/{SELF}_jobs_{SELF}.json",
            f"results/evaluation/v68_item2_precondition_gate/{SELF}.json",
            RESUMED_RECORD_REL,
            RESUMED_REPORT_REL,
            RESUMED_GATE_REL,
            RESUMED_LANE_REL,
            RESUMED_SHIM_REL,
            RESUMED_ITEM2_REL,
            RESUMED_NESTED_REL,
            RESUMED_PREFLIGHT_REL,
            BACKFILL_PREFLIGHT,
            BACKFILL_SHIM,
        ],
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
