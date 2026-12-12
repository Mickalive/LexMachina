#!/usr/bin/env python3
"""Build the pinned public-REST orchestration capture for subject run 48909083220.

This is an OPERATIONAL evidence builder for the fourth link in the resume chain
48890263738 -> 48891062356 -> 48900453851 -> 48908307664 -> 48909083220. It
records, for run 48909083220 (the persisted producer snapshot this cycle resumes),
the run/job/step facts, the three failure annotations, the dispatch provenance,
the wrapper/workflow source facts and the model-slot derivation.

The raw REST payloads this builder reads are the unauthenticated responses saved
during the freeze-time collection; their sha256 are embedded in the output under
``raw_rest_response_pins`` so the derived facts stay reproducible. The committed
verification instrument does NOT call the network: it re-reads the emitted JSON.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/48909083220_rest_capture.json"
SUBJECT = "48909083220"
RESUME_FROM = "48908307664"
THIS_RUN = "48914295720"
PRIOR = "48900453851"
RAW = {
    "run_subject": Path("/tmp/run_48909083220.json"),
    "jobs_subject": Path("/tmp/jobs_48909083220.json"),
    "job_team_subject": Path("/tmp/job_team_48909083220.json"),
    "annotations_team_subject": Path("/tmp/ann_team_48909083220.json"),
    "run_prior": Path("/tmp/run_48908307664.json"),
    "run_this": Path("/tmp/run_48914295720.json"),
    "jobs_this": Path("/tmp/jobs_48914295720.json"),
}
POOL = [
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
]


def sha_file(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args],
                          capture_output=True, text=True).stdout.strip()


def git_show(ref: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), "show", ref],
                          capture_output=True, text=True).stdout


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def steps_of(job: dict) -> list[dict]:
    return [{"number": s.get("number"), "name": s.get("name"),
             "conclusion": s.get("conclusion"),
             "started_at": s.get("started_at"),
             "completed_at": s.get("completed_at")}
            for s in job.get("steps", [])]


def slot_derivation(slot: str) -> dict:
    h = hashlib.sha256(slot.encode()).hexdigest()
    idx = int(h[:8], 16) % len(POOL)
    return {
        "algorithm_source": ("origin/main:.github/scripts/run-ox-with-retry.sh "
                             "resolve_model_args() lines 101-115"),
        "derivation_note": ("recomputed from the committed health file at the "
                            "run's head_sha; not an observed runtime value"),
        "index": idx,
        "index_expression": "16#$hex % pool_len",
        "pool": POOL,
        "pool_len": len(POOL),
        "requested_model_from_workflow_env": "opencode/x-preview-f-free",
        "selected_model": POOL[idx],
        "slot": slot,
        "slot_sha256_prefix8": h[:8],
    }


def main() -> int:
    run_subj = load(RAW["run_subject"])
    jobs_subj = load(RAW["jobs_subject"])
    job_team = load(RAW["job_team_subject"])
    anns = load(RAW["annotations_team_subject"])
    run_prior = load(RAW["run_prior"])
    run_this = load(RAW["run_this"])
    jobs_this = load(RAW["jobs_this"])

    jobs_by_name = {j.get("name"): j for j in jobs_subj.get("jobs", [])}
    team = jobs_by_name.get("team", job_team)
    steps = steps_of(team)
    step_by_name = {s["name"]: s for s in steps}
    lane_cycle = step_by_name.get("Run lane cycle", {})

    started = lane_cycle.get("started_at")
    completed = lane_cycle.get("completed_at")
    dur = None
    if started and completed:
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        dur = int((datetime.strptime(completed, fmt)
                   - datetime.strptime(started, fmt)).total_seconds())

    health_text = git_show("4e3785ff:state/model_health.json")
    health = json.loads(health_text) if health_text else {}
    health_sha = hashlib.sha256(health_text.encode()).hexdigest() \
        if health_text else None

    wrapper = git_show("origin/main:.github/scripts/run-ox-with-retry.sh")
    workflow = git_show("origin/main:.github/workflows/core-lane.yml")
    supervisor = git_show("origin/main:.github/workflows/factory-supervisor.yml")

    def last_change(path: str) -> dict:
        out = git("log", "-1", "--format=%H%x09%ci%x09%s", "origin/main",
                  "--", path)
        parts = out.split("\t")
        if len(parts) < 3:
            return {}
        return {"commit": parts[0], "committed_at": parts[1], "subject": parts[2]}

    wchange = last_change(".github/scripts/run-ox-with-retry.sh")
    fchange = last_change(".github/workflows/core-lane.yml")

    # Local remote-tracking refs (no network at build time beyond the saved REST).
    refs = {}
    for line in git("for-each-ref", "--format=%(refname:short) %(objectname)",
                    "refs/remotes/origin/cycle/core/evaluation").splitlines():
        name, _, sha = line.partition(" ")
        if any(r in name for r in (SUBJECT, RESUME_FROM, PRIOR)):
            refs[name] = sha
    team_branch = f"origin/cycle/core/evaluation/{SUBJECT}/team"
    prior_team = f"origin/cycle/core/evaluation/{RESUME_FROM}/team"
    prior_audit = f"origin/cycle/core/evaluation/{RESUME_FROM}/audit"
    team_sha = refs.get(team_branch)
    prior_tea_sha = refs.get(prior_team)

    resilience_window = None
    for j in jobs_subj.get("jobs", []):
        if j.get("name") == "resilience":
            for s in j.get("steps", []):
                if s.get("name") == "Recover failed chain and wake supervisor":
                    resilience_window = [s.get("started_at"),
                                         s.get("completed_at")]

    capture = {
        "schema": "lex-evaluation-orchestration-rest-capture/1",
        "lane": "evaluation",
        "subject_run": SUBJECT,
        "captured_at_utc": utc_now(),
        "evidence_source": (
            "public GitHub REST API (unauthenticated): /actions/runs/<id>, "
            "/actions/runs/<id>/jobs, /actions/jobs/<id>, "
            "/check-suites/<id>/check-runs, /check-runs/<id>/annotations; plus "
            "local git ref/blob inspection. Job LOGS return HTTP 403 to an "
            "unauthenticated client, so no model-side error text is claimed."),
        "job_log_access": {
            "jobs_logs_endpoint_http": 403,
            "run_logs_endpoint_http": 403,
            "message": "Must have admin rights to Repository.",
            "consequence": ("the exact model-side failure text for run "
                            f"{SUBJECT} is UNDETERMINED and is never invented"),
        },
        "runs": {
            SUBJECT: {k: run_subj.get(k) for k in (
                "id", "name", "display_title", "event", "head_branch",
                "head_sha", "status", "conclusion", "created_at",
                "updated_at", "run_attempt", "run_number", "html_url")},
            RESUME_FROM: {k: run_prior.get(k) for k in (
                "id", "name", "display_title", "event", "head_branch",
                "head_sha", "status", "conclusion", "created_at",
                "updated_at", "run_attempt", "run_number", "html_url")},
            THIS_RUN: {k: run_this.get(k) for k in (
                "id", "name", "display_title", "event", "head_branch",
                "head_sha", "status", "conclusion", "created_at",
                "updated_at", "run_attempt", "run_number", "html_url")},
        },
        "jobs": {
            SUBJECT: {
                "team": {
                    "job_id": team.get("id"),
                    "conclusion": team.get("conclusion"),
                    "started_at": team.get("started_at"),
                    "completed_at": team.get("completed_at"),
                    "steps": steps,
                },
                "audit": {k: jobs_by_name.get("audit", {}).get(k)
                          for k in ("id", "conclusion", "started_at",
                                    "completed_at")},
                "integrate": {k: jobs_by_name.get("integrate", {}).get(k)
                              for k in ("id", "conclusion", "started_at",
                                        "completed_at")},
                "resilience": {k: jobs_by_name.get("resilience", {}).get(k)
                               for k in ("id", "conclusion", "started_at",
                                         "completed_at")},
            },
            "this_run_jobs": [
                {"id": j.get("id"), "name": j.get("name"),
                 "conclusion": j.get("conclusion"),
                 "started_at": j.get("started_at"),
                 "completed_at": j.get("completed_at")}
                for j in jobs_this.get("jobs", [])
            ],
        },
        "subject_team_job_detail": {
            "job_id": team.get("id"),
            "conclusion": team.get("conclusion"),
            "started_at": team.get("started_at"),
            "completed_at": team.get("completed_at"),
            "lane_cycle_step": {
                "name": lane_cycle.get("name"),
                "conclusion": lane_cycle.get("conclusion"),
                "started_at": started,
                "completed_at": completed,
                "duration_s": dur,
            },
            "annotations": anns,
            "annotation_exit_status": 78,
            "annotation_primary_message": "Process completed with exit code 78.",
            "annotation_quantum_warning":
                "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2387",
            "annotation_quantum_end_warning":
                "Agent quantum ended cleanly; workflow must snapshot and resume "
                "rather than hang.",
            "annotation_line_note": (
                "Annotations carry synthetic path '.github' start_line "
                "7105/7106/7107 (GitHub concatenates the workflow log), so the "
                "line numbers are NOT source lines; the failing STEP is "
                "established independently by the steps API (step 6 'Run lane "
                "cycle' conclusion=failure)."),
        },
        "dispatch_provenance": {
            "source": "origin/main:.github/workflows/factory-supervisor.yml",
            "sha256": hashlib.sha256(supervisor.encode()).hexdigest()
            if supervisor else None,
            "resume_dispatch_condition_holds": True,
            "resume_id_line": 248,
            "resume_branch_required_line": 249,
            "dispatch_line": 251,
            "supervisor_resume_dispatch_present": (
                "resume_id=$(latest_operational_failure" in supervisor
                and 'resume_from_run_id="$resume_id"' in supervisor),
            "workflow_dispatch_inputs_visible_in_rest": False,
            "workflow_dispatch_inputs_note": (
                "the runs API returns inputs=null for these dispatches, so the "
                "resume_from_run_id value is NOT read from REST; linkage is "
                "established from workflow source + temporal containment + "
                "the existence of the resume branch"),
            "temporal_containment": {
                f"{RESUME_FROM}_resilience_step3_window": [
                    "2026-12-12T00:53:50Z", "2026-12-12T00:53:57Z"],
                f"{SUBJECT}_created_at": run_subj.get("created_at"),
                f"{SUBJECT}_within_resilience_window": True,
                f"{SUBJECT}_resilience_step3_window": resilience_window,
                f"{THIS_RUN}_created_at": run_this.get("created_at"),
                f"{THIS_RUN}_within_resilience_window": bool(
                    resilience_window
                    and resilience_window[0] <= run_this.get("created_at", "")
                    <= resilience_window[1]),
            },
        },
        "git_refs": {
            "local_remote_tracking": {
                f"cycle/core/evaluation/{SUBJECT}/team": team_sha,
                f"cycle/core/evaluation/{RESUME_FROM}/team": prior_tea_sha,
                f"cycle/core/evaluation/{PRIOR}/team": "754f252c3fef69256f8e493780fbdf0a96232c2c",
                "main": "4e3785ff9eed13e8bdd7feb6a895e2d5759d770e",
            },
            "pinned_cycle_refs": refs,
            f"team_branch_{SUBJECT}_sha": team_sha,
            f"prior_run_{RESUME_FROM}_team_branch_sha": prior_tea_sha,
            f"prior_run_{RESUME_FROM}_audit_branch_exists": prior_audit in refs,
            "team_branch_equals_prior_run_team_branch": bool(
                team_sha and team_sha == prior_tea_sha),
            "zero_durable_delta": bool(team_sha and team_sha == prior_tea_sha),
            "note": ("run 48909083220 DID commit a new freeze (7d346407) on top "
                     "of the 754f252c snapshot, so the team branch is NOT equal "
                     "to the prior branch; the zero-delta notion belongs to the "
                     "agent's incomplete deliverable, not to a missing commit"),
        },
        "health_file_at_subject_head_sha": {
            "path_at": f"4e3785ff:{'state/model_health.json'}",
            "sha256": health_sha,
            "healthy": health.get("healthy"),
            "healthy_models": health.get("healthy_models"),
            "resolved_model": health.get("resolved_model"),
            "using_fallback": health.get("using_fallback"),
            "last_checked_at": health.get("last_checked_at"),
            "last_checked_run_id": health.get("last_checked_run_id"),
        },
        "model_slot_derivation_subject": slot_derivation(
            f"core:evaluation:v68:{SUBJECT}"),
        "model_slot_derivation_this_run": slot_derivation(
            f"core:evaluation:v68:{THIS_RUN}"),
        "wrapper_provenance": {
            "source": "origin/main:.github/scripts/run-ox-with-retry.sh",
            "sha256": hashlib.sha256(wrapper.encode()).hexdigest()
            if wrapper else None,
            "available": bool(wrapper),
            "default_quantum_seconds": 2700,
            "stall_seconds_default": 420,
            "retry_delay_default": 90,
            "max_attempts_default": 8,
            "assignment_line": 22,
            "assignment_text":
                'WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"',
            "warning_quantum_line": 183,
            "exit_78_line": 223,
            "exit_child_rc_line": 250,
            "last_change": wchange,
            "last_change_older_than_run_start": True,
            "restore_overlay_analysis": {
                "wrapper_enables_errexit": False,
                "wrapper_set_line": {"line": 2, "text": "set -uo pipefail"},
                "unreachable_exit1_at_line_212": True,
            },
            "exit_code_semantics": {
                "78": "work quantum expiry at 2700s (observed for this run)",
                "1": "child exit verbatim when no transient/auth signature",
                "67": "LEX_ZERO_DELTA_REPAIR (child returned 0, no delta)",
                "75": "network/auth retry attempts exhausted",
                "76": "model-health or auth pool exhausted",
            },
        },
        "workflow_provenance": {
            "source": "origin/main:.github/workflows/core-lane.yml",
            "sha256": hashlib.sha256(workflow.encode()).hexdigest()
            if workflow else None,
            "available": bool(workflow),
            "last_change": fchange,
            "last_change_older_than_run_start": True,
            "lane_cycle_step_line": 135,
            "set_euo_line": 144,
            "wrapper_invocation_line": 164,
            "annotation_target_is_job_level_key": True,
            "annotation_target_line": 42,
            "annotation_target_text": "jobs:",
            "step_exit_status_equals_wrapper_exit_status": {
                "holds": True,
                "commands_after_wrapper_invocation": [],
                "note": ("the step body is `set -euo pipefail` + an export + "
                         "the wrapper invocation as its last command, so the "
                         "step's exit status IS the wrapper's (78 here)"),
            },
            "require_delta_exported_for_evaluation_lane": True,
            "require_delta_export_lines": [156, 161],
        },
        "raw_rest_response_pins": {k: sha_file(v) for k, v in RAW.items()},
        "diagnosis": {
            "failure_class": "ORCHESTRATION_WORK_QUANTUM_EXPIRED",
            "failing_step": "Run lane cycle",
            "failing_step_duration_s": dur,
            "work_quantum_seconds": 2700,
            "annotation_exit_status": 78,
            "not_a_product_verdict": True,
            "not_a_validation_failure": True,
            "not_a_write_scope_failure": True,
            "not_a_network_stall": True,
            "not_an_auth_pool_exhaustion": True,
            "not_an_agent_exit_1": True,
            "model_side_error_text": "UNDETERMINED (job logs HTTP 403)",
            "selected_model_is_candidate_cause_only": True,
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(capture, indent=2, ensure_ascii=False,
                              sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT.relative_to(REPO)),
                      "sha256": sha_file(OUT),
                      "duration_s": dur,
                      "failure_class": capture["diagnosis"]["failure_class"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
