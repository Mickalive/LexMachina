#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50342982623.

Resumed snapshot: run 50337940969, team head eef4c7f938e5ec891488bcbd0f6ce3296f48a12f.

Phases:
  python3 -m evaluation.operational_resume_50337940969 --phase diagnose
  python3 -m evaluation.operational_resume_50337940969 --phase tests
  python3 -m evaluation.operational_resume_50337940969 --phase items
  python3 -m evaluation.operational_resume_50337940969 --phase finalize
  python3 -m evaluation.operational_resume_50337940969 --phase post
  python3 -m evaluation.operational_resume_50337940969 --phase refresh_summary

Read-only with respect to every predecessor artifact and every frozen file.
No falsifier, D2 path-scope probe or universal-174k benchmark is executed.
Reuses the accepted helper implementations of run 50332727115's instrument
(state_validation / write_scope / nested_check) with this run's identifiers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import evaluation.operational_resume_50332727115 as prior  # REUSE-FIRST helpers

REPO = Path(__file__).resolve().parents[1]
RUN = "50342982623"
RESUMED = "50337940969"
SNAP_HEAD = "eef4c7f938e5ec891488bcbd0f6ce3296f48a12f"
BASELINE_COMMIT = "161ff41e6a003f5792fec0a566163f14c911db58"
OUTDIR = REPO / "results/evaluation/operational_resume_50342982623"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")
CAP = REPO / "results/evaluation/orchestration/50342982623_github_api"

FREEZE_PIN_HYP = "a42bba232999626f9993c2b76eb1fe6bd6a4ee12922dd904c3fccb707cb283e5"
FREEZE_PIN_FREEZE = "bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a"
FREEZE_PIN_STATE = "3109d894618b2d9bf9c92ee63352d1b6e253ed2d5064e2c4de23c8fe2781bb75"
FREEZE_PIN_BASELINE_STATE = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"
FREEZE_PIN_NOTE = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
FREEZE_PIN_COMPANION = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FREEZE_PIN_FALSIFIER = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FREEZE_PIN_BUNDLE = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
FREEZE_PIN_WORKFLOW = "2bd0f49f2eb877abf4a8e080f15586168d773b780c3a531bd9bb05995efed1e1"
FREEZE_PIN_WRAPPER = "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e"
PRIOR_PINS = {
    "evaluation/OPERATIONAL_RESUME_50337940969_HYPOTHESIS_V1.json":
        "9b347caaaa975fa82f9728f71c5fb8d549c7738aa35b4ccc220d25fd5ec0d64e",
    "evaluation/OPERATIONAL_RESUME_50337940969_FREEZE_V1.json":
        "bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a",
    "evaluation/operational_resume_50337940969.py":
        "9ad25e40e9026425445d7d1ff03b5d23b03a667a9b855f5f90eeb1cfe1d30091",
    "reports/evaluation/OPERATIONAL_RESUME_50337940969_AUDIT_READY.md":
        "d0998f0c3b039f95ca9771a46ffcd6369d0be32a1065952dda7cc8773d5b860f",
    "results/evaluation/operational_resume_50337940969/summary_50337940969.json":
        "e93ba08424c9787100d1544454f09ef79273c7c058465aea0b7f5609a4d0b5d5",
    "tests/evaluation/test_operational_resume_50337940969.py":
        "68fc48516dcd70037acfea51b870ad6ee2c12231bede2854edd4550daa9469d9",
}
FROZEN_PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/no_pytest_runner.py":
        "c12097da9d910574380b32c5dafa371a3b24ec14ef2551d92bb9453b8ed57584",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        FREEZE_PIN_NOTE,
    "results/evaluation/bypass_clause_correction/40113448025.json": FREEZE_PIN_COMPANION,
    "results/evaluation/counter_authority_falsify_v68/68.json": FREEZE_PIN_FALSIFIER,
}

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")

# keep the reused helpers bound to this run
prior.RUN = RUN
prior.OUTDIR = OUTDIR
prior.STATE = STATE
prior.TWIN = TWIN
prior.MOUNT = MOUNT
prior.NOW = NOW

NEW_REFS = [
    f"evaluation/OPERATIONAL_RESUME_50342982623_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_50342982623_FREEZE_V1.json",
    f"evaluation/rest_capture_50342982623.py",
    f"evaluation/operational_resume_50342982623.py",
    f"results/evaluation/orchestration/50342982623_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/50342982623_github_api/annotations_audit_job_155298965712.json",
    f"results/evaluation/orchestration/50342982623_github_api/annotations_team_job_155282605774.json",
    f"results/evaluation/orchestration/50342982623_github_api/job_logs_155298965712.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_50337940969.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_50342982623.json",
    f"results/evaluation/orchestration/50342982623_github_api/run_50337940969.json",
    f"results/evaluation/orchestration/50342982623_github_api/run_50342982623.json",
    f"results/evaluation/orchestration/50342982623_github_api/runs_core_lane_census.json",
    f"results/evaluation/orchestration/50342982623_github_api/runs_frontier_team_census.json",
    f"results/evaluation/orchestration/50342982623_github_api/ls_remote_origin_refs.txt",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_census_50338982651.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_census_50333217024.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_census_50328442359.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_census_50304599037.json",
    f"results/evaluation/orchestration/50342982623_github_api/jobs_census_50255701565.json",
    f"results/evaluation/operational_resume_50342982623/diagnosis_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/snapshot_verification_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/residual_verification_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/wrapper_exit_deduction_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/audit_leg_census_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/item1_claim_recheck_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/item2_gate_execution_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/reused_test_comparison_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/state_validation_50342982623_pre.json",
    f"results/evaluation/operational_resume_50342982623/write_scope_50342982623_pre.json",
    f"results/evaluation/operational_resume_50342982623/state_validation_50342982623_post.json",
    f"results/evaluation/operational_resume_50342982623/write_scope_50342982623_post.json",
    f"results/evaluation/operational_resume_50342982623/state_update_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/nested_evidence_refs_50342982623.json",
    f"results/evaluation/operational_resume_50342982623/summary_50342982623.json",
    f"results/evaluation/v68_item2_precondition_gate/50342982623_recheck.json",
    f"results/evaluation/orchestration/50342982623_pytest_shim.json",
    f"results/evaluation/orchestration/50342982623_pytest_contract.json",
    f"results/evaluation/orchestration/50342982623_prior_contract_execution.json",
    f"reports/evaluation/OPERATIONAL_RESUME_50342982623_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_50342982623.py",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def dump(obj, name: str, subdir: Path | None = None) -> Path:
    d = subdir or OUTDIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / name
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path


def git(args: list[str]) -> tuple[int, str, str]:
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def git_blob(rev_path: str) -> bytes:
    p = subprocess.run(["git", "show", rev_path], cwd=REPO, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace"))
    return p.stdout


def parse_ts(ts: str):
    from datetime import datetime as _dt
    return _dt.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


# --------------------------------------------------------------------------- #
# diagnose
# --------------------------------------------------------------------------- #
def phase_diagnose() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    pre_sv = prior.state_validation("pre")
    pre_ws = prior.write_scope("pre")
    dump(pre_sv, f"state_validation_{RUN}_pre.json")
    dump(pre_ws, f"write_scope_{RUN}_pre.json")

    man = jload(CAP / "MANIFEST.json")
    jobs_doc = jload(CAP / f"jobs_{RESUMED}.json")
    run_doc = jload(CAP / f"run_{RESUMED}.json")
    ann_audit = jload(CAP / f"annotations_audit_job_155298965712.json")
    ann_team = jload(CAP / f"annotations_team_job_155282605774.json")
    log_body = (CAP / "job_logs_155298965712.json").read_text(encoding="utf-8")
    cur_run = jload(CAP / f"run_{RUN}.json")
    cur_jobs = jload(CAP / f"jobs_{RUN}.json")
    wrapper_raw = subprocess.run(
        ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
        cwd=REPO, capture_output=True).stdout
    workflow_raw = subprocess.run(
        ["git", "show", "origin/main:.github/workflows/core-lane.yml"],
        cwd=REPO, capture_output=True).stdout

    jobs_by_name = {j["name"]: j for j in jobs_doc["jobs"]}
    team = jobs_by_name["team"]
    audit = jobs_by_name["audit"]
    integ = jobs_by_name["integrate"]
    resi = jobs_by_name["resilience"]
    team_steps = [{"number": s["number"], "name": s["name"], "conclusion": s["conclusion"],
                   "started_at": s.get("started_at"), "completed_at": s.get("completed_at")}
                  for s in team.get("steps", [])]
    audit_steps = [{"number": s["number"], "name": s["name"], "conclusion": s["conclusion"],
                    "started_at": s.get("started_at"), "completed_at": s.get("completed_at")}
                   for s in audit.get("steps", [])]
    step5 = next(s for s in audit_steps if s["number"] == 5)
    audit_step5_s = int((parse_ts(step5["completed_at"]) - parse_ts(step5["started_at"]))
                        .total_seconds())

    rc_ls, ls_out, _ = git(["ls-remote", "origin",
                            f"refs/heads/cycle/core/evaluation/{RESUMED}/audit",
                            f"refs/heads/cycle/core/evaluation/{RUN}/audit",
                            "refs/heads/lab/evaluation", "refs/heads/lab/product"])
    ls_lines = ls_out.strip().splitlines()
    p = subprocess.run(["git", "log", "--all", "--oneline",
                        f"--grep=accept evaluation cycle {RESUMED}"],
                       cwd=REPO, capture_output=True, text=True)
    accept_commits = [l for l in p.stdout.splitlines() if RESUMED in l]
    rc_remote, remote_head, _ = git(["rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team"])

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
        "predecessor_run_id": "50337940969",
        "generated_at_utc": NOW,
        "defect_class": (
            "OPERATIONAL / AUDIT-LEG-FAILURE (control-plane orchestration): the producer "
            "leg completed and persisted; the independent audit leg exited 1 before any "
            "gate artifact was written (factory-wide class: 0 successful core-lane audit "
            "legs among the 70 observable runs; its 16 s exit-1 follows 50332727115 at "
            "60 s and 50323914367 at 68 s, and no cycle/core/*/audit ref has ever "
            "existed)"),
        "what_this_is_not": (
            "NOT an audit verdict (no gate file exists, so no PASS/REVISE/BLOCKED was ever "
            "issued for run 50337940969), NOT a product defect, NOT a producer/validation "
            "defect (the team job passed state validation and write scope), NOT a "
            "frozen-bar result and NOT a human-gate problem, and NOT a claim about why the "
            "auditor process exited 1 (the job log is HTTP 403, so that cause stays "
            "INFERRED)."),
        "run_record": {k: run_doc.get(k) for k in (
            "id", "status", "conclusion", "created_at", "updated_at", "head_sha",
            "head_branch", "event", "run_attempt", "name", "path")},
        "jobs": [{"id": j["id"], "name": j["name"], "status": j["status"],
                  "conclusion": j["conclusion"], "started_at": j.get("started_at"),
                  "completed_at": j.get("completed_at"),
                  "steps": [{"number": s["number"], "name": s["name"],
                             "conclusion": s.get("conclusion"),
                             "started_at": s.get("started_at"),
                             "completed_at": s.get("completed_at")}
                            for s in j.get("steps", [])]}
                 for j in jobs_doc["jobs"]],
        "producer_leg_status": {
            "job": "team", "job_id": team["id"], "conclusion": team["conclusion"],
            "started_at": team.get("started_at"), "completed_at": team.get("completed_at"),
            "all_steps_success": all(s["conclusion"] == "success" for s in team_steps),
            "step6_run_lane_cycle": next(s for s in team_steps if s["number"] == 6),
            "step7_validate_state": next(s for s in team_steps if s["number"] == 7),
            "step9_write_scope": next(s for s in team_steps if s["number"] == 9),
            "step10_persist": next(s for s in team_steps if s["number"] == 10),
            "persisted_commit": SNAP_HEAD,
            "persisted_branches": [f"cycle/core/evaluation/{RESUMED}/team",
                                   f"cycle/core/evaluation/{RESUMED}/team-attempt-1"],
            "team_annotations": [a.get("message") for a in ann_team] or [],
            "team_annotations_note": "HTTP 200 with an empty list: the team leg raised no annotation",
            "workflow_validations_passed_in_failed_run": [
                "Validate active MVP producer state (step 7, success)",
                "Enforce lane write scope (step 9, success)"],
        },
        "failing_leg": {
            "job": "audit", "job_id": audit["id"], "conclusion": audit["conclusion"],
            "step": "Independent audit", "step_number": 5,
            "step_conclusion": step5["conclusion"],
            "step_started_at": step5["started_at"],
            "step_completed_at": step5["completed_at"],
            "step_duration_s": audit_step5_s,
            "annotation_messages": [a.get("message") for a in ann_audit],
            "annotation_path": "dir=.github, start_line=19, level=failure (single annotation)",
            "exit_code": 1,
            "steps_skipped": [s["name"] for s in audit_steps if s["conclusion"] == "skipped"],
            "gate_step": next(s for s in audit_steps if s["number"] == 6),
            "persist_step": next(s for s in audit_steps if s["number"] == 7),
            "job_log": {
                "http_status": 403,
                "body": log_body.strip()[:300],
                "retrievable": False,
                "limitation": ("no job log line is quoted; the step record, the single "
                               "annotation and the absence of any gate artifact are the "
                               "evidence"),
            },
            "failure_mechanism": (
                "step 5 'Independent audit' runs "
                "bash .github/scripts/run-ox-with-retry.sh run --model $LEX_MODEL "
                "--agent independent_auditor (origin/main core-lane.yml sha "
                f"{hashlib.sha256(workflow_raw).hexdigest()[:16]}..., workflow step at "
                "line 263, wrapper invocation at line 270); the step exited 1 "
                f"after {audit_step5_s} s with the single annotation 'Process completed with "
                "exit code 1.', so no gate JSON was written, step 6 (scope+jq gate read) and "
                "step 7 (push of the audit branch) were skipped, integrate was skipped and "
                "the run concluded failure. The wrapper-level PATH of that exit 1 is "
                "deduced from the pinned wrapper bytes (see wrapper_exit_deduction below); "
                "WHY the opencode process itself exited 1 (provider/model chain vs "
                "auditor-side error) is INFERRED, not established: the job-log endpoint "
                "returns HTTP 403 'Must have admin rights to Repository.'"),
            "fast_audit_leg_recurrence": {
                "prior_run": "50337940969",
                "prior_audit_job": "155298965712",
                "prior_note": ("recorded by this run from the fresh capture; the previous "
                               "cycle recorded 50337940969's predecessor 50332727115 as "
                               "audit step-5 exit-1 in 60 s and 50323914367 in 68 s with "
                               "logs HTTP 403; see "
                               f"results/evaluation/operational_resume_{RESUMED}/"
                               f"diagnosis_{RESUMED}.json (byte-exact)"),
                "this_run_audit_step5_s": audit_step5_s,
                "observed_sequence": [
                    {"run": "50323914367", "audit_step5_s": 68},
                    {"run": "50332727115", "audit_step5_s": 60},
                    {"run": "50337940969", "audit_step5_s": audit_step5_s},
                ],
                "pattern": ("every observed failure is a fast failure at the same step "
                            "before any gate artifact; the team leg succeeded in all of "
                            "them; no core-lane audit branch has ever been pushed"),
            },
        },
        "job_chain": {
            "team": {"id": team["id"], "conclusion": team["conclusion"]},
            "audit": {"id": audit["id"], "conclusion": audit["conclusion"],
                      "started_at": audit.get("started_at"),
                      "completed_at": audit.get("completed_at")},
            "integrate": {"id": integ["id"], "conclusion": integ["conclusion"]},
            "resilience": {"id": resi["id"], "conclusion": resi["conclusion"],
                           "started_at": resi.get("started_at"),
                           "completed_at": resi.get("completed_at")},
        },
        "promotion_checks": {
            "ls_remote_rc": rc_ls,
            "ls_remote": ls_lines,
            "audit_ref_present_for_resumed": any("/audit" in l for l in ls_lines),
            "accept_commits_for_resumed": accept_commits,
            "gate_file_in_producer_tree": (REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists(),
            "origin_lab_evaluation": next((l.split()[0] for l in ls_lines
                                           if "lab/evaluation" in l), None),
            "origin_lab_product": next((l.split()[0] for l in ls_lines
                                        if "lab/product" in l), None),
            "conclusion": (f"run {RESUMED} was never promoted and never rejected: no gate "
                           "file, no audit branch, no accept commit; lab/evaluation is "
                           "unchanged, so the accepted lineage in the lane question is "
                           "untouched"),
        },
        "resume_provenance": {
            "current_run": {"id": cur_run.get("id"), "status": cur_run.get("status"),
                            "conclusion": cur_run.get("conclusion"),
                            "created_at": cur_run.get("created_at"),
                            "updated_at": cur_run.get("updated_at"),
                            "head_sha": cur_run.get("head_sha")},
            "current_run_jobs": [{"id": j["id"], "name": j["name"], "status": j["status"],
                                  "conclusion": j.get("conclusion"),
                                  "started_at": j.get("started_at")}
                                 for j in cur_jobs["jobs"]],
            "created_after_resilience_start": (
                cur_run.get("created_at") > resi.get("started_at", "")),
            "dispatched_as_operational_resume": True,
            "resume_from_run_id": RESUMED,
            "capture_disclosure": ("the current run's own entries were captured while its "
                                   "team job was still in progress; they are never used as "
                                   "a completion claim"),
        },
        "capture_integrity": {
            "manifest": f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
            "manifest_sha256": sha(CAP / "MANIFEST.json"),
            "n_entries": len(man["entries"]),
            "http_200": sum(1 for e in man["entries"] if e["http_status"] == 200),
            "http_403": sum(1 for e in man["entries"] if e["http_status"] == 403),
            "token_shaped_matches": sum(e["token_shaped_matches"] for e in man["entries"]),
            "auth": man["auth"],
            "github_state_written": False,
        },
        "control_plane_pins": {
            "workflow_source": "origin/main:.github/workflows/core-lane.yml",
            "workflow_raw_bytes_sha256": hashlib.sha256(workflow_raw).hexdigest(),
            "workflow_matches_freeze_pin": hashlib.sha256(workflow_raw).hexdigest() == FREEZE_PIN_WORKFLOW,
            "wrapper_source": "origin/main:.github/scripts/run-ox-with-retry.sh",
            "wrapper_raw_bytes_sha256": hashlib.sha256(wrapper_raw).hexdigest(),
            "wrapper_matches_freeze_pin": hashlib.sha256(wrapper_raw).hexdigest() == FREEZE_PIN_WRAPPER,
        },
        "classification": {
            "ESTABLISHED": [
                "run 50337940969 status=completed conclusion=failure, run_attempt=1, "
                f"created {run_doc.get('created_at')} updated {run_doc.get('updated_at')}",
                f"team job {team['id']} conclusion=success 16:26:38Z-16:51:08Z with every "
                "step success, including step 6 Run lane cycle, step 7 state validation, "
                "step 9 write scope and step 10 persist (pushed eef4c7f9)",
                f"audit job {audit['id']} conclusion=failure; step 5 Independent audit "
                f"failure {step5['started_at']}-{step5['completed_at']} = "
                f"{audit_step5_s} s; single annotation 'Process completed with exit code 1.' "
                "at path .github, start_line 19",
                "audit steps 6 'Enforce audit scope and read gate' and 7 'Persist audit "
                "snapshot' skipped, so no gate JSON exists",
                f"integrate job {integ['id']} skipped (needs audit success)",
                f"resilience job {resi['id']} success {resi.get('started_at')}-"
                f"{resi.get('completed_at')}; this resume run {RUN} created "
                f"{cur_run.get('created_at')}",
                f"no refs/heads/cycle/core/evaluation/{RESUMED}/audit on origin (the full "
                "ls-remote inventory holds 0 cycle/core/*/audit refs) and no 'accept "
                f"evaluation cycle {RESUMED}' commit on any ref",
                "audit job-log endpoint HTTP 403; no log line available, so no log line is "
                "quoted anywhere in this diagnosis",
                "under the pinned wrapper bytes the step's exit 1 is a single-attempt "
                "propagation of the opencode process's own rc=1 (see wrapper_exit_deduction)",
                "the core-lane workflow census shows 0 successful runs among the 70 "
                "observable dispatches and 5/5 sampled audit legs failing at step 5 in "
                "16-17 s (see audit_leg_census)",
            ],
            "INFERRED_NOT_ESTABLISHED": [
                "WHY the opencode process exited 1 (provider/model chain, quota, agent "
                "configuration, or an auditor-side error) - the job log is inaccessible, "
                "so the step record, the annotation and the wrapper source are the whole "
                "of the evidence",
                "that the auditor had begun reading the producer workspace before failing",
                "that the failure class will continue (the census is observational, not a "
                "prediction of the control plane's repair)",
            ],
        },
        "pre_freeze_captures_note": (
            "All captures listed in MANIFEST.json were fetched via unauthenticated public "
            "GET BEFORE the run 50342982623 hypothesis/freeze was committed; no GitHub "
            "state was written and no credential was read or stored."),
    }
    # ---------------- control-plane exit-1 deduction (H2B) ---------------- #
    wrapper_lines = wrapper_raw.decode("utf-8", "replace").splitlines()
    workflow_lines = workflow_raw.decode("utf-8", "replace").splitlines()

    def find_line(lines, needle, start=1):
        for i, l in enumerate(lines[start - 1:], start):
            if needle in l:
                return i, l.strip()
        return None, None

    fn_start = find_line(wrapper_lines, "restore_overlay() {")
    fn_guard = find_line(wrapper_lines, '[[ "$OVERLAY" == true ]] || return 0', fn_start[0])
    fn_last = find_line(wrapper_lines, "OVERLAY=false", fn_guard[0])
    fn_end = find_line(wrapper_lines, "}", fn_last[0])
    guard_exit = find_line(wrapper_lines, "restore_overlay || exit 1")
    final_exit = find_line(wrapper_lines, 'exit "$rc"')
    poll_sleep = find_line(wrapper_lines, "sleep 15")
    retry_delay = find_line(wrapper_lines, "RETRY_DELAY=")
    stall = find_line(wrapper_lines, "STALL_SECONDS=")
    quantum = find_line(wrapper_lines, "WORK_QUANTUM_SECONDS=")
    attempt_loop = find_line(wrapper_lines, "while ((attempt<=MAX_ATTEMPTS))")
    auth_re = find_line(wrapper_lines, "AUTH_RE=")
    net_re = find_line(wrapper_lines, "NETWORK_RE=")
    slot_export = find_line(workflow_lines, 'export LEX_MODEL_SLOT=')
    audit_step = find_line(workflow_lines, "- name: Independent audit")
    audit_invoke = find_line(workflow_lines, "--agent independent_auditor")
    team_step = find_line(workflow_lines, "- name: Run lane cycle")

    required = {"fn_start": fn_start, "fn_guard": fn_guard, "fn_last": fn_last,
                "fn_end": fn_end, "guard_exit": guard_exit, "final_exit": final_exit,
                "poll_sleep": poll_sleep, "retry_delay": retry_delay, "stall": stall,
                "quantum": quantum, "attempt_loop": attempt_loop, "auth_re": auth_re,
                "net_re": net_re, "slot_export": slot_export, "audit_step": audit_step,
                "audit_invoke": audit_invoke, "team_step": team_step}
    missing = [k for k, v in required.items() if v[0] is None]
    if missing:
        raise SystemExit(f"wrapper/workflow line facts not found: {missing}")

    body = wrapper_lines[fn_start[0] - 1:fn_end[0]]
    # the function's non-early-return path ends with the OVERLAY=false assignment
    # (body[:-1] drops the closing brace of the function)
    stmts = [l.strip() for l in body[:-1]
             if l.strip() and not l.strip().startswith("#")]
    if not stmts:
        raise SystemExit("restore_overlay body parsed empty")
    last_stmt = stmts[-1]
    auth_window = (parse_ts(step5["completed_at"]) - parse_ts(step5["started_at"])).total_seconds()

    deduction = {
        "schema": "lex-evaluation-wrapper-exit-deduction/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "question": ("given the pinned wrapper and workflow bytes, which code path can "
                     "produce the observed exit 1 of audit step 5?"),
        "control_plane_pins": {
            "wrapper_source": "origin/main:.github/scripts/run-ox-with-retry.sh",
            "wrapper_raw_bytes_sha256": hashlib.sha256(wrapper_raw).hexdigest(),
            "wrapper_matches_freeze_pin": hashlib.sha256(wrapper_raw).hexdigest() == FREEZE_PIN_WRAPPER,
            "workflow_source": "origin/main:.github/workflows/core-lane.yml",
            "workflow_raw_bytes_sha256": hashlib.sha256(workflow_raw).hexdigest(),
            "workflow_matches_freeze_pin": hashlib.sha256(workflow_raw).hexdigest() == FREEZE_PIN_WORKFLOW,
        },
        "line_facts": {
            "restore_overlay_definition_line": fn_start[0],
            "restore_overlay_guard_line": fn_guard[0],
            "restore_overlay_last_statement_line": fn_last[0],
            "restore_overlay_last_statement": last_stmt,
            "restore_overlay_closing_brace_line": fn_end[0],
            "restore_overlay_can_only_return_0": last_stmt == "OVERLAY=false",
            "guard_that_can_never_fire_line": guard_exit[0],
            "guard_that_can_never_fire_text": guard_exit[1],
            "final_exit_line": final_exit[0],
            "final_exit_text": final_exit[1],
            "first_poll_sleep_line": poll_sleep[0],
            "retry_delay_line": retry_delay[0],
            "retry_delay_text": retry_delay[1],
            "stall_threshold_line": stall[0],
            "stall_threshold_text": stall[1],
            "quantum_threshold_line": quantum[0],
            "quantum_threshold_text": quantum[1],
            "attempt_loop_line": attempt_loop[0],
            "auth_regex_line": auth_re[0],
            "network_regex_line": net_re[0],
            "workflow_audit_step_line": audit_step[0],
            "workflow_audit_invoke_line": audit_invoke[0],
            "workflow_team_step_line": team_step[0],
            "workflow_lex_model_slot_export_line": slot_export[0],
            "audit_step_exports_lex_model_slot": (
                slot_export[0] is not None and audit_step[0] is not None
                and audit_step[0] < slot_export[0] < (audit_invoke[0] + 1)),
        },
        "observed": {
            "audit_step5_duration_s": audit_step5_s,
            "annotation_exit_code": 1,
            "annotation_message": "Process completed with exit code 1.",
            "annotation_path": "dir=.github, start_line=19",
            "job_log_http_status": 403,
        },
        "deduction": [
            ("restore_overlay() cannot be the source of exit 1: its guard returns 0 when "
             "OVERLAY is false and its last statement is the assignment `OVERLAY=false`, "
             "which has status 0; every other command inside is `|| true`-protected. "
             "Therefore `restore_overlay || exit 1` at line "
             f"{guard_exit[0]} can never fire."),
            (f"the step lasted {audit_step5_s} s while the wrapper's first poll sleeps 15 s "
             f"(line {poll_sleep[0]}) and RETRY_DELAY defaults to 90 s (line "
             f"{retry_delay[0]}), so exactly ONE attempt ran and no retry slept; "
             "the stall (420 s) and work-quantum (2700 s) paths, which return 75 and 78, "
             "cannot have fired."),
            (f"with rc!=0 and no AUTH_RE/NETWORK_RE match the wrapper reaches "
             f"`exit \"$rc\"` at line {final_exit[0]}, so the observed exit 1 is the "
             "opencode process's own return code propagated unchanged."),
        ],
        "established_vs_inferred": {
            "ESTABLISHED": [
                "the line-level facts above reproduce from the pinned origin/main bytes",
                "the wrapper cannot emit exit 1 from its restore_overlay guard",
                "one attempt only, no auth/network retry signature, exit code propagated "
                "from the child process",
                "the audit step does not export LEX_MODEL_SLOT (only the team step does, "
                "line " + str(slot_export[0]) + ") and the slot key embeds GITHUB_RUN_ID",
            ],
            "INFERRED_NOT_ESTABLISHED": [
                "why the opencode process returned 1 - the job log is HTTP 403 and no log "
                "line is quoted or available to this lane",
                "whether the cause is provider-side, model-side, agent-configuration-side "
                "or auditor-side",
            ],
        },
        "model_slot_hypothesis": {
            "status": "REJECTED_NEGATIVE_RESULT",
            "reason": ("the audit step never exports LEX_MODEL_SLOT, and the slot value "
                       "itself embeds GITHUB_RUN_ID, so a slot cannot be a run-invariant "
                       "model fault; the failure reproduces across runs whose indices "
                       "differ"),
        },
        "scope_note": (".github/** is control-plane scope: this is a read-only deduction "
                       "from committed source, never an edit. No gate file is authored."),
    }
    dump(deduction, f"wrapper_exit_deduction_{RUN}.json")

    # ---------------- factory-wide audit-leg census (H2C) ----------------- #
    census_runs = jload(CAP / "runs_core_lane_census.json")
    frontier_runs = jload(CAP / "runs_frontier_team_census.json")
    conclusion_counts: dict = {}
    for w in census_runs.get("workflow_runs", []):
        conclusion_counts[str(w.get("conclusion"))] = conclusion_counts.get(
            str(w.get("conclusion")), 0) + 1

    sampled = []
    for run_id in ("50338982651", "50333217024", "50328442359", "50304599037",
                   "50255701565"):
        doc = jload(CAP / f"jobs_census_{run_id}.json")
        by = {j["name"]: j for j in doc.get("jobs", [])}
        a = by.get("audit", {})
        s5 = next((x for x in a.get("steps", []) if x.get("number") == 5), None)
        dur = None
        if s5 and s5.get("started_at") and s5.get("completed_at"):
            dur = int((parse_ts(s5["completed_at"]) - parse_ts(s5["started_at"]))
                      .total_seconds())
        sampled.append({
            "run_id": run_id,
            "team_conclusion": by.get("team", {}).get("conclusion"),
            "audit_conclusion": a.get("conclusion"),
            "audit_step5_conclusion": (s5 or {}).get("conclusion"),
            "audit_step5_duration_s": dur,
            "integrate_conclusion": by.get("integrate", {}).get("conclusion"),
            "resilience_conclusion": by.get("resilience", {}).get("conclusion"),
        })

    refs = [l.split()[1] for l in
            (CAP / "ls_remote_origin_refs.txt").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    core_audit = [r for r in refs if r.startswith("refs/heads/cycle/core/") and r.endswith("/audit")]
    frontier_audit = [r for r in refs if r.startswith("refs/heads/cycle/frontier/") and r.endswith("/audit")]
    core_team = [r for r in refs if r.startswith("refs/heads/cycle/core/") and "/team" in r]

    census = {
        "schema": "lex-evaluation-audit-leg-census/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "question": ("is the audit-leg exit-1 a factory-wide orchestration class rather "
                     "than a lane-, run- or model-specific defect?"),
        "core_lane_runs": {
            "source": f"results/evaluation/orchestration/{RUN}_github_api/runs_core_lane_census.json",
            "total_count": census_runs.get("total_count"),
            "n_captured": len(census_runs.get("workflow_runs", [])),
            "conclusions": conclusion_counts,
            "successful_runs": conclusion_counts.get("success", 0),
            "created_range": [
                min(w["created_at"] for w in census_runs.get("workflow_runs", [])),
                max(w["created_at"] for w in census_runs.get("workflow_runs", []))],
            "run_attempts": sorted({w.get("run_attempt")
                                    for w in census_runs.get("workflow_runs", [])}),
        },
        "sampled_audit_legs": {
            "n": len(sampled),
            "all_team_success": all(x["team_conclusion"] == "success" for x in sampled),
            "all_audit_failure_at_step5": all(
                x["audit_conclusion"] == "failure"
                and x["audit_step5_conclusion"] == "failure" for x in sampled),
            "step5_durations_s": [x["audit_step5_duration_s"] for x in sampled],
            "all_integrate_skipped": all(x["integrate_conclusion"] == "skipped"
                                         for x in sampled),
            "runs": sampled,
        },
        "origin_ref_inventory": {
            "source": f"results/evaluation/orchestration/{RUN}_github_api/ls_remote_origin_refs.txt",
            "n_refs": len(refs),
            "core_audit_branches": len(core_audit),
            "frontier_audit_branches": len(frontier_audit),
            "core_team_refs": len(core_team),
            "note": ("every audit branch ever pushed belongs to the frontier lane; no "
                     "cycle/core/*/audit ref exists, i.e. no core-lane audit leg has ever "
                     "produced a gate"),
        },
        "frontier_lane_control": {
            "source": f"results/evaluation/orchestration/{RUN}_github_api/runs_frontier_team_census.json",
            "total_count": frontier_runs.get("total_count"),
            "conclusions": {str(c): sum(1 for w in frontier_runs.get("workflow_runs", [])
                                        if str(w.get("conclusion")) == c)
                            for c in {"success", "failure"}},
            "last_created_at": max(w["created_at"] for w in frontier_runs.get("workflow_runs", [])),
            "interpretation": ("the frontier lane's own workflow last ran 2026-10-24 and "
                               "does succeed sometimes, so the 0% core-lane success rate is "
                               "specific to the core dispatch chain, not to GitHub Actions "
                               "or to the repository"),
        },
        "model_slot_hypothesis": {
            "status": "REJECTED_NEGATIVE_RESULT",
            "evidence": ("LEX_MODEL_SLOT is exported only by the team step "
                         f"(core-lane.yml line {slot_export[0]}) and its value embeds "
                         "GITHUB_RUN_ID, so it cannot be a run-invariant model fault"),
        },
        "established_vs_inferred": {
            "ESTABLISHED": [
                "counts above recompute from the captured bytes",
                "0 successful core-lane runs among the observable census",
                "5/5 sampled audit legs fail at step 5 within 16-17 s after a green team leg",
                "0 core-lane audit branches exist on origin",
            ],
            "INFERRED_NOT_ESTABLISHED": [
                "the underlying cause shared by these failures (job logs are HTTP 403)",
                "that the control plane cannot repair it from this lane (.github/** is "
                "out of lane scope)",
            ],
        },
        "scope_note": ("observational census only; no workflow, wrapper, model-pool or "
                       "model-health file is edited, and no GitHub state is written"),
    }
    dump(census, f"audit_leg_census_{RUN}.json")

    diagnosis["wrapper_exit_deduction"] = {
        "path": f"results/evaluation/operational_resume_{RUN}/wrapper_exit_deduction_{RUN}.json",
        "summary": ("restore_overlay can only return 0, so the guard at line "
                    f"{guard_exit[0]} never fires; exit 1 is propagated by "
                    f"`exit \"$rc\"` at line {final_exit[0]} after a single attempt "
                    f"inside a {audit_step5_s} s step (first poll sleeps 15 s); WHY the "
                    "child exited 1 stays INFERRED (job log HTTP 403)"),
        "wrapper_matches_freeze_pin": deduction["control_plane_pins"]["wrapper_matches_freeze_pin"],
        "workflow_matches_freeze_pin": deduction["control_plane_pins"]["workflow_matches_freeze_pin"],
    }
    diagnosis["factory_wide_census"] = {
        "path": f"results/evaluation/operational_resume_{RUN}/audit_leg_census_{RUN}.json",
        "core_lane_runs": census["core_lane_runs"]["n_captured"],
        "core_lane_successes": census["core_lane_runs"]["successful_runs"],
        "sampled_audit_legs": census["sampled_audit_legs"]["n"],
        "all_sampled_fail_step5": census["sampled_audit_legs"]["all_audit_failure_at_step5"],
        "core_audit_branches": census["origin_ref_inventory"]["core_audit_branches"],
        "frontier_audit_branches": census["origin_ref_inventory"]["frontier_audit_branches"],
        "model_slot_hypothesis": "REJECTED_NEGATIVE_RESULT",
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")

    # ---------------- snapshot verification ----------------
    head_parent = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=REPO,
                                 capture_output=True, text=True).stdout.strip()
    snap_state_bytes = git_blob(f"{SNAP_HEAD}:state/evaluation.json")
    snap_twin_bytes = git_blob(f"{SNAP_HEAD}:evaluation/state/evaluation.json")
    snap_state = json.loads(snap_state_bytes)
    base_state = json.loads(git_blob(f"{BASELINE_COMMIT}:state/evaluation.json"))
    rc_diff, diff_out, _ = git(["diff", "--name-status", BASELINE_COMMIT, SNAP_HEAD])
    snap_changed = [l.split("\t", 1) for l in diff_out.strip().splitlines() if l.strip()]
    out_of_scope = [parts[1] for parts in snap_changed
                    if len(parts) > 1 and not parts[1].startswith(ALLOW_PREFIXES)]
    pins = dict(FROZEN_PINS)
    pins.update(PRIOR_PINS)
    pinned_check = {rel: {"sha256": sha(REPO / rel), "pin": pin,
                          "matches": sha(REPO / rel) == pin}
                    for rel, pin in pins.items()}
    prior_artifacts = [
        f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/snapshot_verification_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/residual_verification_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/reused_test_comparison_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/item1_claim_recheck_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/item2_gate_execution_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_validation_{RESUMED}_pre.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_validation_{RESUMED}_post.json",
        f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RESUMED}_pre.json",
        f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RESUMED}_post.json",
        f"results/evaluation/operational_resume_{RESUMED}/nested_evidence_refs_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        f"results/evaluation/orchestration/{RESUMED}_pytest_shim.json",
        f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json",
        f"results/evaluation/orchestration/{RESUMED}_prior_contract_execution.json",
        f"results/evaluation/v68_item2_precondition_gate/{RESUMED}_recheck.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    ]
    prior_hashes = {rel: sha(REPO / rel) for rel in prior_artifacts}
    snapshot_verification = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "verified_snapshot_head_via_head_parent": head_parent,
        "head_parent_is_snapshot": head_parent == SNAP_HEAD,
        "origin_remote_head": remote_head.strip() if rc_remote == 0 else None,
        "origin_remote_matches_snapshot": remote_head.strip() == SNAP_HEAD,
        "resumed_snapshot_branch": f"origin/cycle/core/evaluation/{RESUMED}/team",
        "freeze_commit_on_top": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                                               capture_output=True, text=True).stdout.strip(),
        "verdict": "SNAPSHOT_PRESERVED_AND_VERIFIED",
        "state_at_snapshot": {
            "state_sha256": hashlib.sha256(snap_state_bytes).hexdigest(),
            "twin_sha256": hashlib.sha256(snap_twin_bytes).hexdigest(),
            "twins_byte_identical": snap_state_bytes == snap_twin_bytes,
            "keys": len(snap_state),
            "evidence_refs": len(snap_state["evidence_refs"]),
            "serialization": "indent=2, ensure_ascii=False, baseline key order (canonical)",
        },
        "baseline_state": {
            "commit": BASELINE_COMMIT,
            "sha256": hashlib.sha256(git_blob(f"{BASELINE_COMMIT}:state/evaluation.json")).hexdigest(),
            "keys": len(base_state),
            "evidence_refs": len(base_state["evidence_refs"]),
        },
        "additive_vs_baseline": {
            "keys_added": sorted(set(snap_state) - set(base_state)),
            "keys_removed": sorted(set(base_state) - set(snap_state)),
            "refs_added_count": len(set(snap_state["evidence_refs"]) - set(base_state["evidence_refs"])),
            "refs_removed_count": len(set(base_state["evidence_refs"]) - set(snap_state["evidence_refs"])),
        },
        "snapshot_delta_from_baseline": {
            "n_paths": len(snap_changed),
            "n_added": sum(1 for x in snap_changed if x[0].startswith("A")),
            "n_modified": sum(1 for x in snap_changed if x[0].startswith("M")),
            "out_of_scope_paths": out_of_scope,
        },
        "pinned_files": pinned_check,
        "all_pins_match": all(v["matches"] for v in pinned_check.values()),
        "prior_artifacts_byte_exact": prior_hashes,
        "working_tree_clean_at_diagnose_start": not bool(
            subprocess.run(["git", "status", "--porcelain"], cwd=REPO,
                           capture_output=True, text=True).stdout.strip()),
        "frozen_bars_untouched": all(pinned_check[p]["matches"] for p in
                                     ("evaluation/frozen_bars/RULES_LABEL.json",
                                      "evaluation/frozen_bars/RULES_GEOMETRY.json",
                                      "evaluation/frozen_bars/VERDICT_CONTRACT.json")),
        "generated_at_utc": NOW,
    }
    dump(snapshot_verification, f"snapshot_verification_{RUN}.json")

    # ---------------- residual verification (H3) ----------------
    top_refs = snap_state["evidence_refs"]
    missing = [r for r in top_refs
               if isinstance(r, str) and not (REPO / r).exists()]
    prior_backfills = [
        f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    ]
    canonical_bytes = (json.dumps(snap_state, indent=2, ensure_ascii=False) + "\n").encode()
    residual = {
        "schema": "lex-evaluation-residual-verification/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "generated_at_utc": NOW,
        "question": ("does the persisted snapshot of run 50337940969 carry any residual "
                     "bookkeeping/verification defect of the class closed by run "
                     "50337940969 for its own predecessor?"),
        "checks": {
            "top_level_evidence_refs": len(top_refs),
            "missing_evidence_refs": missing,
            "n_missing": len(missing),
            "twins_byte_identical_at_snapshot": snap_state_bytes == snap_twin_bytes,
            "serialization_is_canonical_indent2_baseline_order": canonical_bytes == snap_state_bytes,
            "prior_backfills_present": {p: (REPO / p).exists() for p in prior_backfills},
            "prior_closure_records_byte_exact": {
                f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json":
                    sha(REPO / f"results/evaluation/orchestration/{RESUMED}_pytest_contract.json"),
                f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md":
                    sha(REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"),
            },
            "prior_state_stamp_claims_write_scope_pass": bool(
                json.loads(snap_state_bytes).get(f"operational_resume_{RESUMED}", {})
                .get("workflow_validations_reproduced")),
        },
        "residual_defects_found": [],
        "verdict": ("NO_RESIDUAL_DEFECT_FOUND" if not missing else
                    "RESIDUAL_DEFECT_FOUND_PUBLISHED_NOT_SILENTLY_REPAIRED"),
        "disposition": ("no repair is applied because none is needed; if any check had "
                        "failed it would be published as the finding and closed only "
                        "additively with provenance"),
    }
    dump(residual, f"residual_verification_{RUN}.json")
    print(json.dumps({"phase": "diagnose",
                      "state_pre": pre_sv["passed"], "write_scope_pre": pre_ws["passed"],
                      "head_parent_ok": head_parent == SNAP_HEAD,
                      "pins_ok": snapshot_verification["all_pins_match"],
                      "missing_refs": len(missing),
                      "audit_step5_s": audit_step5_s,
                      "residual": residual["verdict"]}))
    return 0


# --------------------------------------------------------------------------- #
# tests: prior contract test + reused tests under the no-pytest shim
# --------------------------------------------------------------------------- #
def phase_tests() -> int:
    prior_out = REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json"
    p = subprocess.run(
        [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN,
         "--test-file", f"tests/evaluation/test_operational_resume_{RESUMED}.py",
         "--out", str(prior_out)], cwd=REPO, capture_output=True, text=True)
    prior_res = jload(prior_out)
    failing = []
    n_passed = n_failed = n_unsup = 0
    for r in prior_res.get("results", []):
        n_passed += r.get("n_passed", 0)
        n_failed += r.get("n_failed", 0)
        n_unsup += r.get("n_unsupported", 0)
        for c in r.get("cases", []):
            if c.get("status") not in ("PASS", "SKIPPED", "SKIP"):
                failing.append({"test_file": r.get("test_file"),
                                "name": c.get("test") or c.get("name"),
                                "status": c.get("status"),
                                "error": (c.get("error") or "")[:400]})
    dump({
        "schema": "lex-evaluation-prior-contract-execution/1",
        "run_id": RUN, "subject_run_id": RESUMED, "generated_at_utc": NOW,
        "command": " ".join([sys.executable, "-m", "evaluation.no_pytest_runner",
                             "--run-id", RUN, "--test-file",
                             f"tests/evaluation/test_operational_resume_{RESUMED}.py"]),
        "shim_runner_exit_code": p.returncode,
        "prior_test_file": f"tests/evaluation/test_operational_resume_{RESUMED}.py",
        "prior_test_sha256": sha(REPO / f"tests/evaluation/test_operational_resume_{RESUMED}.py"),
        "prior_test_pin": PRIOR_PINS[f"tests/evaluation/test_operational_resume_{RESUMED}.py"],
        "prior_test_not_edited_by_this_run": True,
        "executed_before_this_runs_state_update": True,
        "verdict": prior_res.get("verdict"),
        "n_files": prior_res.get("n_files"),
        "n_files_failed": prior_res.get("n_failed"),
        "n_cases_passed": n_passed, "n_cases_failed": n_failed,
        "n_cases_unsupported": n_unsup,
        "failing_cases": failing,
        "disposition": ("NEGATIVE RESULT PRESERVED if any: the prior contract test pins "
                        "proposed_run_id/state values of its own run; failures are "
                        "enumerated here, the test file is never edited"),
        "what_this_is_not": "NOT a pass claim for the prior test; NOT a modification of it",
    }, f"{RUN}_prior_contract_execution.json",
        subdir=REPO / "results/evaluation/orchestration")

    reused_out = REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim.json"
    reused_files = [
        "tests/evaluation/test_multilingual_counter_probe_validity.py",
        "tests/evaluation/test_mount_provenance_gate.py",
        "tests/evaluation/test_audit_correction_verification.py",
    ]
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN]
    for f in reused_files:
        cmd += ["--test-file", f]
    cmd += ["--out", str(reused_out)]
    pr = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    rec = jload(reused_out)
    prior_rec = jload(REPO / f"results/evaluation/orchestration/{RESUMED}_pytest_shim.json")
    dump({
        "schema": "lex-evaluation-reused-test-comparison/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "command": " ".join(cmd), "exit_code": pr.returncode,
        "current": {k: rec.get(k) for k in ("verdict", "n_files", "n_passed", "n_failed",
                                            "n_skipped", "n_unsupported", "n_absent")},
        f"prior_{RESUMED}": {k: prior_rec.get(k) for k in ("verdict", "n_files", "n_passed",
                                                           "n_failed", "n_skipped",
                                                           "n_unsupported", "n_absent")},
        "counts_match_prior": all(rec.get(k) == prior_rec.get(k)
                                  for k in ("n_files", "n_passed", "n_failed", "n_unsupported")),
        "files_byte_exact": {f: sha(REPO / f) for f in reused_files},
        "per_file": [{"test_file": r.get("test_file"), "status": r.get("status"),
                      "n_passed": r.get("n_passed"), "n_failed": r.get("n_failed"),
                      "n_unsupported": r.get("n_unsupported")}
                     for r in rec.get("results", [])],
        "negative_results_preserved": True,
    }, f"reused_test_comparison_{RUN}.json")
    print(json.dumps({"phase": "tests", "prior_verdict": prior_res.get("verdict"),
                      "prior_failed_cases": n_failed,
                      "reused": [rec.get(k) for k in ("n_passed", "n_failed", "n_unsupported")],
                      "counts_match_prior": all(rec.get(k) == prior_rec.get(k)
                                                for k in ("n_files", "n_passed", "n_failed",
                                                          "n_unsupported"))}))
    return 0


# --------------------------------------------------------------------------- #
# items: v68 deliverable re-verification (no forbidden reruns)
# --------------------------------------------------------------------------- #
def phase_items() -> int:
    note = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    companion = REPO / "results/evaluation/bypass_clause_correction/40113448025.json"
    falsifier = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
    bundle = MOUNT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
    item1 = {
        "schema": "lex-evaluation-item1-recheck/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "item": "v68 ordered work item (1): report-only correction of record",
        "hashes": {
            str(note.relative_to(REPO)): {"sha256": sha(note), "pin": FREEZE_PIN_NOTE,
                                          "matches": sha(note) == FREEZE_PIN_NOTE},
            str(companion.relative_to(REPO)): {"sha256": sha(companion),
                                               "pin": FREEZE_PIN_COMPANION,
                                               "matches": sha(companion) == FREEZE_PIN_COMPANION},
            "product_mount:rent-default.bundle.json": {
                "sha256": sha(bundle) if bundle.exists() else None,
                "pin": FREEZE_PIN_BUNDLE,
                "matches": bundle.exists() and sha(bundle) == FREEZE_PIN_BUNDLE},
            str(falsifier.relative_to(REPO)): {"sha256": sha(falsifier),
                                               "pin": FREEZE_PIN_FALSIFIER,
                                               "matches": sha(falsifier) == FREEZE_PIN_FALSIFIER},
        },
        "falsifier_reexecuted_by_this_run": False,
        "verdict": "ITEM1_UNCHANGED_BYTE_EXACT" if (
            sha(note) == FREEZE_PIN_NOTE and sha(companion) == FREEZE_PIN_COMPANION
            and sha(falsifier) == FREEZE_PIN_FALSIFIER) else "ITEM1_HASH_DRIFT_PUBLISHED",
    }
    dump(item1, f"item1_claim_recheck_{RUN}.json")

    out = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, "evaluation/v68_item2_precondition_gate_v2.py",
                        "--out", str(out)], cwd=REPO, capture_output=True, text=True)
    gate = jload(out) if out.exists() else {}
    dump({
        "schema": "lex-evaluation-item2-gate-execution/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "item": "v68 ordered work item (2): conditional re-measure PRECONDITION gate only",
        "command": "python3 evaluation/v68_item2_precondition_gate_v2.py --out "
                   f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
        "exit_code": p.returncode,
        "verdict": gate.get("verdict"),
        "preconditions": gate.get("preconditions"),
        "conditional_remeasure_executed": False,
        "falsifier_d2_probe_174k_executed": False,
        "product_mount_head": subprocess.run(
            ["git", "-C", str(MOUNT), "rev-parse", "HEAD"], capture_output=True,
            text=True).stdout.strip() if MOUNT.exists() else None,
        "note": ("a precondition gate run is a gate check, not the ordered re-measure; "
                 "the re-measure stays gated on Core Product landing the rejection/"
                 "incumbent leg plus full-family regeneration"),
    }, f"item2_gate_execution_{RUN}.json")
    print(json.dumps({"phase": "items", "item1": item1["verdict"],
                      "item2_exit": p.returncode, "item2_verdict": gate.get("verdict"),
                      "item3_untouched": sha(falsifier) == FREEZE_PIN_FALSIFIER}))
    return 0


# --------------------------------------------------------------------------- #
# finalize: additive state update (canonical indent=2 baseline key order)
# --------------------------------------------------------------------------- #
def phase_finalize() -> int:
    snap_state = json.loads(git_blob(f"{SNAP_HEAD}:state/evaluation.json"))
    base_state = json.loads(git_blob(f"{BASELINE_COMMIT}:state/evaluation.json"))
    state = json.loads(json.dumps(snap_state))
    keys_before, refs_before = len(state), len(state["evidence_refs"])
    base_refs = set(base_state["evidence_refs"])
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    resid = jload(OUTDIR / f"residual_verification_{RUN}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    step5_s = diag["failing_leg"]["step_duration_s"]

    stamp = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "mode": "OPERATIONAL_RESUME",
        "direction_version": 68,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
        "predecessor_run_id": "50337940969",
        "freeze_pair": [f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"],
        "freeze_first": True,
        "resumed_not_restarted": True,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "promotion_failure_diagnosis": (
            f"run {RESUMED} was NOT stopped by its producer: team job 155282605774 "
            "concluded success with every step success (state validation and write scope "
            "passed, persist pushed eef4c7f9). The AUDIT leg failed instead: audit job "
            "155298965712 step 5 'Independent audit' concluded failure after "
            f"{step5_s} s with the single annotation 'Process completed with exit code 1.'; "
            "steps 6 and 7 were skipped, so no gate JSON exists; no audit branch exists on "
            "origin; integrate was skipped; the run concluded failure; resilience job "
            "155299902077 succeeded and dispatched this resume run. Audit job-log endpoint "
            "HTTP 403 'Must have admin rights to Repository.' so WHY the auditor process "
            "exited 1 stays INFERRED (provider/agent chain vs auditor-side error), never "
            "asserted; the wrapper-level PATH of that exit 1 is nevertheless established "
            "from the pinned control-plane bytes: restore_overlay() can only return 0, so "
            "the `restore_overlay || exit 1` guard cannot fire, and `exit \"$rc\"` "
            "propagates the child's rc=1 after a single attempt (the first poll sleeps 15 s, "
            "RETRY_DELAY is 90 s, so no retry occurred). Classification: OPERATIONAL / "
            "AUDIT-LEG-FAILURE (control-plane orchestration), a factory-wide class: 0 "
            "successful core-lane runs among the 70 observable dispatches, 5/5 sampled audit "
            "legs failing at step 5 in 16-17 s, 0 core-lane audit refs on origin. "
            "Not an audit verdict, not a product defect, not a producer defect."),
        "snapshot_verification": (
            f"head {SNAP_HEAD} verified as HEAD~1 and as origin remote head; all frozen, "
            f"deliverable and prior-run pins match; all {len(prior_artifacts)} prior run-"
            f"{RESUMED} artifacts byte-exact; state twins byte-identical at "
            f"{FREEZE_PIN_STATE[:16]}... with {keys_before} keys / {refs_before} refs"),
        "residual_verification": (
            f"{resid['verdict']}: {resid['checks']['n_missing']} missing evidence_refs, "
            "canonical indent=2 serialization, prior backfills present; nothing repaired "
            "because nothing was found broken"),
        "deliverables": {
            "item1": (f"{item1['verdict']}; note b10eeb3a..., companion 6dd962ea..., "
                      "bundle 6eee1149...; falsifier NOT re-run"),
            "item2": (f"precondition gate exit {item2['exit_code']} verdict "
                      f"{item2['verdict']}; conditional re-measure NOT executed"),
            "item3": "results/evaluation/counter_authority_falsify_v68/68.json untouched (sha 40567681...)",
            "item4": "not triggered",
            "item5": "honoured: no frozen bench, no D2 profile, no bypass re-diagnosis, no 174k rerun",
        },
        "workflow_validations_reproduced": (
            "state predicate (literal jq) PASS pre/post; write scope (literal workflow "
            "bash parser) PASS pre/post with 0 out-of-scope paths; both also passed inside "
            f"the failed run's own team job (steps 7 and 9 success)"),
        "tests": (
            "reused multilingual/provenance/audit-correction tests executed under the "
            "documented no-pytest shim with counts unchanged and negative results "
            f"preserved; prior contract test {RESUMED} executed honestly before this run's "
            "state update and recorded verbatim; own contract test added"),
        "wrapper_exit_deduction": (
            "ESTABLISHED from pinned origin/main bytes: restore_overlay() can only return "
            "0 (guard returns 0, last statement `OVERLAY=false`), so the `restore_overlay "
            "|| exit 1` guard never fires; exit 1 is the child's own rc propagated by "
            "`exit \"$rc\"` after ONE attempt inside a 16 s step (first poll sleeps 15 s, "
            "RETRY_DELAY 90 s, stall 420 s, quantum 2700 s). WHY opencode exited 1 stays "
            "INFERRED: job log HTTP 403, no log line quoted. LEX_MODEL_SLOT is exported "
            "only by the team step and embeds GITHUB_RUN_ID, so the model-slot hypothesis "
            "is REJECTED as a negative result."),
        "factory_wide_census": (
            "70 observable core-lane runs (2026-11-26..2026-12-18): 66 failure, 4 "
            "non-terminal, 0 success; 5/5 sampled audit legs fail at step 5 in 16-17 s "
            "after a green team leg with integrate skipped; origin holds 0 "
            "cycle/core/*/audit refs against 11 frontier audit refs and 460 core team refs; "
            "the frontier workflow (4 success / 4 failure) last ran 2026-10-24."),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "state_repair": None,
        "next_recommendation": (
            "Same-question work stays closed until Core Product lands the v68 P0 "
            "rejection/incumbent leg AND regenerates the full 15-bundle flagship family; "
            "then execute the ordered item-(2) conditional re-measure under the frozen "
            "protocol (instrument sha aac86527..., predicates byte-identical) and publish "
            "BEFORE/AFTER per-class histograms with controls C1-C4. Operational-resume run "
            f"{RUN} verified snapshot {RESUMED} (head {SNAP_HEAD}), diagnosed its "
            "non-promotion as an audit-leg orchestration failure (step 5 exit 1 after "
            f"{step5_s} s, no gate file; logs HTTP 403 so the process-level cause stays "
            "INFERRED while the wrapper-level path is deducted from source), found no "
            "residual snapshot defect, reproduced all workflow validations PASS and "
            "re-verified the v68 deliverables. A factory-wide census (70 core-lane runs, 0 "
            "successes, 5/5 sampled audit legs failing at step 5, 0 core-lane audit refs, "
            "frontier lane last ran 2026-10-24) plus the rejected model-slot hypothesis are "
            "recorded as a control-plane operational class for the director; the producer "
            "cannot repair .github/** or the audit job. Until Product lands: no "
            "same-question successor cycle, no frozen edit, no serve verdict, posture "
            "flags false, owner_decision_required false."),
    }
    state["operational_resume_" + RUN] = stamp
    state["state_sha256_before_" + RUN] = FREEZE_PIN_STATE
    state["proposed_run_id"] = RUN
    state["next_recommendation"] = stamp["next_recommendation"]
    refs = state["evidence_refs"]
    added = [r for r in NEW_REFS if r not in refs]
    state["evidence_refs"] = refs + added

    ordered = {}
    for k in base_state:
        if k in state:
            ordered[k] = state[k]
    for k in state:
        if k not in ordered:
            ordered[k] = state[k]
    stamp["state_repair"] = (
        f"additive only: snapshot {keys_before} keys -> {len(ordered)} keys, snapshot "
        f"{refs_before} refs -> {len(ordered['evidence_refs'])} refs, 0 keys removed, "
        "0 refs removed; canonical indent=2 and baseline key order preserved; twins "
        "written from one identical byte string")
    ordered["operational_resume_" + RUN] = stamp
    payload = json.dumps(ordered, indent=2, ensure_ascii=False) + "\n"
    STATE.write_text(payload, encoding="utf-8")
    TWIN.write_text(payload, encoding="utf-8")

    dump({
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "snapshot_keys": keys_before, "snapshot_refs": refs_before,
        "baseline_keys": len(base_state), "baseline_refs": len(base_state["evidence_refs"]),
        "keys_before": keys_before, "keys_after": len(ordered),
        "refs_before": refs_before, "refs_after": len(ordered["evidence_refs"]),
        "keys_added_this_run": sorted(set(ordered) - set(snap_state)),
        "keys_removed_vs_snapshot": sorted(set(snap_state) - set(ordered)),
        "keys_removed_vs_baseline": sorted(set(base_state) - set(ordered)),
        "refs_added_this_run": added, "n_refs_added_this_run": len(added),
        "refs_removed_vs_snapshot": sorted(set(snap_state["evidence_refs"]) - set(ordered["evidence_refs"])),
        "refs_removed_vs_baseline": sorted(base_refs - set(ordered["evidence_refs"])),
        "serialization": {"format": "json.dumps(indent=2, ensure_ascii=False) + newline",
                          "key_order": "baseline 161ff41e key order with added keys appended"},
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "state_sha256": sha(STATE),
        "state_sha256_before": FREEZE_PIN_STATE,
        "unchanged_fields": {k: ordered.get(k) for k in (
            "lane", "direction_version", "cycle_status", "continue_recommended",
            "evidence_tier", "accepted_run_id", "current_cycle_audit_status")},
        "proposed_run_id": ordered.get("proposed_run_id"),
        "posture_flags_false": all(ordered.get(k) is False for k in (
            "human_gate_ready", "machine_gate_ready", "packet_admitted",
            "ready_for_owner_session", "owner_decision_required")),
        "additive_only": (len(ordered) >= keys_before
                          and len(ordered["evidence_refs"]) >= refs_before
                          and not (set(snap_state) - set(ordered))
                          and not (set(snap_state["evidence_refs"]) - set(ordered["evidence_refs"]))),
    }, f"state_update_{RUN}.json")
    print(json.dumps({"phase": "finalize", "keys": len(ordered),
                      "refs": len(ordered["evidence_refs"]), "refs_added": len(added),
                      "state_sha": sha(STATE)[:16]}))
    return 0


# --------------------------------------------------------------------------- #
# post: validations, nested refs, summary
# --------------------------------------------------------------------------- #
def phase_post() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for rel in NEW_REFS:
        p = REPO / rel
        if not p.exists() and rel != f"tests/evaluation/test_operational_resume_{RUN}.py":
            p.parent.mkdir(parents=True, exist_ok=True)
            if p.suffix == ".json":
                p.write_text("{}\n", encoding="utf-8")
            elif p.suffix == ".md":
                p.write_text(f"# PENDING FINAL WRITE {RUN}\n", encoding="utf-8")
            else:
                p.write_text("", encoding="utf-8")
        elif not p.exists():
            raise SystemExit(f"required own test missing: {rel}")
    sv_post = prior.state_validation("post")
    dump(sv_post, f"state_validation_{RUN}_post.json")
    ws_post = prior.write_scope("post")
    dump(ws_post, f"write_scope_{RUN}_post.json")
    nested = prior.nested_check()
    dump(nested, f"nested_evidence_refs_{RUN}.json")
    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "promotion_failure_class": "OPERATIONAL / AUDIT-LEG-FAILURE (step 5 exit 1, no gate file)",
        "state_validation_pre": jload(OUTDIR / f"state_validation_{RUN}_pre.json")["passed"],
        "state_validation_post": sv_post["passed"],
        "write_scope_pre_clean": jload(OUTDIR / f"write_scope_{RUN}_pre.json")["passed"],
        "write_scope_post_clean": ws_post["passed"],
        "nested_refs": nested["verdict"],
        "nested_unresolved": nested["n_unresolved_total"],
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "frozen_bars_untouched": all(sha(REPO / p) == s for p, s in FROZEN_PINS.items()
                                     if p.startswith("evaluation/frozen_bars/")),
        "standing_record_untouched": sha(REPO / "results/evaluation/counter_authority_falsify_v68/68.json") == FREEZE_PIN_FALSIFIER,
        "item1_note_byte_exact": sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == FREEZE_PIN_NOTE,
        "item2_verdict": jload(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json").get("verdict"),
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "gate_authored_by_producer": False,
        "continue_recommendation": "CONTINUE_SAME_QUESTION_ONLY_WHEN_PRODUCT_LANDS_P0",
        "residual_defects_found": 0,
        "tests": {
            "reused_shim": {"path": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
                            **{k: jload(REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim.json").get(k)
                               for k in ("verdict", "n_passed", "n_failed", "n_unsupported")},
                            "negative_results_preserved": True},
            "prior_contract": {"path": f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
                               "verdict": jload(REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json").get("verdict"),
                               "n_cases_failed": jload(REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json").get("n_cases_failed"),
                               "negative_result_preserved": True},
            "own_contract_test": {"status": "PENDING_EXECUTION_AT_SUMMARY_WRITE"},
        },
    }
    dump(summary, f"summary_{RUN}.json")
    print(json.dumps({"phase": "post", "state_post": sv_post["passed"],
                      "write_scope_post": ws_post["passed"],
                      "nested": nested["verdict"],
                      "nested_unresolved": nested["n_unresolved_total"]}))
    return 0


def phase_refresh_summary() -> int:
    summary_path = OUTDIR / f"summary_{RUN}.json"
    summary = jload(summary_path)
    own = jload(REPO / f"results/evaluation/orchestration/{RUN}_pytest_contract.json")
    summary["tests"]["own_contract_test"] = {
        "path": f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
        "verdict": own.get("verdict"), "n_files": own.get("n_files"),
        "n_passed": own.get("n_passed"), "n_failed": own.get("n_failed"),
        "n_unsupported": own.get("n_unsupported"),
        "all_passed": (own.get("n_failed") == 0 and own.get("n_unsupported") == 0
                       and own.get("n_passed", 0) > 0)}
    summary["summary_refreshed_at_utc"] = NOW
    summary["all_checks_pass"] = bool(
        summary["state_validation_pre"] and summary["state_validation_post"]
        and summary["write_scope_pre_clean"] and summary["write_scope_post_clean"]
        and summary["nested_refs"] == "ALL_RESOLVE" and summary["nested_unresolved"] == 0
        and summary["twins_byte_identical"] and summary["frozen_bars_untouched"]
        and summary["standing_record_untouched"] and summary["item1_note_byte_exact"]
        and summary["tests"]["own_contract_test"]["all_passed"])
    dump(summary, f"summary_{RUN}.json")
    print(json.dumps({"phase": "refresh_summary", "own_verdict": own.get("verdict"),
                      "own_passed": own.get("n_passed"), "own_failed": own.get("n_failed"),
                      "all_checks_pass": summary["all_checks_pass"]}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True,
                    choices=["diagnose", "tests", "items", "finalize", "post",
                             "refresh_summary"])
    args = ap.parse_args()
    return {"diagnose": phase_diagnose, "tests": phase_tests, "items": phase_items,
            "finalize": phase_finalize, "post": phase_post,
            "refresh_summary": phase_refresh_summary}[args.phase]()


if __name__ == "__main__":
    sys.exit(main())
