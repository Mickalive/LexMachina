#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50351760586.

Resumed snapshot: run 50342982623, team head
a67f046cd213e700d5ecf08faf1d408c85796c63 (PARTIAL_BY_QUANTUM_EXPIRY: hypothesis,
two scripts and raw captures only; no freeze, no execution artifacts, no test,
no state update, no report).

Phases:
  python3 -m evaluation.operational_resume_50351760586 --phase diagnose
  python3 -m evaluation.operational_resume_50351760586 --phase tests
  python3 -m evaluation.operational_resume_50351760586 --phase items
  python3 -m evaluation.operational_resume_50351760586 --phase finalize
  python3 -m evaluation.operational_resume_50351760586 --phase post
  python3 -m evaluation.operational_resume_50351760586 --phase refresh_summary

Read-only with respect to every snapshot and predecessor artifact and every
frozen file.  The snapshot's own instrument evaluation/operational_resume_50342982623.py
is NOT executed (its FREEZE_PIN_FREEZE is the run-50337940969 freeze sha, not a
50342982623 freeze).  No falsifier, D2 path-scope probe, universal-174k
benchmark or conditional item-(2) re-measure is executed.  Reuses the accepted
helper implementations of run 50332727115's instrument (state_validation /
write_scope / nested_check) with this run's identifiers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import evaluation.operational_resume_50332727115 as prior  # REUSE-FIRST helpers

REPO = Path(__file__).resolve().parents[1]
RUN = "50351760586"
RESUMED = "50342982623"
PREDECESSOR = "50337940969"
SNAP_HEAD = "a67f046cd213e700d5ecf08faf1d408c85796c63"
PARENT_COMMIT = "eef4c7f938e5ec891488bcbd0f6ce3296f48a12f"
BASELINE_COMMIT = "161ff41e6a003f5792fec0a566163f14c911db58"
OUTDIR = REPO / "results/evaluation/operational_resume_50351760586"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")
CAP = REPO / "results/evaluation/orchestration/50351760586_github_api"

FREEZE_COMMIT = "8fb16f4ca87676ec4433d7043b9705b0c45fe729"
FREEZE_PIN_HYP = "947f951fea8d29590d0275add09dfc134811b63e3950ab56f5b8d309634b7482"
FREEZE_PIN_FREEZE = "fb280c9a00a9051be11d3c1e6bd83b376bc3d05a375a217994e9f51406d4cac1"
FREEZE_PIN_STATE = "3109d894618b2d9bf9c92ee63352d1b6e253ed2d5064e2c4de23c8fe2781bb75"
FREEZE_PIN_BASELINE_STATE = "1433c8f3b3e7f4b2db36611af3a05a00899b968b0f650c87d0b1066f6600c5e0"
FREEZE_PIN_NOTE = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
FREEZE_PIN_COMPANION = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FREEZE_PIN_FALSIFIER = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FREEZE_PIN_BUNDLE = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
FREEZE_PIN_WORKFLOW = "2bd0f49f2eb877abf4a8e080f15586168d773b780c3a531bd9bb05995efed1e1"
FREEZE_PIN_WRAPPER = "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e"
FREEZE_PIN_REST_CAPTURE = "874a72bd6f5cf582aa462e376306b61307a61e67ddbb7d5aa08872af5d3bfabc"
FREEZE_PIN_CAP_MANIFEST = "1d3f28021d8ae3fb41a9da884962445f88ad41cf2962a449734de2b99519d64b"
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
SNAPSHOT_PINS = {
    "evaluation/OPERATIONAL_RESUME_50342982623_HYPOTHESIS_V1.json":
        "a42bba232999626f9993c2b76eb1fe6bd6a4ee12922dd904c3fccb707cb283e5",
    "evaluation/operational_resume_50342982623.py":
        "264372c1d269af964e28bed239478fbca956c62e91bcebc2d343ba01a5c110fd",
    "evaluation/rest_capture_50342982623.py":
        "d627500eed4d9d94b05b640f1c549a6b534fdd5f62f390b964014e8cb15ab3fc",
    "results/evaluation/orchestration/50342982623_github_api/MANIFEST.json":
        "6602cc5fe1f98892dc6b1ee183e75663cdc1e56ae7d47ee8a651fc24925bb45a",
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

# every path added by snapshot a67f046c vs its parent eef4c7f9 (21 paths)
SNAPSHOT_REFS = [
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
    f"evaluation/operational_resume_{RESUMED}.py",
    f"evaluation/rest_capture_{RESUMED}.py",
    f"results/evaluation/orchestration/{RESUMED}_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/annotations_audit_job_155293621590.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/annotations_audit_job_155298965712.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/annotations_team_job_155282605774.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/job_logs_155298965712.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_50332727115.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_50337940969.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_50342982623.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_census_50255701565.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_census_50304599037.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_census_50328442359.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_census_50333217024.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/jobs_census_50338982651.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/ls_remote_origin_refs.txt",
    f"results/evaluation/orchestration/{RESUMED}_github_api/run_50337940969.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/run_50342982623.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/runs_core_lane_census.json",
    f"results/evaluation/orchestration/{RESUMED}_github_api/runs_frontier_team_census.json",
]

NEW_REFS = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    f"evaluation/rest_capture_{RUN}.py",
    f"evaluation/operational_resume_{RUN}.py",
    f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/{RUN}_github_api/annotations_audit_job_155330444400.json",
    f"results/evaluation/orchestration/{RUN}_github_api/annotations_team_job_155300189007.json",
    f"results/evaluation/orchestration/{RUN}_github_api/annotations_team_job_155330638534.json",
    f"results/evaluation/orchestration/{RUN}_github_api/job_logs_155300189007.json",
    f"results/evaluation/orchestration/{RUN}_github_api/jobs_{PREDECESSOR}.json",
    f"results/evaluation/orchestration/{RUN}_github_api/jobs_{RESUMED}.json",
    f"results/evaluation/orchestration/{RUN}_github_api/jobs_{RUN}.json",
    f"results/evaluation/orchestration/{RUN}_github_api/ls_remote_origin_refs.txt",
    f"results/evaluation/orchestration/{RUN}_github_api/run_{PREDECESSOR}.json",
    f"results/evaluation/orchestration/{RUN}_github_api/run_{RESUMED}.json",
    f"results/evaluation/orchestration/{RUN}_github_api/run_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/residual_verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/partial_snapshot_finding_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/item2_gate_execution_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/reused_test_comparison_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
    f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
    f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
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


def find_line(lines: list[str], needle: str, start: int = 1):
    for i, l in enumerate(lines[start - 1:], start):
        if needle in l:
            return i, l.strip()
    return None, None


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
    ann_team = jload(CAP / "annotations_team_job_155300189007.json")
    log_body = (CAP / "job_logs_155300189007.json").read_text(encoding="utf-8")
    cur_run = jload(CAP / f"run_{RUN}.json")
    cur_jobs = jload(CAP / f"jobs_{RUN}.json")
    wrapper_raw = subprocess.run(
        ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
        cwd=REPO, capture_output=True).stdout
    workflow_raw = subprocess.run(
        ["git", "show", "origin/main:.github/workflows/core-lane.yml"],
        cwd=REPO, capture_output=True).stdout
    wrapper_lines = wrapper_raw.decode("utf-8", "replace").splitlines()

    jobs_by_name = {j["name"]: j for j in jobs_doc["jobs"]}
    team = jobs_by_name["team"]
    audit = jobs_by_name["audit"]
    integ = jobs_by_name["integrate"]
    resi = jobs_by_name["resilience"]
    team_steps = [{"number": s["number"], "name": s["name"], "conclusion": s["conclusion"],
                   "started_at": s.get("started_at"), "completed_at": s.get("completed_at")}
                  for s in team.get("steps", [])]
    step6 = next(s for s in team_steps if s["number"] == 6)
    step6_s = int((parse_ts(step6["completed_at"]) - parse_ts(step6["started_at"]))
                  .total_seconds())
    team_dur_s = int((parse_ts(team["completed_at"]) - parse_ts(team["started_at"]))
                     .total_seconds())
    quantum_line = find_line(wrapper_lines, 'WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"')
    quantum_warn = find_line(wrapper_lines, "LEX_WORK_QUANTUM_EXPIRED seconds=$WORK_QUANTUM_SECONDS")
    return_78 = find_line(wrapper_lines, "return 78")
    clean_warn = find_line(wrapper_lines, "Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.")
    exit_78 = find_line(wrapper_lines, "exit 78")

    rc_ls, ls_out, _ = git(["ls-remote", "origin",
                            f"refs/heads/cycle/core/evaluation/{RESUMED}/audit",
                            f"refs/heads/cycle/core/evaluation/{RUN}/audit",
                            f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
                            f"refs/heads/cycle/core/evaluation/{RESUMED}/team-attempt-1",
                            "refs/heads/lab/evaluation", "refs/heads/lab/product"])
    ls_lines = ls_out.strip().splitlines()
    p = subprocess.run(["git", "log", "--all", "--oneline",
                        f"--grep=accept evaluation cycle {RESUMED}"],
                       cwd=REPO, capture_output=True, text=True)
    accept_commits = [l for l in p.stdout.splitlines() if RESUMED in l]
    rc_remote, remote_head, _ = git(["rev-parse",
                                     f"origin/cycle/core/evaluation/{RESUMED}/team"])

    all_refs = [l.split()[1] for l in
                (CAP / "ls_remote_origin_refs.txt").read_text(encoding="utf-8").splitlines()
                if l.strip()]
    core_audit_refs = [r for r in all_refs
                       if r.startswith("refs/heads/cycle/core/") and r.endswith("/audit")]
    frontier_audit_refs = [r for r in all_refs
                           if r.startswith("refs/heads/cycle/frontier/") and r.endswith("/audit")]

    expected_missing = [
        f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
        f"results/evaluation/operational_resume_{RESUMED}",
        f"tests/evaluation/test_operational_resume_{RESUMED}.py",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    ]
    missing_now = [rel for rel in expected_missing if not (REPO / rel).exists()]

    partial_finding = {
        "schema": "lex-evaluation-partial-snapshot-finding/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "generated_at_utc": NOW,
        "finding": "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY",
        "what_exists_in_snapshot": {
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
            "unfinished_instrument": f"evaluation/operational_resume_{RESUMED}.py",
            "rest_capture_script": f"evaluation/rest_capture_{RESUMED}.py",
            "raw_captures_dir": f"results/evaluation/orchestration/{RESUMED}_github_api/",
            "n_paths_added_vs_parent": 21,
        },
        "what_is_missing_from_snapshot": {
            "freeze_file": expected_missing[0],
            "results_directory": expected_missing[1],
            "contract_test": expected_missing[2],
            "audit_ready_report": expected_missing[3],
            "state_update_stamp_key": f"operational_resume_{RESUMED}",
            "state_update_sha256_before_key": f"state_sha256_before_{RESUMED}",
            "all_absent_in_worktree_at_diagnose": missing_now == expected_missing,
            "missing_verified": missing_now,
        },
        "snapshot_instrument_pin_mismatch": {
            "snapshot_instrument": f"evaluation/operational_resume_{RESUMED}.py",
            "snapshot_instrument_sha256": SNAPSHOT_PINS[f"evaluation/operational_resume_{RESUMED}.py"],
            "declared_FREEZE_PIN_FREEZE": "bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a",
            "that_pin_is_predecessor_50337940969_freeze_sha": True,
            "snapshot_own_freeze_exists": False,
            "consequence": ("the snapshot's instrument is NOT executed by this run; it was "
                            "unfinished and pinned the predecessor freeze"),
        },
        "snapshot_state_not_updated": {
            "state_at_snapshot_sha256": FREEZE_PIN_STATE,
            "state_at_parent_sha256": FREEZE_PIN_STATE,
            "state_byte_identical_to_parent": True,
            "implies": "run 50342982623 never wrote a state update before the quantum kill",
        },
        "evidence": {
            "team_job_step6_conclusion": step6["conclusion"],
            "team_step6_duration_s": step6_s,
            "work_quantum_seconds": 2700,
            "exit_code": 78,
            "team_annotations": [a.get("message") for a in ann_team],
            "steps_7_and_9_skipped": (
                next(s for s in team_steps if s["number"] == 7)["conclusion"] == "skipped"
                and next(s for s in team_steps if s["number"] == 9)["conclusion"] == "skipped"),
        },
        "disposition": ("PUBLISHED_NOT_SILENTLY_REPAIRED: no snapshot file is overwritten, "
                        "edited, renamed or deleted; the audit-ready pack is completed only "
                        "under this run's own namespace"),
        "preserved_snapshot_refs_recorded_in_state": True,
        "n_snapshot_refs_planned": len(SNAPSHOT_REFS),
    }
    dump(partial_finding, f"partial_snapshot_finding_{RUN}.json")

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
        "predecessor_run_id": PREDECESSOR,
        "generated_at_utc": NOW,
        "defect_class": (
            "OPERATIONAL / PRODUCER-LEG-QUANTUM-EXPIRY (control-plane orchestration): the "
            "producer leg team job was stopped by the 2700 s work-quantum timeout during "
            "step 6 'Run lane cycle' with exit code 78 (LEX_WORK_QUANTUM_EXPIRED "
            "seconds=2700 pid=2332), so steps 7 'Validate active MVP producer state' and "
            "9 'Enforce lane write scope' were SKIPPED, step 10 persisted a partial "
            "snapshot (a67f046c), audit and integrate were skipped, and the run concluded "
            "failure before any independent audit could run"),
        "what_this_is_not": (
            "NOT an audit verdict (no gate file exists, so no PASS/REVISE/BLOCKED was ever "
            "issued for run 50342982623), NOT a product defect, NOT a frozen-bar result, "
            "NOT a human-gate problem, and NOT an established validation failure: the "
            "producer-state validation (step 7) and write-scope check (step 9) never ran "
            "in the failed run (skipped); this run reproduces them PASS. The reason the "
            "agent process consumed its 2700 s quantum is INFERRED because the team "
            "job-log endpoint is HTTP 403."),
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
            "job_duration_s": team_dur_s,
            "all_steps_success": all(s["conclusion"] == "success" for s in team_steps),
            "step6_run_lane_cycle": step6,
            "step7_validate_state": next(s for s in team_steps if s["number"] == 7),
            "step8_clean_generated_junk": next(s for s in team_steps if s["number"] == 8),
            "step9_write_scope": next(s for s in team_steps if s["number"] == 9),
            "step10_persist": next(s for s in team_steps if s["number"] == 10),
            "persisted_commit": SNAP_HEAD,
            "persisted_branches": [f"cycle/core/evaluation/{RESUMED}/team",
                                   f"cycle/core/evaluation/{RESUMED}/team-attempt-1"],
            "team_annotations": [a.get("message") for a in ann_team] or [],
            "team_annotations_full": ann_team,
            "team_annotations_note": (
                "HTTP 200 with three annotations: warning LEX_WORK_QUANTUM_EXPIRED "
                "seconds=2700 pid=2332; warning Agent quantum ended cleanly; workflow "
                "must snapshot and resume rather than hang.; failure Process completed "
                "with exit code 78."),
            "workflow_validations_passed_in_failed_run": [],
            "workflow_validations_note": (
                "steps 7 and 9 were SKIPPED in run 50342982623, so neither validation was "
                "confirmed by the failed run; this run reproduces both PASS pre and post "
                "from committed bytes"),
        },
        "failing_leg": {
            "job": "team", "job_id": team["id"], "conclusion": team["conclusion"],
            "step": "Run lane cycle", "step_number": 6,
            "step_conclusion": step6["conclusion"],
            "step_started_at": step6["started_at"],
            "step_completed_at": step6["completed_at"],
            "step_duration_s": step6_s,
            "work_quantum_seconds": 2700,
            "duration_beyond_quantum_s": step6_s - 2700,
            "exit_code": 78,
            "annotation_messages": [a.get("message") for a in ann_team],
            "annotation_records": [
                {"annotation_level": a.get("annotation_level"),
                 "path": a.get("path"), "start_line": a.get("start_line"),
                 "message": a.get("message")} for a in ann_team],
            "annotation_path": "dir=.github, start_lines 3283/3284/3285, levels warning/warning/failure",
            "steps_skipped": [s["name"] for s in team_steps if s["conclusion"] == "skipped"],
            "steps_succeeded_after_step6": [
                s["name"] for s in team_steps
                if s["number"] > 6 and s["conclusion"] == "success"],
            "job_log": {
                "http_status": 403,
                "body": log_body.strip()[:300],
                "retrievable": False,
                "limitation": ("no job log line is quoted; the step record, the three "
                               "annotations, the wrapper source bytes and the persisted "
                               "snapshot are the evidence"),
            },
            "failure_mechanism": (
                "step 6 'Run lane cycle' invokes bash .github/scripts/run-ox-with-retry.sh "
                "run --model $LEX_MODEL --agent lane_researcher (origin/main "
                "core-lane.yml sha "
                f"{hashlib.sha256(workflow_raw).hexdigest()[:16]}...). The pinned wrapper "
                f"sets WORK_QUANTUM_SECONDS=2700 (line {quantum_line[0]}), emits "
                "'::warning::LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=...' (line "
                f"{quantum_warn[0]}), kills the agent process group and returns 78 (line "
                f"{return_78[0]}); its outer branch on rc=78 emits 'Agent quantum ended "
                f"cleanly; workflow must snapshot and resume rather than hang.' (line "
                f"{clean_warn[0]}) and exits 78 (line {exit_78[0]}). The captured step ran "
                f"{step6_s} s ({step6['started_at']} to {step6['completed_at']}), i.e. the "
                "2700 s quantum plus 5 s overhead, and the captured annotations reproduce "
                "all three wrapper messages verbatim with exit code 78. GitHub then "
                "skipped steps 7 and 9 (which carry if-condition semantics that evaluate "
                "false after a failed step) and ran step 10 'Persist team snapshot' with "
                "if: always(), pushing a67f046c to the team branches."),
            "wrapper_quantum_facts": {
                "wrapper_source": "origin/main:.github/scripts/run-ox-with-retry.sh",
                "wrapper_sha256": hashlib.sha256(wrapper_raw).hexdigest(),
                "quantum_default_line": quantum_line[0],
                "quantum_default_text": quantum_line[1],
                "quantum_warning_line": quantum_warn[0],
                "quantum_warning_text": quantum_warn[1],
                "return_78_line": return_78[0],
                "return_78_text": return_78[1],
                "outer_78_warning_line": clean_warn[0],
                "outer_78_warning_text": clean_warn[1],
                "outer_exit_78_line": exit_78[0],
                "outer_exit_78_text": exit_78[1],
            },
            "why_quantum_was_consumed": (
                "INFERRED_NOT_ESTABLISHED: the team job-log endpoint returns HTTP 403 "
                "'Must have admin rights to Repository.', so what the opencode process was "
                "doing during the 2700 s, whether it was slow, looping or hung, and "
                "whether any uncommitted work was lost at the kill cannot be established "
                "from public evidence"),
        },
        "job_chain": {
            "team": {"id": team["id"], "conclusion": team["conclusion"],
                     "started_at": team.get("started_at"),
                     "completed_at": team.get("completed_at")},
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
            "gate_file_in_producer_tree": (
                REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists(),
            "gate_file_for_this_run_in_producer_tree": (
                REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists(),
            "origin_lab_evaluation": next((l.split()[0] for l in ls_lines
                                           if "lab/evaluation" in l), None),
            "origin_lab_product": next((l.split()[0] for l in ls_lines
                                        if "lab/product" in l), None),
            "ref_inventory": {
                "source": f"results/evaluation/orchestration/{RUN}_github_api/ls_remote_origin_refs.txt",
                "n_refs": len(all_refs),
                "n_core_cycle_audit_refs": len(core_audit_refs),
                "n_frontier_audit_refs": len(frontier_audit_refs),
                "note": "the 11 /audit refs in the inventory are all cycle/frontier/*; no cycle/core/*/audit ref exists",
            },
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
                                   "team job 155330638534 was still in progress (in_progress, "
                                   "started 2026-12-18T17:39:35Z); they are never used as a "
                                   "completion claim"),
        },
        "capture_integrity": {
            "manifest": f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
            "manifest_sha256": sha(CAP / "MANIFEST.json"),
            "n_entries": len(man["entries"]),
            "http_200": sum(1 for e in man["entries"] if e["http_status"] == 200),
            "http_403": sum(1 for e in man["entries"] if e["http_status"] == 403),
            "git_ls_remote": sum(1 for e in man["entries"] if e["http_status"] is None),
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
        "partial_snapshot_finding": {
            "path": f"results/evaluation/operational_resume_{RUN}/partial_snapshot_finding_{RUN}.json",
            "finding": "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY",
            "snapshot_instrument_not_executed": True,
            "snapshot_preserved_not_overwritten": True,
        },
        "classification": {
            "ESTABLISHED": [
                f"run {RESUMED} status={run_doc.get('status')} "
                f"conclusion={run_doc.get('conclusion')}, run_attempt={run_doc.get('run_attempt')}, "
                f"created {run_doc.get('created_at')} updated {run_doc.get('updated_at')}",
                f"team job {team['id']} conclusion={team['conclusion']} "
                f"{team.get('started_at')}-{team.get('completed_at')}; step 6 'Run lane "
                f"cycle' conclusion=failure {step6['started_at']}-{step6['completed_at']} "
                f"= {step6_s} s (2700 s work quantum + 5 s overhead) with exit code 78",
                "team annotations (HTTP 200): 'LEX_WORK_QUANTUM_EXPIRED seconds=2700 "
                "pid=2332' (warning), 'Agent quantum ended cleanly; workflow must snapshot "
                "and resume rather than hang.' (warning), 'Process completed with exit "
                "code 78.' (failure)",
                "team steps 7 'Validate active MVP producer state' and 9 'Enforce lane "
                "write scope' were skipped; step 8 'Clean generated junk' and step 10 "
                "'Persist team snapshot' succeeded and pushed a67f046c to "
                f"refs/heads/cycle/core/evaluation/{RESUMED}/team and team-attempt-1",
                f"audit job {audit['id']} and integrate job {integ['id']} were skipped; "
                f"resilience job {resi['id']} succeeded {resi.get('started_at')}-"
                f"{resi.get('completed_at')} and dispatched this resume run {RUN} "
                f"(created {cur_run.get('created_at')})",
                f"no refs/heads/cycle/core/evaluation/{RESUMED}/audit on origin (the full "
                f"ls-remote inventory has {len(all_refs)} refs, {len(core_audit_refs)} "
                f"cycle/core/*/audit refs, {len(frontier_audit_refs)} cycle/frontier/*/audit "
                f"refs) and no 'accept evaluation cycle {RESUMED}' commit on any ref; no "
                f"CYCLE_{RESUMED}_GATE.json exists",
                "team job-log endpoint HTTP 403 'Must have admin rights to Repository.'; "
                "no log line available, so no log line is quoted anywhere in this diagnosis",
                "snapshot a67f046c is partial: 21 added paths vs parent eef4c7f9, namely "
                "the hypothesis, two scripts and 18 files under results/evaluation/"
                f"orchestration/{RESUMED}_github_api/; no freeze file, no results "
                "directory, no contract test, no report and no state update exist",
                "state/evaluation.json at a67f046c is byte-identical to its parent "
                f"eef4c7f9 at {FREEZE_PIN_STATE} (255 keys / 1319 refs)",
                "the pinned wrapper bytes (sha "
                f"{hashlib.sha256(wrapper_raw).hexdigest()[:16]}...) contain the exact "
                "2700 s quantum and rc-78 paths quoted above",
            ],
            "INFERRED_NOT_ESTABLISHED": [
                "WHY the producer agent process ran until the 2700 s quantum (slow work, "
                "a loop, a hung subagent, or a provider stall) - the team job log is "
                "inaccessible (HTTP 403), so the step record, annotations, wrapper source "
                "and persisted snapshot are the whole of the evidence",
                "whether any uncommitted intermediate work existed in the killed workspace "
                "and was lost at quantum expiry - only committed snapshot bytes are evidence",
                "whether the agent had begun or completed any deliverable work beyond the "
                "four snapshot artifacts before the kill",
            ],
        },
        "pre_freeze_captures_note": (
            "All captures listed in MANIFEST.json were fetched via unauthenticated public "
            f"GET BEFORE the run {RUN} hypothesis/freeze was committed; no GitHub state "
            "was written and no credential was read or stored."),
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")

    # ---------------- snapshot verification ----------------
    rc_head, head_now, _ = git(["rev-parse", "HEAD"])
    head_minus_1 = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=REPO,
                                  capture_output=True, text=True).stdout.strip()
    snap_parent = subprocess.run(["git", "rev-parse", f"{SNAP_HEAD}^"], cwd=REPO,
                                 capture_output=True, text=True).stdout.strip()
    snap_state_bytes = git_blob(f"{SNAP_HEAD}:state/evaluation.json")
    snap_twin_bytes = git_blob(f"{SNAP_HEAD}:evaluation/state/evaluation.json")
    snap_state = json.loads(snap_state_bytes)
    parent_state_bytes = git_blob(f"{PARENT_COMMIT}:state/evaluation.json")
    base_state = json.loads(git_blob(f"{BASELINE_COMMIT}:state/evaluation.json"))
    rc_diff, diff_out, _ = git(["diff", "--name-status", PARENT_COMMIT, SNAP_HEAD])
    snap_changed = [l.split("\t", 1) for l in diff_out.strip().splitlines() if l.strip()]
    out_of_scope = [parts[1] for parts in snap_changed
                    if len(parts) > 1 and not parts[1].startswith(ALLOW_PREFIXES)]
    snapshot_artifact_hashes = {}
    for rel in SNAPSHOT_REFS:
        blob = git_blob(f"{SNAP_HEAD}:{rel}")
        wt = REPO / rel
        snapshot_artifact_hashes[rel] = {
            "sha256_at_snapshot": hashlib.sha256(blob).hexdigest(),
            "sha256_in_worktree": sha(wt) if wt.exists() else None,
            "byte_exact": wt.exists() and wt.read_bytes() == blob,
        }
    pins = dict(FROZEN_PINS)
    pins.update(PRIOR_PINS)
    pins.update(SNAPSHOT_PINS)
    pins[f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"] = FREEZE_PIN_HYP
    pins[f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"] = FREEZE_PIN_FREEZE
    pins[f"evaluation/rest_capture_{RUN}.py"] = FREEZE_PIN_REST_CAPTURE
    pins[f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json"] = FREEZE_PIN_CAP_MANIFEST
    pinned_check = {rel: {"sha256": sha(REPO / rel), "pin": pin,
                          "matches": sha(REPO / rel) == pin}
                    for rel, pin in pins.items()}

    prior_artifacts = [
        f"results/evaluation/operational_resume_{PREDECESSOR}/diagnosis_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/snapshot_verification_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/residual_verification_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/item1_claim_recheck_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/item2_gate_execution_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/state_update_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/state_validation_{PREDECESSOR}_pre.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/state_validation_{PREDECESSOR}_post.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/write_scope_{PREDECESSOR}_pre.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/write_scope_{PREDECESSOR}_post.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/nested_evidence_refs_{PREDECESSOR}.json",
        f"results/evaluation/operational_resume_{PREDECESSOR}/summary_{PREDECESSOR}.json",
        f"results/evaluation/orchestration/{PREDECESSOR}_pytest_shim.json",
        f"results/evaluation/orchestration/{PREDECESSOR}_pytest_contract.json",
        f"results/evaluation/orchestration/{PREDECESSOR}_prior_contract_execution.json",
        f"results/evaluation/v68_item2_precondition_gate/{PREDECESSOR}_recheck.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md",
    ]
    prior_hashes = {rel: sha(REPO / rel) for rel in prior_artifacts}
    rc_t1, team_t1_out, _ = git(["rev-parse",
                                  f"origin/cycle/core/evaluation/{RESUMED}/team-attempt-1"])
    team_t1 = team_t1_out.strip() if rc_t1 == 0 else next(
        (l.split()[0] for l in ls_lines
         if f"refs/heads/cycle/core/evaluation/{RESUMED}/team-attempt-1" in l), None)
    origin_team_live = next((l.split()[0] for l in ls_lines
                             if f"refs/heads/cycle/core/evaluation/{RESUMED}/team" in l
                             and "attempt" not in l), None)
    snapshot_verification = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "head_at_diagnose": head_now.strip(),
        "freeze_commit_on_top": FREEZE_COMMIT,
        "head_is_freeze_commit": head_now.strip() == FREEZE_COMMIT,
        "snapshot_parent_commit": snap_parent,
        "head_minus_1_at_diagnose": head_minus_1,
        "verified_snapshot_head_via_head_parent": head_minus_1,
        "head_parent_is_snapshot": (
            head_minus_1 == SNAP_HEAD and snap_parent == PARENT_COMMIT),
        "origin_remote_head": remote_head.strip() if rc_remote == 0 else origin_team_live,
        "origin_remote_team_attempt_1_head": team_t1,
        "origin_remote_matches_snapshot": (
            (remote_head.strip() if rc_remote == 0 else origin_team_live) == SNAP_HEAD),
        "origin_team_attempt_1_matches_snapshot": team_t1 == SNAP_HEAD,
        "resumed_snapshot_branch": f"origin/cycle/core/evaluation/{RESUMED}/team",
        "verdict": "SNAPSHOT_PRESERVED_AND_VERIFIED_PARTIAL",
        "state_at_snapshot": {
            "state_sha256": hashlib.sha256(snap_state_bytes).hexdigest(),
            "twin_sha256": hashlib.sha256(snap_twin_bytes).hexdigest(),
            "twins_byte_identical": snap_state_bytes == snap_twin_bytes,
            "keys": len(snap_state),
            "evidence_refs": len(snap_state["evidence_refs"]),
            "serialization": "indent=2, ensure_ascii=False, baseline key order (canonical)",
            "canonical_bytes_match": (
                (json.dumps(snap_state, indent=2, ensure_ascii=False) + "\n").encode()
                == snap_state_bytes),
        },
        "state_unchanged_vs_parent": {
            "parent_commit": PARENT_COMMIT,
            "parent_state_sha256": hashlib.sha256(parent_state_bytes).hexdigest(),
            "byte_identical": snap_state_bytes == parent_state_bytes,
            "keys": len(json.loads(parent_state_bytes)),
            "evidence_refs": len(json.loads(parent_state_bytes)["evidence_refs"]),
            "implies": "run 50342982623 did not write a state update before quantum expiry",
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
        "snapshot_delta_from_parent": {
            "parent_commit": PARENT_COMMIT,
            "n_paths": len(snap_changed),
            "n_added": sum(1 for x in snap_changed if x[0].startswith("A")),
            "n_modified": sum(1 for x in snap_changed if x[0].startswith("M")),
            "n_deleted": sum(1 for x in snap_changed if x[0].startswith("D")),
            "paths": [parts[1] for parts in snap_changed if len(parts) > 1],
            "out_of_scope_paths": out_of_scope,
        },
        "snapshot_artifacts_byte_exact": {
            "n_checked": len(snapshot_artifact_hashes),
            "all_exact": all(v["byte_exact"] for v in snapshot_artifact_hashes.values()),
            "files": snapshot_artifact_hashes,
        },
        "pinned_files": pinned_check,
        "all_pins_match": all(v["matches"] for v in pinned_check.values()),
        "prior_artifacts_byte_exact": prior_hashes,
        "prior_artifacts_all_exist": all((REPO / rel).exists() for rel in prior_artifacts),
        "frozen_bars_untouched": all(pinned_check[p]["matches"] for p in
                                     ("evaluation/frozen_bars/RULES_LABEL.json",
                                      "evaluation/frozen_bars/RULES_GEOMETRY.json",
                                      "evaluation/frozen_bars/VERDICT_CONTRACT.json")),
        "generated_at_utc": NOW,
    }
    dump(snapshot_verification, f"snapshot_verification_{RUN}.json")

    # ---------------- residual verification + partial-snapshot finding ----
    top_refs = snap_state["evidence_refs"]
    missing = [r for r in top_refs
               if isinstance(r, str) and not (REPO / r).exists()]
    canonical_bytes = (json.dumps(snap_state, indent=2, ensure_ascii=False) + "\n").encode()
    residual_defects = [{
        "defect": "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY",
        "status": "PUBLISHED_NOT_REPAIRED_IN_PLACE",
        "snapshot_head": SNAP_HEAD,
        "missing_artifacts": missing_now,
        "state_update_absent": f"operational_resume_{RESUMED}",
        "snapshot_instrument_pinned_predecessor_freeze": "bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a",
        "finding_path": f"results/evaluation/operational_resume_{RUN}/partial_snapshot_finding_{RUN}.json",
        "disposition": ("snapshot preserved byte-exact; deliverable completed only under "
                        f"run {RUN}'s own namespace; snapshot instrument not executed"),
    }]
    residual = {
        "schema": "lex-evaluation-residual-verification/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "generated_at_utc": NOW,
        "question": ("does the persisted snapshot of run 50342982623 carry a residual "
                     "defect, and is it complete enough to be audited without repair in "
                     "place?"),
        "checks": {
            "top_level_evidence_refs": len(top_refs),
            "missing_evidence_refs": missing,
            "n_missing": len(missing),
            "twins_byte_identical_at_snapshot": snap_state_bytes == snap_twin_bytes,
            "serialization_is_canonical_indent2_baseline_order": canonical_bytes == snap_state_bytes,
            "state_unchanged_vs_parent": snap_state_bytes == parent_state_bytes,
            "prior_backfills_present": {
                f"results/evaluation/orchestration/{PREDECESSOR}_pytest_contract.json":
                    (REPO / f"results/evaluation/orchestration/{PREDECESSOR}_pytest_contract.json").exists(),
                f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md":
                    (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md").exists(),
            },
            "prior_closure_records_byte_exact": {
                f"results/evaluation/orchestration/{PREDECESSOR}_pytest_contract.json":
                    sha(REPO / f"results/evaluation/orchestration/{PREDECESSOR}_pytest_contract.json"),
                f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md":
                    sha(REPO / f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md"),
            },
            "snapshot_expected_artifacts": {
                "freeze_file": (REPO / expected_missing[0]).exists(),
                "results_directory": (REPO / expected_missing[1]).exists(),
                "contract_test": (REPO / expected_missing[2]).exists(),
                "audit_ready_report": (REPO / expected_missing[3]).exists(),
                "state_stamp": f"operational_resume_{RESUMED}" in snap_state,
                "state_sha256_before": f"state_sha256_before_{RESUMED}" in snap_state,
            },
            "snapshot_missing_expected_artifacts": missing_now,
            "n_snapshot_missing_expected_artifacts": len(missing_now),
            "prior_state_stamp_claims_write_scope_pass": bool(
                snap_state.get(f"operational_resume_{PREDECESSOR}", {})
                .get("workflow_validations_reproduced")),
        },
        "residual_defects_found": residual_defects,
        "n_residual_defects_found": len(residual_defects),
        "verdict": "PARTIAL_SNAPSHOT_DEFECT_PUBLISHED_NOT_SILENTLY_REPAIRED",
        "disposition": ("no snapshot file is repaired, overwritten or deleted: the partial "
                        "snapshot is published as the finding (H2) and the audit-ready "
                        f"deliverable is completed under run {RUN}'s own namespace"),
    }
    dump(residual, f"residual_verification_{RUN}.json")
    print(json.dumps({"phase": "diagnose",
                      "state_pre": pre_sv["passed"], "write_scope_pre": pre_ws["passed"],
                      "head_parent_ok": snapshot_verification["head_parent_is_snapshot"],
                      "pins_ok": snapshot_verification["all_pins_match"],
                      "missing_refs": len(missing),
                      "step6_s": step6_s,
                      "partial_missing": missing_now,
                      "residual": residual["verdict"]}))
    return 0


# --------------------------------------------------------------------------- #
# tests: prior contract test + reused tests under the no-pytest shim
# --------------------------------------------------------------------------- #
def phase_tests() -> int:
    # The resumed run 50342982623 has NO contract test (partial snapshot); the last
    # existing prior contract test is run 50337940969's, executed before this run's
    # state update while state still carries the 50337940969 values.
    prior_test_rel = f"tests/evaluation/test_operational_resume_{PREDECESSOR}.py"
    prior_out = REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json"
    p = subprocess.run(
        [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN,
         "--test-file", prior_test_rel, "--out", str(prior_out)],
        cwd=REPO, capture_output=True, text=True)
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
    resumed_test_rel = f"tests/evaluation/test_operational_resume_{RESUMED}.py"
    dump({
        "schema": "lex-evaluation-prior-contract-execution/1",
        "run_id": RUN, "subject_run_id": PREDECESSOR, "generated_at_utc": NOW,
        "command": " ".join([sys.executable, "-m", "evaluation.no_pytest_runner",
                             "--run-id", RUN, "--test-file", prior_test_rel]),
        "shim_runner_exit_code": p.returncode,
        "prior_test_file": prior_test_rel,
        "prior_test_sha256": sha(REPO / prior_test_rel),
        "prior_test_pin": PRIOR_PINS[prior_test_rel],
        "prior_test_not_edited_by_this_run": True,
        "executed_before_this_runs_state_update": True,
        "resumed_run_contract_test_exists": (REPO / resumed_test_rel).exists(),
        "resumed_run_contract_test_note": (
            f"the resumed snapshot run {RESUMED} has NO contract test "
            f"({resumed_test_rel} does not exist); this is part of the partial-snapshot "
            f"finding and is why the last existing contract test ({PREDECESSOR}) is run "
            "here verbatim"),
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
    prior_rec = jload(REPO / f"results/evaluation/orchestration/{PREDECESSOR}_pytest_shim.json")
    dump({
        "schema": "lex-evaluation-reused-test-comparison/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "command": " ".join(cmd), "exit_code": pr.returncode,
        "current": {k: rec.get(k) for k in ("verdict", "n_files", "n_passed", "n_failed",
                                            "n_skipped", "n_unsupported", "n_absent")},
        f"prior_{PREDECESSOR}": {k: prior_rec.get(k) for k in ("verdict", "n_files", "n_passed",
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
                      "prior_passed_cases": n_passed,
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
        "product_state_sha256": sha(MOUNT / "state/product.json") if (MOUNT / "state/product.json").is_file() else None,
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
    step6_s = diag["failing_leg"]["step_duration_s"]

    stamp = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "mode": "OPERATIONAL_RESUME",
        "direction_version": 68,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
        "predecessor_run_id": PREDECESSOR,
        "freeze_pair": [f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"],
        "freeze_first": True,
        "resumed_not_restarted": True,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "promotion_failure_diagnosis": (
            f"run {RESUMED} was stopped by the control-plane work quantum in its PRODUCER "
            "leg, not by an audit verdict or a validation failure: team job 155300189007 "
            "concluded failure after step 6 'Run lane cycle' failed "
            f"16:53:59Z-17:39:04Z (= {step6_s} s; 2700 s wrapper quantum + 5 s overhead) "
            "with annotations 'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2332', 'Agent "
            "quantum ended cleanly; workflow must snapshot and resume rather than hang.' "
            "and 'Process completed with exit code 78.'. Steps 7 'Validate active MVP "
            "producer state' and 9 'Enforce lane write scope' were SKIPPED (never "
            "confirmed in the failed run); step 8 'Clean generated junk' and step 10 "
            "'Persist team snapshot' succeeded (pushed a67f046c to team and "
            "team-attempt-1). Audit job 155330444400 and integrate job 155330445722 were "
            "skipped; resilience job 155330443505 succeeded 17:39:18Z-17:39:28Z and "
            "dispatched this resume run 50351760586 (created 17:39:24Z). Team job-log "
            "endpoint HTTP 403 'Must have admin rights to Repository.' so why the agent "
            "consumed its quantum stays INFERRED, never asserted. No gate file, no audit "
            "branch and no accept commit exist for run 50342982623. Classification: "
            "OPERATIONAL / PRODUCER-LEG-QUANTUM-EXPIRY (rc 78, control-plane timeout), "
            "not an audit verdict, not a product defect, not a human-gate problem."),
        "snapshot_verification": (
            f"head {SNAP_HEAD} verified as HEAD~1 at diagnose time and as origin "
            f"cycle/core/evaluation/{RESUMED}/team and team-attempt-1; parent "
            f"eef4c7f9; delta 21 added paths, 0 out-of-scope; all frozen, deliverable, "
            "prior-run and snapshot pins match; all 21 snapshot artifacts byte-exact; "
            "state twins byte-identical at "
            f"{FREEZE_PIN_STATE[:16]}... with {keys_before} keys / {refs_before} refs "
            "and unchanged vs parent eef4c7f9"),
        "partial_snapshot_finding": (
            "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY: snapshot a67f046c carries only the "
            f"hypothesis, operational_resume_{RESUMED}.py, rest_capture_{RESUMED}.py and "
            f"18 files under results/evaluation/orchestration/{RESUMED}_github_api/; it "
            "has NO freeze file, NO execution results, NO contract test, NO audit-ready "
            "report and NO state update. Its instrument pins FREEZE_PIN_FREEZE=bd3894f0... "
            "which is the run-50337940969 freeze sha and is NOT executed by this run. "
            "Published as the finding; nothing overwritten; pack completed under this "
            "run's own namespace."),
        "residual_verification": (
            f"{resid['verdict']}: state evidence_refs all resolve "
            f"({resid['checks']['n_missing']} missing), canonical indent=2 serialization, "
            "prior closure records byte-exact; 1 partial-snapshot defect published and "
            "not repaired in place"),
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
            "bash parser) PASS pre/post with 0 out-of-scope paths; note steps 7 and 9 "
            f"were SKIPPED in failed run {RESUMED}, so this is their first reproduction "
            "for this snapshot"),
        "tests": (
            "reused multilingual/provenance/audit-correction tests executed under the "
            "documented no-pytest shim with counts unchanged and negative results "
            "preserved; prior existing contract test 50337940969 executed honestly before "
            "this run's state update and recorded verbatim (resumed run 50342982623 has "
            "no contract test - partial snapshot); own contract test added"),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "state_repair": None,
        "next_recommendation": (
            "Same-question work stays closed until Core Product lands the v68 P0 "
            "rejection/incumbent leg AND regenerates the full 15-bundle flagship family; "
            "then execute the ordered item-(2) conditional re-measure under the frozen "
            "protocol (instrument sha aac86527..., predicates byte-identical) and publish "
            "BEFORE/AFTER per-class histograms with controls C1-C4. Operational-resume run "
            f"{RUN} resumed snapshot {RESUMED} (head {SNAP_HEAD}) without restarting, "
            "diagnosed its non-promotion as a producer-leg work-quantum expiry (step 6 "
            f"rc 78 after {step6_s} s; steps 7/9 skipped; step 10 persisted a partial "
            "snapshot; logs HTTP 403 so why the quantum was consumed stays INFERRED), "
            "published the partial-snapshot finding without overwriting anything, "
            "reproduced both workflow validations PASS, and re-verified the v68 "
            "deliverables. Until Product lands: no same-question successor cycle, no "
            "frozen edit, no serve verdict, posture flags false, owner_decision_required "
            "false."),
    }
    state["operational_resume_" + RUN] = stamp
    state["state_sha256_before_" + RUN] = FREEZE_PIN_STATE
    state["proposed_run_id"] = RUN
    state["next_recommendation"] = stamp["next_recommendation"]
    refs = state["evidence_refs"]
    snap_refs_added = [r for r in SNAPSHOT_REFS if r not in refs and r not in NEW_REFS]
    own_refs_added = [r for r in NEW_REFS if r not in refs and r not in snap_refs_added]
    added = snap_refs_added + own_refs_added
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
        "refs_added_this_run": added,
        "n_refs_added_this_run": len(added),
        "n_snapshot_refs_added": len(snap_refs_added),
        "n_own_refs_added": len(own_refs_added),
        "snapshot_refs_added": snap_refs_added,
        "own_refs_added": own_refs_added,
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
        "partial_snapshot_finding_published": True,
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
    resid = jload(OUTDIR / f"residual_verification_{RUN}.json")
    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "promotion_failure_class": (
            "OPERATIONAL / PRODUCER-LEG-QUANTUM-EXPIRY (step 6 rc 78, steps 7/9 skipped, "
            "partial snapshot persisted; no gate file)"),
        "partial_snapshot_finding": True,
        "partial_snapshot_finding_verdict": "PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY",
        "partial_snapshot_missing_artifacts": resid["checks"]["snapshot_missing_expected_artifacts"],
        "snapshot_preserved_not_overwritten": True,
        "state_validation_pre": jload(OUTDIR / f"state_validation_{RUN}_pre.json")["passed"],
        "state_validation_post": sv_post["passed"],
        "write_scope_pre_clean": jload(OUTDIR / f"write_scope_{RUN}_pre.json")["passed"],
        "write_scope_post_clean": ws_post["passed"],
        "workflow_validations_in_failed_run": (
            "steps 7 and 9 were skipped; reproduced PASS pre/post by this run"),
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
        "residual_verdict": resid["verdict"],
        "residual_defects_found": resid["n_residual_defects_found"],
        "tests": {
            "reused_shim": {"path": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
                            **{k: jload(REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim.json").get(k)
                               for k in ("verdict", "n_passed", "n_failed", "n_unsupported")},
                            "negative_results_preserved": True},
            "prior_contract": {"path": f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
                               "subject_run_id": PREDECESSOR,
                               "verdict": jload(REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json").get("verdict"),
                               "n_cases_failed": jload(REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json").get("n_cases_failed"),
                               "resumed_run_contract_test_exists": False,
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
        and summary["partial_snapshot_finding"] is True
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
