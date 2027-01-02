#!/usr/bin/env python3
"""Operational-resume diagnosis for run 53258790904 (evaluation lane, v68).

Run 53259583488 resumes the persisted producer snapshot of run 53258790904.
This instrument establishes, from committed and public evidence only, WHY run
53258790904 produced no durable delta and no verdict, and proves that the
snapshot it left behind is the preserved base this run works on.

Evidence used (every claim below carries the artifact that reproduces it):

  1. GitHub REST run + jobs capture for 53258790904 and 53256607735
     (results/evaluation/orchestration/<run>_run_record.json and _jobs.json).
  2. The public run-HTML annotation text for both runs
     (results/evaluation/orchestration/53259583488_public_run_annotations.json),
     retrieved from https://github.com/<owner>/<repo>/actions/runs/<id> because
     the REST annotations endpoint returns 404 unauthenticated and the job-log
     endpoint returns 403 ("Must have admin rights to Repository") for this
     public repository. Job logs were NOT read; that limitation is disclosed,
     never hidden.
  3. The control-plane sources on origin/main, re-hashed in this run:
     .github/scripts/run-ox-with-retry.sh and .github/workflows/core-lane.yml.
  4. Git refs: origin/cycle/core/evaluation/53258790904/team and HEAD.

Nothing here is a product, evidence, gate or human-gate verdict; the audit job
of 53258790904 was SKIPPED (needs: team failed), so that run issued no verdict
at all.  Exit code 0 = measured; never a pass/fail claim about the product.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "53259583488"
UNDER = "53258790904"
PRIOR = "53256607735"
OUT = REPO / f"results/evaluation/orchestration/{RUN}_orchestration_failure_diagnosis_{UNDER}.json"


def sha256_file(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git(*args: str) -> str:
    r = subprocess.run(["git", "-C", str(REPO), *args],
                       capture_output=True, text=True, timeout=60)
    return r.stdout.strip()


def git_raw(*args: str) -> bytes:
    """Raw bytes: digests must be over the exact blob, never a newline-translated
    text round-trip (subprocess text mode applies universal newlines)."""
    r = subprocess.run(["git", "-C", str(REPO), *args],
                       capture_output=True, timeout=60)
    return r.stdout


def line_of(path: Path, needle: str) -> dict:
    try:
        label = str(path.relative_to(REPO))
    except ValueError:
        label = str(path)
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return {"file": label, "line": i, "text": line.strip()}
    return {"file": label, "line": None, "text": f"NOT FOUND: {needle}"}


def main() -> int:
    started = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    run_rec_p = REPO / f"results/evaluation/orchestration/{UNDER}_run_record.json"
    jobs_p = REPO / f"results/evaluation/orchestration/{UNDER}_jobs.json"
    prior_jobs_p = REPO / f"results/evaluation/orchestration/{PRIOR}_jobs.json"
    ann_p = REPO / "results/evaluation/orchestration/53259583488_public_run_annotations.json"

    run_rec = json.loads(run_rec_p.read_text())
    jobs = json.loads(jobs_p.read_text())["jobs"]
    prior_jobs = json.loads(prior_jobs_p.read_text())["jobs"]
    ann = json.loads(ann_p.read_text())

    team = next(j for j in jobs if j["name"] == "team")
    audit = next(j for j in jobs if j["name"] == "audit")
    prior_audit = next(j for j in prior_jobs if j["name"] == "audit")

    wrapper = REPO / ".github/scripts/run-ox-with-retry.sh"
    workflow = REPO / ".github/workflows/core-lane.yml"
    # The wrapper re-executes itself from origin/main at run time; cite BOTH the
    # worktree bytes and the origin/main bytes that were operative.
    wrapper_main_b = git_raw("show", "origin/main:.github/scripts/run-ox-with-retry.sh")
    workflow_main_b = git_raw("show", "origin/main:.github/workflows/core-lane.yml")
    wrapper_main_sha = hashlib.sha256(wrapper_main_b).hexdigest()
    workflow_main_sha = hashlib.sha256(workflow_main_b).hexdigest()
    tmpw = Path("/tmp/_lex_diag_wrapper.sh"); tmpw.write_bytes(wrapper_main_b)
    tmpc = Path("/tmp/_lex_diag_workflow.yml"); tmpc.write_bytes(workflow_main_b)

    failed_steps = [s for s in team["steps"] if s["conclusion"] == "failure"]
    skipped = [s["name"] for s in team["steps"] if s["conclusion"] == "skipped"]
    annotations = ann.get(UNDER, [])

    snapshot_head = git("rev-parse", f"origin/cycle/core/evaluation/{UNDER}/team")
    head = git("rev-parse", "HEAD")
    parent = git("rev-parse", "HEAD~1")
    porcelain = git("status", "--porcelain")

    record = {
        "schema": "lex-evaluation-orchestration-failure-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "run_under_resume": UNDER,
        "prior_cycle_of_the_snapshot": PRIOR,
        "generated_at_utc": started,
        "failure_class": "ZERO_DELTA_GUARD_RC_67_ON_OPERATIONAL_RESUME",
        "verdict_scope": (
            "orchestration/validation diagnosis only: why run "
            f"{UNDER} produced no durable delta and no gate. It is NOT a "
            "product verdict, NOT an evidence verdict, NOT a gate REVISE/BLOCKED "
            "and NOT a human-gate question."),
        "public_evidence": {
            "run": {
                "id": run_rec["id"],
                "name": run_rec["name"],
                "event": run_rec["event"],
                "status": run_rec["status"],
                "conclusion": run_rec["conclusion"],
                "head_sha": run_rec["head_sha"],
                "created_at": run_rec["created_at"],
                "updated_at": run_rec["updated_at"],
                "api_url": run_rec["html_url"],
                "capture": f"results/evaluation/orchestration/{UNDER}_run_record.json",
                "capture_sha256": sha256_file(run_rec_p),
            },
            "jobs": {
                "capture": f"results/evaluation/orchestration/{UNDER}_jobs.json",
                "capture_sha256": sha256_file(jobs_p),
                "team": {"id": team["id"], "conclusion": team["conclusion"],
                         "started_at": team["started_at"],
                         "completed_at": team["completed_at"],
                         "failed_step": failed_steps[0] if failed_steps else None,
                         "skipped_steps": skipped},
                "audit": {"id": audit["id"], "conclusion": audit["conclusion"],
                          "note": "skipped: needs.team.result != success, so no "
                                  "audit branch, no CYCLE_*_GATE.json and no "
                                  "verdict exists for this run"},
                "integrate": next(j for j in jobs if j["name"] == "integrate")["conclusion"],
                "resilience": next(j for j in jobs if j["name"] == "resilience")["conclusion"],
            },
            "annotations": {
                "capture": "results/evaluation/orchestration/"
                           "53259583488_public_run_annotations.json",
                "capture_sha256": sha256_file(ann_p),
                "messages": annotations,
                "retrieval_method": "public run HTML page "
                                    "(https://github.com/Mickalive/LexMachina/actions/runs/"
                                    f"{UNDER}), div.annotation--contracted",
                "why_not_rest": "GET /actions/jobs/<id>/annotations returns 404 and "
                                "GET /actions/jobs/<id>/logs returns 403 "
                                "('Must have admin rights to Repository') unauthenticated; "
                                "job logs were NOT read (disclosed limitation).",
                "interpretation": "both annotations belong to the team job's step 6 "
                                  "'Run lane cycle': the wrapper printed "
                                  "LEX_ZERO_DELTA_REPAIR and the step ended with "
                                  "'Process completed with exit code 67'.",
            },
        },
        "mechanism": {
            "summary": (
                f"Run {UNDER} is an operational RESUME dispatch (resume_from_run_id="
                f"{PRIOR}); its agent finished successfully (rc 0) but left HEAD "
                "unchanged and the worktree clean, so the wrapper's durable-delta "
                "guard fired and exited 67, failing step 6 before state validation "
                "(step 7) and write-scope enforcement (step 9). Snapshot persistence "
                "(step 10, if: always()) then re-pushed the UNCHANGED snapshot."),
            "chain": [
                {"step": 1, "what": "core-lane.yml sets LEX_REQUIRE_DELTA=1 for the "
                                    "product and evaluation lanes on EVERY dispatch "
                                    "(repair, resume and fresh), not only repairs",
                 "cited_as": "origin/main:.github/workflows/core-lane.yml",
                 "evidence_origin_main": line_of(tmpc, 'if [[ "$LANE" == "product" || "$LANE" == "evaluation" ]]; then')},
                {"step": 2, "what": "run-ox-with-retry.sh turns LEX_REQUIRE_DELTA=1 "
                                    "into REPAIR_INTENT=true",
                 "cited_as": "origin/main:.github/scripts/run-ox-with-retry.sh",
                 "evidence": line_of(tmpw, '[[ "${LEX_REQUIRE_DELTA:-0}" == 1 ]] && REPAIR_INTENT=true')},
                {"step": 3, "what": "after an rc-0 agent run the wrapper compares "
                                    "HEAD with START_HEAD and the porcelain status; "
                                    "both unchanged -> ::error::LEX_ZERO_DELTA_REPAIR; exit 67",
                 "cited_as": "origin/main:.github/scripts/run-ox-with-retry.sh",
                 "evidence": line_of(tmpw, "LEX_ZERO_DELTA_REPAIR")},
                {"step": 4, "what": "core-lane.yml treats the non-zero exit as a team-job "
                                    "failure, so state validation and write-scope steps "
                                    "are skipped and audit/integrate never run",
                 "cited_as": "origin/main:.github/workflows/core-lane.yml",
                 "evidence": {"workflow_snapshot_push_step":
                              line_of(tmpc, 'git commit -m "$LANE cycle ${GITHUB_RUN_ID}')}},
            ],
            "control_plane_source_pins": {
                "origin/main:.github/scripts/run-ox-with-retry.sh": wrapper_main_sha,
                "origin/main:.github/workflows/core-lane.yml": workflow_main_sha,
                "worktree:.github/scripts/run-ox-with-retry.sh": sha256_file(wrapper),
                "worktree:.github/workflows/core-lane.yml": sha256_file(workflow),
                "note": "the wrapper re-executes the origin/main copy at run time "
                        "(bootstrap re-exec block), so the origin/main digests are the "
                        "operative ones; the worktree copies are the lab-branch "
                        "checkout and are recorded for transparency, not as the "
                        "operative code.",
            },
        },
        "snapshot_preservation_proof": {
            "snapshot_branch": f"origin/cycle/core/evaluation/{UNDER}/team",
            "snapshot_head": snapshot_head,
            "worktree_HEAD_at_entry": head,
            "HEAD_equals_snapshot": head == snapshot_head,
            "HEAD_parent_commit": parent,
            "prior_cycle_commit_subject": git("log", "-1", "--format=%s", snapshot_head),
            "prior_cycle_commit_date": git("log", "-1", "--format=%cI", snapshot_head),
            "porcelain_at_diagnosis_time": porcelain.splitlines() if porcelain else [],
            "tracked_files_modified_vs_HEAD": (git("diff", "--name-only").splitlines()
                                               if git("diff", "--name-only") else []),
            "untracked_entries_are_this_run_outputs": all(
                ("diagnose_orchestration_" + RUN) in line
                or line.startswith("?? results/evaluation/orchestration/")
                for line in (porcelain.splitlines() if porcelain else [])),
            "meaning": (f"run {UNDER} added NO commit of its own: the persisted "
                        "snapshot it pushed is byte-identical to the previous cycle's "
                        f"commit ({git('log', '-1', '--format=%h', snapshot_head)}). "
                        "All prior completed work is therefore preserved intact and "
                        "this run builds on it instead of restarting."),
        },
        "what_this_is_not": [
            "not a product defect: no product code, packet or bundle was touched",
            "not an evidence verdict: no benchmark was re-run or re-scored",
            "not a gate verdict: the audit job was skipped, so no CYCLE_"
            f"{UNDER}_GATE.json exists and none is claimed",
            "not a human-gate question: every posture flag stays FALSE",
            "not a model-health verdict: the free-model pool was healthy at "
            "dispatch (state/model_health.json, run 53258824188, 4 healthy models, "
            "2027-01-02T06:15:32Z)",
        ],
        "correlated_observation_reported_only": {
            "what": f"the audit job of {PRIOR} failed at step 5 'Independent audit' "
                    f"({prior_audit['started_at']} -> {prior_audit['completed_at']}, "
                    "exit code 1 per its own annotation) with steps 6/7 skipped and "
                    "integrate skipped; no gate file exists for that run either. That "
                    "failed audit is why this resume chain exists at all.",
            "why_reported_only": "job logs are not readable from this public "
                                 "repository (HTTP 403), so the cause of the audit "
                                 "exit is NOT established here; a free-model health "
                                 "refresh (run 53258824188) completed 29s after that "
                                 "audit finished and reports 4 healthy models, but "
                                 "correlation is NOT causation and none is claimed.",
            "prior_audit_capture": f"results/evaluation/orchestration/{PRIOR}_jobs.json",
            "prior_audit_capture_sha256": sha256_file(prior_jobs_p),
        },
        "route_around": [
            "factory-wide requirement 10: rc 67 means 'the producer found nothing "
            "to do', never 'the lane is broken'; it is not a product, evidence or "
            "human-gate problem",
            "every operational resume must carry a CONCRETE deliverable that the "
            "previous snapshot does not already contain (this run: the rc-67 "
            "diagnosis of record, a freeze-first v68 item-(2) precondition record "
            "on the current mount replacing the two INTEGRITY_FAILURE attempts, and "
            "the dispatch-mandated reused multilingual/provenance test execution)",
            "never re-dispatch the identical resume: the durable stop for an "
            "exhausted lane is the portfolio/state status field, not "
            "continue_recommended (factory-wide requirements 13/15, jq // dead code)",
            ".github/** is control-plane scope and is recorded here, never edited "
            "by this lane; the concrete hardening item is that the durable-delta "
            "guard is armed on non-repair evaluation dispatches, so a resume whose "
            "predecessor already finalized the snapshot fails rc 67 by construction",
        ],
        "controls": {
            "C1_captures_present_and_hashed": all(
                sha256_file(p) for p in (run_rec_p, jobs_p, prior_jobs_p, ann_p)),
            "C2_failed_step_is_run_lane_cycle": bool(
                failed_steps and failed_steps[0]["name"] == "Run lane cycle"),
            "C3_annotations_match_rc67": ("LEX_ZERO_DELTA_REPAIR" in annotations
                                          and any("exit code 67" in a for a in annotations)),
            "C4_snapshot_unchanged": snapshot_head == head == git("log", "-1", "--format=%H", snapshot_head),
            "C5_audit_skipped_no_gate_claimed": audit["conclusion"] == "skipped",
            "C6_control_plane_sources_read_from_origin_main": bool(
                wrapper_main_sha and workflow_main_sha),
            "C7_prior_committed_work_untouched": not git("diff", "--name-only").strip(),
        },
        "claim_ceiling": (
            "One orchestration fact only: why run "
            f"{UNDER} ended with no durable delta and no verdict, plus proof that "
            "its snapshot is the preserved base of this run. It measures no "
            "retrieval, counter-authority, label or geometry quantity, moves no bar, "
            "edits nothing frozen and issues no serve verdict."),
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "ready_for_owner_session": False,
                    "packet_admitted": False, "owner_decision_required": False},
        "exit_code": 0,
    }
    failed = [k for k, v in record["controls"].items() if v is not True]
    if failed:
        record["exit_code"] = 2
        record["failed_controls"] = failed
        print("INTEGRITY_FAILURE", failed)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}")
    print(f"failure_class={record['failure_class']} exit={record['exit_code']}")
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
